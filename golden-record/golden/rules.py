"""Survivorship rules: which source record's value wins each golden field.

Every field has candidates (one per source record in the Splink cluster that
holds a value) and rule sets that order them; the first candidate wins.
  naive        the first record by id: what you get with no rules (the baseline)
  planned      the rules in the project plan, as written before any scoring
  alternative  one other rule, only for fields where a known pattern in the
               sources could defeat the planned one
CHOSEN says which rule set the golden record uses for each field. It was set
after scoring both against the truth set (README, phase 8), which a real
project would do on a sample its data stewards had checked.
"""

from __future__ import annotations

# Record date: CRM and marketing rows have a last-modified date; ERP rows only a created date.
RECENT = "as_of desc nulls last, party_id"
# An arbitrary record. Not plain party_id order: 'crm_' sorts first, which would make it "CRM wins".
NAIVE = "hash(party_id), party_id"


def prefer(*tables: str) -> str:
    whens = " ".join(f"when '{t}' then {i}" for i, t in enumerate(tables))
    return f"case source_table {whens} else {len(tables)} end"


ORG = ("crm_accounts", "erp_customers")
PERSON = ("crm_contacts", "mkt_contacts")

# field -> spec. value: the SQL for the value; norm: what counts as "the same
# value" when looking for conflicts (default: the value itself).
FIELDS: dict[str, dict] = {
    # --- organizations -----------------------------------------------------------
    "legal_name": {
        "party_type": "organization", "sources": ORG, "value": "display_name", "norm": "org_name_core",
        "planned": ("ERP wins, then the most recent", f"{prefer('erp_customers', 'crm_accounts')}, {RECENT}"),
        "alternative": ("The most recent record wins", RECENT),
    },
    "registration_no": {
        "party_type": "organization", "sources": ORG, "value": "reg_no",
        "planned": ("ERP wins, then the most recent", f"{prefer('erp_customers', 'crm_accounts')}, {RECENT}"),
        "alternative": ("A 12-digit (post-2019) number wins, then ERP, then the most recent",
                        f"case when reg_no_format = 'new' then 0 else 1 end, "
                        f"{prefer('erp_customers', 'crm_accounts')}, {RECENT}"),
    },
    "phone": {
        "party_type": "organization", "sources": ORG, "value": "phone_e164",
        "planned": ("The most recent record wins", RECENT),
    },
    "website_domain": {
        "party_type": "organization", "sources": ORG, "value": "website_domain",
        "planned": ("The most recent record wins", RECENT),
    },
    "industry": {
        "party_type": "organization", "sources": ORG, "value": "industry",
        "planned": ("ERP wins, then the most recent", f"{prefer('erp_customers', 'crm_accounts')}, {RECENT}"),
    },
    "account_owner": {
        "party_type": "organization", "sources": ("crm_accounts",), "value": "owner_name",
        "planned": ("CRM wins (the most recent CRM record)", RECENT),
    },
    # --- people ------------------------------------------------------------------
    "full_name": {
        "party_type": "person", "sources": PERSON, "value": "display_name", "norm": "lower(display_name)",
        "planned": ("CRM wins, then the most recent", f"{prefer('crm_contacts', 'mkt_contacts')}, {RECENT}"),
    },
    "email": {
        "party_type": "person", "sources": PERSON, "value": "email",
        "planned": ("The most recent marketing or CRM value wins", RECENT),
        # marketing addresses are typed by the person into a form, so they carry typos
        "alternative": ("CRM wins, then the most recent", f"{prefer('crm_contacts', 'mkt_contacts')}, {RECENT}"),
    },
    "mobile": {
        "party_type": "person", "sources": PERSON, "value": "mobile_e164",
        "planned": ("The most recent marketing or CRM value wins", RECENT),
    },
    "email_consent": {
        "party_type": "person", "sources": PERSON, "value": "email_consent",
        "planned": ("The strictest value wins: any opt-out means no", f"value asc, {RECENT}"),
    },
    "job_title": {
        "party_type": "person", "sources": PERSON, "value": "job_title",
        "planned": ("CRM wins, then the most recent", f"{prefer('crm_contacts', 'mkt_contacts')}, {RECENT}"),
        "alternative": ("The most recent record wins", RECENT),
    },
    "contact_owner": {
        "party_type": "person", "sources": ("crm_contacts",), "value": "owner_name",
        "planned": ("CRM wins (the most recent CRM record)", RECENT),
    },
}

# Set from the phase 8 scores (README, phase 8): the alternative scored higher
# on all four fields that have one.
CHOSEN: dict[str, str] = {field: "planned" for field in FIELDS} | {
    "legal_name": "alternative",       # the ERP keeps the old name after a rename
    "registration_no": "alternative",  # the ERP keeps pre-2019 numbers
    "email": "alternative",            # marketing emails are typed into forms, with typos
    "job_title": "alternative",        # a CRM title goes stale after a promotion
}


def rule(field: str, ruleset: str) -> tuple[str, str]:
    """(rule text, ORDER BY) for a field under a rule set; falls back to planned."""
    spec = FIELDS[field]
    if ruleset == "naive":
        return "The first record by id wins (no rules)", NAIVE
    return spec.get(ruleset) or spec["planned"]


def lineage_sql(ruleset: str | dict[str, str]) -> str:
    """One row per (golden party, field): the winning value and where it came from.

    ruleset: a rule set name for every field, or a field -> rule set mapping.
    """
    parts = []
    for field, spec in FIELDS.items():
        which = ruleset if isinstance(ruleset, str) else ruleset[field]
        text, order = rule(field, which)
        tables = ", ".join(f"'{t}'" for t in spec["sources"])
        parts.append(f"""
        select '{field}' as field, cluster_id, party_id, source_table, value::varchar as value,
               norm, as_of, '{which}' as ruleset, '{text.replace("'", "''")}' as rule,
               row_number() over (partition by cluster_id order by {order}) as rank,
               count(*) over (partition by cluster_id) as candidates
        from (
            select c.cluster_id, s.party_id, s.source_table, s.reg_no_format,
                   {spec['value']} as value, ({spec.get('norm', spec['value'])})::varchar as norm,
                   coalesce(s.updated_at, s.created_at) as as_of
            from stg_party s join match_clusters c using (party_id)
            where s.party_type = '{spec['party_type']}' and s.source_table in ({tables})
              and {spec['value']} is not null
        )""")
    body = "\nunion all\n".join(parts)
    # distinct values per field, for the conflict flag (a grouped count, not a window)
    return f"""
    with ranked as ({body}),
    spread as (select field, cluster_id, count(distinct norm) as distinct_values from ranked group by 1, 2)
    select r.cluster_id as golden_id, r.field, r.value, r.norm as value_key, r.source_table,
           split_part(r.party_id, ':', 2) as source_row_id, r.as_of as source_date, r.ruleset, r.rule,
           r.candidates, s.distinct_values, s.distinct_values > 1 as conflict
    from ranked r join spread s using (field, cluster_id)
    where r.rank = 1"""
