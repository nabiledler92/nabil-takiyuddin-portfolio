"""Phase 9: push the golden record to HubSpot.

`python -m sync --dry-run` builds what would be sent and writes it to
data/sync/plan.json without calling HubSpot. `python -m sync` reads what
HubSpot holds, sends only what changed, and writes a run report.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOKEN_VAR = "HUBSPOT_SERVICE_KEY"


def token() -> str:
    """The HubSpot service key: env HUBSPOT_SERVICE_KEY, else golden-record/.env. Never printed."""
    if os.environ.get(TOKEN_VAR):
        return os.environ[TOKEN_VAR].strip()
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith(TOKEN_VAR + "="):
                value = line.split("=", 1)[1].strip()
                if value:
                    return value
    raise SystemExit(f"Set {TOKEN_VAR} in golden-record/.env (a HubSpot service key; see the README, phase 9)")
