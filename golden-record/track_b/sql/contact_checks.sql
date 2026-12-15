-- Email and phone checks, run once at load time on raw values held in the
-- temporary table raw_contact (record_id, email, phone, mobile). The raw values
-- never reach a stored table. Same patterns as the track A SHACL shapes.

insert into customer.contact_check (record_id, check_name)
select distinct record_id, 'invalid_email'
from raw_contact
where coalesce(email, '') <> ''
  and email !~ '^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$'
union
select distinct r.record_id, 'bad_phone'
from raw_contact r
cross join lateral (values (r.phone), (r.mobile)) as v (number)
where coalesce(v.number, '') <> ''
  -- a Klang Valley landline (03 + 8 digits) or a Malaysian mobile, with or without +60
  and v.number !~ '^(\+?60|0)[ -]?(3[ -]?\d{4}[ -]?\d{4}|1[02-9][ -]?\d{3}[ -]?\d{4}|11[ -]?\d{4}[ -]?\d{4})$';
