"""Decide whether a query may run, then run it. The AI analyst has no other way to the database.

A query passes three locks:
1. check() parses it and allows one SELECT over the approved tables, using approved functions only.
2. The gamescope_reader database user can read the marts and nothing else.
3. run() opens a read-only transaction with a time limit and keeps only the first rows.
"""

import sys
from pathlib import Path

import psycopg
import sqlglot
from sqlglot import exp

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "loaders"))
from db import dsn

TABLES = {
    "dim_character",
    "dim_date",
    "dim_game",
    "dim_hero",
    "fct_character_daily",
    "fct_players_daily",
    "fct_reviews_daily",
    "mart_dota_patch_impact",
    "mart_dota_patch_placebo",
    "mart_dota_patch_verdict",
    "mart_dota_patch_verdict_placebo",
    "mart_patch_impact",
    "mart_patch_placebo",
    "mart_patch_verdict",
    "mart_patch_verdict_placebo",
}
FUNCTIONS = (
    *(exp.And, exp.Or, exp.Xor, exp.Case, exp.If, exp.Cast, exp.Exists, exp.Extract),
    *(exp.Count, exp.Sum, exp.Avg, exp.Min, exp.Max, exp.Median, exp.Corr, exp.Stddev),
    *(exp.StddevSamp, exp.PercentileCont, exp.PercentileDisc, exp.GroupConcat),
    *(exp.Round, exp.Abs, exp.Ceil, exp.Floor, exp.Sqrt, exp.Sign, exp.Greatest, exp.Least),
    *(exp.Coalesce, exp.Nullif, exp.Lower, exp.Upper, exp.Concat, exp.TimestampTrunc),
    *(exp.RowNumber, exp.Rank, exp.DenseRank, exp.Lag, exp.Lead, exp.FirstValue, exp.LastValue),
)
FORBIDDEN = (
    exp.DDL,
    exp.DML,
    exp.Command,
    exp.Into,
    exp.Lock,
    exp.UDTF,
    exp.Placeholder,
    exp.Parameter,
)
MAX_LENGTH = 5_000
MAX_ROWS = 200
TIMEOUT_MS = 10_000


class Blocked(Exception):
    """The query isn't allowed. The message says why."""


def check(sql: str) -> str:
    """Return the query to run, rebuilt from what was parsed, or raise Blocked."""
    if len(sql) > MAX_LENGTH:
        raise Blocked(f"The query is longer than {MAX_LENGTH} characters")
    try:
        statements = sqlglot.parse(sql, dialect="postgres")
    except (sqlglot.errors.SqlglotError, RecursionError) as error:
        raise Blocked("The query could not be parsed") from error
    if len(statements) != 1 or not isinstance(statements[0], exp.Select | exp.SetOperation):
        raise Blocked("Only a single SELECT is allowed")

    query = statements[0]
    named = {cte.alias.lower() for cte in query.find_all(exp.CTE)}
    # A CTE only exists in part of a query. Elsewhere its name could reach a system table.
    if any(name.startswith("pg_") or name in TABLES for name in named):
        raise Blocked("A WITH name can't match a table name")

    for node in query.walk():
        if isinstance(node, FORBIDDEN):
            raise Blocked(f"{node.key.upper()} is not allowed")
        if isinstance(node, exp.With) and node.recursive:
            raise Blocked("Recursive queries are not allowed")
        if isinstance(node, exp.Func) and not isinstance(node, FUNCTIONS):
            name = node.name if isinstance(node, exp.Anonymous) else node.sql_name()
            raise Blocked(f"The function {name.lower()} is not allowed")
        if isinstance(node, exp.Table):
            check_table(node, named)
    return query.sql(dialect="postgres", comments=False)


def check_table(table: exp.Table, named: set[str]) -> None:
    if not isinstance(table.this, exp.Identifier):
        raise Blocked("Only tables can be read from")
    name = table.name.lower()
    if table.catalog or table.db.lower() not in ("", "marts"):
        raise Blocked(f"The table {table.sql(dialect='postgres')} is not allowed")
    if name not in TABLES and (table.db or name not in named):
        raise Blocked(f"The table {name} is not allowed")


def connect() -> psycopg.Connection:
    connection = psycopg.connect(
        dsn(read_only=True),
        connect_timeout=10,
        options=f"-c statement_timeout={TIMEOUT_MS} -c search_path=marts",
    )
    connection.read_only = True
    return connection


def run(sql: str) -> tuple[list[str], list[tuple], bool]:
    """Check and run a query. Returns its column names, rows, and whether rows were cut off."""
    query = check(sql)
    # A named cursor stays on the server, so a huge result is never sent here.
    with connect() as connection, connection.cursor(name="analyst") as cursor:
        cursor.execute(query)
        rows = cursor.fetchmany(MAX_ROWS + 1)
        columns = [column.name for column in cursor.description]
    return columns, rows[:MAX_ROWS], len(rows) > MAX_ROWS
