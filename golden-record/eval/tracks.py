"""Score an ontology track against the phase 4 answer key: `python -m eval.tracks a`.

Measures 3 to 5 of the scorecard, plus key accounts. Each track writes its
results to golden.duckdb as tables named track_<x>_*:
  track_<x>_ultimate_parent  (cluster_id, ultimate_parent_cluster_id)
  track_<x>_household_pairs  (cluster_id_a, cluster_id_b)
  track_<x>_key_accounts     (cluster_id)
  track_<x>_violations       (focus_kind, focus_id, check_name, ...) where record
                             focus_ids are source party_ids
Tracks work on Splink's clusters, so each cluster stands for the real entity
most of its rows belong to. Writes data/metrics/track_<x>.json.
"""

from __future__ import annotations

import json
import sys

import duckdb

from generator import config as cfg

KEY = cfg.TRUTH_DIR / "answer_key"


def setup(con) -> None:
    def csv(name, path):
        con.execute(f"create or replace temp view {name} as "
                    f"select * from read_csv('{path.as_posix()}', header = true, all_varchar = true)")
    csv("k_parents", KEY / "ultimate_parents.csv")
    csv("k_households", KEY / "household_pairs.csv")
    csv("k_key_accounts", KEY / "key_accounts.csv")
    csv("k_links", cfg.TRUTH_DIR / "truth_links.csv")
    csv("k_issues", cfg.TRUTH_DIR / "planted_issues.csv")
    csv("k_hard", cfg.TRUTH_DIR / "hard_cases.csv")
    # each cluster -> the real entity most of its rows belong to
    con.execute("""create or replace temp table cluster_truth as
        select cluster_id, true_id from (
            select c.cluster_id, l.true_id,
                   row_number() over (partition by c.cluster_id order by count(*) desc, l.true_id) as rn
            from main.match_clusters c join k_links l on l.source_table || ':' || l.source_row_id = c.party_id
            group by 1, 2) where rn = 1""")
    # each real entity -> the cluster holding most of its rows
    con.execute("""create or replace temp table truth_cluster as
        select true_id, cluster_id from (
            select l.true_id, c.cluster_id,
                   row_number() over (partition by l.true_id order by count(*) desc, c.cluster_id) as rn
            from main.match_clusters c join k_links l on l.source_table || ':' || l.source_row_id = c.party_id
            group by 1, 2) where rn = 1""")


def prf(tp, fp, fn) -> dict:
    p = tp / (tp + fp) if tp + fp else 1.0
    r = tp / (tp + fn) if tp + fn else 1.0
    return {"precision": round(p, 4), "recall": round(r, 4), "true_positives": tp,
            "false_positives": fp, "false_negatives": fn}


def ultimate_parents(con, track: str) -> dict:
    rows = con.sql(f"""
        select k.company_id, lower(k.visible) = 'true' as visible,
               ct.true_id = k.ultimate_parent_id as correct, u.ultimate_parent_cluster_id is not null as answered
        from k_parents k
        join truth_cluster tc on tc.true_id = k.company_id
        left join main.track_{track}_ultimate_parent u on u.cluster_id = tc.cluster_id
        left join cluster_truth ct on ct.cluster_id = u.ultimate_parent_cluster_id""").fetchall()

    def share(subset):
        return {"companies": len(subset), "correct": sum(1 for r in subset if r[2]),
                "accuracy": round(sum(1 for r in subset if r[2]) / len(subset), 4) if subset else None,
                "unanswered": sum(1 for r in subset if not r[3])}
    return {"all": share(rows), "visible": share([r for r in rows if r[1]]),
            "not_visible": share([r for r in rows if not r[1]])}


def households(con, track: str) -> dict:
    con.execute(f"""create or replace temp table predicted_households as
        select distinct least(a.true_id, b.true_id) as id_a, greatest(a.true_id, b.true_id) as id_b
        from main.track_{track}_household_pairs h
        join cluster_truth a on a.cluster_id = h.cluster_id_a
        join cluster_truth b on b.cluster_id = h.cluster_id_b
        where a.true_id <> b.true_id""")
    tp, fp, fn_all, fn_visible = con.sql("""
        select
          (select count(*) from predicted_households p join k_households k
             on k.person_id_a = p.id_a and k.person_id_b = p.id_b),
          (select count(*) from predicted_households p where not exists (select 1 from k_households k
             where k.person_id_a = p.id_a and k.person_id_b = p.id_b)),
          (select count(*) from k_households k where not exists (select 1 from predicted_households p
             where k.person_id_a = p.id_a and k.person_id_b = p.id_b)),
          (select count(*) from k_households k where lower(k.visible) = 'true' and not exists (select 1 from predicted_households p
             where k.person_id_a = p.id_a and k.person_id_b = p.id_b))""").fetchall()[0]
    tp_visible = con.sql("""select count(*) from predicted_households p join k_households k
        on k.person_id_a = p.id_a and k.person_id_b = p.id_b where lower(k.visible) = 'true'""").fetchall()[0][0]
    traps = con.sql("""select count(*) from predicted_households p
        where p.id_a in (select true_ids from k_hard where case_type = 'moved_out_of_household')
           or p.id_b in (select true_ids from k_hard where case_type = 'moved_out_of_household')""").fetchall()[0][0]
    return {"against_all_pairs": prf(tp, fp, fn_all),
            "against_visible_pairs": prf(tp_visible, fp, fn_visible),
            "pairs_with_moved_people": traps}


def rule_breaks(con, track: str) -> dict:
    con.execute(f"""create or replace temp table flagged as
        select distinct focus_id, check_name from main.track_{track}_violations
        where focus_kind = 'record' and check_name is not null""")
    out = {}
    for issue_type, caught, planted in con.sql("""
        select i.issue_type,
               count(*) filter (where exists (select 1 from flagged f
                   where f.focus_id = i.source_table || ':' || i.source_row_id and f.check_name = i.issue_type)),
               count(*)
        from k_issues i group by 1 order by 1""").fetchall():
        out[issue_type] = {"planted": planted, "caught": caught}
    false_alarms = con.sql("""select count(*) from flagged f where not exists (select 1 from k_issues i
        where f.focus_id = i.source_table || ':' || i.source_row_id and f.check_name = i.issue_type)""").fetchall()[0][0]
    planted = sum(v["planted"] for v in out.values())
    caught = sum(v["caught"] for v in out.values())
    return {"by_type": out, "planted": planted, "caught": caught,
            "share_caught": round(caught / planted, 4), "false_alarms": false_alarms}


def key_accounts(con, track: str) -> dict:
    con.execute(f"""create or replace temp table predicted_keys as
        select distinct ct.true_id from main.track_{track}_key_accounts k join cluster_truth ct using (cluster_id)""")
    tp, fp, fn = con.sql("""select
        (select count(*) from predicted_keys p join k_key_accounts k on k.top_company_id = p.true_id),
        (select count(*) from predicted_keys p where p.true_id not in (select top_company_id from k_key_accounts)),
        (select count(*) from k_key_accounts k where k.top_company_id not in (select true_id from predicted_keys))
        """).fetchall()[0]
    return prf(tp, fp, fn)


def score(con, track: str) -> dict:
    setup(con)
    return {"track": track, "ultimate_parent": ultimate_parents(con, track),
            "households": households(con, track), "rule_breaks": rule_breaks(con, track),
            "key_accounts": key_accounts(con, track)}


def main(argv: list[str]) -> int:
    track = (argv or ["a"])[0]
    con = duckdb.connect(str(cfg.GOLDEN_DB), read_only=True)
    result = score(con, track)
    con.close()
    out = cfg.DATA_DIR / "metrics" / f"track_{track}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
