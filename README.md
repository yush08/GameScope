# GameScope

What keeps players playing, and what does a balance patch do to them? GameScope studies five live
games. Tekken 8 and Dota 2 carry the patch analysis; Marvel Rivals, Mortal Kombat 1 and Where
Winds Meet are compared on Steam player counts and reviews.

**Status:** Phase 1, the Steam pipeline, is finished. Phase 2, Tekken 8 patch
impact, has ranked eight patches. Phase 3, Dota 2 patch 7.41f, is collecting matches.
See [data_checks.md](data_checks.md) for what each source provides.

![Weekly share of positive Steam reviews since launch, and recent hourly players, for four games](docs/daily_overview.png)

**Which Tekken 8 patches worked?** [Four of eight](docs/tekken_ranking.md) moved win rates the
intended way, only one of them (1.04) with strong evidence. The other four made no clear difference.

![Average intended effect of eight Tekken 8 patches with 95% intervals](docs/tekken_ranking.png)

## Collected data

GitHub Actions saves three datasets on the [`data` branch](../../tree/data):

- `steam_players/`: each game's Steam player count, hourly
- `dota_heroes/`: Dota 2 picks and wins per hero, daily
- `steam_prices/`: each game's US Steam price, daily

To collect them yourself (Python 3.12, nothing to install):

```
python collectors/steam_players.py
python collectors/dota_heroes.py
python collectors/steam_prices.py
```

## Database

GameScope needs PostgreSQL 16 or later. This creates the `gamescope` database, its raw tables, a
loading user and a read-only user, and writes their passwords to `.env`. It asks for your PostgreSQL
admin password and is safe to rerun:

```
python db/setup.py
```

Then install the packages and bring everything up to date. The first run downloads every review of
four games, which takes a few hours; stop it any time and run it again to carry on:

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python pipeline.py
```

On Linux, use `.venv/bin/python`. Authors' Steam IDs are not stored.

The Tekken 8 matches are a separate download, about an hour per patch. Give it the patch's release
time in UTC, then run `pipeline.py` again:

```
.venv/Scripts/python loaders/tekken_replays.py 2026-08-19T22:00
```

Dota 2 matches work the same way, but OpenDota's free limit spreads one patch over about four days:

```
.venv/Scripts/python loaders/dota_matches.py 2026-09-15T18:44
```

`pipeline.py` loads new data into `raw`, uses dbt to rebuild and test the tables in `staging` and
`marts`, then redraws the charts in `docs/`. The main tables are `marts.fct_players_daily` and
`marts.fct_reviews_daily`, with one row per game per day.

## Dashboard

```
.venv/Scripts/python -m pip install -r dashboard/requirements.txt
.venv/Scripts/python -m streamlit run dashboard/app.py
```

It shows the Tekken 8 ranking, every character's change in each patch, and daily win rates. It reads
the small files in `dashboard/tables/`, which `pipeline.py` refreshes, so it needs no database.

## Tests

```
.venv/Scripts/python -m unittest discover -s tests
```

GitHub runs these on every push, then builds the whole pipeline on an empty database with made-up
reviews.

Dota 2 match data comes from [OpenDota](https://www.opendota.com), Tekken 8 match data from
[Wavu Wank](https://wank.wavu.wiki).

Not affiliated with or endorsed by Valve, NetEase, Bandai Namco or Warner Bros. Games.
