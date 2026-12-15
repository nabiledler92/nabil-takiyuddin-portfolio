-- Every organization keeps a company name and every person a name to match on.
select party_id, party_type, name_raw
from {{ ref('stg_party') }}
where (party_type = 'organization' and org_name_core is null)
   or (party_type = 'person' and (given_name_key is null or display_name is null or display_name = ''))
