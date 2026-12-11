# Full Chem

A daily football squad-building puzzle. You get starting XIs with players missing and type in real players who would bring the team to full chemistry, under modern or classic chemistry rules. Each challenge is set in one season of Europe's top five leagues: 2004-05 to 2020-21, or 2024-25 and 2025-26. A player counts for every club he played for that season.

Open `index.html` in a browser. It loads its player data from `data/players.js`.

## Player data

`data/players.js` is generated. Don't edit it by hand. To rebuild it:

```
python tools/build_data.py <ewenme/squads> <PL-History-Dashboard> <top5-football-dataset>
```

Sources:
- [ewenme/squads](https://github.com/ewenme/squads): Transfermarkt squads for LaLiga, Serie A, the Bundesliga and Ligue 1, plus positions, 2004-05 to 2020-21
- [ethankaufman/PL-History-Dashboard](https://github.com/ethankaufman/PL-History-Dashboard): Premier League appearances, 2004-05 to 2020-21
- [m-mahadi/top5-football-dataset](https://github.com/m-mahadi/top5-football-dataset) (MIT): all five leagues with minutes and EA FC positions, 2024-25 and 2025-26

`tools/own_positions.json` holds the game's original hand-made positions, which the build uses when a source has none. The original 2023-24 squads are still in `index.html` so puzzles and stats saved before the change still work, but no new puzzles use them.
