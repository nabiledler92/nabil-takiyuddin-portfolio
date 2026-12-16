"""What the golden record looks like in HubSpot: properties and links, built
from golden.duckdb with no network calls, so it can be tested and dry-run.

Companies and contacts are keyed by golden_id, a custom unique property, so a
re-run updates the same records instead of adding new ones.
"""

from __future__ import annotations

# Custom properties this sync creates. Everything else is a HubSpot default property.
CUSTOM_PROPERTIES = {
    "companies": [
        {"name": "golden_id", "label": "Golden ID", "type": "string", "fieldType": "text", "hasUniqueValue": True},
        {"name": "golden_registration_no", "label": "Registration number (golden)", "type": "string", "fieldType": "text"},
        {"name": "golden_key_account", "label": "Key account (golden)", "type": "bool", "fieldType": "booleancheckbox"},
    ],
    "contacts": [
        {"name": "golden_id", "label": "Golden ID", "type": "string", "fieldType": "text", "hasUniqueValue": True},
        {"name": "golden_email_consent", "label": "Email consent (golden)", "type": "bool", "fieldType": "booleancheckbox"},
        {"name": "golden_household_id", "label": "Household (golden)", "type": "string", "fieldType": "text"},
    ],
}
BOOL_OPTIONS = [{"label": "Yes", "value": "true", "displayOrder": 0},
                {"label": "No", "value": "false", "displayOrder": 1}]

# Values HubSpot stores in a normalised form, compared the same way.
LOWER = {"email", "domain"}


def text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value).strip()


def same(prop: str, current, desired) -> bool:
    a, b = text(current), text(desired)
    return a.lower() == b.lower() if prop in LOWER else a == b


def companies(con) -> list[dict]:
    rows = con.sql("""select golden_id, legal_name, website_domain, phone, registration_no, is_key_account
        from golden_customer where party_type = 'organization' order by golden_id""").fetchall()
    return [{"golden_id": gid, "name": name, "domain": domain, "phone": phone,
             "golden_registration_no": reg, "golden_key_account": text(bool(key))}
            for gid, name, domain, phone, reg, key in rows]


def contacts(con) -> tuple[list[dict], list[dict]]:
    """Contacts, and the golden people whose email another golden person already has.

    HubSpot allows one contact per email. When matching left two golden people
    with one address, the one with more source records keeps it.
    """
    rows = con.sql("""select golden_id, full_name, email, mobile, job_title, email_consent, household_id,
               row_number() over (partition by email order by source_records desc, golden_id) as email_rank
        from golden_customer where party_type = 'person' order by golden_id""").fetchall()
    out, dropped = [], []
    for gid, name, email, mobile, title, consent, household, email_rank in rows:
        if email and email_rank > 1:
            dropped.append({"golden_id": gid, "reason": "email held by another golden person"})
            email = None
        # Malaysian names don't split into first and last name, so the whole name goes in firstname.
        out.append({"golden_id": gid, "firstname": name, "email": email, "mobilephone": mobile,
                    "jobtitle": title, "golden_email_consent": text(consent) if consent is not None else None,
                    "golden_household_id": household})
    return out, dropped


def employer_links(con) -> list[tuple[str, str]]:
    """(person golden_id, company golden_id)."""
    return con.sql("""select golden_id, employer_id from golden_customer
        where party_type = 'person' and employer_id is not null order by 1""").fetchall()


def parent_links(con) -> list[tuple[str, str]]:
    """(company golden_id, its ultimate parent's golden_id). HubSpot holds one
    parent per company, so each group is flattened under its top company."""
    return con.sql("""select golden_id, ultimate_parent_id from golden_customer
        where party_type = 'organization' and ultimate_parent_id is not null
          and ultimate_parent_id <> golden_id order by 1""").fetchall()
