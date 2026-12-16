"""Phase 9 checks: the HubSpot payload and the sync logic, with no network.

A fake HubSpot keeps records and links in memory and stores values the way
HubSpot does (empty for missing), so the sync can be run twice and the second
run checked for zero changes.
"""

import itertools

import duckdb
import pytest

from sync.__main__ import run
from sync.hubspot import CHILD_TO_PARENT, PRIMARY_COMPANY
from sync.payload import companies, contacts, employer_links, parent_links, same


class FakeHubSpot:
    def __init__(self):
        self.props, self.records, self.links = set(), {}, set()
        self.ids = itertools.count(1000)
        self.calls = 0
        self.upserted = []

    def ensure_property(self, object_type, spec, options):
        key = (object_type, spec["name"])
        new = key not in self.props
        self.props.add(key)
        return new

    def read(self, object_type, golden_ids, properties):
        store = self.records.setdefault(object_type, {})
        return {g: {"id": store[g]["id"], "properties": dict(store[g]["properties"])} for g in golden_ids if g in store}

    def upsert(self, object_type, records):
        store = self.records.setdefault(object_type, {})
        for r in records:
            self.upserted.append((object_type, r["golden_id"]))
            rec = store.setdefault(r["golden_id"], {"id": str(next(self.ids)), "properties": {}})
            rec["properties"].update({k: ("" if v is None else str(v)) for k, v in r.items()})
        return []

    def read_links(self, from_type, to_type, ids):
        out = {}
        for f, t, a, b, type_id in self.links:
            if (f, t) == (from_type, to_type) and a in ids:
                out.setdefault(a, []).append({"toObjectId": int(b), "associationTypes": [{"typeId": type_id}]})
        return out

    def link_default(self, from_type, to_type, pairs):
        self.links |= {(from_type, to_type, a, b, 279) for a, b in pairs}

    def link_labelled(self, from_type, to_type, pairs, type_id):
        self.links |= {(from_type, to_type, a, b, type_id) for a, b in pairs}


@pytest.fixture
def golden():
    con = duckdb.connect()
    con.execute("""create table golden_customer (golden_id varchar, party_type varchar, legal_name varchar,
        website_domain varchar, phone varchar, registration_no varchar, is_key_account boolean,
        full_name varchar, email varchar, mobile varchar, job_title varchar, email_consent boolean,
        household_id varchar, employer_id varchar, ultimate_parent_id varchar, source_records int)""")
    rows = [
        ("top", "organization", "Acme Holdings Bhd", "acme.com.my", "+60326504313", "200101010713", True,
         None, None, None, None, None, None, None, "top", 3),
        ("sub", "organization", "Acme Sdn Bhd", "acme.com.my", None, None, False,
         None, None, None, None, None, None, None, "top", 2),
        ("ana", "person", None, None, None, None, None, "Ana Lim", "ana@acme.com.my", "+60123456789",
         "Buyer", True, "hh_1", "sub", None, 3),
        ("ana2", "person", None, None, None, None, None, "Ana Lim", "ana@acme.com.my", None,
         None, False, None, "sub", None, 1),
    ]
    con.executemany("insert into golden_customer values (" + ", ".join("?" * 16) + ")", rows)
    return con


def plan(con):
    people, dropped = contacts(con)
    return {"companies": companies(con), "contacts": people, "emails_dropped": dropped,
            "employer_links": employer_links(con), "parent_links": parent_links(con)}


def test_payload(golden):
    p = plan(golden)
    assert [c["golden_id"] for c in p["companies"]] == ["sub", "top"]
    assert {c["golden_key_account"] for c in p["companies"]} == {"true", "false"}
    # one email per HubSpot contact: the golden person with more records keeps it
    by_id = {c["golden_id"]: c for c in p["contacts"]}
    assert by_id["ana"]["email"] == "ana@acme.com.my" and by_id["ana2"]["email"] is None
    assert p["emails_dropped"] == [{"golden_id": "ana2", "reason": "email held by another golden person"}]
    assert p["parent_links"] == [("sub", "top")]      # the top company is not its own child
    assert p["employer_links"] == [("ana", "sub"), ("ana2", "sub")]


def test_values_compare_the_way_hubspot_stores_them():
    assert same("email", "Ana@Acme.com.my", "ana@acme.com.my")
    assert same("jobtitle", "", None)
    assert same("golden_key_account", "true", "true") and not same("jobtitle", "Buyer", "buyer")


def test_second_run_changes_nothing(golden):
    hs = FakeHubSpot()
    first = run(hs, plan(golden))
    assert first["companies"]["created"] == 2 and first["contacts"]["created"] == 2
    assert first["employer_links"]["created"] == 2 and first["parent_links"]["created"] == 1
    assert len(first["properties_created"]) == 6
    hs.upserted.clear()
    second = run(hs, plan(golden))
    assert hs.upserted == []
    assert second["companies"]["unchanged"] == 2 and second["contacts"]["unchanged"] == 2
    assert second["employer_links"]["created"] == 0 and second["parent_links"]["created"] == 0
    assert second["properties_created"] == []


def test_a_golden_change_updates_one_record(golden):
    hs = FakeHubSpot()
    run(hs, plan(golden))
    golden.execute("update golden_customer set job_title = 'Head of Procurement' where golden_id = 'ana'")
    hs.upserted.clear()
    report = run(hs, plan(golden))
    assert hs.upserted == [("contacts", "ana")]
    assert report["contacts"] == {"records": 2, "created": 0, "updated": 1, "unchanged": 1}


def test_links_use_hubspot_labels(golden):
    hs = FakeHubSpot()
    run(hs, plan(golden))
    ids = {g: r["id"] for g, r in hs.records["companies"].items()}
    people = {g: r["id"] for g, r in hs.records["contacts"].items()}
    assert ("companies", "companies", ids["sub"], ids["top"], CHILD_TO_PARENT) in hs.links
    assert ("contacts", "companies", people["ana"], ids["sub"], PRIMARY_COMPANY) in hs.links


def test_an_unlabelled_link_gets_the_primary_label(golden):
    """HubSpot's own domain link to the right company isn't enough: the employer must be primary."""
    hs = FakeHubSpot()
    run(hs, plan(golden))
    hs.links = {l for l in hs.links if l[4] != PRIMARY_COMPANY}
    ids = {g: r["id"] for g, r in hs.records["companies"].items()}
    hs.link_default("contacts", "companies", [(r["id"], ids["sub"]) for r in hs.records["contacts"].values()])
    assert run(hs, plan(golden))["employer_links"]["created"] == 2
