"""Phase 4 checks: the answer key is complete, consistent and fair to both tracks."""

import re

import duckdb
import pytest

from eval import reference as ref


@pytest.fixture(scope="module")
def key():
    con = duckdb.connect()
    ref.load(con)
    built = {
        "parents": ref.ultimate_parents(con),
        "households": ref.household_pairs(con),
        "key_accounts": ref.key_accounts(con),
        "con": con,
    }
    built["questions"] = ref.questions(con, len(built["key_accounts"]), 0)
    yield built
    con.close()


def names(items):
    return {i["name"] for i in items}


def test_reference_model_covers_the_plan():
    """The plan's scorecard names these concepts and links; the key must hold them all."""
    concepts = names(ref.REFERENCE_MODEL["concepts"])
    assert {"Person", "Organization", "Household", "Address",
            "CrmRecord", "ErpRecord", "MarketingRecord"} <= concepts
    links = names(ref.REFERENCE_MODEL["links"])
    assert {"worksFor", "hasParent", "livesAt", "memberOf", "derivedFrom"} <= links
    for link in ref.REFERENCE_MODEL["links"]:
        assert link["from"] in concepts | {"Party"} and link["to"] in concepts


def test_every_known_company_has_one_ultimate_parent(key):
    rows = key["parents"]
    ids = [r[0] for r in rows]
    assert len(ids) == len(set(ids)) == 258
    for company_id, _, level, top_id, _, _ in rows:
        assert (level == 1) == (company_id == top_id)


def test_acme_story_in_the_key(key):
    acme = {r[1]: r[4] for r in key["parents"] if r[1].startswith("Acme")}
    assert set(acme.values()) == {"Acme Holdings Bhd"} and len(acme) == 5
    q05 = next(q for q in key["questions"] if q["id"] == "Q05")
    assert q05["answer"] == "Acme Holdings Bhd"


def test_household_pairs_are_known_people_at_one_address(key):
    con = key["con"]
    known = {r[0] for r in con.sql("select true_id from known where entity_type = 'person'").fetchall()}
    homes = dict(con.sql("select person_id, home_address_id from t_people").fetchall())
    for a, b, _, address_id, _ in key["households"]:
        assert a in known and b in known and a < b
        assert homes[a] == homes[b] == address_id


def test_moved_people_are_never_paired_with_old_housemates(key):
    movers = {r[0] for r in key["con"].sql(
        "select true_ids from t_hard_cases where case_type = 'moved_out_of_household'").fetchall()}
    assert not any(a in movers or b in movers for a, b, *_ in key["households"])


def test_visible_households_are_a_subset(key):
    visible = [r for r in key["households"] if r[4]]
    assert 0 < len(visible) < len(key["households"])


def test_every_marketing_home_address_maps_to_a_truth_address(key):
    """The answer key's address matching must see what marketing shows, or 'visible' undercounts."""
    con = key["con"]
    with_address, mapped = con.sql(f"""
        select count(*), count(*) filter (where exists (
            select 1 from t_addresses a where a.postcode = m.zip
              and {ref.ADDRESS_KEY.format(col='a.line1')} = {ref.ADDRESS_KEY.format(col='m.address')}))
        from r_mkt_contacts m where m.address is not null""").fetchall()[0]
    assert with_address == mapped > 0


def test_questions_are_well_formed(key):
    qs = key["questions"]
    assert 15 <= len(qs) <= 20
    assert len({q["id"] for q in qs}) == len(qs)
    for q in qs:
        if q["answer_type"] == "integer":
            assert isinstance(q["answer"], int) and q["answer"] >= 0, q["id"]
        assert q["question"].endswith("?")


def test_questions_never_need_personal_details(key):
    """Track B drops person names, emails and phones, so no question may need them."""
    people = key["con"].sql("select full_name from t_people").fetchall()
    for q in key["questions"]:
        text = q["question"].lower()
        assert not re.search(r"@|\+60|\bemail address\b|\bphone number\b", text), q["id"]
        assert not any(name.lower() in text for (name,) in people), q["id"]
