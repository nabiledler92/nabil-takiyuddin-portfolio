-- One row per source row, people and organizations from all three systems,
-- in one shape. This is what matching (phase 3) reads.
with unioned as (
    select * from {{ ref('stg_crm_accounts') }}
    union all by name
    select * from {{ ref('stg_crm_contacts') }}
    union all by name
    select * from {{ ref('stg_erp_customers') }}
    union all by name
    select * from {{ ref('stg_mkt_contacts') }}
)

select
    source_table || ':' || source_row_id              as party_id,
    source_system,
    source_table,
    source_row_id,
    party_type,

    -- names
    name_raw,
    case when party_type = 'organization'
         then trim({{ title_case('org_name_core') }} || ' '
                   || coalesce(case org_suffix when 'SDN BHD' then 'Sdn Bhd' when 'BHD' then 'Bhd' end, ''))
         else trim(concat_ws(' ', first_name, name_link, last_name))
    end                                                 as display_name,
    org_name_core,
    org_suffix,
    trim(org_name_core || ' ' || coalesce(org_suffix, '')) as org_name_key,
    first_name,
    last_name,
    name_link,
    given_name_key,
    family_name_key,
    coalesce(name_was_split, false)                     as name_was_split,

    -- organization links and ids
    parent_source_row_id,
    erp_account_group,
    erp_sold_to_row_id,
    group_key,
    reg_no,
    reg_no_format,
    website_domain,
    industry,

    -- person links
    employer_source_row_id,
    employer_name_raw,
    employer_name_core,
    job_title,

    -- contact details
    email_raw,
    email,
    split_part(email, '@', 2)                           as email_domain,
    {{ is_personal_domain("split_part(email, '@', 2)") }} as email_is_personal,
    phone_raw,
    phone_e164,
    mobile_raw,
    mobile_e164,

    -- address
    address_kind,
    address_line_raw,
    address_key,
    city,
    postcode,
    state,

    -- consent and activity
    email_consent,
    opened_last_campaign,
    last_form,
    owner_name,
    created_at,
    updated_at,

    -- data quality flags: a value was there but could not be cleaned
    (email_raw is not null and email is null)           as has_invalid_email,
    (phone_raw is not null and phone_e164 is null)
      or (mobile_raw is not null and mobile_e164 is null) as has_invalid_phone
from unioned
