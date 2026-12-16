"""Shared fixtures: one throwaway database per test session."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from generator import config as cfg


def dbt_executable() -> str:
    """The dbt that sits next to this Python (the project's virtual env)."""
    scripts = Path(sys.executable).parent
    for name in ("dbt.exe", "dbt"):
        if (scripts / name).exists():
            return str(scripts / name)
    return shutil.which("dbt") or "dbt"


@pytest.fixture(scope="session")
def golden_db_path(tmp_path_factory):
    """Generate the data if needed, then dbt build into a temp database.

    dbt runs in its own process so it lets go of the file when done (DuckDB
    allows one owner per file in a process). Later steps read cfg.GOLDEN_DB,
    which points at the temp file for the session; data/golden.duckdb is
    never touched by tests.
    """
    if not (cfg.RAW_DIR / "mkt_contacts.csv").exists():
        from generator.__main__ import main
        assert main() == 0

    db_path = tmp_path_factory.mktemp("dbt") / "test.duckdb"
    result = subprocess.run(
        [dbt_executable(), "build", "--project-dir", "dbt", "--profiles-dir", "dbt", "--quiet"],
        cwd=cfg.ROOT, env={**os.environ, "GOLDEN_DB": str(db_path)},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr

    old = cfg.GOLDEN_DB
    cfg.GOLDEN_DB = db_path
    yield db_path
    cfg.GOLDEN_DB = old
