"""Track B: NVIDIA Auto Ontology on the golden-record data.

`python -m track_b` loads the staged records and Splink clusters into Postgres
(without personal details), adds the hand-written views, and copies the view
results back to golden.duckdb as track_b_* tables for `python -m eval.tracks b`.
Auto Ontology then compiles the Postgres database; see the README.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = Path(__file__).resolve().parent / "sql"


def dsn() -> str:
    """Postgres connection string: env TRACK_B_PG_DSN, else golden-record/.env."""
    if os.environ.get("TRACK_B_PG_DSN"):
        return os.environ["TRACK_B_PG_DSN"]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("TRACK_B_PG_DSN="):
                return line.split("=", 1)[1].strip()
    raise SystemExit("Set TRACK_B_PG_DSN (in the environment or golden-record/.env), "
                     "e.g. postgresql://postgres:<password>@localhost:5433/golden_record")
