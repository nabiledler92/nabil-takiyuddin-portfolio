-- ERP customers (SAP-style) -> organization rows. A bill-to row points at
-- its sold-to row: same customer, another billing address.
with src as (
    select * from {{ source('raw', 'erp_customers') }}
),

named as (
    select
        *,
        {{ squish("concat_ws(' ', NAME1, NAME2)") }} as name_joined,
        {{ org_name_upper("concat_ws(' ', NAME1, NAME2)") }} as name_upper
    from src
)

select
    'erp'                               as source_system,
    'erp_customers'                     as source_table,
    KUNNR                               as source_row_id,
    'organization'                      as party_type,

    name_joined                         as name_raw,
    {{ org_core('name_upper') }}        as org_name_core,
    {{ org_suffix('name_upper') }}      as org_suffix,
    case KTOKD when 'SOLD' then 'sold_to' when 'BILL' then 'bill_to' end as erp_account_group,
    {{ squish('SOLD_TO_KUNNR') }}       as erp_sold_to_row_id,
    {{ squish('KONZS') }}               as group_key,
    {{ reg_no('STCD1') }}               as reg_no,
    {{ reg_no_format('STCD1') }}        as reg_no_format,

    {{ squish('SMTP_ADDR') }}           as email_raw,
    {{ clean_email('SMTP_ADDR') }}      as email,
    {{ squish('TELF1') }}               as phone_raw,
    {{ phone_e164('TELF1') }}           as phone_e164,

    case KTOKD when 'BILL' then 'billing' else 'business' end as address_kind,
    {{ squish('STRAS') }}               as address_line_raw,
    {{ address_key('STRAS') }}          as address_key,
    {{ title_case('ORT01') }}           as city,
    {{ clean_postcode('PSTLZ') }}       as postcode,
    {{ clean_state('REGIO', 'PSTLZ') }} as state,

    try_strptime(ERDAT, '%Y%m%d')::date as created_at,
    null::date                          as updated_at
from named
