-- Hand-written views for track B: the parent, household, key-account and
-- rule-break logic that Auto Ontology does not derive by itself. They are the
-- track B counterpart of rules.ttl and shapes.ttl, and count as manual work in
-- the scorecard. Auto Ontology sees them as tables, so its chat can use them.

-- One golden customer per Splink cluster.
create view customer.golden_customer as
with names as (
    select customer_id, company_name, count(*) as n
    from customer.source_record
    where company_name is not null
    group by 1, 2
), best_name as (
    -- the most common spelling, then the longest
    select distinct on (customer_id) customer_id, company_name
    from names
    order by customer_id, n desc, length(company_name) desc, company_name
)
select r.customer_id,
       min(r.party_type)                                   as customer_type,
       b.company_name                                      as name,
       count(*)                                            as record_count,
       bool_or(r.source_system = 'crm')                    as in_crm,
       bool_or(r.source_system = 'erp')                    as in_erp,
       bool_or(r.source_system = 'marketing')              as in_marketing,
       count(*) filter (where r.source_system = 'marketing') as marketing_record_count,
       bool_or(r.email_consent = false)                    as any_email_opt_out,
       bool_or(r.opened_last_campaign)                     as opened_last_campaign
from customer.source_record r
left join best_name b using (customer_id)
group by r.customer_id, b.company_name;

-- Company -> its direct parent company, lifted from CRM account parent links.
-- A record pointing at itself is a rule break (see record_rule_break), not a parent.
create view customer.company_parent as
select distinct c.customer_id as company_id, p.customer_id as parent_company_id
from customer.source_record c
join customer.source_record p on p.record_id = 'crm_accounts:' || c.crm_parent_row_id
where c.source_table = 'crm_accounts'
  and c.customer_id <> p.customer_id;

-- Company -> its ultimate parent: walk up the parent links to a company with
-- no parent. A company with no parent is its own ultimate parent.
create view customer.company_ultimate_parent as
with recursive walk (company_id, ancestor_id, path) as (
    select customer_id, customer_id, array[customer_id]
    from customer.golden_customer
    where customer_type = 'organization'
    union all
    select w.company_id, p.parent_company_id, w.path || p.parent_company_id
    from walk w
    join customer.company_parent p on p.company_id = w.ancestor_id
    where not p.parent_company_id = any (w.path)          -- stop at loops
)
select distinct w.company_id, w.ancestor_id as ultimate_parent_id
from walk w
where not exists (select 1 from customer.company_parent p where p.company_id = w.ancestor_id);

-- Top companies with 3 or more companies below them.
create view customer.key_account as
select ultimate_parent_id as company_id, count(distinct company_id) as companies_below
from customer.company_ultimate_parent
where company_id <> ultimate_parent_id
group by 1
having count(distinct company_id) >= 3;

-- Person -> the company they work for: the CRM contact's account, or for
-- marketing records the typed company name when it matches exactly one company.
create view customer.person_employer as
select distinct c.customer_id as person_id, a.customer_id as company_id, 'crm_account' as link_source
from customer.source_record c
join customer.source_record a on a.record_id = 'crm_accounts:' || c.crm_account_row_id
where c.source_table = 'crm_contacts'
union
select distinct m.customer_id, n.customer_id, 'marketing_company_name'
from customer.source_record m
join (
    select company_name_core, min(customer_id) as customer_id
    from customer.source_record
    where party_type = 'organization' and company_name_core is not null
    group by 1
    having count(distinct customer_id) = 1
) n on n.company_name_core = m.employer_name_core
where m.source_table = 'mkt_contacts';

-- Each person's home: the address on their most recent record, so an address
-- from before a move does not put them in their old household.
create view customer.person_home as
select distinct on (customer_id) customer_id as person_id, address_id, postcode, state
from customer.source_record
where party_type = 'person' and address_kind = 'home' and address_id is not null
order by customer_id, created_at desc nulls last, updated_at desc nulls last, record_id desc;

-- Pairs of people who live at the same address.
create view customer.household_pair as
select a.person_id as person_a_id, b.person_id as person_b_id, a.address_id
from customer.person_home a
join customer.person_home b on b.address_id = a.address_id and a.person_id < b.person_id;

-- Households of 2 or more people.
create view customer.household as
select address_id, count(*) as member_count
from customer.person_home
group by 1
having count(*) >= 2;

-- Source records that break a data rule.
create view customer.record_rule_break as
select record_id, check_name from customer.contact_check
union all
select c.record_id, 'contact_without_company'
from customer.source_record c
where c.source_table = 'crm_contacts'
  and not exists (select 1 from customer.source_record a
                  where a.record_id = 'crm_accounts:' || c.crm_account_row_id)
union all
select record_id, 'self_parent'
from customer.source_record
where source_table = 'crm_accounts' and crm_parent_row_id = source_row_id;
