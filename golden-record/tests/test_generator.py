"""Phase 1 checks: the truth set is sound and the mess is measurable."""

import random
import re
from collections import Counter
from dataclasses import asdict

import pytest
from faker import Faker

from generator import config as cfg
from generator.__main__ import duplicate_stats
from generator.exports import build_exports
from generator.truth import build_truth

E164 = re.compile(r"^\+60\d{9,10}$")
EMAIL = re.compile(r"^[a-z0-9._]+@[a-z0-9.-]+\.[a-z]{2,}$")
RAW_ID = {"crm_accounts": "Id", "crm_contacts": "Id", "erp_customers": "KUNNR", "mkt_contacts": "hs_object_id"}


def build():
    rng = random.Random(cfg.SEED)
    fake = Faker("en_MS")
    fake.seed_instance(cfg.SEED)
    truth = build_truth(rng, fake)
    return truth, build_exports(truth, rng)


@pytest.fixture(scope="module")
def data():
    return build()


def test_same_output_every_run(data):
    truth, exports = data
    truth2, exports2 = build()
    assert [asdict(p) for p in truth.people] == [asdict(p) for p in truth2.people]
    assert exports.mkt_contacts == exports2.mkt_contacts
    assert exports.truth_links == exports2.truth_links


def test_truth_sizes(data):
    truth, _ = data
    assert len(truth.companies) == cfg.N_COMPANIES
    assert len(truth.people) == cfg.N_PEOPLE
    assert len({c.group_id for c in truth.companies}) == cfg.N_GROUPS
    assert {c.level for c in truth.companies} == {1, 2, 3}


def test_every_company_has_one_ultimate_parent(data):
    truth, _ = data
    by_id = {c.company_id: c for c in truth.companies}
    for company in truth.companies:
        seen, node = set(), company
        while node.parent_id:
            assert node.company_id not in seen, "cycle in truth hierarchy"
            seen.add(node.company_id)
            node = by_id[node.parent_id]
        assert node.level == 1 and node.group_id == company.group_id


def test_truth_values_are_clean(data):
    truth, _ = data
    for p in truth.people:
        assert E164.match(p.mobile) and EMAIL.match(p.work_email) and EMAIL.match(p.personal_email)
    for c in truth.companies:
        assert E164.match(c.phone) and re.fullmatch(r"\d{12}", c.reg_no)
    assert len({p.work_email for p in truth.people}) == len(truth.people)
    assert len({c.reg_no for c in truth.companies}) == len(truth.companies)


def test_households(data):
    truth, _ = data
    sizes = Counter(p.household_id for p in truth.people if p.household_id)
    assert all(2 <= n <= 4 for n in sizes.values())
    homes = {}
    for p in truth.people:
        if p.household_id:
            homes.setdefault(p.household_id, set()).add(p.home_address_id)
    assert all(len(a) == 1 for a in homes.values()), "a household shares one address"
    movers = [p for p in truth.people if p.previous_home_address_id]
    assert len(movers) == cfg.N_MOVED_PEOPLE and all(not p.household_id for p in movers)


def test_hard_cases_planted(data):
    truth, _ = data
    counts = Counter(h["case_type"] for h in truth.hard_cases)
    assert counts == {"renamed_company": cfg.N_RENAMED_COMPANIES,
                      "moved_out_of_household": cfg.N_MOVED_PEOPLE,
                      "same_name_same_company": cfg.N_SAME_NAME_PAIRS}
    people = {p.person_id: p for p in truth.people}
    for h in truth.hard_cases:
        if h["case_type"] == "same_name_same_company":
            a, b = (people[i] for i in h["true_ids"].split(";"))
            assert a.full_name == b.full_name and a.company_id == b.company_id and a.person_id != b.person_id


def test_every_raw_row_has_exactly_one_truth_link(data):
    _, exports = data
    linked = Counter((l["source_table"], l["source_row_id"]) for l in exports.truth_links)
    assert all(n == 1 for n in linked.values())
    for table, id_field in RAW_ID.items():
        rows = getattr(exports, table)
        ids = [r[id_field] for r in rows]
        assert len(ids) == len(set(ids)), f"duplicate ids in {table}"
        assert {(table, i) for i in ids} <= set(linked)
    assert sum(len(getattr(exports, t)) for t in RAW_ID) == len(exports.truth_links)


def test_planted_issues_are_in_the_raw_rows(data):
    _, exports = data
    assert Counter(i["issue_type"] for i in exports.planted_issues) == {
        "invalid_email": cfg.N_INVALID_EMAILS, "self_parent": cfg.N_SELF_PARENT,
        "contact_without_company": cfg.N_CONTACT_WITHOUT_COMPANY, "bad_phone": cfg.N_BAD_PHONES}
    for issue in exports.planted_issues:
        table = issue["source_table"]
        row = next(r for r in getattr(exports, table) if r[RAW_ID[table]] == issue["source_row_id"])
        assert row[issue["field"]] == issue["bad_value"]
        if issue["issue_type"] == "invalid_email":
            assert not EMAIL.match(row[issue["field"]])


def test_duplicate_rate_in_target_band(data):
    _, exports = data
    stats = duplicate_stats(exports.truth_links)["all"]
    low, high = cfg.TARGET_DUP_RATE
    assert low <= stats["duplicate_rate"] <= high
    assert 1.4 <= stats["records_per_real_entity"] <= 1.6


def test_acme_story_is_present(data):
    _, exports = data
    assert any(r["NAME1"] == "ACME SDN. BHD." for r in exports.erp_customers)
    assert any(r["Name"].startswith("Acme") for r in exports.crm_accounts)
    acme_leads = {r["email"] for r in exports.mkt_contacts if r["email"].endswith("@acme.com.my")}
    assert len(acme_leads) >= 3


def test_erp_names_split_at_word_breaks(data):
    _, exports = data
    for r in exports.erp_customers:
        assert len(r["NAME1"]) <= 35
        assert not r["NAME2"] or not r["NAME2"].startswith(".")


def test_renamed_companies_appear_under_both_names(data):
    """Sales updated the CRM; finance's ERP still has the old legal name."""
    truth, exports = data
    by_row = {(l["source_table"], l["source_row_id"]): l["true_id"] for l in exports.truth_links}
    for company in (c for c in truth.companies if c.former_name):
        crm = [r["Name"] for r in exports.crm_accounts if by_row[("crm_accounts", r["Id"])] == company.company_id]
        erp = [r["NAME1"] + " " + r["NAME2"] for r in exports.erp_customers
               if by_row[("erp_customers", r["KUNNR"])] == company.company_id]
        stem = company.former_name.removesuffix(" Sdn Bhd").upper()
        assert crm and erp
        assert all(n.upper().startswith(company.name.removesuffix(" Sdn Bhd").upper()) for n in crm)
        assert all(n.startswith(stem) for n in erp)


def test_same_name_pairs_have_emails_that_fit_the_name(data):
    """B takes A's name, so B's personal email must come from that name too."""
    truth, _ = data
    people = {p.person_id: p for p in truth.people}
    for h in (h for h in truth.hard_cases if h["case_type"] == "same_name_same_company"):
        for pid in h["true_ids"].split(";"):
            p = people[pid]
            family = p.family_name.split()[-1].lower()
            go_by = (p.english_name or p.given_name).split()[-1].lower()
            local = p.personal_email.split("@")[0]
            assert family in local or any(w.lower() in local for w in (p.english_name + " " + p.given_name).split()), \
                (p.full_name, p.personal_email, go_by)


def test_moved_people_registered_at_the_old_address_first(data):
    """The old-address registration predates the move, so 'latest record wins' finds the new home."""
    truth, exports = data
    movers = {p.person_id: p for p in truth.people if p.previous_home_address_id}
    by_row = {l["source_row_id"]: l["true_id"] for l in exports.truth_links if l["source_table"] == "mkt_contacts"}
    addresses = {a.address_id: a for a in truth.addresses}
    for pid, person in movers.items():
        rows = [r for r in exports.mkt_contacts if by_row[r["hs_object_id"]] == pid]
        old_zip = addresses[person.previous_home_address_id].postcode
        old_rows = [r for r in rows if r["zip"] == old_zip and r["address"]]
        others = [r for r in rows if r not in old_rows]
        assert old_rows and others
        assert max(r["createdate"] for r in old_rows) < min(r["createdate"] for r in others)
