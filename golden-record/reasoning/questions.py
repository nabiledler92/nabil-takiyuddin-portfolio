"""Track A's answers to the question set (scorecard measure 6): `python -m reasoning.questions`.

One SPARQL query per question, written once and run against the inferred graph
from `python -m reasoning` (data/reasoning/golden_graph.ttl). Each is run 3
times, like track B's chat, and written to data/track_a/answers.jsonl in the
same shape, so eval.answers scores both tracks the same way. SPARQL gives the
same answer every run; the repeats are there for the timing and the fairness.
"""

from __future__ import annotations

import json
import statistics
import sys
import time

from rdflib import Graph

from generator import config as cfg

GRAPH = cfg.DATA_DIR / "reasoning" / "golden_graph.ttl"
OUT_DIR = cfg.DATA_DIR / "track_a"

P = "PREFIX : <http://example.org/golden-record/customer#>\n"
ACME = ':name "Acme Holdings Bhd" ; a :TopCompany'

SPARQL = {
    # golden parties are the nodes derived from source records
    "Q01": "SELECT (COUNT(DISTINCT ?o) AS ?n) WHERE { ?o a :Organization ; :derivedFrom ?r }",
    "Q02": "SELECT (COUNT(DISTINCT ?p) AS ?n) WHERE { ?p a :Person ; :derivedFrom ?r }",
    # :worksFor? is zero or one step: the company itself, or a person who works there
    "Q03": f"""SELECT (COUNT(DISTINCT ?x) AS ?n) WHERE {{
                 ?top {ACME} . ?c :ultimateParent ?top . ?x :worksFor? ?c }}""",
    "Q04": f"SELECT (COUNT(DISTINCT ?c) AS ?n) WHERE {{ ?top {ACME} . ?c :ultimateParent ?top }}",
    "Q05": """SELECT ?name WHERE {
                 ?c :name "Acme Logistics (Shah Alam) Sdn Bhd" ; :ultimateParent ?top . ?top :name ?name }""",
    "Q06": "SELECT (COUNT(DISTINCT ?top) AS ?n) WHERE { ?c a :Organization ; :ultimateParent ?top }",
    "Q07": "SELECT (COUNT(DISTINCT ?k) AS ?n) WHERE { ?k a :KeyAccount }",
    # rdflib joins two record patterns before tying them to the party, so each
    # "has a record of type X" test is its own FILTER EXISTS.
    "Q08": """SELECT (COUNT(DISTINCT ?o) AS ?n) WHERE { ?o a :Organization .
                 FILTER EXISTS { ?o :derivedFrom ?a . ?a a :CrmRecord }
                 FILTER EXISTS { ?o :derivedFrom ?b . ?b a :ErpRecord } }""",
    "Q09": """SELECT (COUNT(DISTINCT ?o) AS ?n) WHERE { ?o a :Organization .
                 FILTER EXISTS { ?o :derivedFrom ?b . ?b a :ErpRecord }
                 FILTER NOT EXISTS { ?o :derivedFrom ?a . ?a a :CrmRecord } }""",
    "Q10": """SELECT (COUNT(DISTINCT ?p) AS ?n) WHERE { ?p a :Person .
                 FILTER EXISTS { ?p :derivedFrom ?a . ?a a :CrmRecord }
                 FILTER EXISTS { ?p :derivedFrom ?b . ?b a :MarketingRecord } }""",
    "Q11": """SELECT (COUNT(?p) AS ?n) WHERE {
                 { SELECT ?p WHERE { ?p a :Person ; :derivedFrom ?m . ?m a :MarketingRecord }
                   GROUP BY ?p HAVING (COUNT(DISTINCT ?m) > 1) } }""",
    "Q12": f"""SELECT (COUNT(DISTINCT ?p) AS ?n) WHERE {{
                 ?top {ACME} . ?c :ultimateParent ?top . ?p :worksFor ?c ;
                 :derivedFrom ?r . ?r :openedLastCampaign true }}""",
    "Q13": """SELECT (COUNT(DISTINCT ?p) AS ?n) WHERE {
                 ?p a :Person ; :derivedFrom ?r . ?r :emailConsent false }""",
    "Q14": """SELECT (COUNT(DISTINCT ?o) AS ?n) WHERE { ?o a :Organization .
                 FILTER EXISTS { ?o :derivedFrom ?e . ?e a :ErpRecord ; :nameCore ?old .
                                 ?o :derivedFrom ?c . ?c a :CrmAccount ; :nameCore ?new .
                                 FILTER (?old != ?new) } }""",
    "Q15": """SELECT (COUNT(?h) AS ?n) WHERE {
                 { SELECT ?h WHERE { ?p :memberOf ?h } GROUP BY ?h HAVING (COUNT(DISTINCT ?p) >= 2) } }""",
    "Q16": """SELECT (COUNT(DISTINCT ?o) AS ?n) WHERE {
                 ?o a :Organization ; :locatedAt ?a . ?a :state "WP Kuala Lumpur" }""",
    "Q17": """SELECT ?name (COUNT(DISTINCT ?c) AS ?companies) WHERE {
                 ?c a :Organization ; :ultimateParent ?top . ?top :name ?name }
              GROUP BY ?top ?name ORDER BY DESC(?companies) ?name LIMIT 1""",
}


def run(g: Graph, sparql: str) -> list[dict]:
    return [{str(k): (v.toPython() if v is not None else None) for k, v in row.asdict().items()}
            for row in g.query(P + sparql)]


def answer_text(rows: list[dict]) -> str:
    if not rows:
        return "No result."
    return "; ".join(", ".join(str(v) for v in r.values()) for r in rows)


def main(argv: list[str]) -> int:
    repeats = int(argv[0]) if argv else 3
    if not GRAPH.exists():
        print("golden_graph.ttl not found: run `make reason` first", file=sys.stderr)
        return 1
    questions = json.loads((cfg.TRUTH_DIR / "answer_key" / "questions.json").read_text(encoding="utf-8"))
    assert set(SPARQL) == {q["id"] for q in questions}, "one query per question"
    started = time.perf_counter()
    g = Graph().parse(GRAPH)
    print(f"Loaded {len(g)} triples in {time.perf_counter() - started:.1f}s")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    for n in range(1, repeats + 1):
        for q in questions:
            t0 = time.perf_counter()
            try:
                rows, error = run(g, SPARQL[q["id"]]), None
            except Exception as e:  # a broken query is a wrong answer, not a crash
                rows, error = None, f"{type(e).__name__}: {e}"
            seconds = round(time.perf_counter() - t0, 3)
            out.append({"id": q["id"], "run": n, "question": q["question"],
                        "answer": answer_text(rows) if rows is not None else None,
                        "sparql": SPARQL[q["id"]].strip(), "rows": rows, "error": error, "seconds": seconds})
    path = OUT_DIR / "answers.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in out), encoding="utf-8")
    for r in out[:len(questions)]:
        print(f"  {r['id']}: {r['answer'] or r['error']}")
    print(f"Median time {statistics.median(r['seconds'] for r in out):.3f}s over {len(out)} answers -> "
          f"{path.relative_to(cfg.ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
