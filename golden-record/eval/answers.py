"""Score a track's answers (scorecard measure 6): `python -m eval.answers b` (or `a`).

Reads data/track_<x>/answers.jsonl (track B: `python -m track_b.auto_ontology
ask`; track A: `python -m reasoning.questions`) and scores each answer by value
against the phase 4 answer key:
  integer       right if the query returned that single number, or, when it
                returned no single number, the first number in the prose is it
  company_name  right if the answer names the company
Next to the truth it reports a data ceiling: what hand-written SQL on the same
views returns. Where the ceiling misses the truth, the gap is in matching or in
the source data, not in the agent. The ceiling comes from track B's Postgres
when it is reachable, else from the committed track_b/results file. Writes
data/metrics/track_<x>_questions.json.
"""

from __future__ import annotations

import json
import re
import statistics
import sys

import psycopg

from generator import config as cfg
from track_b import dsn

ACME_TOP = "(select customer_id from customer.golden_customer where name = 'Acme Holdings Bhd')"
ACME_COMPANIES = f"(select company_id from customer.company_ultimate_parent where ultimate_parent_id = {ACME_TOP})"
ACME_PEOPLE = f"(select person_id from customer.person_employer where company_id in {ACME_COMPANIES})"
GC = "customer.golden_customer"

CEILING = {
    "Q01": f"select count(*) from {GC} where customer_type = 'organization'",
    "Q02": f"select count(*) from {GC} where customer_type = 'person'",
    "Q03": f"select (select count(*) from {ACME_COMPANIES} x) + (select count(distinct person_id) from {ACME_PEOPLE} y)",
    "Q04": f"select count(*) from {ACME_COMPANIES} x",
    "Q05": "select t.name from customer.company_ultimate_parent u "
           f"join {GC} c on c.customer_id = u.company_id join {GC} t on t.customer_id = u.ultimate_parent_id "
           "where c.name = 'Acme Logistics (Shah Alam) Sdn Bhd'",
    "Q06": "select count(distinct ultimate_parent_id) from customer.company_ultimate_parent",
    "Q07": "select count(*) from customer.key_account",
    "Q08": f"select count(*) from {GC} where customer_type = 'organization' and in_crm and in_erp",
    "Q09": f"select count(*) from {GC} where customer_type = 'organization' and in_erp and not in_crm",
    "Q10": f"select count(*) from {GC} where customer_type = 'person' and in_crm and in_marketing",
    "Q11": f"select count(*) from {GC} where customer_type = 'person' and marketing_record_count > 1",
    "Q12": f"select count(*) from {GC} where customer_id in {ACME_PEOPLE} and opened_last_campaign",
    "Q13": f"select count(*) from {GC} where customer_type = 'person' and any_email_opt_out",
    "Q14": "select count(distinct e.customer_id) from customer.source_record e "
           "join customer.source_record c on c.customer_id = e.customer_id and c.source_table = 'crm_accounts' "
           "where e.source_table = 'erp_customers' and e.company_name_core <> c.company_name_core",
    "Q15": "select count(*) from customer.household",
    "Q16": f"select count(distinct customer_id) from customer.source_record "
           "where party_type = 'organization' and address_kind = 'business' and state = 'WP Kuala Lumpur'",
    "Q17": "select t.name from customer.company_ultimate_parent u join customer.golden_customer t "
           "on t.customer_id = u.ultimate_parent_id group by t.name order by count(*) desc, t.name limit 1",
}


def norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def numbers(text: str) -> list[int]:
    return [int(n.replace(",", "")) for n in re.findall(r"(?<![\w.])\d[\d,]*(?![\w.]\d)", text or "")]


def single_value(rows):
    """The one value of a 1x1 result, else None."""
    # Auto Ontology returns the rows as a one-item list holding a JSON string.
    if isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], str):
        rows = rows[0]
    if isinstance(rows, str):
        try:
            rows = json.loads(rows)
        except ValueError:
            return None
    if isinstance(rows, dict):
        rows = rows.get("rows") or rows.get("data") or [rows]
    if isinstance(rows, list) and len(rows) == 1:
        row = rows[0]
        values = list(row.values()) if isinstance(row, dict) else (row if isinstance(row, list) else [row])
        if len(values) == 1:
            return values[0]
    return None


def judge(q: dict, a: dict) -> bool:
    if a.get("error") or not a.get("answer"):
        return False
    if q["answer_type"] == "integer":
        value = single_value(a.get("rows"))
        if value is not None:
            try:
                return int(float(value)) == q["answer"]
            except (TypeError, ValueError):
                pass
        found = numbers(a["answer"])
        return bool(found) and found[0] == q["answer"]
    names = q["answer"] if isinstance(q["answer"], list) else [q["answer"]]
    text = norm(a["answer"] + " " + json.dumps(a.get("rows"), default=str))
    return any(norm(n) in text for n in names)


COMMITTED = cfg.ROOT / "track_b" / "results" / "track_b_questions.json"


def ceilings() -> dict:
    try:
        with psycopg.connect(dsn(), connect_timeout=3) as c:
            return {qid: c.execute(sql).fetchone()[0] for qid, sql in CEILING.items()}
    except (SystemExit, psycopg.OperationalError):
        committed = json.loads(COMMITTED.read_text(encoding="utf-8"))
        return {p["id"]: p["data_ceiling"] for p in committed["per_question"]}


def score(track: str = "b") -> dict:
    questions = json.loads((cfg.TRUTH_DIR / "answer_key" / "questions.json").read_text(encoding="utf-8"))
    path = cfg.DATA_DIR / f"track_{track}" / "answers.jsonl"
    answers = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()]
    ceiling = ceilings()
    per_question = []
    for q in questions:
        runs = [a for a in answers if a["id"] == q["id"]]
        right = [judge(q, a) for a in runs]
        # The same answers judged against what the data supports: the agent's own accuracy.
        as_ceiling = {**q, "answer": ceiling.get(q["id"]),
                      "answer_type": "integer" if q["answer_type"] == "integer" else "company_name"}
        right_vs_ceiling = [judge(as_ceiling, a) for a in runs]
        expected = q["answer"][0] if isinstance(q["answer"], list) else q["answer"]
        per_question.append({
            "id": q["id"], "truth": q["answer"], "data_ceiling": ceiling.get(q["id"]),
            "ceiling_matches_truth": ceiling.get(q["id"]) == expected,
            "runs": len(runs), "right": sum(right), "right_vs_ceiling": sum(right_vs_ceiling),
            "answers": [(a["answer"] or a["error"] or "")[:160] for a in runs],
            "median_seconds": statistics.median([a["seconds"] for a in runs if a.get("seconds")] or [0]),
        })
    times = [a["seconds"] for a in answers if a.get("seconds")]
    total_runs = sum(p["runs"] for p in per_question)
    return {
        "track": track,
        "questions": len(per_question),
        "answers": total_runs,
        "right": sum(p["right"] for p in per_question),
        "share_right": round(sum(p["right"] for p in per_question) / total_runs, 4) if total_runs else None,
        "questions_right_every_run": sum(1 for p in per_question if p["runs"] and p["right"] == p["runs"]),
        "right_vs_ceiling": sum(p["right_vs_ceiling"] for p in per_question),
        "questions_right_vs_ceiling_every_run": sum(1 for p in per_question
                                                    if p["runs"] and p["right_vs_ceiling"] == p["runs"]),
        "questions_where_data_ceiling_matches_truth": sum(1 for p in per_question if p["ceiling_matches_truth"]),
        "median_seconds": statistics.median(times) if times else None,
        "per_question": per_question,
    }


def main(argv: list[str]) -> int:
    track = (argv or ["b"])[0]
    result = score(track)
    out = cfg.DATA_DIR / "metrics" / f"track_{track}_questions.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(f"Against the truth: {result['right']}/{result['answers']} answers right, "
          f"{result['questions_right_every_run']}/{result['questions']} questions right every run")
    print(f"Against the data ceiling: {result['right_vs_ceiling']}/{result['answers']} answers right, "
          f"{result['questions_right_vs_ceiling_every_run']}/{result['questions']} questions right every run")
    print(f"Median time {result['median_seconds']}s")
    for p in result["per_question"]:
        print(f"  {p['id']}: truth {p['right']}/{p['runs']}  ceiling {p['right_vs_ceiling']}/{p['runs']}  "
              f"truth={p['truth']}  ceiling={p['data_ceiling']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
