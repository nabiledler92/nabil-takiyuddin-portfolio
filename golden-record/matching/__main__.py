"""Phase 3 entry point: `python -m matching` (or `make match`).

Reads stg_party from data/golden.duckdb, trains one Splink model for
organizations and one for people, scores candidate pairs, clusters them, and
writes back:
  match_org_pairs, match_person_pairs   scored pairs (match probability >= 0.01)
  match_clusters                        party_id -> cluster_id at the match threshold
  match_person_cannot_links             pairs of people kept apart by the work-email rule
Also saves each trained model as JSON and its charts as HTML in data/matching/.

Splink works in its own in-memory DuckDB, so its scratch tables never land in
golden.duckdb.
"""

from __future__ import annotations

import logging
import sys

import duckdb
from splink import DuckDBAPI, Linker
from splink.clustering import cluster_pairwise_predictions_at_threshold

from generator import config as cfg

from . import features as ft
from . import models as m
from .constrained import constrained_clusters

OUT_DIR = cfg.DATA_DIR / "matching"


def floor_m_probabilities(model: dict, floor: float) -> dict:
    """Give every non-null level at least `floor` m probability, then renormalise.

    On clean synthetic data EM learns m = 0 for many 'disagree' levels, which
    turns a single disagreement into a veto. Real data has typing errors, so no
    one field should be able to rule a match out on its own.
    """
    for comparison in model["comparisons"]:
        levels = [lvl for lvl in comparison["comparison_levels"] if not lvl.get("is_null_level")]
        for lvl in levels:
            lvl["m_probability"] = max(lvl.get("m_probability") or 0.0, floor)
        total = sum(lvl["m_probability"] for lvl in levels)
        for lvl in levels:
            lvl["m_probability"] /= total
    return model


def train_and_predict(con, db_api, kind: str, settings, training_blocks, rules, recall):
    trainer = Linker(db_api.register(f"{kind}_features", table_name=f"{kind}_train"),
                     settings, log_level=logging.WARNING)
    trainer.training.estimate_probability_two_random_records_match(rules, recall=recall)
    trainer.training.estimate_u_using_random_sampling(max_pairs=m.U_MAX_PAIRS, seed=m.U_SAMPLING_SEED)
    for block in training_blocks:
        trainer.training.estimate_parameters_using_expectation_maximisation(block)

    model = floor_m_probabilities(trainer.misc.save_model_to_json(), m.M_PROBABILITY_FLOOR)
    linker = Linker(db_api.register(f"{kind}_features", table_name=f"{kind}_predict"),
                    model, log_level=logging.WARNING)
    linker.misc.save_model_to_json(str(OUT_DIR / f"{kind}_model.json"), overwrite=True)
    linker.visualisations.match_weights_chart().save(str(OUT_DIR / f"{kind}_match_weights.html"))
    linker.visualisations.m_u_parameters_chart().save(str(OUT_DIR / f"{kind}_m_u_parameters.html"))

    predictions = linker.inference.predict(threshold_match_probability=m.KEEP_PAIRS_ABOVE)
    con.execute(f"create or replace table {kind}_pairs as select * from {predictions.physical_name}")
    return linker


def cluster_orgs(con, db_api) -> None:
    """Splink connected components over pairs at the threshold, plus sure links."""
    con.execute(f"""create or replace table org_edges as
        select unique_id_l, unique_id_r, match_probability from org_pairs
        union all {ft.ORG_SURE_LINKS}""")
    clusters = cluster_pairwise_predictions_at_threshold(
        nodes="org_features", edges="org_edges", db_api=db_api,
        node_id_column_name="unique_id", threshold_match_probability=m.MATCH_THRESHOLD,
    )
    con.execute(f"create or replace table org_clusters as "
                f"select unique_id as party_id, cluster_id from {clusters.physical_name}")


def cluster_people(con) -> None:
    """Constrained clustering: pairs at the threshold, never across a cannot-link.

    Cannot-links are found over every pair of people sharing a work domain, not
    only the pairs blocking scored, because chaining can join records that were
    never compared. Scored pairs keep their model score and get a cannot_link flag.
    """
    con.execute(f"""create or replace table person_cannot_links as
        select l.unique_id as unique_id_l, r.unique_id as unique_id_r
        from (select unique_id, work_email as work_email_l, work_domain from person_features) l
        join (select unique_id, work_email as work_email_r, work_domain from person_features) r
          on l.work_domain = r.work_domain and l.unique_id < r.unique_id
        where {ft.PERSON_CANNOT_LINK}""")
    con.execute("""create or replace table person_pairs as
        select p.*, c.unique_id_l is not null as cannot_link
        from person_pairs p left join person_cannot_links c
          on c.unique_id_l = least(p.unique_id_l, p.unique_id_r)
         and c.unique_id_r = greatest(p.unique_id_l, p.unique_id_r)""")
    nodes = [r[0] for r in con.sql("select unique_id from person_features").fetchall()]
    edges = con.sql("select unique_id_l, unique_id_r, match_probability from person_pairs "
                    "where not cannot_link").fetchall()
    cannot = {frozenset(r) for r in con.sql("select unique_id_l, unique_id_r from person_cannot_links").fetchall()}
    assignment = constrained_clusters(nodes, edges, cannot, m.MATCH_THRESHOLD)
    con.execute("create or replace table person_clusters (party_id varchar, cluster_id varchar)")
    con.executemany("insert into person_clusters values (?, ?)", sorted(assignment.items()))


def main() -> int:
    if not cfg.GOLDEN_DB.exists():
        print("data/golden.duckdb not found: run `make data stage` first", file=sys.stderr)
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    con.execute(f"attach '{cfg.GOLDEN_DB.as_posix()}' as golden")
    con.execute(ft.ORG_FEATURES)
    con.execute(ft.PERSON_FEATURES)
    db_api = DuckDBAPI(connection=con)

    train_and_predict(con, db_api, "org", m.ORG_SETTINGS, m.ORG_TRAINING_BLOCKS,
                      m.ORG_DETERMINISTIC_RULES, m.ORG_DETERMINISTIC_RECALL)
    train_and_predict(con, db_api, "person", m.PERSON_SETTINGS, m.PERSON_TRAINING_BLOCKS,
                      m.PERSON_DETERMINISTIC_RULES, m.PERSON_DETERMINISTIC_RECALL)
    cluster_orgs(con, db_api)
    cluster_people(con)

    con.execute("create or replace table golden.main.match_org_pairs as select * from org_pairs")
    con.execute("create or replace table golden.main.match_person_pairs as select * from person_pairs")
    con.execute("create or replace table golden.main.match_person_cannot_links as select * from person_cannot_links")
    con.execute("""
        create or replace table golden.main.match_clusters as
        select party_id, 'organization' as party_type, cluster_id from org_clusters
        union all
        select party_id, 'person' as party_type, cluster_id from person_clusters
    """)

    summary = con.sql(f"""
        select party_type, count(*) as rows, count(distinct cluster_id) as clusters
        from golden.main.match_clusters group by 1 order by 1""").fetchall()
    pairs = {k: con.sql(f"select count(*) filter (match_probability >= {m.MATCH_THRESHOLD}), count(*) "
                        f"from {k}_pairs").fetchall()[0] for k in ("org", "person")}
    con.execute("detach golden")
    con.close()

    for party_type, rows, clusters in summary:
        print(f"{party_type:<13} {rows:>5} rows -> {clusters:>5} clusters")
    for kind, (matched, scored) in pairs.items():
        print(f"{kind:<13} {scored:>5} scored pairs, {matched} at or above p={m.MATCH_THRESHOLD}")
    print(f"Models and charts: {OUT_DIR.relative_to(cfg.ROOT).as_posix()}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
