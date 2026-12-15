{#
  Cleaning rules, one macro each, shared by every staging model so the three
  systems are standardised the same way. All return an expression.
#}

{# Trim, collapse inner spaces, empty -> null. #}
{% macro squish(col) -%}
nullif(trim(regexp_replace({{ col }}, '\s+', ' ', 'g')), '')
{%- endmacro %}

{# 'ACME LOGISTICS (SHAH ALAM)' -> 'Acme Logistics (Shah Alam)'. DuckDB has no initcap. #}
{% macro title_case(col) -%}
array_to_string(list_transform(
    list_filter(string_split(lower({{ squish(col) }}), ' '), lambda w: w <> ''),
    lambda w: case when left(w, 1) = '('
                   then '(' || upper(substr(w, 2, 1)) || substr(w, 3)
                   else upper(left(w, 1)) || substr(w, 2) end
), ' ')
{%- endmacro %}

{# Malay and Indian name links stay lower case: 'Hafiz bin Ahmad', 'Suresh a/l Ramasamy'. #}
{% macro person_name_case(col) -%}
trim(replace(replace(replace(replace(replace(' ' || {{ title_case(col) }} || ' ',
    ' Bin ', ' bin '), ' Binti ', ' binti '), ' Bt ', ' bt '), ' A/l ', ' a/l '), ' A/p ', ' a/p '))
{%- endmacro %}

{# --- email ---------------------------------------------------------------- #}
{% macro email_is_valid(col) -%}
coalesce(regexp_matches(lower({{ squish(col) }}),
    '^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$'), false)
{%- endmacro %}

{# Lower-cased email, or null when it is not a valid address. #}
{% macro clean_email(col) -%}
case when {{ email_is_valid(col) }} then lower({{ squish(col) }}) end
{%- endmacro %}

{% macro is_personal_domain(domain) -%}
({{ domain }} in ('gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'live.com', 'ymail.com'))
{%- endmacro %}

{# --- phone ---------------------------------------------------------------- #}
{# Any Malaysian way of writing a number -> E.164 (+60...), or null if it isn't one.
   Landlines in the Klang Valley: +603 + 8 digits. Mobiles: +601X + 7 digits, +6011 + 8. #}
{% macro phone_e164(col) -%}
case when regexp_matches(coalesce({{ col }}, ''), '[A-Za-z]') then null else
    nullif(regexp_extract(
        case
            when regexp_replace({{ col }}, '[^0-9]', '', 'g') like '60%'
                then '+' || regexp_replace({{ col }}, '[^0-9]', '', 'g')
            when regexp_replace({{ col }}, '[^0-9]', '', 'g') like '0%'
                then '+6' || regexp_replace({{ col }}, '[^0-9]', '', 'g')
        end,
        '^\+60(3\d{8}|1[02-9]\d{7}|11\d{8})$', 0), '')
end
{%- endmacro %}

{# --- address ------------------------------------------------------------- #}
{% macro clean_postcode(col) -%}
case when regexp_matches(trim(coalesce({{ col }}, '')), '^\d{5}$') then trim({{ col }}) end
{%- endmacro %}

{# The state as written, else worked out from the postcode. #}
{% macro clean_state(state_col, postcode_col) -%}
coalesce(
    case
        when upper(trim({{ state_col }})) in ('SELANGOR', 'SEL', '10') then 'Selangor'
        when upper(trim({{ state_col }})) in ('WP KUALA LUMPUR', 'W.P. KUALA LUMPUR', 'KUALA LUMPUR', 'KL', '14')
            then 'WP Kuala Lumpur'
    end,
    case
        when try_cast({{ postcode_col }} as integer) between 50000 and 60999 then 'WP Kuala Lumpur'
        when try_cast({{ postcode_col }} as integer) between 40000 and 48999
          or try_cast({{ postcode_col }} as integer) between 63000 and 68999 then 'Selangor'
    end
)
{%- endmacro %}

{# Upper case, 'Jln' -> 'JALAN', no punctuation, no 'No.' prefix, 'Lot5' -> 'LOT 5':
   a key for matching. #}
{% macro address_key(col) -%}
nullif(trim(regexp_replace(regexp_replace(regexp_replace(regexp_replace(regexp_replace(regexp_replace(
    upper(coalesce({{ col }}, '')),
    '^ACCOUNTS DEPT,\s*', ''),
    '\bJLN\b', 'JALAN', 'g'),
    '[.,]', ' ', 'g'),
    '^\s*NO\s*(\d)', '\1'),
    '^\s*LOT\s*(\d)', 'LOT \1'),
    '\s+', ' ', 'g')), '')
{%- endmacro %}

{# --- companies ------------------------------------------------------------ #}
{# Upper case, no dots, no '(M)': 'Acme (M) Sdn. Bhd.' -> 'ACME SDN BHD'. #}
{% macro org_name_upper(col) -%}
{{ squish("regexp_replace(replace(upper(" ~ col ~ "), '.', ''), '\\s*\\(M\\)\\s*', ' ', 'g')") }}
{%- endmacro %}

{% macro org_suffix(upper_name) -%}
case
    when regexp_matches({{ upper_name }}, '\s(SDN BHD|SENDIRIAN BERHAD|S/B|SB)$') then 'SDN BHD'
    when regexp_matches({{ upper_name }}, '\s(BHD|BERHAD)$') then 'BHD'
end
{%- endmacro %}

{% macro org_core(upper_name) -%}
nullif(trim(regexp_replace({{ upper_name }}, '\s+(SDN BHD|SENDIRIAN BERHAD|S/B|SB|BHD|BERHAD)$', '')), '')
{%- endmacro %}

{# 2019+ SSM numbers are 12 digits; older ones look like 1234567-K. #}
{% macro reg_no(col) -%}
case
    when regexp_matches(upper(replace(coalesce({{ col }}, ''), ' ', '')), '^\d{12}$')
        then replace({{ col }}, ' ', '')
    when regexp_matches(upper(replace(coalesce({{ col }}, ''), ' ', '')), '^\d{5,7}-?[A-Z]$')
        then regexp_replace(upper(replace({{ col }}, ' ', '')), '^(\d+)-?([A-Z])$', '\1-\2')
end
{%- endmacro %}

{% macro reg_no_format(col) -%}
case
    when regexp_matches(upper(replace(coalesce({{ col }}, ''), ' ', '')), '^\d{12}$') then 'new'
    when regexp_matches(upper(replace(coalesce({{ col }}, ''), ' ', '')), '^\d{5,7}-?[A-Z]$') then 'old'
end
{%- endmacro %}

{% macro website_domain(col) -%}
nullif(regexp_replace(regexp_replace(lower(trim(coalesce({{ col }}, ''))),
    '^(https?://)?(www\.)?', ''), '/.*$', ''), '')
{%- endmacro %}

{# --- people's names ------------------------------------------------------ #}
{# A matching key for the given name: 'Mohd Hafiz' and 'Muhammad Hafiz' both
   become 'MUHAMMAD HAFIZ'; 'Noor'/'Nurul' -> 'NUR'; 'St.' -> 'SITI'; 'Abd' -> 'ABDUL'. #}
{% macro given_name_key(col) -%}
regexp_replace(regexp_replace(regexp_replace(regexp_replace(
    {{ squish("replace(upper(" ~ col ~ "), '.', ' ')") }},
    '^(MOHD|MUHD|MOHAMAD|MOHAMMAD|MUHAMAD|M)( |$)', 'MUHAMMAD\2'),
    '^(NOR|NOOR|NURUL)( |$)', 'NUR\2'),
    '^(ST)( |$)', 'SITI\2'),
    '^(ABD|AB)( |$)', 'ABDUL\2')
{%- endmacro %}

{# The link word at the start of a last name: bin, binti, a/l, a/p. #}
{% macro name_link(col) -%}
lower(nullif(regexp_extract(upper(trim(coalesce({{ col }}, ''))), '^(BIN|BINTI|BT|A/L|A/P)\s', 1), ''))
{%- endmacro %}

{# Last name without the link word: 'bin Ahmad' -> 'Ahmad'. #}
{% macro strip_name_link(col) -%}
nullif(trim(regexp_replace(trim(coalesce({{ col }}, '')), '(?i)^(bin|binti|bt|a/l|a/p)\s+', '')), '')
{%- endmacro %}
