-- CRM accounts (Salesforce-style) -> organization rows.
with src as (
    select * from {{ source('raw', 'crm_accounts') }}
),

named as (
    select *, {{ org_name_upper('Name') }} as name_upper
    from src
)

select
    'crm'                                         as source_system,
    'crm_accounts'                                as source_table,
    Id                                            as source_row_id,
    'organization'                                as party_type,

    {{ squish('Name') }}                          as name_raw,
    {{ org_core('name_upper') }}                  as org_name_core,
    {{ org_suffix('name_upper') }}                as org_suffix,
    {{ squish('ParentId') }}                      as parent_source_row_id,
    {{ reg_no('Registration_Number__c') }}        as reg_no,
    {{ reg_no_format('Registration_Number__c') }} as reg_no_format,
    {{ website_domain('Website') }}               as website_domain,
    {{ squish('Industry') }}                      as industry,

    {{ squish('Phone') }}                         as phone_raw,
    {{ phone_e164('Phone') }}                     as phone_e164,

    'business'                                    as address_kind,
    {{ squish('BillingStreet') }}                 as address_line_raw,
    {{ address_key('BillingStreet') }}            as address_key,
    {{ title_case('BillingCity') }}               as city,
    {{ clean_postcode('BillingPostalCode') }}     as postcode,
    {{ clean_state('BillingState', 'BillingPostalCode') }} as state,

    {{ squish('OwnerName') }}                     as owner_name,
    try_cast(CreatedDate as date)                 as created_at,
    try_cast(LastModifiedDate as date)            as updated_at
from named
