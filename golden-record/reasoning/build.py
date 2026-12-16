"""Turn stg_party + Splink clusters into an RDF data graph.

Source records keep the links the systems hold (a contact's account, an
account's parent, a bill-to's sold-to). Each Splink cluster becomes one golden
Party, derived from its records, and the record links are lifted to party
links: worksFor and hasParent. Reasoning (OWL 2 RL, SHACL rules) happens later,
on this graph; nothing here reads the truth set.
"""

from __future__ import annotations

from urllib.parse import quote

from rdflib import RDF, Graph, Literal, Namespace, URIRef

C = Namespace("http://example.org/golden-record/customer#")
BASE = "http://example.org/golden-record/"

RECORD_CLASS = {
    "crm_accounts": C.CrmAccount,
    "crm_contacts": C.CrmContact,
    "erp_customers": C.ErpRecord,
    "mkt_contacts": C.MarketingRecord,
}


def record_iri(party_id: str) -> URIRef:
    return URIRef(BASE + "record/" + quote(party_id, safe=""))


def party_iri(cluster_id: str) -> URIRef:
    return URIRef(BASE + "party/" + quote(cluster_id, safe=""))


def address_iri(postcode: str, address_key: str) -> URIRef:
    return URIRef(BASE + "address/" + quote(f"{postcode}/{address_key}", safe=""))


def build_graph(con) -> tuple[Graph, dict]:
    """con: a DuckDB connection with stg_party and match_clusters."""
    g = Graph()
    g.bind("", C)
    rows = con.sql("""
        select s.party_id, s.source_table, s.source_row_id, s.party_type, s.display_name,
               s.email_raw, s.phone_raw, s.mobile_raw, s.group_key,
               s.employer_source_row_id, s.parent_source_row_id, s.erp_account_group, s.erp_sold_to_row_id,
               c.cluster_id
        from stg_party s join match_clusters c using (party_id)
        order by s.party_id""").fetchall()
    # Record facts added in phase 7 so SPARQL can answer the question set; they are
    # plain values, not rules (track B loads the same columns).
    extras = {party_id: rest for party_id, *rest in con.sql("""
        select party_id, org_name_core, email_consent, opened_last_campaign from stg_party""").fetchall()}
    record_ids = {r[0] for r in rows}
    cluster_of = {r[0]: r[13] for r in rows}

    # --- source records, with the links each system holds -------------------------
    for (party_id, table, row_id, _, name, email, phone, mobile, group_key,
         account_id, parent_id, erp_group, sold_to, _) in rows:
        rec = record_iri(party_id)
        g.add((rec, RDF.type, RECORD_CLASS[table]))
        g.add((rec, C.sourceSystem, Literal(table)))
        g.add((rec, C.sourceRowId, Literal(row_id)))
        if name:
            g.add((rec, C.name, Literal(name)))
        if email:
            g.add((rec, C.rawEmail, Literal(email)))
        for value in (phone, mobile):
            if value:
                g.add((rec, C.rawPhone, Literal(value)))
        if group_key:
            g.add((rec, C.groupKey, Literal(group_key)))
        if account_id and f"crm_accounts:{account_id}" in record_ids:
            g.add((rec, C.accountRecord, record_iri(f"crm_accounts:{account_id}")))
        if parent_id and f"crm_accounts:{parent_id}" in record_ids:
            g.add((rec, C.parentRecord, record_iri(f"crm_accounts:{parent_id}")))
        if erp_group == "bill_to" and sold_to:
            g.add((rec, C.soldToRecord, record_iri(f"erp_customers:{sold_to}")))
        name_core, consent, opened = extras.get(party_id, (None, None, None))
        if name_core:
            g.add((rec, C.nameCore, Literal(name_core)))
        if consent is not None:
            g.add((rec, C.emailConsent, Literal(bool(consent))))
        if opened is not None:
            g.add((rec, C.openedLastCampaign, Literal(bool(opened))))

    # --- golden parties: one per cluster ------------------------------------------
    clusters: dict[str, dict] = {}
    for party_id, _, _, party_type, name, *_rest, cluster_id in rows:
        c = clusters.setdefault(cluster_id, {"type": party_type, "names": []})
        if name:
            c["names"].append(name)
    for cluster_id, c in clusters.items():
        party = party_iri(cluster_id)
        g.add((party, RDF.type, C.Person if c["type"] == "person" else C.Organization))
        if c["names"]:
            # the most common spelling, then the longest, as a readable label
            best = max(sorted(set(c["names"])), key=lambda n: (c["names"].count(n), len(n)))
            g.add((party, C.name, Literal(best)))
    for party_id, cluster_id in cluster_of.items():
        g.add((party_iri(cluster_id), C.derivedFrom, record_iri(party_id)))

    # --- lift record links to party links -------------------------------------------
    for party_id, table, _, _, _, _, _, _, _, account_id, parent_id, *_ in rows:
        me = party_iri(cluster_of[party_id])
        if table == "crm_contacts" and account_id and f"crm_accounts:{account_id}" in cluster_of:
            g.add((me, C.worksFor, party_iri(cluster_of[f"crm_accounts:{account_id}"])))
        if table == "crm_accounts" and parent_id and f"crm_accounts:{parent_id}" in cluster_of:
            g.add((me, C.hasParent, party_iri(cluster_of[f"crm_accounts:{parent_id}"])))

    # Marketing-only people: their typed company name, when it equals exactly one
    # company's standardised name.
    for person_cluster, org_cluster in con.sql("""
        with names as (
            select org_name_core, any_value(c.cluster_id) as cluster_id
            from stg_party s join match_clusters c using (party_id)
            where s.party_type = 'organization' and s.org_name_core is not null
            group by 1 having count(distinct c.cluster_id) = 1)
        select distinct c.cluster_id, n.cluster_id
        from stg_party s join match_clusters c using (party_id)
        join names n on n.org_name_core = s.employer_name_core
        where s.source_table = 'mkt_contacts'""").fetchall():
        g.add((party_iri(person_cluster), C.worksFor, party_iri(org_cluster)))

    # --- addresses ------------------------------------------------------------------------
    # A person lives at the address on their most recent marketing record, so an
    # old address from before a move doesn't put them in their former household.
    for cluster_id, postcode, key, state in con.sql("""
        select cluster_id, postcode, address_key, state from (
            select c.cluster_id, s.postcode, s.address_key, s.state,
                   row_number() over (partition by c.cluster_id
                                      order by s.created_at desc, s.updated_at desc, s.party_id desc) as rn
            from stg_party s join match_clusters c using (party_id)
            where s.party_type = 'person' and s.address_kind = 'home'
              and s.address_key is not null and s.postcode is not null)
        where rn = 1""").fetchall():
        addr = address_iri(postcode, key)
        g.add((party_iri(cluster_id), C.livesAt, addr))
        g.add((addr, RDF.type, C.Address))
        g.add((addr, C.postcode, Literal(postcode)))
        g.add((addr, C.addressKey, Literal(key)))
        if state:
            g.add((addr, C.state, Literal(state)))
    for cluster_id, postcode, key, state in con.sql("""
        select cluster_id, postcode, address_key, state from (
            select c.cluster_id, s.postcode, s.address_key, s.state,
                   row_number() over (partition by c.cluster_id order by s.party_id) as rn
            from stg_party s join match_clusters c using (party_id)
            where s.party_type = 'organization' and s.address_kind = 'business'
              and s.address_key is not null and s.postcode is not null)
        where rn = 1""").fetchall():
        addr = address_iri(postcode, key)
        g.add((party_iri(cluster_id), C.locatedAt, addr))
        g.add((addr, RDF.type, C.Address))
        g.add((addr, C.postcode, Literal(postcode)))
        g.add((addr, C.addressKey, Literal(key)))
        if state:
            g.add((addr, C.state, Literal(state)))

    return g, {"records": len(rows), "parties": len(clusters)}
