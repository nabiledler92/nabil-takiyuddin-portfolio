"""Phase 1 entry point: `python -m generator` (or `make data`).

Writes:
  data/truth/   companies, people, addresses, hard_cases, planted_issues, truth_links
                (the answer key; only evaluation code may read it)
  data/raw/     crm_accounts, crm_contacts, erp_customers, mkt_contacts
                (the messy exports every later phase starts from)
  data/generation_summary.json
"""

from __future__ import annotations

import csv
import json
import random
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from faker import Faker

from . import config as cfg
from .exports import (CRM_ACCOUNT_COLUMNS, CRM_CONTACT_COLUMNS, ERP_CUSTOMER_COLUMNS, ISSUE_COLUMNS,
                      MKT_CONTACT_COLUMNS, TRUTH_LINK_COLUMNS, build_exports)
from .truth import build_truth


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def duplicate_stats(links: list[dict]) -> dict:
    """Share of source rows that duplicate another row of the same real entity."""
    stats = {}
    for entity_type in ("organization", "person", "all"):
        rows = [l for l in links if entity_type == "all" or l["entity_type"] == entity_type]
        distinct = len({l["true_id"] for l in rows})
        stats[entity_type] = {
            "source_rows": len(rows),
            "real_entities": distinct,
            "records_per_real_entity": round(len(rows) / distinct, 3),
            "duplicate_rate": round(1 - distinct / len(rows), 3),
        }
    return stats


def main() -> int:
    rng = random.Random(cfg.SEED)
    fake = Faker("en_MS")
    fake.seed_instance(cfg.SEED)

    truth = build_truth(rng, fake)
    exports = build_exports(truth, rng)

    as_rows = lambda items: [asdict(i) for i in items]  # noqa: E731
    companies, people, addresses = as_rows(truth.companies), as_rows(truth.people), as_rows(truth.addresses)
    write_csv(cfg.TRUTH_DIR / "companies.csv", companies, list(companies[0]))
    write_csv(cfg.TRUTH_DIR / "people.csv", people, list(people[0]))
    write_csv(cfg.TRUTH_DIR / "addresses.csv", addresses, list(addresses[0]))
    write_csv(cfg.TRUTH_DIR / "hard_cases.csv", truth.hard_cases, ["case_type", "true_ids", "note"])
    write_csv(cfg.TRUTH_DIR / "planted_issues.csv", exports.planted_issues, ISSUE_COLUMNS)
    write_csv(cfg.TRUTH_DIR / "truth_links.csv", exports.truth_links, TRUTH_LINK_COLUMNS)

    write_csv(cfg.RAW_DIR / "crm_accounts.csv", exports.crm_accounts, CRM_ACCOUNT_COLUMNS)
    write_csv(cfg.RAW_DIR / "crm_contacts.csv", exports.crm_contacts, CRM_CONTACT_COLUMNS)
    write_csv(cfg.RAW_DIR / "erp_customers.csv", exports.erp_customers, ERP_CUSTOMER_COLUMNS)
    write_csv(cfg.RAW_DIR / "mkt_contacts.csv", exports.mkt_contacts, MKT_CONTACT_COLUMNS)

    dup = duplicate_stats(exports.truth_links)
    households = Counter(p.household_id for p in truth.people if p.household_id)
    summary = {
        "seed": cfg.SEED,
        "truth": {
            "groups": len({c.group_id for c in truth.companies}),
            "companies": len(truth.companies),
            "companies_by_level": dict(sorted(Counter(c.level for c in truth.companies).items())),
            "people": len(truth.people),
            "households": len(households),
            "people_in_households": sum(households.values()),
            "hard_cases": dict(Counter(h["case_type"] for h in truth.hard_cases)),
        },
        "raw_rows": {
            "crm_accounts": len(exports.crm_accounts),
            "crm_contacts": len(exports.crm_contacts),
            "erp_customers": len(exports.erp_customers),
            "mkt_contacts": len(exports.mkt_contacts),
        },
        "planted_issues": dict(Counter(i["issue_type"] for i in exports.planted_issues)),
        "duplicates": dup,
    }
    (cfg.DATA_DIR / "generation_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(summary, indent=2))
    low, high = cfg.TARGET_DUP_RATE
    rate = dup["all"]["duplicate_rate"]
    if not low <= rate <= high:
        print(f"WARNING: duplicate rate {rate:.1%} is outside the {low:.0%}-{high:.0%} target", file=sys.stderr)
        return 1
    print(f"OK: duplicate rate {rate:.1%} is inside the {low:.0%}-{high:.0%} target")
    return 0


if __name__ == "__main__":
    sys.exit(main())
