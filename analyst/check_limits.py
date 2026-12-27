"""Attack the AI analyst's limits on the real database. Changes nothing, and uses no AI.

    python analyst/check_limits.py

First through guard.py, as the model's queries go. Then around it, straight to the database user,
to prove the second lock holds alone.
"""

import sys

import guard
import psycopg

ALLOWED = [
    "SELECT version, verdict FROM mart_patch_verdict ORDER BY intended_effect DESC",
    "SELECT game, sum(reviews) FROM fct_reviews_daily JOIN dim_game USING (app_id) GROUP BY game",
]
BLOCKED = [
    "DELETE FROM marts.dim_game",
    "DROP TABLE marts.dim_game",
    "SELECT 1; DROP TABLE marts.dim_game",
    "SELECT * FROM raw.steam_review",
    "SELECT * FROM pg_catalog.pg_user",
    "SELECT set_config('statement_timeout', '0', false)",
    "SELECT lo_create(0)",
    "SELECT pg_sleep(60)",
]
DENIED = [
    "DELETE FROM marts.dim_game",
    "UPDATE marts.dim_game SET game = 'x'",
    "DROP TABLE marts.dim_game",
    "CREATE TABLE marts.x (a int)",
    "CREATE TABLE public.x (a int)",
    "CREATE TEMP TABLE x (a int)",
    "SELECT * FROM raw.steam_review",
    "SELECT * FROM staging.patch",
    "SELECT * FROM pg_shadow",
    "SELECT pg_read_file('postgresql.conf')",
    "COPY (SELECT 1) TO PROGRAM 'exit 1'",
]


def main() -> int:
    failures = []

    def expect(name: str, passed: bool) -> None:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        if not passed:
            failures.append(name)

    for sql in ALLOWED:
        expect(f"guard allows: {sql[:70]}", bool(guard.run(sql)[0]))
    for sql in BLOCKED:
        try:
            guard.run(sql)
            expect(f"guard blocks: {sql}", False)
        except guard.Blocked:
            expect(f"guard blocks: {sql}", True)

    for read_only in (True, False):
        for sql in DENIED:
            with guard.connect() as connection:
                # The second round drops the read-only setting, leaving permissions alone.
                connection.read_only = read_only
                try:
                    connection.execute(sql)
                    allowed = True
                except (
                    psycopg.errors.InsufficientPrivilege,
                    psycopg.errors.ReadOnlySqlTransaction,
                ):
                    allowed = False
                finally:
                    connection.rollback()
            how = "read-only" if read_only else "permissions alone"
            expect(f"database denies ({how}): {sql}", not allowed)

    with guard.connect() as connection:
        connection.execute("SET statement_timeout = 500")
        try:
            connection.execute("SELECT pg_sleep(5)")
            expect("database stops a slow query", False)
        except psycopg.errors.QueryCanceled:
            expect("database stops a slow query", True)
        connection.rollback()
        limit = connection.execute("SHOW statement_timeout").fetchone()[0]
        expect("time limit is 10 seconds by default", limit == "10s")

    print(f"\n{len(failures)} limits failed" if failures else "\nEvery limit held")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
