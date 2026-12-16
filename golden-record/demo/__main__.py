"""The 3-minute demo, one scene at a time: `python -m demo [scene]` (1 to 6, or all).

Each scene prints what the recording shows; docs/demo.md has the script.
  1  Acme as the three systems see it
  2  why Splink matched two Acme rows: the match weights
  3  what reasoning adds: ultimate parent and a household (SPARQL)
  4  the golden record, with where each value came from
  5  the same company in HubSpot (needs the HubSpot key; read only)
  6  the metrics table
"""

from __future__ import annotations

import sys

import duckdb

from generator import config as cfg

COMPANY = "Acme Sdn Bhd"


def title(text: str) -> None:
    print(f"\n=== {text} ===")


def table(rows, headers) -> None:
    rows = [["" if v is None else str(v) for v in r] for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in rows)) if rows else len(h) for i, h in enumerate(headers)]
    print("  ".join(h.ljust(w) for h, w in zip(headers, widths)))
    for r in rows:
        print("  ".join(v.ljust(w) for v, w in zip(r, widths)))


def scene_1(con) -> None:
    title("1. Acme as the three systems see it")
    table(con.sql("""select source_system, source_table, name_raw, reg_no from stg_party
        where party_type = 'organization' and upper(name_raw) like '%ACME%' order by 1, 3""").fetchall(),
          ["system", "table", "name as written", "registration no."])
    n, spellings = con.sql("""select count(*), count(distinct employer_name_raw) from stg_party
        where source_table = 'mkt_contacts' and upper(employer_name_raw) like '%ACME%'""").fetchall()[0]
    print(f"\nMarketing: {n} form fills typed an Acme company name, {spellings} different ways. No system has a group view.")


def scene_2(con) -> None:
    title("2. Why Splink matched two of them")
    row = con.sql("""select display_name_l, source_system_l, display_name_r, source_system_r, match_probability,
               match_weight, mw_org_name_core, mw_reg_no, mw_phone_e164, mw_address_key, mw_org_domain
        from match_org_pairs where upper(display_name_l) like 'ACME SDN%' and upper(display_name_r) like 'ACME SDN%'
          and source_system_l <> source_system_r
        order by match_weight desc limit 1""").fetchall()[0]
    print(f"{row[0]} ({row[1]})  vs  {row[2]} ({row[3]})")
    print(f"match probability {row[4]:.4f}, total match weight {row[5]:.1f}")
    table([(f, f"{w:+.1f}" if w is not None else "") for f, w in zip(
        ["name core", "registration no.", "phone", "address", "web domain"], row[6:])],
        ["evidence", "weight"])


def scene_3(con) -> None:
    title("3. What reasoning adds (SPARQL on the inferred graph)")
    from rdflib import Graph
    g = Graph().parse(cfg.DATA_DIR / "reasoning" / "golden_graph.ttl")
    p = "PREFIX : <http://example.org/golden-record/customer#>\n"
    for (top,) in g.query(p + f'SELECT ?top WHERE {{ ?c :name "{COMPANY}" ; :ultimateParent ?t . ?t :name ?top }}'):
        print(f'{COMPANY} -> ultimate parent: {top} (hasAncestor is transitive; a SHACL rule picks the one with no parent)')
    for (n,) in g.query(p + 'SELECT (COUNT(?c) AS ?n) WHERE { ?c :ultimateParent ?t . ?t :name "Acme Holdings Bhd" . FILTER (?c != ?t) }'):
        print(f"Companies the data places under Acme Holdings: {n} of the real group's 4 "
              "(the CRM is missing the other parent links)")
    rows = g.query(p + """SELECT DISTINCT ?a ?b WHERE {
        ?a :worksFor ?co ; :sameHouseholdAs ?b . ?co :ultimateParent ?t . ?t :name ?tn .
        FILTER (STRSTARTS(?tn, "Acme") && STR(?a) < STR(?b)) }""")
    for a, b in rows:
        print(f"Same household (shared home address): {g.value(a, g.namespace_manager.expand_curie(':name'))} "
              f"and {g.value(b, g.namespace_manager.expand_curie(':name'))}")


def scene_4(con) -> None:
    title("4. The golden record, and where each value came from")
    gid = con.sql(f"select golden_id from golden_customer where legal_name = '{COMPANY}'").fetchall()[0][0]
    table(con.sql(f"""select l.field, l.value, l.source_table, l.source_date, l.candidates,
               case when l.conflict then 'yes' else '' end, l.rule
        from field_lineage l where golden_id = '{gid}' order by field""").fetchall(),
          ["field", "value", "from", "dated", "records", "conflict", "rule"])
    n = con.sql(f"select count(*) from golden_customer where employer_id = '{gid}'").fetchall()[0][0]
    print(f"\n{n} contacts have {COMPANY} as their employer.")


def scene_5(con) -> None:
    title("5. The same company in HubSpot (read only)")
    try:
        from sync import token
        from sync.hubspot import CHILD_TO_PARENT, HubSpot
        hs = HubSpot(token())
    except SystemExit as e:
        print(f"Skipped: {e}")
        return
    gid, top = con.sql(f"""select golden_id, ultimate_parent_id from golden_customer
        where legal_name = '{COMPANY}'""").fetchall()[0]
    found = hs.read("companies", [gid, top], ["name", "golden_registration_no"])
    me = found[gid]
    print(f"HubSpot company {me['id']}: {me['properties']['name']}, "
          f"registration no. {me['properties']['golden_registration_no']}")
    links = hs.read_links("companies", "companies", [me["id"]]).get(me["id"], [])
    for t in links:
        if CHILD_TO_PARENT in {x.get("typeId") for x in t["associationTypes"]}:
            print(f"Parent company: {found[top]['properties']['name']} (HubSpot id {t['toObjectId']})")
    contacts = hs.read_links("companies", "contacts", [me["id"]]).get(me["id"], [])
    print(f"Contacts linked: {len(contacts)}")


def scene_6(con) -> None:
    title("6. The metrics")
    print((cfg.ROOT / "docs" / "metrics.md").read_text(encoding="utf-8").split("\n\n", 2)[2])


SCENES = [scene_1, scene_2, scene_3, scene_4, scene_5, scene_6]


def main(argv: list[str]) -> int:
    which = argv[0] if argv else "all"
    con = duckdb.connect(str(cfg.GOLDEN_DB), read_only=True)
    for i, scene in enumerate(SCENES, 1):
        if which in ("all", str(i)):
            scene(con)
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
