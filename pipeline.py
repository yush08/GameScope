"""Bring GameScope up to date: load new data, rebuild and test the tables, redraw the charts.

    python pipeline.py               # everything
    python pipeline.py --no-reviews  # skip downloading new Steam reviews

Run it with the project's own Python (.venv), after db/setup.py.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Bring GameScope up to date.")
    parser.add_argument("--no-reviews", action="store_true", help="skip new Steam reviews")
    args = parser.parse_args()

    dbt = [str(Path(sys.executable).with_name("dbt"))]
    where = ["--project-dir", "dbt", "--profiles-dir", "dbt"]
    steps = [
        ("Loading snapshots", [sys.executable, "loaders/snapshots.py"]),
        ("Loading new reviews", [sys.executable, "loaders/steam_reviews.py"]),
        ("Building and testing tables", [*dbt, "build", *where]),
        ("Checking the data is recent", [*dbt, "source", "freshness", *where]),
        ("Drawing the overview chart", [sys.executable, "analysis/daily_overview.py"]),
        ("Drawing the patch charts", [sys.executable, "analysis/patch_impact.py"]),
        ("Saving the dashboard's tables", [sys.executable, "dashboard/export.py"]),
    ]
    env = os.environ | dotenv_values(ROOT / ".env")
    for number, (title, command) in enumerate(steps, 1):
        if args.no_reviews and "steam_reviews" in command[1]:
            continue
        print(f"\n[{number}/{len(steps)}] {title}", flush=True)
        if subprocess.run(command, cwd=ROOT, env=env, check=False).returncode:
            print(f"\nStopped: {title.lower()} failed. See the messages above.")
            return 1
    print("\nGameScope is up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
