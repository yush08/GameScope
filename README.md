# GameScope

What keeps players playing, and what does a balance patch do to them? GameScope studies four live
games: Marvel Rivals, Tekken 8, Mortal Kombat 1 and Where Winds Meet.

**Status:** Phase 0, checking data sources and collecting hourly Steam player counts.
See [data_checks.md](data_checks.md) for what each source provides.

## Player counts

GitHub Actions records each game's Steam player count hourly and saves it on the
[`data` branch](../../tree/data). To take a snapshot yourself (Python 3.12, nothing to install):

```
python collectors/steam_players.py
```

Run the tests:

```
python -m unittest discover -s tests
```

Not affiliated with or endorsed by Valve, NetEase, Bandai Namco or Warner Bros. Games.
