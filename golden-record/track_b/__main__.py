"""Load track B into Postgres and copy its view results to golden.duckdb.

1. Create database golden_record if it is missing.
2. Load customer.source_record from stg_party + match_clusters, leaving out
   names, emails, phones and street addresses.
3. Run the email and phone checks on the raw values in a temporary table, and
   keep only the results (customer.contact_check).
4. Create the hand-written views (track_b/sql/views.sql).
5. Copy the view results to golden.duckdb as track_b_ultimate_parent,
   track_b_household_pairs, track_b_key_accounts and track_b_violations.
"""

from __future__ import annotations

import hashlib
import sys
from urllib.parse import urlsplit, urlunsplit

import duckdb
import psycopg

from generator import config as cfg

from . import SQL_DIR, dsn

COLUMNS = [
    "record_id", "source_system", "source_table", "source_row_id", "party_type", "customer_id",
    "company_name", "company_name_core", "company_suffix", "registration_no", "website_domain", "industry",
    "crm_parent_row_id", "crm_account_row_id", "erp_account_group", "erp_sold_to_row_id",
    "employer_name_core", "job_title", "address_kind", "address_id", "city", "postcode", "state",
    "email_consent", "opened_last_campaign", "last_form", "created_at", "updated_at",
]


def address_id(postcode: str | None, key: str | None) -> str | None:
    if not postcode or not key:
        return None
    return "addr_" + hashlib.sha256(f"{postcode}/{key}".encode()).hexdigest()[:12]


def ensure_database(url: str) -> None:
    parts = urlsplit(url)
    name = parts.path.lstrip("/")
    admin = urlunsplit(parts._replace(path="/postgres"))
    with psycopg.connect(admin, autocommit=True) as c:
        if not c.execute("select 1 from pg_database where datname = %s", (name,)).fetchone():
            c.execute(f'create database "{name}"')


def read_staged(con) -> tuple[list[tuple], list[tuple]]:
    rows = con.sql("""
        select s.party_id, s.source_system, s.source_table, s.source_row_id, s.party_type, c.cluster_id,
               case when s.party_type = 'organization' then s.display_name end,
               s.org_name_core, s.org_suffix, s.reg_no, s.website_domain, s.industry,
               s.parent_source_row_id,
               case when s.source_table = 'crm_contacts' then s.employer_source_row_id end,
               s.erp_account_group, s.erp_sold_to_row_id,
               s.employer_name_core, s.job_title, s.address_kind, s.postcode, s.address_key, s.city, s.state,
               s.email_consent, s.opened_last_campaign, s.last_form, s.created_at, s.updated_at,
               s.email_raw, s.phone_raw, s.mobile_raw
        from stg_party s join match_clusters c using (party_id)
        order by s.party_id""").fetchall()
    records, contacts = [], []
    for r in rows:
        records.append((*r[:19], address_id(r[19], r[20]), r[21], r[19], *r[22:28]))
        contacts.append((r[0], r[28], r[29], r[30]))
    return records, contacts


def load(url: str, records: list[tuple], contacts: list[tuple]) -> None:
    with psycopg.connect(url) as c:
        c.execute((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        with c.cursor().copy(f"copy customer.source_record ({', '.join(COLUMNS)}) from stdin") as cp:
            for r in records:
                cp.write_row(r)
        c.execute("create temporary table raw_contact (record_id text, email text, phone text, mobile text) "
                  "on commit drop")
        with c.cursor().copy("copy raw_contact from stdin") as cp:
            for r in contacts:
                cp.write_row(r)
        c.execute((SQL_DIR / "contact_checks.sql").read_text(encoding="utf-8"))
        c.execute((SQL_DIR / "views.sql").read_text(encoding="utf-8"))
        c.execute("analyze")


def export(url: str, con) -> dict[str, int]:
    queries = {
        "track_b_ultimate_parent": ("cluster_id varchar, ultimate_parent_cluster_id varchar",
                                    "select company_id, ultimate_parent_id from customer.company_ultimate_parent order by 1, 2"),
        "track_b_household_pairs": ("cluster_id_a varchar, cluster_id_b varchar",
                                    "select person_a_id, person_b_id from customer.household_pair order by 1, 2"),
        "track_b_key_accounts": ("cluster_id varchar",
                                 "select company_id from customer.key_account order by 1"),
        "track_b_violations": ("focus_kind varchar, focus_id varchar, check_name varchar, path varchar, "
                               "value varchar, message varchar",
                               "select 'record', record_id, check_name, null, null, null "
                               "from customer.record_rule_break order by 2, 3"),
    }
    sizes = {}
    with psycopg.connect(url) as c:
        for table, (columns, query) in queries.items():
            rows = c.execute(query).fetchall()
            con.execute(f"create or replace table {table} ({columns})")
            if rows:
                con.executemany(f"insert into {table} values ({', '.join('?' * len(rows[0]))})", rows)
            sizes[table] = len(rows)
    return sizes


def main() -> int:
    if not cfg.GOLDEN_DB.exists():
        print("golden.duckdb not found: run `make data stage match` first", file=sys.stderr)
        return 1
    url = dsn()
    ensure_database(url)
    con = duckdb.connect(str(cfg.GOLDEN_DB))
    records, contacts = read_staged(con)
    load(url, records, contacts)
    sizes = export(url, con)
    con.close()
    print(f"Loaded {len(records)} source records into Postgres (customer schema), no personal details")
    for table, n in sizes.items():
        print(f"  {table}: {n} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
