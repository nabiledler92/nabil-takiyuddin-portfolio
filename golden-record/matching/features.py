"""Matching inputs, built from stg_party.

Two tables, one per kind of party, with only the columns the models compare.
Nothing here reads the truth set.
"""

ORG_FEATURES = """
create or replace table org_features as
select
    party_id                                   as unique_id,
    source_system,
    source_table,
    source_row_id,
    display_name,
    org_name_core,
    split_part(org_name_core, ' ', 1)          as name_first_token,
    org_suffix,
    reg_no,
    reg_no_format,
    phone_e164,
    -- A bill-to address is the group's finance office, not the customer's own
    -- site, so it says nothing about which company this is.
    case when erp_account_group = 'bill_to' then null else address_key end as address_key,
    postcode,
    -- the company's own web domain: the website, or a non-personal email domain
    coalesce(website_domain, case when not email_is_personal then email_domain end) as org_domain,
    erp_account_group,
    erp_sold_to_row_id
from golden.main.stg_party
where party_type = 'organization'
"""

PERSON_FEATURES = """
create or replace table person_features as
with people as (
    select * from golden.main.stg_party where party_type = 'person'
),
crm_accounts as (
    select source_row_id, org_name_core
    from golden.main.stg_party
    where source_table = 'crm_accounts'
)
select
    p.party_id                                  as unique_id,
    p.source_system,
    p.source_table,
    p.source_row_id,
    p.display_name,
    p.given_name_key,
    p.family_name_key,
    -- given-name words only (the family name is compared on its own), minus
    -- very common first words that say little
    list_sort(list_distinct(list_filter(
        string_split(coalesce(p.given_name_key, ''), ' '),
        lambda t: t <> '' and t not in ('MUHAMMAD', 'NUR', 'SITI', 'ABDUL')
    )))                                         as given_tokens,
    -- A person has one work email. Two different work emails at one company
    -- point to two people; a work and a personal email point to nothing.
    case when not p.email_is_personal then p.email end as work_email,
    case when p.email_is_personal then p.email end     as personal_email,
    case when not p.email_is_personal then p.email_domain end as work_domain,
    p.mobile_e164,
    -- employer: the CRM account's name, or what was typed into a web form
    coalesce(a.org_name_core, p.employer_name_core) as employer_core,
    case when p.address_kind = 'home' then p.address_key end as home_address_key
from people as p
left join crm_accounts as a
  on p.source_table = 'crm_contacts' and a.source_row_id = p.employer_source_row_id
"""

# Pairs we know are the same customer without a model: an ERP bill-to record
# always belongs to its sold-to customer.
ORG_SURE_LINKS = """
select
    b.unique_id as unique_id_l,
    s.unique_id as unique_id_r,
    1.0         as match_probability
from org_features as b
join org_features as s
  on s.source_table = 'erp_customers'
 and s.source_row_id = b.erp_sold_to_row_id
where b.erp_account_group = 'bill_to'
"""

# Pairs we know are two different people, whatever the model scores: two work
# emails at the same company domain that differ by more than a typo. A person
# has one work address per company, so a clash suffix (hafiz2@) or another
# initial (hafizk@, nurhalizas@ vs nurhalizaz@) means a colleague.
# "A typo" = one swapped, dropped, doubled or changed letter, but not a change
# in digits, not only the last letter, and not one extra letter at the end.
_L = "split_part(work_email_l, '@', 1)"
_R = "split_part(work_email_r, '@', 1)"
_TYPO_APART = f"""(
    damerau_levenshtein({_L}, {_R}) = 1
    and regexp_replace({_L}, '[^0-9]', '', 'g') = regexp_replace({_R}, '[^0-9]', '', 'g')
    and substr({_L}, 1, length({_L}) - 1) <> substr({_R}, 1, length({_R}) - 1)
    and substr({_L}, 1, length({_L}) - 1) <> {_R}
    and substr({_R}, 1, length({_R}) - 1) <> {_L}
)"""
PERSON_CANNOT_LINK = f"""(
    work_email_l is not null and work_email_r is not null
    and work_email_l <> work_email_r
    and split_part(work_email_l, '@', 2) = split_part(work_email_r, '@', 2)
    and not {_TYPO_APART}
)"""
