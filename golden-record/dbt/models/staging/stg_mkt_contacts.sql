-- Marketing contacts (HubSpot-style) -> person rows. The company is free
-- text, and the address is the person's home from a form fill.
with src as (
    select * from {{ source('raw', 'mkt_contacts') }}
),

-- When the whole name was typed into 'firstname', take the last word as the
-- last name. Right for most names here; matching also uses the full name.
names as (
    select
        *,
        {{ squish('lastname') }} is null and {{ squish('firstname') }} like '% %' as name_was_split,
        case when {{ squish('lastname') }} is null and {{ squish('firstname') }} like '% %'
             then regexp_replace({{ squish('firstname') }}, '\s+\S+$', '')
             else firstname end as first_part,
        case when {{ squish('lastname') }} is null and {{ squish('firstname') }} like '% %'
             then regexp_extract({{ squish('firstname') }}, '(\S+)$', 1)
             else lastname end as last_part
    from src
)

select
    'marketing'                              as source_system,
    'mkt_contacts'                           as source_table,
    hs_object_id                             as source_row_id,
    'person'                                 as party_type,

    {{ squish("concat_ws(' ', firstname, lastname)") }} as name_raw,
    {{ person_name_case('first_part') }}     as first_name,
    {{ person_name_case(strip_name_link('last_part')) }} as last_name,
    {{ name_link('last_part') }}             as name_link,
    {{ given_name_key('first_part') }}       as given_name_key,
    upper({{ strip_name_link('last_part') }}) as family_name_key,
    name_was_split,

    {{ squish('company') }}                  as employer_name_raw,
    {{ org_core(org_name_upper('company')) }} as employer_name_core,
    {{ title_case('jobtitle') }}             as job_title,

    {{ squish('email') }}                    as email_raw,
    {{ clean_email('email') }}               as email,
    {{ squish('phone') }}                    as mobile_raw,
    {{ phone_e164('phone') }}                as mobile_e164,

    'home'                                   as address_kind,
    {{ squish('address') }}                  as address_line_raw,
    {{ address_key('address') }}             as address_key,
    {{ title_case('city') }}                 as city,
    {{ clean_postcode('zip') }}              as postcode,
    {{ clean_state('state', 'zip') }}        as state,

    case lower(marketing_consent) when 'yes' then true when 'no' then false end as email_consent,
    lower(opened_last_campaign) = 'true'     as opened_last_campaign,
    {{ squish('recent_conversion_event_name') }} as last_form,
    try_cast(createdate as date)             as created_at,
    try_cast(lastmodifieddate as date)       as updated_at
from names
