"""Phase 8 entry point: `python -m golden` (or `make golden`).

Builds the golden record in golden.duckdb from the staged records, the Splink
clusters and track A's inferred facts:
  field_lineage    one row per golden party and field: the winning value, the
                   source record it came from, the rule that picked it, how many
                   candidates there were and whether they disagreed
  golden_customer  one row per golden party, every field pivoted from
                   field_lineage, plus the track A links: employer, ultimate
                   parent, key account, household
  steward_queue    the fields where sources disagree on a value the business
                   cares about, for a person to check
"""

from __future__ import annotations

import sys

import duckdb

from generator import config as cfg

from .rules import CHOSEN, FIELDS, lineage_sql

# Disagreements worth a person's time; phone and owner churn on their own.
STEWARD_FIELDS = ("legal_name", "registration_no", "email_consent", "job_title")


def build(con) -> dict:
    con.execute(f"create or replace table field_lineage as {lineage_sql(CHOSEN)} order by golden_id, field")
    pivot = ",\n".join(f"max(value) filter (where field = '{f}') as {f}" for f in FIELDS)
    con.execute(f"""
    create or replace table golden_customer as
    with parties as (
        select c.cluster_id as golden_id, any_value(s.party_type) as party_type,
               count(*) as source_records,
               bool_or(s.source_system = 'crm') as in_crm, bool_or(s.source_system = 'erp') as in_erp,
               bool_or(s.source_system = 'marketing') as in_marketing
        from match_clusters c join stg_party s using (party_id) group by 1),
    fields as (select golden_id, {pivot} from field_lineage group by 1),
    employer as (select person_cluster_id as golden_id, min(org_cluster_id) as employer_id,
                        count(*) as employer_count from track_a_works_for group by 1)
    select p.golden_id, p.party_type, f.* exclude (golden_id),
           e.employer_id, e.employer_count,
           u.ultimate_parent_cluster_id as ultimate_parent_id,
           k.cluster_id is not null as is_key_account,
           h.household_id,
           p.source_records, p.in_crm, p.in_erp, p.in_marketing
    from parties p
    left join fields f using (golden_id)
    left join employer e using (golden_id)
    left join track_a_ultimate_parent u on u.cluster_id = p.golden_id
    left join track_a_key_accounts k on k.cluster_id = p.golden_id
    left join track_a_member_of h on h.person_cluster_id = p.golden_id
    order by p.golden_id""")
    # email_consent is cast to text in the lineage; keep it a boolean here
    con.execute("alter table golden_customer alter email_consent type boolean using email_consent::boolean")
    fields = ", ".join(f"'{f}'" for f in STEWARD_FIELDS)
    con.execute(f"""create or replace table steward_queue as
        select l.golden_id, g.party_type, l.field, l.value as chosen_value, l.source_table as chosen_from,
               l.candidates, l.distinct_values, l.rule
        from field_lineage l join golden_customer g using (golden_id)
        where l.conflict and l.field in ({fields})
        order by l.field, l.golden_id""")
    return {
        "golden_parties": con.sql("select count(*) from golden_customer").fetchall()[0][0],
        "by_type": dict(con.sql("select party_type, count(*) from golden_customer group by 1 order by 1").fetchall()),
        "lineage_rows": con.sql("select count(*) from field_lineage").fetchall()[0][0],
        "steward_queue": dict(con.sql("select field, count(*) from steward_queue group by 1 order by 1").fetchall()),
    }


def main() -> int:
    if not cfg.GOLDEN_DB.exists():
        print("golden.duckdb not found: run `make data stage match reason` first", file=sys.stderr)
        return 1
    con = duckdb.connect(str(cfg.GOLDEN_DB))
    tables = {r[0] for r in con.sql("show tables").fetchall()}
    if "track_a_works_for" not in tables:
        print("track A links not found: run `python -m reasoning` first", file=sys.stderr)
        return 1
    sizes = build(con)
    con.close()
    print(f"Golden parties: {sizes['golden_parties']} {sizes['by_type']}")
    print(f"Field lineage rows: {sizes['lineage_rows']}")
    print(f"Steward queue: {sizes['steward_queue']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
