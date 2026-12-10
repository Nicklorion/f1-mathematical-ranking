# F1 teammate head-to-head

A static site that compares every Formula 1 driver with his teammates since 1950, and rates drivers who never shared a car by linking them through teammates of teammates.

**Live site:** https://nicklorion.github.io/f1-mathematical-ranking/

## What's on the page

- **Compare any two drivers.** Each driver's rating, the chance A finishes ahead of B in the same car, and the shortest chain of teammates that links them.
- **Driver vs teammates.** Season-end position, points, points share and race-by-race qualifying/race head-to-heads against every teammate.
- **Career leaderboard.** How often each driver finished the season ahead of his teammate.
- **All-time rating.** One Elo-style rating per driver (1500 = average F1 driver), with a ± range.
- **One season.** Every team's pairing for a chosen year.

Filters are kept in the URL, so any view can be shared as a link.

## How it works

- `scripts/build.py` reads the [F1DB](https://github.com/f1db/f1db) CSV release and writes `data/teammate_pairs.json`: every teammate pair per season (same entrant and constructor), with championship positions, points, and per-race qualifying and finishing head-to-heads.
- `scripts/model.py` fits a Bradley-Terry model with a ridge prior on all same-team comparisons (qualifying and race head-to-heads weight 1 each, season-end order weight 3) and writes `data/driver_ratings.json` on an Elo scale.
- `index.html` loads both files and draws everything in the browser with d3. No server or database.

## Updating

`.github/workflows/update-data.yml` runs every Monday (and on demand from the Actions tab). It downloads the latest F1DB release, reruns both scripts and commits the data if anything changed; Pages then redeploys.

To rebuild locally:

```
curl -sSL -o f1db.zip https://github.com/f1db/f1db/releases/latest/download/f1db-csv.zip
unzip -q f1db.zip -d f1db
python scripts/build.py f1db data/teammate_pairs.json
python scripts/model.py data/teammate_pairs.json data/driver_ratings.json
```

## Caveats

- One rating per career: it doesn't capture a driver's peak or decline.
- Links with few direct comparisons (short stints, substitutes) add uncertainty; the chain finder avoids them when it can.
- 1950s works teams often ran 3–5 cars, so drivers from that era have many more pairings.

Data: [F1DB](https://github.com/f1db/f1db) — see its repository for license and attribution terms.
