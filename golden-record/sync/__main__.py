"""Phase 9 entry point: `python -m sync [--dry-run]` (or `make sync`).

1. Make sure the custom properties exist (golden_id is unique on both objects).
2. Read what HubSpot holds for every golden_id, and upsert only the records
   that are new or differ, in batches of 100.
3. Read the existing links and create only the missing ones: contact to its
   employer as its primary company, and child company to its group's top company.
A second run with no golden changes sends no upserts and creates no links.
Each run's counts go to data/sync/run_<timestamp>.json; record values don't.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone

import duckdb

from generator import config as cfg

from . import token
from .payload import BOOL_OPTIONS, CUSTOM_PROPERTIES, companies, contacts, employer_links, parent_links, same

OUT_DIR = cfg.DATA_DIR / "sync"


def changed(current: dict | None, desired: dict) -> bool:
    if current is None:
        return True
    props = current["properties"]
    return any(not same(k, props.get(k), v) for k, v in desired.items())


def plan(con) -> dict:
    people, dropped = contacts(con)
    return {"companies": companies(con), "contacts": people, "emails_dropped": dropped,
            "employer_links": employer_links(con), "parent_links": parent_links(con)}


def sync_objects(hs, object_type: str, records: list[dict]) -> tuple[dict, dict]:
    props = sorted({k for r in records for k in r if k != "golden_id"})
    current = hs.read(object_type, [r["golden_id"] for r in records], props)
    todo = [r for r in records if changed(current.get(r["golden_id"]), r)]
    created = sum(1 for r in todo if r["golden_id"] not in current)
    hs.upsert(object_type, todo)
    ids = hs.read(object_type, [r["golden_id"] for r in records], []) if todo else current
    counts = {"records": len(records), "created": created, "updated": len(todo) - created,
              "unchanged": len(records) - len(todo)}
    return counts, {g: v["id"] for g, v in ids.items()}


def sync_links(hs, from_type, to_type, pairs, from_ids, to_ids, type_id=None) -> dict:
    wanted = [(from_ids[a], to_ids[b]) for a, b in pairs if a in from_ids and b in to_ids]
    existing = hs.read_links(from_type, to_type, sorted({a for a, _ in wanted}))
    have = set()
    for a, targets in existing.items():
        for t in targets:
            types = {x.get("typeId") for x in t.get("associationTypes", [])}
            if type_id is None or type_id in types:
                have.add((a, str(t["toObjectId"])))
    missing = [p for p in wanted if p not in have]
    if type_id is None:
        hs.link_default(from_type, to_type, missing)
    else:
        hs.link_labelled(from_type, to_type, missing, type_id)
    return {"wanted": len(wanted), "created": len(missing), "already_there": len(wanted) - len(missing),
            "skipped_missing_record": len(pairs) - len(wanted)}


def run(hs, p: dict) -> dict:
    """One sync against a HubSpot client (the real one, or a fake in the tests)."""
    from .hubspot import CHILD_TO_PARENT, PRIMARY_COMPANY
    started = time.perf_counter()
    created_props = [f"{t}.{spec['name']}" for t, specs in CUSTOM_PROPERTIES.items() for spec in specs
                     if hs.ensure_property(t, spec, BOOL_OPTIONS)]
    company_counts, company_ids = sync_objects(hs, "companies", p["companies"])
    contact_counts, contact_ids = sync_objects(hs, "contacts", p["contacts"])
    return {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "properties_created": created_props,
        "companies": company_counts, "contacts": contact_counts,
        "emails_dropped": len(p["emails_dropped"]),
        "employer_links": sync_links(hs, "contacts", "companies", p["employer_links"], contact_ids, company_ids,
                                     PRIMARY_COMPANY),
        "parent_links": sync_links(hs, "companies", "companies", p["parent_links"], company_ids, company_ids,
                                   CHILD_TO_PARENT),
        "api_calls": hs.calls, "seconds": round(time.perf_counter() - started, 1),
    }


def main(argv: list[str]) -> int:
    args = argparse.ArgumentParser(prog="python -m sync")
    args.add_argument("--dry-run", action="store_true", help="build the payload only; no HubSpot calls")
    opts = args.parse_args(argv)
    con = duckdb.connect(str(cfg.GOLDEN_DB), read_only=True)
    if "golden_customer" not in {r[0] for r in con.sql("show tables").fetchall()}:
        print("golden_customer not found: run `python -m golden` first", file=sys.stderr)
        return 1
    p = plan(con)
    con.close()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary = {"companies": len(p["companies"]), "contacts": len(p["contacts"]),
               "emails_dropped": len(p["emails_dropped"]), "employer_links": len(p["employer_links"]),
               "parent_links": len(p["parent_links"])}
    if opts.dry_run:
        (OUT_DIR / "plan.json").write_text(json.dumps(p, indent=1, default=str) + "\n", encoding="utf-8")
        print(f"Dry run, nothing sent: {summary}")
        return 0

    from .hubspot import HubSpot
    report = run(HubSpot(token()), p)
    path = OUT_DIR / f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
