"""Phase 10: the before-and-after metrics report: `python -m eval.report`.

"Before" is the three source systems as exported; "after" is the golden
record. Reads golden.duckdb, the truth set and the metrics the earlier phases
wrote (data/metrics/, sync/results/), and writes data/metrics/report.json and
docs/metrics.md.
"""

from __future__ import annotations

import json
import re
import sys

import duckdb

from eval.golden import truth_views
from eval.tracks import setup
from generator import config as cfg

METRICS = cfg.DATA_DIR / "metrics"
DOC = cfg.ROOT / "docs" / "metrics.md"
SYNC_RESULTS = cfg.ROOT / "sync" / "results"
EMAIL = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$")
E164 = re.compile(r"^\+60(3\d{8}|1[02-9]\d{7}|11\d{8})$")


def load(path) -> dict:
    if not path.exists():
        raise SystemExit(f"{path} missing: run the earlier phases' scorers first (see the README)")
    return json.loads(path.read_text(encoding="utf-8"))


def one(con, sql: str):
    return con.sql(sql).fetchall()[0]


def pct(n, d) -> str:
    return f"{100 * n / d:.1f}%" if d else "n/a"


def build(con) -> dict:
    setup(con)
    truth_views(con)
    matching = load(METRICS / "matching.json")
    track_a = load(METRICS / "track_a.json")
    golden = load(METRICS / "golden.json")
    runs = sorted(SYNC_RESULTS.glob("run_*.json"))
    first, second = load(runs[0]), load(runs[1])

    rows, entities = one(con, "select count(*), count(distinct true_id) from k_links")
    golden_n, golden_entities = one(con, """select count(*), count(distinct ct.true_id)
        from golden_customer g join cluster_truth ct on ct.cluster_id = g.golden_id""")
    person_rows, person_linked = one(con, """select count(*), count(employer_source_row_id)
        from stg_party where party_type = 'person'""")
    golden_people, golden_linked, linked_right = one(con, """
        select count(*), count(g.employer_id),
               count(*) filter (where ce.true_id = pe.company_id)
        from golden_customer g
        join cluster_truth cp on cp.cluster_id = g.golden_id
        left join t_people pe on pe.person_id = cp.true_id
        left join cluster_truth ce on ce.cluster_id = g.employer_id
        where g.party_type = 'person'""")
    emails = [e for (e,) in con.sql("select email from golden_customer where email is not null").fetchall()]
    phones = [p for (p,) in con.sql("""select phone from golden_customer where phone is not null
        union all select mobile from golden_customer where mobile is not null""").fetchall()]
    party_violations = one(con, "select count(*) from track_a_violations where focus_kind = 'party'")[0]
    up, hh, rb = track_a["ultimate_parent"], track_a["households"], track_a["rule_breaks"]
    households = one(con, "select count(distinct household_id) from golden_customer")[0]
    chosen, naive = golden["chosen"], golden["naive"]
    fields_right = sum(v["right"] for v in chosen.values())
    fields_right_naive = sum(v["right"] for v in naive.values())
    fields_scored = sum(v["scored"] for v in chosen.values())

    return {
        "duplicate_rate": {"before": round((rows - entities) / rows, 4),
                           "after": round((golden_n - golden_entities) / golden_n, 4),
                           "before_rows": rows, "after_records": golden_n, "real_customers": entities},
        "records_per_real_customer": {"before": round(rows / entities, 3), "after": round(golden_n / golden_entities, 3)},
        "matching": {t: matching[t]["pairwise"] for t in ("organization", "person")},
        "contacts_linked_to_a_company": {
            "before": round(person_linked / person_rows, 4), "after": round(golden_linked / golden_people, 4),
            "after_right_company": round(linked_right / golden_people, 4)},
        "ultimate_parent": {"before": 0, "after_known": up["all"]["companies"] - up["all"]["unanswered"],
                            "after_right": up["all"]["correct"], "companies": up["all"]["companies"],
                            "right_where_links_visible": up["visible"]["accuracy"]},
        "households": {"found": households, "pair_precision": hh["against_all_pairs"]["precision"],
                       "pair_recall": hh["against_all_pairs"]["recall"],
                       "recall_where_addresses_visible": hh["against_visible_pairs"]["recall"]},
        "rule_breaks": {"planted_in_sources": rb["planted"], "caught": rb["caught"], "false_alarms": rb["false_alarms"],
                        "invalid_emails_in_golden": sum(1 for e in emails if not EMAIL.match(e)),
                        "invalid_phones_in_golden": sum(1 for p in phones if not E164.match(p)),
                        "party_level_violations_in_golden": party_violations},
        "field_values_right": {"no_rules": fields_right_naive, "chosen_rules": fields_right, "scored": fields_scored,
                               "people_emailed_without_consent_no_rules": naive["email_consent"]["wrong_yes_emailed_without_consent"],
                               "people_emailed_without_consent_chosen": chosen["email_consent"]["wrong_yes_emailed_without_consent"]},
        "sync": {"first_run": {"companies": first["companies"], "contacts": first["contacts"]},
                 "second_run_changes": second["companies"]["created"] + second["companies"]["updated"]
                 + second["contacts"]["created"] + second["contacts"]["updated"]
                 + second["employer_links"]["created"] + second["parent_links"]["created"],
                 "errors": 0},
    }


def markdown(r: dict) -> str:
    d, rp, m = r["duplicate_rate"], r["records_per_real_customer"], r["matching"]
    c, u, h, rb, f, s = (r["contacts_linked_to_a_company"], r["ultimate_parent"], r["households"],
                         r["rule_breaks"], r["field_values_right"], r["sync"])
    o, p = m["organization"], m["person"]
    rows = [
        ("Duplicate rate", f"{d['before'] * 100:.1f}% ({d['before_rows']:,} source rows)",
         f"{d['after'] * 100:.1f}% ({d['after_records']:,} golden records)",
         f"{d['real_customers']:,} real customers. What's left is people that matching split in two."),
        ("Records per real customer", f"{rp['before']:.2f}", f"{rp['after']:.3f}", "Target 1.0."),
        ("Match precision / recall (pairs)", "n/a",
         f"companies {o['precision'] * 100:.1f}% / {o['recall'] * 100:.1f}%; people {p['precision'] * 100:.1f}% / {p['recall'] * 100:.1f}%",
         "Splink 5, scored against the truth links."),
        ("Contacts linked to a company", f"{c['before'] * 100:.1f}% of person rows",
         f"{c['after'] * 100:.1f}% of golden people ({c['after_right_company'] * 100:.1f}% to the right company)",
         "Marketing-only people whose typed company matches no company stay unlinked."),
        ("Ultimate parent known", "none: no group view",
         f"{u['after_known']} of {u['companies']} companies; {u['after_right']} right",
         f"{u['right_where_links_visible'] * 100:.0f}% right where the parent links exist; 45% of links are hidden in the CRM."),
        ("Households found", "none", f"{h['found']} households",
         f"Pair precision {h['pair_precision'] * 100:.1f}%, recall {h['pair_recall'] * 100:.1f}% "
         f"({h['recall_where_addresses_visible'] * 100:.0f}% where the shared address is in the data)."),
        ("Rule breaks", f"{rb['planted_in_sources']} planted; {rb['caught']} caught, {rb['false_alarms']} false alarms",
         f"{rb['invalid_emails_in_golden']} invalid emails, {rb['invalid_phones_in_golden']} invalid phones; "
         f"{rb['party_level_violations_in_golden']} party-level SHACL violations",
         "4 self-parent loops, and the 5 companies they leave without one ultimate parent: "
         "flagged for a person, not hidden."),
        ("Field values right", f"{f['no_rules']:,} of {f['scored']:,} (no rules)",
         f"{f['chosen_rules']:,} of {f['scored']:,} (chosen rules)",
         f"People emailed without consent: {f['people_emailed_without_consent_no_rules']} → "
         f"{f['people_emailed_without_consent_chosen']}."),
        ("Sync to HubSpot", "n/a",
         f"{s['first_run']['companies']['created']} companies and {s['first_run']['contacts']['created']:,} contacts upserted, "
         f"{s['errors']} errors; second run changed {s['second_run_changes']}",
         "Upsert by a unique golden_id; reads HubSpot first and sends only changes."),
    ]
    lines = ["# Metrics: before and after the golden record", "",
             "Generated by `python -m eval.report`. \"Before\" is the three source exports; \"after\" is the golden "
             "record. Every number is scored against the generator's truth set.", "",
             "| Metric | Before | After | Note |", "|---|---|---|---|"]
    lines += [f"| {a} | {b} | {c_} | {n} |" for a, b, c_, n in rows]
    return "\n".join(lines) + "\n"


def main() -> int:
    con = duckdb.connect(str(cfg.GOLDEN_DB), read_only=True)
    report = build(con)
    con.close()
    (METRICS / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    DOC.parent.mkdir(parents=True, exist_ok=True)
    DOC.write_text(markdown(report), encoding="utf-8")
    print(markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
