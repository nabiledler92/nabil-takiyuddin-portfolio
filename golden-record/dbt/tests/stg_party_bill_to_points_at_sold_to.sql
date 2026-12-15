-- Each ERP bill-to row must point at an existing sold-to row.
select b.party_id, b.erp_sold_to_row_id
from {{ ref('stg_party') }} as b
left join {{ ref('stg_party') }} as s
  on s.source_table = 'erp_customers'
 and s.source_row_id = b.erp_sold_to_row_id
 and s.erp_account_group = 'sold_to'
where b.erp_account_group = 'bill_to'
  and s.party_id is null
