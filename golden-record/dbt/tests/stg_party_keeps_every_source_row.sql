-- Staging must not drop or duplicate rows: one stg_party row per raw row.
with expected as (
    select
        (select count(*) from {{ source('raw', 'crm_accounts') }})
      + (select count(*) from {{ source('raw', 'crm_contacts') }})
      + (select count(*) from {{ source('raw', 'erp_customers') }})
      + (select count(*) from {{ source('raw', 'mkt_contacts') }}) as n
)
select expected.n as expected_rows, actual.n as actual_rows
from expected, (select count(*) as n from {{ ref('stg_party') }}) as actual
where expected.n <> actual.n
