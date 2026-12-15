"""Phase 4: the reference model and answer key, built from the truth set.

`python -m eval.reference` writes data/truth/answer_key/. Both ontology tracks
(phase 5 hand-built OWL, phase 6 NVIDIA Auto Ontology) are scored against it in
phase 7, so it is written before either exists and neither can shape it.

It holds:
  reference_model.json   concepts and links the data really has (scorecard 1, 2)
  ultimate_parents.csv   every known company's top parent (scorecard 3)
  household_pairs.csv    every pair of known people who share a home (scorecard 4)
  key_accounts.csv       groups with 3+ known companies below the top
  questions.json         17 plain-language questions with answers (scorecard 6)
  summary.json           counts, and how much of each fact the data shows
Rule breaks (scorecard 5) are data/truth/planted_issues.csv, written in phase 1.

"Known" means the entity has at least one row in a source system. Facts about
entities no system knows can't be inferred by any track, so they aren't scored.
Where a known fact still can't be seen in the data (no parent link, no visible
home address), the row is kept and flagged `visible = false`, so phase 7 can
report scores on everything and on the visible part.
"""

from __future__ import annotations

import csv
import json
import sys

import duckdb

from generator import config as cfg

OUT_DIR = cfg.TRUTH_DIR / "answer_key"

# --- Scorecard 1 and 2: what a model of this data should contain -----------------
# `also_accept` lists names a track may use for the same idea; phase 7 matches on
# them (case and separators ignored) and a reviewer checks anything else by hand.
REFERENCE_MODEL = {
    "concepts": [
        {"name": "Party", "definition": "Anyone the business deals with: a person or an organization.",
         "also_accept": ["customer", "contact or account", "entity"]},
        {"name": "Person", "definition": "A human being, e.g. a buyer at a customer company.",
         "also_accept": ["individual", "contact", "people"]},
        {"name": "Organization", "definition": "A company: a group holding company, subsidiary or branch.",
         "also_accept": ["company", "account", "customer company", "business"]},
        {"name": "Household", "definition": "People who currently share a home address.",
         "also_accept": ["family", "home"]},
        {"name": "Address", "definition": "A street address with postcode, city and state.",
         "also_accept": ["location", "postal address"]},
        {"name": "SourceRecord", "definition": "One row in one source system, before matching.",
         "also_accept": ["record", "source row", "raw record"]},
        {"name": "CrmRecord", "definition": "A CRM account or contact row.",
         "also_accept": ["crm account", "crm contact", "salesforce record"]},
        {"name": "ErpRecord", "definition": "An ERP sold-to or bill-to customer row.",
         "also_accept": ["erp customer", "sap customer", "sold-to", "bill-to"]},
        {"name": "MarketingRecord", "definition": "A marketing platform contact from a form fill.",
         "also_accept": ["marketing contact", "hubspot contact", "lead"]},
    ],
    "links": [
        {"name": "worksFor", "from": "Person", "to": "Organization",
         "definition": "The person is employed by the organization.",
         "also_accept": ["employed by", "employer", "works at", "contact of account"]},
        {"name": "hasParent", "from": "Organization", "to": "Organization",
         "definition": "The organization's direct parent company.",
         "also_accept": ["parent of", "parent company", "subsidiary of", "parent account"]},
        {"name": "hasAncestor", "from": "Organization", "to": "Organization",
         "definition": "Any company above it in the group; hasParent, followed any number of times.",
         "also_accept": ["ultimate parent", "group", "top parent"]},
        {"name": "livesAt", "from": "Person", "to": "Address",
         "definition": "The person's current home address.",
         "also_accept": ["home address", "resides at"]},
        {"name": "locatedAt", "from": "Organization", "to": "Address",
         "definition": "The organization's business address.",
         "also_accept": ["business address", "billing address", "address of"]},
        {"name": "memberOf", "from": "Person", "to": "Household",
         "definition": "The person belongs to the household.",
         "also_accept": ["in household", "household member", "same household as"]},
        {"name": "derivedFrom", "from": "Party", "to": "SourceRecord",
         "definition": "A golden record was built from this source row.",
         "also_accept": ["source of", "lineage", "matched record", "cluster member"]},
    ],
    "inferred_facts": [
        {"name": "ultimateParent", "definition": "The ancestor with no parent. A top company is its own ultimate parent."},
        {"name": "sameHouseholdAs", "definition": "Two people whose current home address is the same."},
        {"name": "keyAccount", "definition": "A group whose top company has 3 or more known companies below it."},
    ],
    "rule_checks": [
        {"name": "invalid_email", "definition": "An email that isn't a valid address."},
        {"name": "self_parent", "definition": "An organization that is its own parent (or ancestor)."},
        {"name": "contact_without_company", "definition": "A CRM contact with no account."},
        {"name": "bad_phone", "definition": "A phone that isn't a Malaysian number."},
    ],
}

# The same normalisation as the dbt macro address_key, applied to truth addresses
# so they can be compared with what marketing rows show.
ADDRESS_KEY = r"""nullif(trim(regexp_replace(regexp_replace(regexp_replace(regexp_replace(regexp_replace(
    upper(coalesce({col}, '')), '\bJLN\b', 'JALAN', 'g'), '[.,]', ' ', 'g'),
    '^\s*NO\s*(\d)', '\1'), '^\s*LOT\s*(\d)', 'LOT \1'), '\s+', ' ', 'g')), '')"""


def load(con) -> None:
    for name in ("companies", "people", "addresses", "truth_links", "hard_cases"):
        path = (cfg.TRUTH_DIR / f"{name}.csv").as_posix()
        con.execute(f"create or replace temp view t_{name} as "
                    f"select * from read_csv('{path}', header = true, all_varchar = true)")
    for name in ("crm_accounts", "crm_contacts", "erp_customers", "mkt_contacts"):
        path = (cfg.RAW_DIR / f"{name}.csv").as_posix()
        con.execute(f"create or replace temp view r_{name} as "
                    f"select * from read_csv('{path}', header = true, all_varchar = true)")
    con.execute("""create or replace temp view known as
        select distinct entity_type, true_id from t_truth_links""")
    con.execute("""create or replace temp view links as
        select source_table, source_row_id, true_id from t_truth_links""")
    # each company's top: walk parent_id up to level 1
    con.execute("""create or replace temp table top_of as
        with recursive walk(company_id, ancestor_id) as (
            select company_id, company_id from t_companies
            union all
            select w.company_id, c.parent_id from walk w join t_companies c on c.company_id = w.ancestor_id
            where c.parent_id is not null)
        select w.company_id, w.ancestor_id as top_id
        from walk w join t_companies c on c.company_id = w.ancestor_id where c.parent_id is null""")


def ultimate_parents(con) -> list[dict]:
    """Known companies and their top parent. Visible = the CRM's parent links lead there."""
    con.execute("""create or replace temp table crm_parent_edges as
        select lc.true_id as child_id, lp.true_id as parent_id
        from r_crm_accounts a
        join links lc on lc.source_table = 'crm_accounts' and lc.source_row_id = a.Id
        join links lp on lp.source_table = 'crm_accounts' and lp.source_row_id = a.ParentId
        where a.ParentId is not null and a.ParentId <> a.Id""")
    return con.sql("""
        with recursive reach(company_id, reached_id) as (
            select company_id, company_id from t_companies
            union
            select r.company_id, e.parent_id from reach r join crm_parent_edges e on e.child_id = r.reached_id)
        select c.company_id, c.name, c.level::int as level, t.top_id as ultimate_parent_id,
               p.name as ultimate_parent_name,
               exists (select 1 from reach r where r.company_id = c.company_id and r.reached_id = t.top_id
                       and t.top_id in (select true_id from known)) as visible
        from t_companies c
        join top_of t using (company_id)
        join t_companies p on p.company_id = t.top_id
        where c.company_id in (select true_id from known)
        order by c.company_id""").fetchall()


def household_pairs(con) -> list[tuple]:
    """Pairs of known people sharing a home. Visible = marketing shows both at that home."""
    con.execute(f"""create or replace temp table seen_at_home as
        select distinct l.true_id as person_id, a.address_id
        from r_mkt_contacts m
        join links l on l.source_table = 'mkt_contacts' and l.source_row_id = m.hs_object_id
        join t_addresses a on a.postcode = m.zip
         and {ADDRESS_KEY.format(col='a.line1')} = {ADDRESS_KEY.format(col='m.address')}
        where m.address is not null""")
    return con.sql("""
        select a.person_id as person_id_a, b.person_id as person_id_b, a.household_id, a.home_address_id,
               exists (select 1 from seen_at_home s where s.person_id = a.person_id and s.address_id = a.home_address_id)
           and exists (select 1 from seen_at_home s where s.person_id = b.person_id and s.address_id = b.home_address_id)
               as visible
        from t_people a join t_people b
          on a.household_id = b.household_id and a.person_id < b.person_id
        where a.household_id is not null
          and a.person_id in (select true_id from known) and b.person_id in (select true_id from known)
        order by 1, 2""").fetchall()


def key_accounts(con) -> list[tuple]:
    return con.sql("""
        select t.top_id, p.name, count(*) as known_companies_below_top
        from t_companies c join top_of t using (company_id) join t_companies p on p.company_id = t.top_id
        where c.company_id in (select true_id from known) and c.company_id <> t.top_id
        group by 1, 2 having count(*) >= 3 order by 1""").fetchall()


def scalar(con, sql):
    return con.sql(sql).fetchall()[0][0]


def questions(con, n_key_accounts: int, n_visible_households: int) -> list[dict]:
    """Plain-language questions, scored by value. None needs a person's name,
    email or phone, because track B drops those before data leaves the laptop."""
    acme_companies = "(select company_id from top_of where top_id = (select company_id from t_companies where name = 'Acme Holdings Bhd'))"
    systems = lambda ent, tables: " and ".join(  # noqa: E731
        f"exists (select 1 from links l where l.true_id = k.true_id and l.source_table = '{t}')" for t in tables)
    q = []

    def add(qid, text, answer, answer_type="integer", note=""):
        q.append({"id": qid, "question": text, "answer": answer, "answer_type": answer_type, "how": note})

    add("Q01", "How many distinct companies appear across the CRM, ERP and marketing systems?",
        scalar(con, "select count(*) from known where entity_type = 'organization'"),
        note="Companies with at least one source row.")
    add("Q02", "How many distinct people appear across the three systems?",
        scalar(con, "select count(*) from known where entity_type = 'person'"))
    acme_co = scalar(con, f"select count(*) from known where true_id in {acme_companies}")
    acme_people = scalar(con, f"""select count(*) from known k join t_people p on p.person_id = k.true_id
                                  where p.company_id in {acme_companies}""")
    add("Q03", "How many distinct customers sit under Acme Group across all three systems?",
        acme_co + acme_people,
        note=f"Companies under Acme Holdings Bhd ({acme_co}) plus people who work at them ({acme_people}).")
    add("Q04", "How many Acme Group companies appear in at least one system?", acme_co)
    add("Q05", "What is the ultimate parent company of Acme Logistics (Shah Alam) Sdn Bhd?",
        "Acme Holdings Bhd", "company_name")
    add("Q06", "How many corporate groups have at least one company in the data?",
        scalar(con, "select count(distinct t.top_id) from known k join top_of t on t.company_id = k.true_id"),
        note="Groups counted by top company.")
    add("Q07", "How many key accounts are there, meaning groups with 3 or more companies below the top company?",
        n_key_accounts, note="Counting only companies that appear in the data.")
    add("Q08", "How many companies appear in both the CRM and the ERP?",
        scalar(con, f"select count(*) from known k where {systems('o', ['crm_accounts', 'erp_customers'])}"))
    add("Q09", "How many companies appear only in the ERP and not in the CRM?",
        scalar(con, """select count(*) from known k where entity_type = 'organization'
            and exists (select 1 from links l where l.true_id = k.true_id and l.source_table = 'erp_customers')
            and not exists (select 1 from links l where l.true_id = k.true_id and l.source_table = 'crm_accounts')"""))
    add("Q10", "How many people appear in both the CRM and the marketing platform?",
        scalar(con, f"select count(*) from known k where {systems('p', ['crm_contacts', 'mkt_contacts'])}"))
    add("Q11", "How many people registered more than once in the marketing platform?",
        scalar(con, """select count(*) from (select true_id from links where source_table = 'mkt_contacts'
                       group by 1 having count(*) > 1)"""))
    add("Q12", "How many people at Acme Group companies opened the last campaign?",
        scalar(con, f"""select count(distinct l.true_id) from r_mkt_contacts m
            join links l on l.source_table = 'mkt_contacts' and l.source_row_id = m.hs_object_id
            join t_people p on p.person_id = l.true_id
            where m.opened_last_campaign = 'true' and p.company_id in {acme_companies}"""),
        note="Distinct people with any marketing record marked as opened.")
    add("Q13", "How many people have at least one record saying they do not want marketing email?",
        scalar(con, """select count(distinct true_id) from (
            select l.true_id from r_crm_contacts c join links l on l.source_table = 'crm_contacts' and l.source_row_id = c.Id
            where c.HasOptedOutOfEmail = 'true'
            union all
            select l.true_id from r_mkt_contacts m join links l on l.source_table = 'mkt_contacts' and l.source_row_id = m.hs_object_id
            where m.marketing_consent = 'no')"""),
        note="The strictest consent wins, so one 'no' anywhere counts.")
    add("Q14", "How many companies have changed their legal name, with the old name still in the ERP?",
        scalar(con, """select count(*) from t_companies c where c.former_name is not null
            and c.company_id in (select true_id from links where source_table = 'erp_customers')"""))
    add("Q15", "How many households of 2 or more people can be found from home addresses in the data?",
        n_visible_households,
        note="People whose current home address shows in a marketing record; moved people's old addresses don't count.")
    add("Q16", "How many companies are based in WP Kuala Lumpur?",
        scalar(con, """select count(*) from known k join t_companies c on c.company_id = k.true_id
            join t_addresses a on a.address_id = c.address_id where a.state = 'WP Kuala Lumpur'"""),
        note="By the company's own business address.")
    biggest = con.sql("""
        with sizes as (select p.name, count(*) as n from known k join top_of t on t.company_id = k.true_id
                       join t_companies p on p.company_id = t.top_id group by 1)
        select name from sizes where n = (select max(n) from sizes) order by 1""").fetchall()
    add("Q17", "Which corporate group, named by its top company, has the most companies in the data?",
        [r[0] for r in biggest], "company_name_any_of",
        note="If groups tie, any of them is right.")
    return q


def write_csv(name: str, header: list[str], rows) -> None:
    with (OUT_DIR / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def build(con) -> dict:
    load(con)
    parents = ultimate_parents(con)
    households = household_pairs(con)
    keys = key_accounts(con)
    visible_households = scalar(con, """
        select count(*) from (
            select p.household_id from t_people p join seen_at_home s
              on s.person_id = p.person_id and s.address_id = p.home_address_id
            where p.household_id is not null group by 1 having count(distinct p.person_id) >= 2)""")
    qs = questions(con, len(keys), visible_households)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "reference_model.json").write_text(json.dumps(REFERENCE_MODEL, indent=2) + "\n", encoding="utf-8")
    write_csv("ultimate_parents.csv", ["company_id", "name", "level", "ultimate_parent_id",
                                       "ultimate_parent_name", "visible"], parents)
    write_csv("household_pairs.csv", ["person_id_a", "person_id_b", "household_id", "home_address_id",
                                      "visible"], households)
    write_csv("key_accounts.csv", ["top_company_id", "name", "known_companies_below_top"], keys)
    (OUT_DIR / "questions.json").write_text(json.dumps(qs, indent=2) + "\n", encoding="utf-8")

    summary = {
        "concepts": len(REFERENCE_MODEL["concepts"]),
        "links": len(REFERENCE_MODEL["links"]),
        "known_companies": len(parents),
        "ultimate_parent_visible_via_crm_links": sum(1 for r in parents if r[5]),
        "household_pairs_known": len(households),
        "household_pairs_visible": sum(1 for r in households if r[4]),
        "households_visible": visible_households,
        "key_accounts": len(keys),
        "questions": len(qs),
        "trap_pairs_moved_people": scalar(con, "select count(*) from t_hard_cases where case_type = 'moved_out_of_household'"),
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return {"summary": summary, "questions": qs}


def main() -> int:
    con = duckdb.connect()
    result = build(con)
    con.close()
    print(json.dumps(result["summary"], indent=2))
    for q in result["questions"]:
        print(f"{q['id']}  {q['answer']!s:<28}  {q['question']}")
    print(f"Answer key: {OUT_DIR.relative_to(cfg.ROOT).as_posix()}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
