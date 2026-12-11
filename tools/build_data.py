"""Build data/players.js for Full Chem from three public datasets.

Usage:
  python tools/build_data.py <ewenme-squads dir> <PL-History-Dashboard dir> <top5-football-dataset dir>

Seasons and sources (a player counts for every club he played for that season):
  2004-05 to 2020-21  Premier League: PL-History appearances, positions from ewenme (matched on birth date)
                      LaLiga, Serie A, Bundesliga, Ligue 1: ewenme (Transfermarkt squads)
  2024-25, 2025-26    all five leagues: top5 players with minutes, positions from EA FC (SoFIFA),
                      then the game's hand-made 2023-26 data, then ewenme

Players with no specific position or no nationality are left out rather than guessed.
Each player gets a tier: 2 = star (puzzles are built from these), 1 = regular, 0 = squad player.
Every tier can be typed in as an answer.
  2004-05 to 2020-21: regular = 900+ PL minutes, or (other leagues) 4+ top-flight seasons and aged 19+;
                      star = regular with 8+ top-flight seasons in these datasets
  2024-25, 2025-26:   regular = 900+ minutes; star = regular who was in the game's hand-made 2023-26 squads,
                      or played 2000+ minutes
"""
import csv, glob, json, os, re, sys, unicodedata, collections

EW, PLH, T5 = sys.argv[1:4]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'players.js')
sys.stdout.reconfigure(encoding='utf-8')

LEAGUE_FILES = {'premier_league': 'Premier League', 'primera_division': 'LaLiga', 'serie_a': 'Serie A',
                '1_bundesliga': 'Bundesliga', 'ligue_1': 'Ligue 1'}
T5_LEAGUE = {'ENG-Premier League': 'Premier League', 'ESP-La Liga': 'LaLiga', 'ITA-Serie A': 'Serie A',
             'GER-Bundesliga': 'Bundesliga', 'FRA-Ligue 1': 'Ligue 1'}

# ---------- clubs: one short name per club, whatever the source calls it ----------
CLUB = {
    # England
    'AFC Bournemouth': 'Bournemouth', 'Brighton & Hove Albion': 'Brighton', 'Manchester City': 'Man City',
    'Manchester United': 'Man United', 'Manchester Utd': 'Man United', 'Newcastle United': 'Newcastle',
    'Nottingham Forest': 'Nottm Forest', 'Nottingham': 'Nottm Forest', 'Queens Park Rangers': 'QPR',
    'Tottenham Hotspur': 'Tottenham', 'West Bromwich Albion': 'West Brom', 'West Ham United': 'West Ham',
    'Wolverhampton Wanderers': 'Wolves', 'Sunderland AFC': 'Sunderland',
    # Spain
    'Albacete Balompié': 'Albacete', 'Athletic Bilbao': 'Athletic Club', 'CA Osasuna': 'Osasuna', 'CD Leganés': 'Leganés',
    'CD Numancia': 'Numancia', 'CD Tenerife': 'Tenerife', 'Celta de Vigo': 'Celta Vigo', 'Deportivo Alavés': 'Alavés',
    'Deportivo de La Coruña': 'Deportivo La Coruña', 'Gimnàstic de Tarragona': 'Gimnàstic', 'Levante UD': 'Levante',
    'RCD Espanyol Barcelona': 'Espanyol', 'RCD Mallorca': 'Mallorca', 'Real Betis Balompié': 'Real Betis',
    'Recreativo Huelva': 'Recreativo', 'SD Eibar': 'Eibar', 'SD Huesca': 'Huesca', 'UD Almería': 'Almería',
    'UD Las Palmas': 'Las Palmas', 'Xerez CD': 'Xerez', 'Real Valladolid CF': 'Valladolid', 'Real Murcia CF': 'Murcia',
    # Italy
    'AC Cesena': 'Cesena', 'AC Milan': 'Milan', 'AC Siena': 'Siena', 'ACD Treviso': 'Treviso', 'ACF Fiorentina': 'Fiorentina',
    'AS Bari': 'Bari', 'AS Livorno': 'Livorno', 'AS Roma': 'Roma', 'Ascoli Calcio 1898': 'Ascoli', 'Atalanta BC': 'Atalanta',
    'Benevento Calcio': 'Benevento', 'Bologna FC 1909': 'Bologna', 'Brescia Calcio': 'Brescia', 'Cagliari Calcio': 'Cagliari',
    'Calcio Catania': 'Catania', 'Carpi FC 1909': 'Carpi', 'Chievo Verona': 'Chievo', 'Delfino Pescara 1936': 'Pescara',
    'FC Internazionale': 'Inter', 'Inter Milan': 'Inter', 'FC Messina Peloro': 'Messina', 'Frosinone Calcio': 'Frosinone',
    'Genoa CFC': 'Genoa', 'Juventus FC': 'Juventus', 'Novara Calcio 1908': 'Novara', 'Parma Calcio 1913': 'Parma',
    'Parma FC': 'Parma', 'Reggina Calcio': 'Reggina', 'SPAL 2013': 'SPAL', 'SS Lazio': 'Lazio', 'SSC Napoli': 'Napoli',
    'Spezia Calcio': 'Spezia', 'UC Sampdoria': 'Sampdoria', 'US Lecce': 'Lecce', 'US Palermo': 'Palermo',
    'US Sassuolo': 'Sassuolo', 'Udinese Calcio': 'Udinese',
    # Germany
    '1. FC Köln': 'Köln', '1.FC Kaiserslautern': 'Kaiserslautern', '1.FC Nuremberg': 'Nürnberg', '1.FC Union Berlin': 'Union Berlin',
    '1.FSV Mainz 05': 'Mainz 05', 'Bayer 04 Leverkusen': 'Leverkusen', 'Bayern Munich': 'Bayern', 'Borussia Dortmund': 'Dortmund',
    'Borussia Mönchengladbach': 'Gladbach', 'Eintracht Frankfurt': 'Frankfurt', 'FC Energie Cottbus': 'Energie Cottbus',
    'FC Hansa Rostock': 'Hansa Rostock', 'FC Ingolstadt 04': 'Ingolstadt', 'FC St. Pauli': 'St. Pauli', 'St Pauli': 'St. Pauli',
    'Hertha BSC': 'Hertha', 'MSV Duisburg': 'Duisburg', 'SC Freiburg': 'Freiburg', 'SC Paderborn 07': 'Paderborn',
    'SV Darmstadt 98': 'Darmstadt', 'SV Werder Bremen': 'Werder Bremen', 'SpVgg Greuther Fürth': 'Greuther Fürth',
    'TSG 1899 Hoffenheim': 'Hoffenheim', 'VfB Stuttgart': 'Stuttgart', 'VfL Bochum': 'Bochum', 'VfL Wolfsburg': 'Wolfsburg',
    # France
    'AC Ajaccio': 'Ajaccio', 'AC Le Havre': 'Le Havre', 'AJ Auxerre': 'Auxerre', 'AS Monaco': 'Monaco', 'AS Nancy-Lorraine': 'Nancy',
    'AS Saint-Étienne': 'Saint-Étienne', 'Amiens SC': 'Amiens', 'SC Amiens': 'Amiens', 'Athlétic Club Arlésien': 'Arles-Avignon',
    'CS Sedan-Ardennes': 'Sedan', 'Dijon FCO': 'Dijon', 'FCO Dijon': 'Dijon', 'EA Guingamp': 'Guingamp', 'ES Troyes AC': 'Troyes',
    'FC Girondins Bordeaux': 'Bordeaux', 'FC Istres Ouest Provence': 'Istres', 'FC Sochaux-Montbéliard': 'Sochaux',
    'FC Évian Thonon Gaillard': 'Evian', 'GFC Ajaccio': 'Gazélec Ajaccio', 'Grenoble Foot 38': 'Grenoble',
    'HSC Montpellier': 'Montpellier', 'Montpellier HSC': 'Montpellier', 'LOSC Lille': 'Lille', 'Le Mans Union Club 72': 'Le Mans',
    'Nîmes Olympique': 'Nîmes', 'OGC Nice': 'Nice', 'Olympique Lyon': 'Lyon', 'Olympique Marseille': 'Marseille',
    'Paris Saint-Germain': 'PSG', 'Paris': 'Paris FC', 'RC Lens': 'Lens', 'RC Strasbourg Alsace': 'Strasbourg', 'SC Bastia': 'Bastia',
    'SCO Angers': 'Angers', 'SM Caen': 'Caen', 'Stade Brest 29': 'Brest', 'Stade Reims': 'Reims', 'Stade Rennais FC': 'Rennes',
    'US Boulogne': 'Boulogne', 'Valenciennes FC': 'Valenciennes',
}
def club(n):
    n = n.strip()
    if n in CLUB: return CLUB[n]
    n = re.sub(r'^(FC|AFC) | (FC|AFC|CF)$', '', n)
    return CLUB.get(n, n)

# ---------- nations: FIFA codes, as the game uses ----------
NAT = {
    'Afghanistan': 'AFG', 'Albania': 'ALB', 'Algeria': 'ALG', 'Angola': 'ANG', 'Antigua and Barbuda': 'ATG', 'Antigua & Barbuda': 'ATG',
    'Argentina': 'ARG', 'Armenia': 'ARM', 'Australia': 'AUS', 'Austria': 'AUT', 'Azerbaijan': 'AZE', 'Bangladesh': 'BAN',
    'Barbados': 'BRB', 'Belarus': 'BLR', 'Belgium': 'BEL', 'Benin': 'BEN', 'Bermuda': 'BER', 'Bolivia': 'BOL',
    'Bosnia-Herzegovina': 'BIH', 'Bosnia & Herzegovina': 'BIH', 'Brazil': 'BRA', 'Bulgaria': 'BUL', 'Burkina Faso': 'BFA',
    'Burundi': 'BDI', 'Cambodia': 'CAM', 'Cameroon': 'CMR', 'Canada': 'CAN', 'Cape Verde': 'CPV', 'Central African Republic': 'CTA',
    'Chad': 'CHA', 'Chile': 'CHI', 'China': 'CHN', 'Colombia': 'COL', 'Comoros': 'COM', 'Congo': 'CGO', 'Costa Rica': 'CRC',
    "Cote d'Ivoire": 'CIV', 'Cote D’Ivoire': 'CIV', 'Croatia': 'CRO', 'Cuba': 'CUB', 'Curacao': 'CUW', 'Cyprus': 'CYP',
    'Czech Republic': 'CZE', 'DR Congo': 'COD', 'Denmark': 'DEN', 'Dominican Republic': 'DOM', 'Ecuador': 'ECU', 'Egypt': 'EGY',
    'England': 'ENG', 'Equatorial Guinea': 'EQG', 'Eritrea': 'ERI', 'Estonia': 'EST', 'Faroe Island': 'FRO', 'Faroe Islands': 'FRO',
    'Finland': 'FIN', 'France': 'FRA', 'French Guiana': 'GUF', 'Gabon': 'GAB', 'Georgia': 'GEO', 'Germany': 'GER', 'Ghana': 'GHA',
    'Gibraltar': 'GIB', 'Greece': 'GRE', 'Grenada': 'GRN', 'Guadeloupe': 'GLP', 'Guatemala': 'GUA', 'Guinea': 'GUI',
    'Guinea-Bissau': 'GNB', 'Guyana': 'GUY', 'Haiti': 'HAI', 'Honduras': 'HON', 'Hungary': 'HUN', 'Iceland': 'ISL',
    'Indonesia': 'IDN', 'Iran': 'IRN', 'Iraq': 'IRQ', 'Ireland': 'IRL', 'Israel': 'ISR', 'Italy': 'ITA', 'Jamaica': 'JAM',
    'Japan': 'JPN', 'Jordan': 'JOR', 'Kazakhstan': 'KAZ', 'Kenya': 'KEN', 'Korea, North': 'PRK', 'Korea, South': 'KOR',
    'South Korea': 'KOR', 'Kosovo': 'KOS', 'Kyrgyzstan': 'KGZ', 'Latvia': 'LVA', 'Lebanon': 'LBN', 'Liberia': 'LBR', 'Libya': 'LBY',
    'Liechtenstein': 'LIE', 'Lithuania': 'LTU', 'Luxembourg': 'LUX', 'Macao': 'MAC', 'Madagascar': 'MAD', 'Malawi': 'MWI',
    'Malaysia': 'MAS', 'Mali': 'MLI', 'Malta': 'MLT', 'Martinique': 'MTQ', 'Mauritania': 'MTN', 'Mauritius': 'MRI',
    'Mexico': 'MEX', 'Moldova': 'MDA', 'Monaco': 'MON', 'Montenegro': 'MNE', 'Montserrat': 'MSR', 'Morocco': 'MAR',
    'Mozambique': 'MOZ', 'Namibia': 'NAM', 'Netherlands': 'NED', 'Neukaledonien': 'NCL', 'New Zealand': 'NZL', 'Niger': 'NIG',
    'Nigeria': 'NGA', 'North Macedonia': 'MKD', 'Northern Ireland': 'NIR', 'Norway': 'NOR', 'Oman': 'OMA', 'Pakistan': 'PAK',
    'Palästina': 'PLE', 'Panama': 'PAN', 'Paraguay': 'PAR', 'Peru': 'PER', 'Philippines': 'PHI', 'Poland': 'POL',
    'Portugal': 'POR', 'Qatar': 'QAT', 'Romania': 'ROU', 'Russia': 'RUS', 'Réunion': 'REU', 'San Marino': 'SMR',
    'Saudi Arabia': 'KSA', 'Scotland': 'SCO', 'Senegal': 'SEN', 'Serbia': 'SRB', 'Seychelles': 'SEY', 'Sierra Leone': 'SLE',
    'Slovakia': 'SVK', 'Slovenia': 'SVN', 'Somalia': 'SOM', 'South Africa': 'RSA', 'Spain': 'ESP', 'St. Kitts & Nevis': 'SKN',
    'St. Lucia': 'LCA', 'Suriname': 'SUR', 'Sweden': 'SWE', 'Switzerland': 'SUI', 'Syria': 'SYR', 'Tahiti': 'TAH',
    'Tajikistan': 'TJK', 'Tanzania': 'TAN', 'Thailand': 'THA', 'The Gambia': 'GAM', 'Gambia': 'GAM', 'Togo': 'TOG',
    'Trinidad and Tobago': 'TRI', 'Trinidad & Tobago': 'TRI', 'Tunisia': 'TUN', 'Turkey': 'TUR', 'Turkiye': 'TUR',
    'Uganda': 'UGA', 'Ukraine': 'UKR', 'United Arab Emirates': 'UAE', 'United States': 'USA', 'Uruguay': 'URU',
    'Uzbekistan': 'UZB', 'Venezuela': 'VEN', 'Wales': 'WAL', 'Zambia': 'ZAM', 'Zimbabwe': 'ZIM',
}
T5_NAT = {'KVX': 'KOS'}  # top5 codes that differ from the game's
NAT_NAME = {v: k for k, v in NAT.items()}
NAT_NAME.update({'KOR': 'Korea Republic', 'PRK': 'Korea DPR', 'CIV': "Côte d'Ivoire", 'BIH': 'Bosnia and Herzegovina',
                 'FRO': 'Faroe Islands', 'GAM': 'Gambia', 'TUR': 'Türkiye', 'CZE': 'Czechia', 'IRL': 'Republic of Ireland',
                 'NCL': 'New Caledonia', 'PLE': 'Palestine', 'CUW': 'Curaçao', 'ATG': 'Antigua and Barbuda',
                 'TRI': 'Trinidad and Tobago', 'KSA': 'Saudi Arabia', 'PUR': 'Puerto Rico', 'REU': 'Réunion'})

# ---------- positions: only the game's own codes ----------
TM_POS = {'Goalkeeper': ['GK'], 'Centre-Back': ['CB'], 'Sweeper': ['CB'], 'Right-Back': ['RB'], 'Left-Back': ['LB'],
          'Defensive Midfield': ['CDM', 'CM'], 'Central Midfield': ['CM'], 'Attacking Midfield': ['CAM'],
          'Right Midfield': ['RM', 'RW'], 'Left Midfield': ['LM', 'LW'], 'Right Winger': ['RW', 'RM'],
          'Left Winger': ['LW', 'LM'], 'Centre-Forward': ['ST'], 'Second Striker': ['ST', 'CAM']}
EA_POS = {'GK': 'GK', 'CB': 'CB', 'RB': 'RB', 'LB': 'LB', 'RWB': 'RB', 'LWB': 'LB', 'CDM': 'CDM', 'CM': 'CM', 'CAM': 'CAM',
          'RM': 'RM', 'LM': 'LM', 'RW': 'RW', 'LW': 'LW', 'ST': 'ST', 'CF': 'ST'}

def fold(s):
    s = unicodedata.normalize('NFKD', s.replace('ø', 'o').replace('Ø', 'O').replace('ł', 'l').replace('ı', 'i').replace('ß', 'ss'))
    return re.sub(r'[^a-z ]', '', ''.join(c for c in s if not unicodedata.combining(c)).lower().replace('-', ' ')).strip()
def key(name, yob): return f'{fold(name)}|{yob}'
def surname(name): return fold(name).split()[-1] if fold(name) else ''
def season_label(y): return f'{y}-{str(y + 1)[2:]}'

# ---------- load ewenme (Transfermarkt) ----------
ew = []  # dicts: season, league, club, name, nat, pos, dob, yob
for path in glob.glob(os.path.join(EW, 'data', '*', '*.csv')):
    lg = LEAGUE_FILES.get(os.path.splitext(os.path.basename(path))[0])
    year = int(os.path.basename(os.path.dirname(path)))
    if not lg or not 2004 <= year <= 2020: continue
    for r in csv.DictReader(open(path, encoding='utf-8')):
        ew.append({'season': season_label(year), 'league': lg, 'club': club(r['club_name']), 'name': r['player_name'].strip(),
                   'nat': NAT.get(r['nationality']), 'pos': TM_POS.get(r['position']), 'dob': r['date_of_birth'] if r['date_of_birth'][:4].isdigit() else '',
                   'yob': r['date_of_birth'][:4] if r['date_of_birth'][:4].isdigit() else '', 'year': year})
ew_by_dob = collections.defaultdict(list)
for r in ew: ew_by_dob[(r['dob'], surname(r['name']))].append(r)
ew_pos_by_key = {}
for r in sorted(ew, key=lambda r: r['year']):
    if r['pos']: ew_pos_by_key[key(r['name'], r['yob'])] = r['pos']

# ---------- load PL-History ----------
plh = []
for r in csv.DictReader(open(os.path.join(PLH, 'data', 'player_seasons.csv'), encoding='utf-8')):
    y = int(r['season'][:4])
    if not (2004 <= y <= 2020 or y in (2024, 2025)): continue
    if int(r['appearances'] or 0) < 1: continue
    plh.append({'season': season_label(y), 'name': r['player'].strip(), 'club': club(r['club']), 'nat': NAT.get(r['nationality']),
                'dob': r['birth_date'], 'yob': r['birth_date'][:4], 'mins': int(float(r['minutes'] or 0)), 'year': y})

# ---------- load top5 + SoFIFA positions ----------
D5 = os.path.join(T5, 'data')
ea_pos = {}
for r in csv.DictReader(open(os.path.join(D5, 'clean', 'sofifa_players.csv'), encoding='utf-8')):
    toks = re.split(r'\s+', r['name'].strip())
    ps = []
    for t in reversed(toks):
        if t in EA_POS: ps.insert(0, EA_POS[t])
        else: break
    ps = list(dict.fromkeys(ps))
    if ps and r['id']: ea_pos[str(int(float(r['id'])))] = ps
t5 = []
for r in csv.DictReader(open(os.path.join(D5, 'master', 'player_seasons.csv'), encoding='utf-8')):
    mins = int(float(r['playing_time_min'] or 0))
    if mins <= 0: continue
    yob = str(int(float(r['born']))) if r['born'] else ''
    fid = str(int(float(r['fifa_id']))) if r.get('fifa_id') else ''
    t5.append({'season': '2024-25' if r['season'] == '2425' else '2025-26', 'league': T5_LEAGUE[r['league']], 'club': club(r['team']),
               'name': r['player'].strip(), 'nat': T5_NAT.get(r['nation'], r['nation']) or None, 'yob': yob, 'mins': mins,
               'ea': ea_pos.get(fid)})

# ---------- the game's own hand-made positions (2023-24 and its 2024-26 edits) ----------
own_pos = {}
pj = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'own_positions.json')
if os.path.exists(pj):
    for name, ps in json.load(open(pj, encoding='utf-8')).items(): own_pos[fold(name)] = ps

# ---------- career length, to tell regulars from youth-team names ----------
seasons_of = collections.defaultdict(set)
for r in ew: seasons_of[key(r['name'], r['yob'])].add(r['season'])
for r in plh: seasons_of[key(r['name'], r['yob'])].add(r['season'])
for r in t5: seasons_of[key(r['name'], r['yob'])].add(r['season'])

# ---------- assemble ----------
rows = collections.defaultdict(list)  # season -> list of row dicts
drop = collections.Counter()
def add(season, league, clubname, name, nat, pos, yob, core):
    if not nat: drop['no nation'] += 1; return
    if not pos: drop['no position'] += 1; return
    rows[season].append({'league': league, 'club': clubname, 'name': name, 'nat': nat, 'pos': pos, 'yob': yob or '', 'core': core})

def tier_old(r, regular):
    if not regular: return 0
    return 2 if len(seasons_of[key(r['name'], r['yob'])]) >= 8 else 1

for y in range(2004, 2021):
    s = season_label(y)
    # Premier League: who appeared, with ewenme's position matched on birth date and surname
    for r in (x for x in plh if x['season'] == s):
        cands = ew_by_dob.get((r['dob'], surname(r['name'])), [])
        same = [c for c in cands if c['season'] == s and c['pos']] or [c for c in cands if c['pos']]
        pos = same[0]['pos'] if same else ew_pos_by_key.get(key(r['name'], r['yob'])) or own_pos.get(fold(r['name']))
        nat = r['nat'] or (same[0]['nat'] if same else None)
        add(s, 'Premier League', r['club'], r['name'], nat, pos, r['yob'], tier_old(r, r['mins'] >= 900))
    # other four leagues: Transfermarkt squads
    for r in (x for x in ew if x['season'] == s and x['league'] != 'Premier League'):
        age = y - int(r['yob']) if r['yob'] else 0
        core = len(seasons_of[key(r['name'], r['yob'])]) >= 4 and age >= 19
        add(s, r['league'], r['club'], r['name'], r['nat'], r['pos'], r['yob'], tier_old(r, core))

for r in t5:
    k = key(r['name'], r['yob'])
    pos = r['ea'] or own_pos.get(fold(r['name'])) or ew_pos_by_key.get(k)
    tier = 0 if r['mins'] < 900 else 2 if (fold(r['name']) in own_pos or r['mins'] >= 2000) else 1
    add(r['season'], r['league'], r['club'], r['name'], r['nat'], pos, r['yob'], tier)

# ---------- write ----------
used = set()
out = ['// Generated by tools/build_data.py. Do not edit by hand: change the script or its sources and rebuild.',
       '// Format per season: "#League" then "@Club" then "Name|NAT|POS,POS|birth year|tier" (2 star, 1 regular, empty squad player).',
       'const SEASON_DATA = {']
summary = []
for s in sorted(rows):
    lines = []
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    seen = set()
    for r in rows[s]:
        k = (r['club'], r['name'], r['yob'])
        if k in seen: continue
        seen.add(k); by[r['league']][r['club']].append(r); used.add(r['nat'])
    for lg in sorted(by):
        lines.append('#' + lg)
        for c in sorted(by[lg]):
            lines.append('@' + c)
            for r in sorted(by[lg][c], key=lambda r: r['name']):
                lines.append(f"{r['name']}|{r['nat']}|{','.join(r['pos'])}|{r['yob']}|{r['core'] or ''}".rstrip('|'))
    n = sum(len(v) for lg in by.values() for v in lg.values()); allr = [r for lg in by.values() for v in lg.values() for r in v]
    summary.append(f"{s}: {n} players, {sum(r['core'] >= 1 for r in allr)} regulars, {sum(r['core'] == 2 for r in allr)} stars, {sum(len(v) for v in by.values())} clubs")
    out.append(f"'{s}': `\n" + '\n'.join(l.replace('`', "'") for l in lines) + '\n`,')
out.append('};')
out.append('const NATION_NAMES = ' + json.dumps({c: NAT_NAME.get(c, c) for c in sorted(used)}, ensure_ascii=False) + ';')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
print('\n'.join(summary)); print('left out:', dict(drop)); print('wrote', OUT, os.path.getsize(OUT) // 1024, 'KB')
