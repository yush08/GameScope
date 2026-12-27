"""Connection settings shared by the loaders, read from .env or the environment."""

import os
from pathlib import Path

from dotenv import dotenv_values
from psycopg.conninfo import make_conninfo

ROOT = Path(__file__).resolve().parent.parent


def dsn(env_file: Path = ROOT / ".env", *, read_only: bool = False) -> str:
    env = os.environ | dotenv_values(env_file)
    return make_conninfo(
        host=env["PGHOST"],
        port=env["PGPORT"],
        dbname=env["PGDATABASE"],
        user="gamescope_reader" if read_only else "gamescope",
        password=env["GAMESCOPE_READER_PASSWORD" if read_only else "GAMESCOPE_PASSWORD"],
    )
