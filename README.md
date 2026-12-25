# GameScope

What keeps players playing, and what does a balance patch do to them? GameScope studies five live
games. Tekken 8 and Dota 2 carry the patch analysis; Marvel Rivals, Mortal Kombat 1 and Where
Winds Meet are compared on Steam player counts and reviews.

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

Dota 2 match data comes from [OpenDota](https://www.opendota.com), Tekken 8 match data from
[Wavu Wank](https://wank.wavu.wiki).

Not affiliated with or endorsed by Valve, NetEase, Bandai Namco or Warner Bros. Games.
