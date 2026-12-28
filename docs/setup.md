# Running GameScope

You need Python 3.12 and PostgreSQL 16 or later. The commands are for Windows; on Linux, use
`.venv/bin/python`.

## 1. Set up

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python db/setup.py
```

`db/setup.py` creates the `gamescope` database, its raw tables, a loading user and a read-only user,
and writes their passwords to `.env`. It asks for your PostgreSQL admin password and is safe to rerun.

## 2. Run the pipeline

```
.venv/Scripts/python pipeline.py
```

This loads new data into `raw`, uses dbt to rebuild and test the tables in `staging` and `marts`, then
redraws the charts in `docs/` and refreshes the website's and dashboard's data. The first run downloads
every review of four games, and Dota 2's since December 2024. That takes a few hours. Stop it any time and run it again to carry on.

## 3. Download matches

These are separate because they are large. Give each the patch's release time in UTC, then run
`pipeline.py` again:

```
.venv/Scripts/python loaders/tekken_replays.py 2026-08-19T22:00
.venv/Scripts/python loaders/dota_matches.py 2026-09-15T18:44
```

A Tekken 8 patch takes about an hour. OpenDota's free limit spreads a Dota 2 patch over about four days.

## Collectors

GitHub Actions runs these and saves the results on the [`data` branch](../../../tree/data): player
counts hourly, prices and Dota 2 hero totals daily. They need nothing installed:

```
python collectors/steam_players.py
python collectors/dota_heroes.py
python collectors/steam_prices.py
```

## Website

Plain HTML, CSS and JavaScript with no build step. Run this and open http://localhost:8502:

```
python -m http.server 8502 --bind 127.0.0.1 --directory docs
```

## Dashboard

A plainer Streamlit version of the same results. It reads the small files in `dashboard/tables/`, so
it needs no database:

```
.venv/Scripts/python -m pip install -r dashboard/requirements.txt
.venv/Scripts/python -m streamlit run dashboard/app.py
```

## AI analyst

Ask about the results in plain English. Claude writes the SQL, a guard checks it, the database runs
it, and Claude answers from the rows. The SQL and rows are always shown.

```
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
.venv/Scripts/python analyst/ask.py "Which Tekken 8 patch worked best?"
.venv/Scripts/python analyst/ask.py --sql "SELECT version, verdict FROM mart_patch_verdict"   # no AI, free
```

Each question is billed to your Claude Console account, and its cost is printed. `--model` picks a
cheaper model, such as `claude-haiku-5-5`. The answers have not been scored for accuracy yet.

Every query passes three locks:
1. It is parsed, and only a single SELECT over approved tables and functions gets through.
2. Its database user can read the finished tables and nothing else.
3. It runs read-only, for at most 10 seconds, and returns at most 200 rows.

This attacks all three on your own database, without using AI:

```
.venv/Scripts/python analyst/check_limits.py
```

## Tests

```
.venv/Scripts/python -m unittest discover -s tests
```
