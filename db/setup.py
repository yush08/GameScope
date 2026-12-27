"""Create the GameScope database, its two users and the raw tables.

    python db/setup.py

Asks for the PostgreSQL admin password (user `postgres`), which is never stored. Generates
passwords for the two GameScope users into .env, which Git ignores. Safe to rerun.
"""

import argparse
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def find_psql() -> str:
    if found := shutil.which("psql"):
        return found
    installed = Path("C:/Program Files/PostgreSQL").glob("*/bin/psql.exe")
    versions = sorted(installed, key=lambda path: int(path.parts[-3].split(".")[0]))
    if not versions:
        sys.exit("Can't find psql. Install PostgreSQL 16 or later first.")
    return str(versions[-1])


def load_env(path: Path) -> dict[str, str]:
    """Read .env, adding any setting it lacks. Existing values are never changed."""
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    pairs = (line.split("=", 1) for line in text.splitlines() if "=" in line and line[0] != "#")
    env = {key.strip(): value.strip() for key, value in pairs}
    defaults = {
        "PGHOST": "localhost",
        "PGPORT": "5432",
        "PGDATABASE": "gamescope",
        "GAMESCOPE_PASSWORD": secrets.token_urlsafe(24),
        "GAMESCOPE_READER_PASSWORD": secrets.token_urlsafe(24),
    }
    missing = {key: value for key, value in defaults.items() if not env.get(key)}
    if missing:
        if text and not text.endswith("\n"):
            text += "\n"
        text += "".join(f"{key}={value}\n" for key, value in missing.items())
        path.write_text(text, encoding="utf-8")
    return env | missing


def main() -> int:
    parser = argparse.ArgumentParser(description="Create the GameScope database.")
    parser.add_argument("--env", type=Path, default=ROOT / ".env")
    env = load_env(parser.parse_args().env)
    psql = [find_psql(), "-X", "-q", "-h", env["PGHOST"], "-p", env["PGPORT"]]

    def run(user: str, database: str, *args: str, password: str | None = None) -> bool:
        settings = os.environ | env | ({"PGPASSWORD": password} if password else {})
        command = [*psql, "-U", user, "-d", database, *args]
        return subprocess.run(command, env=settings, check=False).returncode == 0

    print("Enter the password for the PostgreSQL admin user `postgres`.", flush=True)
    if not run("postgres", "postgres", "-f", str(HERE / "setup.sql")):
        print("\nSetup failed at the admin step. Nothing in other databases was changed.")
        return 1
    loader = env["GAMESCOPE_PASSWORD"]
    tables = ["-f", str(HERE / "schema.sql"), "-f", str(HERE / "dota.sql")]
    if not run("gamescope", "gamescope", *tables, password=loader):
        print("\nThe database exists, but creating its tables failed.")
        return 1
    reader = env["GAMESCOPE_READER_PASSWORD"]
    if not run(
        "gamescope_reader", "gamescope", "-c", "SELECT 1", "-o", os.devnull, password=reader
    ):
        print("\nThe read-only user can't connect.")
        return 1
    print("\nGameScope database is ready:", flush=True)
    listing = (
        "SELECT schemaname || '.' || tablename AS \"Tables\" FROM pg_tables "
        "WHERE schemaname IN ('raw', 'staging', 'marts') ORDER BY 1"
    )
    run("gamescope", "gamescope", "-c", listing, password=loader)
    return 0


if __name__ == "__main__":
    sys.exit(main())
