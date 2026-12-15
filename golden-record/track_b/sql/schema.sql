-- Track B source tables: what NVIDIA Auto Ontology reads.
-- The same staged rows and Splink clusters track A uses, minus personal
-- details: no person names, emails, phones or street addresses. Sampled values
-- go to NVIDIA-hosted models, so they stay out even though the data is synthetic.
-- An address is kept as an opaque id (a hash of postcode + normalised street),
-- which is enough to find people who share a home.

drop schema if exists customer cascade;
create schema customer;

-- One row per record in a source system (CRM account, CRM contact, ERP
-- customer, marketing contact). customer_id is the Splink cluster: records
-- with the same customer_id are the same real person or company.
create table customer.source_record (
    record_id               text primary key,   -- <source_table>:<source_row_id>
    source_system           text not null,      -- crm | erp | marketing
    source_table            text not null,      -- crm_accounts | crm_contacts | erp_customers | mkt_contacts
    source_row_id           text not null,
    party_type              text not null,      -- organization | person
    customer_id             text not null,
    company_name            text,
    company_name_core       text,
    company_suffix          text,
    registration_no         text,
    website_domain          text,
    industry                text,
    crm_parent_row_id       text,
    crm_account_row_id      text,
    erp_account_group       text,
    erp_sold_to_row_id      text,
    employer_name_core      text,
    job_title               text,
    address_kind            text,
    address_id              text,
    city                    text,
    postcode                text,
    state                   text,
    email_consent           boolean,
    opened_last_campaign    boolean,
    last_form               text,
    created_at              date,
    updated_at              date
);

-- Results of the email and phone checks (track_b/sql/contact_checks.sql),
-- run on the raw values at load time. Only the result is kept.
create table customer.contact_check (
    record_id   text not null references customer.source_record (record_id),
    check_name  text not null,               -- invalid_email | bad_phone
    primary key (record_id, check_name)
);
