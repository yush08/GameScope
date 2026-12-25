# GameScope

What keeps players playing, and what does a balance patch do to them? GameScope studies five live
games. Tekken 8 and Dota 2 carry the patch analysis; Marvel Rivals, Mortal Kombat 1 and Where
Winds Meet are compared on Steam player counts and reviews.

**Status:** Phase 0, checking data sources and collecting the data that can't be recovered later.
See [data_checks.md](data_checks.md) for what each source provides.

## Collected data

GitHub Actions saves two datasets on the [`data` branch](../../tree/data):

- `steam_players/`: each game's Steam player count, hourly
- `dota_heroes/`: Dota 2 picks and wins per hero, daily

To collect them yourself (Python 3.12, nothing to install):

```
python collectors/steam_players.py
python collectors/dota_heroes.py
```

Run the tests:

```
python -m unittest discover -s tests
```

Dota 2 match data comes from [OpenDota](https://www.opendota.com), Tekken 8 match data from
[Wavu Wank](https://wank.wavu.wiki).

Not affiliated with or endorsed by Valve, NetEase, Bandai Namco or Warner Bros. Games.
