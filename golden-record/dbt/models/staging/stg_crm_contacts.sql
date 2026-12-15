-- CRM contacts (Salesforce-style) -> person rows, linked to a CRM account.
with src as (
    select * from {{ source('raw', 'crm_contacts') }}
)

select
    'crm'                                    as source_system,
    'crm_contacts'                           as source_table,
    Id                                       as source_row_id,
    'person'                                 as party_type,

    {{ squish("concat_ws(' ', FirstName, LastName)") }} as name_raw,
    {{ person_name_case('FirstName') }}      as first_name,
    {{ person_name_case(strip_name_link('LastName')) }} as last_name,
    {{ name_link('LastName') }}              as name_link,
    {{ given_name_key('FirstName') }}        as given_name_key,
    upper({{ strip_name_link('LastName') }}) as family_name_key,

    {{ squish('AccountId') }}                as employer_source_row_id,
    {{ title_case('Title') }}                as job_title,

    {{ squish('Email') }}                    as email_raw,
    {{ clean_email('Email') }}               as email,

    {{ squish('Phone') }}                    as phone_raw,
    {{ phone_e164('Phone') }}                as phone_e164,
    {{ squish('MobilePhone') }}              as mobile_raw,
    {{ phone_e164('MobilePhone') }}          as mobile_e164,

    'business'                               as address_kind,
    {{ squish('MailingStreet') }}            as address_line_raw,
    {{ address_key('MailingStreet') }}       as address_key,
    {{ title_case('MailingCity') }}          as city,
    {{ clean_postcode('MailingPostalCode') }} as postcode,
    {{ clean_state('MailingState', 'MailingPostalCode') }} as state,

    case lower(HasOptedOutOfEmail) when 'true' then false when 'false' then true end as email_consent,
    {{ squish('OwnerName') }}                as owner_name,
    try_cast(CreatedDate as date)            as created_at,
    try_cast(LastModifiedDate as date)       as updated_at
from src
