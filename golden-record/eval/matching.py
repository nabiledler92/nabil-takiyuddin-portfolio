"""Score phase 3 matching against the truth set: `python -m eval.matching`.

This is the only place, with eval/ siblings, that reads data/truth/.

Pairwise scores count every pair of source rows:
  true pair      = the two rows belong to the same real entity (truth_links)
  predicted pair = the two rows ended up in the same cluster
Recall's denominator is every true pair, including pairs blocking never scored.

Writes data/metrics/matching.json.
"""

from __future__ import annotations

import json
import sys

import duckdb

from generator import config as cfg
from matching import models as m

OUT = cfg.DATA_DIR / "metrics" / "matching.json"
THRESHOLDS = [0.5, 0.7, 0.8, 0.9, 0.95, 0.99]


def setup(con) -> None:
    links = (cfg.TRUTH_DIR / "truth_links.csv").as_posix()
    hard = (cfg.TRUTH_DIR / "hard_cases.csv").as_posix()
    con.execute(f"""
        create or replace temp view truth as
        select source_table || ':' || source_row_id as party_id, entity_type, true_id
        from read_csv('{links}', header = true, all_varchar = true)""")
    con.execute(f"create or replace temp view hard_cases as "
                f"select * from read_csv('{hard}', header = true, all_varchar = true)")
    # every pair of rows that really are the same entity
    con.execute("""
        create or replace temp table true_pairs as
        select a.party_id as id_l, b.party_id as id_r, a.entity_type
        from truth a join truth b on a.true_id = b.true_id and a.party_id < b.party_id""")


def prf(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4),
            "true_positives": tp, "false_positives": fp, "false_negatives": fn}


def cluster_scores(con, entity_type: str) -> dict:
    con.execute(f"""
        create or replace temp table predicted_pairs as
        select a.party_id as id_l, b.party_id as id_r
        from main.match_clusters a join main.match_clusters b
          on a.cluster_id = b.cluster_id and a.party_id < b.party_id
        where a.party_type = '{entity_type}'""")
    tp, fp, fn = con.sql(f"""
        select
          count(*) filter (where t.id_l is not null and p.id_l is not null),
          count(*) filter (where t.id_l is null),
          count(*) filter (where p.id_l is null)
        from predicted_pairs p
        full join (select * from true_pairs where entity_type = '{entity_type}') t
          on p.id_l = t.id_l and p.id_r = t.id_r""").fetchall()[0]
    rows, clusters, real = con.sql(f"""
        select count(*), count(distinct c.cluster_id), count(distinct t.true_id)
        from main.match_clusters c join truth t using (party_id)
        where c.party_type = '{entity_type}'""").fetchall()[0]
    # a real entity is resolved when all its rows sit in one cluster holding nothing else
    resolved = con.sql(f"""
        with per_cluster as (
            select c.cluster_id, count(distinct t.true_id) as n_true
            from main.match_clusters c join truth t using (party_id)
            where c.party_type = '{entity_type}' group by 1),
        per_entity as (
            select t.true_id, count(distinct c.cluster_id) as n_clusters, max(pc.n_true) as max_true
            from main.match_clusters c join truth t using (party_id)
            join per_cluster pc using (cluster_id)
            where c.party_type = '{entity_type}' group by 1)
        select count(*) filter (where n_clusters = 1 and max_true = 1) from per_entity""").fetchall()[0][0]
    return {
        "source_rows": rows, "real_entities": real, "clusters": clusters,
        "rows_per_cluster": round(rows / clusters, 3),
        "entities_fully_resolved": resolved,
        "share_fully_resolved": round(resolved / real, 4),
        "pairwise": prf(tp, fp, fn),
    }


def threshold_curve(con, entity_type: str, pairs_table: str) -> list[dict]:
    """Pair-level scores if every scored pair at or above t were called a match (no clustering)."""
    n_true = con.sql(f"select count(*) from true_pairs where entity_type = '{entity_type}'").fetchall()[0][0]
    out = []
    for t in THRESHOLDS:
        tp, called = con.sql(f"""
            select count(tp.id_l), count(*)
            from main.{pairs_table} p
            left join true_pairs tp
              on tp.id_l = least(p.unique_id_l, p.unique_id_r) and tp.id_r = greatest(p.unique_id_l, p.unique_id_r)
            where p.match_probability >= {t}""").fetchall()[0]
        out.append({"threshold": t, **prf(tp, called - tp, n_true - tp)})
    return out


def hard_case_report(con) -> dict:
    """How the planted hard cases came out."""
    same_name = con.sql("""
        with pairs as (
            select split_part(true_ids, ';', 1) as a, split_part(true_ids, ';', 2) as b
            from hard_cases where case_type = 'same_name_same_company')
        select count(*) as pairs,
               count(*) filter (where exists (
                   select 1 from truth ta join main.match_clusters ca using (party_id)
                   join main.match_clusters cb on cb.cluster_id = ca.cluster_id
                   join truth tb on tb.party_id = cb.party_id
                   where ta.true_id = pairs.a and tb.true_id = pairs.b)) as wrongly_merged
        from pairs""").fetchall()[0]
    renamed = con.sql("""
        select count(*), count(*) filter (where n_clusters = 1)
        from (select h.true_ids, count(distinct c.cluster_id) as n_clusters
              from hard_cases h join truth t on t.true_id = h.true_ids
              join main.match_clusters c using (party_id)
              where h.case_type = 'renamed_company' group by 1)""").fetchall()[0]
    moved = con.sql("""
        select count(*), count(*) filter (where n_clusters = 1)
        from (select h.true_ids, count(distinct c.cluster_id) as n_clusters
              from hard_cases h join truth t on t.true_id = h.true_ids
              join main.match_clusters c using (party_id)
              where h.case_type = 'moved_out_of_household' group by 1)""").fetchall()[0]
    return {
        "same_name_same_company": {"pairs": same_name[0], "wrongly_merged": same_name[1]},
        "renamed_company": {"companies": renamed[0], "old_and_new_name_joined": renamed[1]},
        "moved_person": {"people": moved[0], "all_rows_joined": moved[1]},
    }


def evaluate(con) -> dict:
    setup(con)
    return {
        "match_threshold": m.MATCH_THRESHOLD,
        "organization": {**cluster_scores(con, "organization"),
                         "threshold_curve": threshold_curve(con, "organization", "match_org_pairs")},
        "person": {**cluster_scores(con, "person"),
                   "threshold_curve": threshold_curve(con, "person", "match_person_pairs")},
        "hard_cases": hard_case_report(con),
    }


def main() -> int:
    con = duckdb.connect(str(cfg.GOLDEN_DB), read_only=True)
    report = evaluate(con)
    con.close()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"Clusters at p >= {m.MATCH_THRESHOLD}:")
    for kind in ("organization", "person"):
        r = report[kind]
        p = r["pairwise"]
        print(f"  {kind:<13} rows {r['source_rows']:>5}  real {r['real_entities']:>5}  clusters {r['clusters']:>5}  "
              f"precision {p['precision']:.3f}  recall {p['recall']:.3f}  F1 {p['f1']:.3f}  "
              f"fully resolved {r['share_fully_resolved']:.1%}")
    print("Scored pairs by threshold (before clustering):")
    for kind in ("organization", "person"):
        line = "  ".join(f"{c['threshold']}: P {c['precision']:.2f} R {c['recall']:.2f}"
                         for c in report[kind]["threshold_curve"])
        print(f"  {kind:<13} {line}")
    print("Hard cases:", json.dumps(report["hard_cases"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
