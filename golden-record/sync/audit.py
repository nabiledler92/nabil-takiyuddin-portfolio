"""Check HubSpot against the golden record: `python -m sync.audit`.

Counts what HubSpot holds that the sync didn't send: companies and contacts
without a golden_id, and contact-company or company-company links beyond the
wanted ones (HubSpot can add these itself, e.g. by email domain). Also reads the
label on one parent link to confirm its direction. Prints counts, no values.
"""

from __future__ import annotations

import json
import sys

import duckdb

from generator import config as cfg

from . import token
from .__main__ import plan
from .hubspot import HubSpot


def total(hs, object_type: str, has_golden_id: bool) -> int:
    op = "HAS_PROPERTY" if has_golden_id else "NOT_HAS_PROPERTY"
    r = hs.call("POST", f"/crm/v3/objects/{object_type}/search",
                {"filterGroups": [{"filters": [{"propertyName": "golden_id", "operator": op}]}], "limit": 1})
    return r.get("total", 0)


def main() -> int:
    con = duckdb.connect(str(cfg.GOLDEN_DB), read_only=True)
    p = plan(con)
    con.close()
    hs = HubSpot(token())
    company_ids = {g: v["id"] for g, v in hs.read("companies", [c["golden_id"] for c in p["companies"]], []).items()}
    contact_ids = {g: v["id"] for g, v in hs.read("contacts", [c["golden_id"] for c in p["contacts"]], []).items()}
    wanted_emp = {(contact_ids[a], company_ids[b]) for a, b in p["employer_links"]}
    links = hs.read_links("contacts", "companies", sorted(contact_ids.values()))
    have_emp = {(a, str(t["toObjectId"])) for a, ts in links.items() for t in ts}
    primary = {(a, str(t["toObjectId"])) for a, ts in links.items() for t in ts
               if 1 in {x.get("typeId") for x in t.get("associationTypes", [])}}
    company_links = hs.read_links("companies", "companies", sorted(company_ids.values()))
    labels = {}
    child, parent = p["parent_links"][0]
    for t in company_links.get(company_ids[child], []):
        if str(t["toObjectId"]) == company_ids[parent]:
            labels = {str(x.get("typeId")): x.get("label") for x in t.get("associationTypes", [])}
    report = {
        "companies_with_golden_id": total(hs, "companies", True),
        "companies_without_golden_id": total(hs, "companies", False),
        "contacts_with_golden_id": total(hs, "contacts", True),
        "contacts_without_golden_id": total(hs, "contacts", False),
        "employer_links": {"wanted": len(wanted_emp), "in_hubspot": len(have_emp),
                           "wanted_and_present": len(wanted_emp & have_emp),
                           "extra_not_from_sync": len(have_emp - wanted_emp),
                           "primary_on_golden_employer": len(primary & wanted_emp),
                           "primary_elsewhere": len(primary - wanted_emp)},
        "contacts_linked_to_a_company_without_golden_link": len({a for a, _ in have_emp - wanted_emp}),
        "parent_link_labels_seen_from_child": labels,
    }
    print(json.dumps(report, indent=2))
    out = cfg.DATA_DIR / "sync" / "audit.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
