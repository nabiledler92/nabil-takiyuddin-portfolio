"""Step 2: copy the truth into three systems, each damaged its own way.

CRM (Salesforce-style): accounts + contacts, duplicate accounts from different
reps, nicknames, stale titles, missing parent links.
ERP (SAP-style): sold-to and bill-to customers, upper case, 'SDN. BHD.',
registration numbers present, emails mostly missing.
Marketing (HubSpot-style): contacts from form fills, personal emails, typos,
repeat registrations, free-text company, consent flags that disagree.

Every row also gets a truth link (row -> true id) that only evaluation reads.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, timedelta

from . import config as cfg
from . import corrupt as cx
from . import reference as ref
from .truth import Company, Person, TruthSet, go_by_name

CRM_ACCOUNT_COLUMNS = [
    "Id", "Name", "ParentId", "Website", "Phone", "BillingStreet", "BillingCity",
    "BillingPostalCode", "BillingState", "BillingCountry", "Industry",
    "Registration_Number__c", "OwnerName", "CreatedDate", "LastModifiedDate",
]
CRM_CONTACT_COLUMNS = [
    "Id", "AccountId", "FirstName", "LastName", "Email", "Phone", "MobilePhone", "Title",
    "MailingStreet", "MailingCity", "MailingPostalCode", "MailingState",
    "HasOptedOutOfEmail", "OwnerName", "CreatedDate", "LastModifiedDate",
]
ERP_CUSTOMER_COLUMNS = [
    "KUNNR", "KTOKD", "SOLD_TO_KUNNR", "NAME1", "NAME2", "STRAS", "ORT01", "PSTLZ",
    "REGIO", "LAND1", "TELF1", "SMTP_ADDR", "STCD1", "KONZS", "ERDAT",
]
MKT_CONTACT_COLUMNS = [
    "hs_object_id", "email", "firstname", "lastname", "phone", "company", "jobtitle",
    "address", "city", "zip", "state", "marketing_consent", "opened_last_campaign",
    "recent_conversion_event_name", "createdate", "lastmodifieddate",
]
TRUTH_LINK_COLUMNS = ["source_table", "source_row_id", "entity_type", "true_id"]
ISSUE_COLUMNS = ["source_table", "source_row_id", "field", "issue_type", "bad_value"]


@dataclass
class Exports:
    crm_accounts: list[dict] = field(default_factory=list)
    crm_contacts: list[dict] = field(default_factory=list)
    erp_customers: list[dict] = field(default_factory=list)
    mkt_contacts: list[dict] = field(default_factory=list)
    truth_links: list[dict] = field(default_factory=list)
    planted_issues: list[dict] = field(default_factory=list)

    def link(self, table: str, row_id: str, entity_type: str, true_id: str) -> None:
        self.truth_links.append({"source_table": table, "source_row_id": row_id,
                                 "entity_type": entity_type, "true_id": true_id})


class _Exporter:
    def __init__(self, truth: TruthSet, rng: random.Random):
        self.t = truth
        self.rng = rng
        self.out = Exports()
        self.crm_account_ids: dict[str, list[str]] = {}  # company_id -> [primary, duplicate?]
        self._hs_id = 51_000_000

    # --- helpers ---------------------------------------------------------------
    def date(self, start_year: int = 2019, end=None) -> str:
        start = cfg.REFERENCE_DATE.replace(year=start_year, month=1, day=1)
        end = end or cfg.REFERENCE_DATE
        return (start + timedelta(days=self.rng.randrange((end - start).days))).isoformat()

    def dates(self) -> tuple[str, str]:
        created = self.date()
        modified = self.date(int(created[:4]))
        return created, max(created, modified)

    def covered(self, rate: float) -> bool:
        return self.rng.random() < rate

    def renamed_ids(self) -> set[str]:
        """Renamed companies sit in both systems: CRM has the new name, ERP the old one."""
        return {c.company_id for c in self.t.companies if c.former_name}

    def acme(self, name: str) -> Company:
        return next(c for c in self.t.companies if c.name == name)

    # --- CRM -------------------------------------------------------------------------
    def crm(self) -> None:
        must = {self.acme("Acme Sdn Bhd").company_id, self.acme("Acme Holdings Bhd").company_id}
        must |= self.renamed_ids()
        for company in self.t.companies:  # parents come before children
            if company.company_id not in must and not self.covered(cfg.CRM_COMPANY_COVERAGE):
                continue
            ids = [self.crm_account(company, duplicate=False)]
            if self.covered(cfg.CRM_DUP_ACCOUNT_RATE):
                ids.append(self.crm_account(company, duplicate=True))
            self.crm_account_ids[company.company_id] = ids

        person_rate = min(1.0, cfg.CRM_PERSON_COVERAGE / cfg.CRM_COMPANY_COVERAGE)
        for person in self.t.people:
            ids = self.crm_account_ids.get(person.company_id)
            if not ids or not self.covered(person_rate):
                continue
            has_dup = len(ids) > 1
            account = ids[1] if has_dup and self.rng.random() < 0.4 else ids[0]
            self.crm_contact(person, account)
            if has_dup and self.covered(cfg.CRM_DUP_CONTACT_RATE):
                other = ids[0] if account == ids[1] else ids[1]
                self.crm_contact(person, other)

    def crm_account(self, company: Company, duplicate: bool) -> str:
        rng = self.rng
        addr = self.t.address(company.address_id)
        name = company.name  # sales updated the CRM when a company was renamed
        if duplicate or rng.random() < 0.3:
            name = cx.company_variant(name, rng)
        parent_id = ""
        parent_ids = self.crm_account_ids.get(company.parent_id)
        if parent_ids and not duplicate and rng.random() > cfg.CRM_MISSING_PARENT_RATE:
            parent_id = parent_ids[0]
        created, modified = self.dates()
        row = {
            "Id": cx.salesforce_id("001", rng),
            "Name": name,
            "ParentId": parent_id,
            "Website": rng.choice([f"www.{company.domain}", f"https://{company.domain}", company.domain, ""]),
            "Phone": cx.phone_display(company.phone, rng) if rng.random() < 0.85 else "",
            "BillingStreet": cx.address_variant(f"{addr.line1}, {addr.line2}", rng),
            "BillingCity": addr.city,
            "BillingPostalCode": addr.postcode if rng.random() < 0.9 else "",
            "BillingState": addr.state if rng.random() < 0.8 else "",
            "BillingCountry": rng.choice(["Malaysia", "Malaysia", "MY", ""]),
            "Industry": company.industry if rng.random() < 0.7 else "",
            "Registration_Number__c": (company.reg_no if rng.random() < 0.7 else company.reg_no_old)
            if rng.random() < 0.25 else "",
            "OwnerName": rng.choice(ref.CRM_REPS),
            "CreatedDate": created,
            "LastModifiedDate": modified,
        }
        self.out.crm_accounts.append(row)
        self.out.link("crm_accounts", row["Id"], "organization", company.company_id)
        return row["Id"]

    def crm_contact(self, person: Person, account_id: str) -> None:
        rng = self.rng
        company = self.t.company(person.company_id)
        first, last = self.crm_name_split(person)
        title = person.job_title
        if person.previous_job_title and rng.random() < cfg.CRM_STALE_TITLE_RATE:
            title = person.previous_job_title
        addr = self.t.address(company.address_id)
        has_mailing = rng.random() < 0.8
        created, modified = self.dates()
        row = {
            "Id": cx.salesforce_id("003", rng),
            "AccountId": account_id,
            "FirstName": first,
            "LastName": last,
            "Email": person.work_email if rng.random() < 0.95 else person.personal_email,
            "Phone": cx.phone_display(company.phone, rng) if rng.random() < 0.5 else "",
            "MobilePhone": cx.phone_display(person.mobile, rng) if rng.random() < 0.7 else "",
            "Title": title if rng.random() < 0.9 else "",
            "MailingStreet": cx.address_variant(addr.line1, rng) if has_mailing else "",
            "MailingCity": addr.city if has_mailing else "",
            "MailingPostalCode": addr.postcode if has_mailing else "",
            "MailingState": addr.state if has_mailing else "",
            "HasOptedOutOfEmail": str((not person.email_consent) if rng.random() < 0.85 else False).lower(),
            "OwnerName": rng.choice(ref.CRM_REPS),
            "CreatedDate": created,
            "LastModifiedDate": modified,
        }
        self.out.crm_contacts.append(row)
        self.out.link("crm_contacts", row["Id"], "person", person.person_id)

    def crm_name_split(self, p: Person) -> tuple[str, str]:
        """Salesforce wants First/Last; Malaysian names don't fit that neatly."""
        rng = self.rng
        given = cx.given_variant(p.given_name, rng) if rng.random() < 0.35 else p.given_name
        if p.ethnicity == "Malay":
            link = "bin" if p.gender == "M" else "binti"
            return given, (f"{link} {p.family_name}" if rng.random() < 0.3 else p.family_name)
        if p.ethnicity == "Chinese":
            if p.english_name and rng.random() < 0.7:
                return (p.english_name if rng.random() < 0.6 else f"{p.english_name} {p.given_name}"), p.family_name
            return p.given_name, p.family_name
        if p.ethnicity == "Indian":
            link = "a/l" if p.gender == "M" else "a/p"
            return given, (f"{link} {p.family_name}" if rng.random() < 0.3 else p.family_name)
        return given, p.family_name

    # --- ERP -------------------------------------------------------------------------
    def erp(self) -> None:
        must = {self.acme("Acme Sdn Bhd").company_id} | self.renamed_ids()
        kunnr = 100_000
        for company in self.t.companies:
            if company.company_id not in must and not self.covered(cfg.ERP_COMPANY_COVERAGE):
                continue
            kunnr += 1
            sold_to = f"{kunnr:010d}"
            self.erp_row(company, sold_to, "SOLD", "", self.t.address(company.address_id))
            if self.covered(cfg.ERP_EXTRA_BILL_TO_RATE):
                kunnr += 1
                # Billing often goes to the group's shared finance office.
                bill_addr = self.t.address(self.t.company(company.parent_id).address_id
                                           if company.parent_id else company.address_id)
                self.erp_row(company, f"{kunnr:010d}", "BILL", sold_to, bill_addr)

    def erp_row(self, company: Company, kunnr: str, account_group: str, sold_to: str, addr) -> None:
        rng = self.rng
        name = company.former_name or company.name  # finance never updated the legal name
        name = cx.erp_company_name(name)
        # SAP NAME1 holds 35 characters; the rest spills into NAME2 at a word break.
        cut = name.rfind(" ", 0, 36) if len(name) > 35 else len(name)
        name1, name2 = name[:cut], name[cut:].strip()
        street = f"{addr.line1}, {addr.line2}".upper()
        if account_group == "BILL" and addr.address_id == company.address_id:
            street = f"ACCOUNTS DEPT, {street}"
        email = ""
        if rng.random() < cfg.ERP_EMAIL_PRESENT_RATE:
            email = f"{rng.choice(['accounts', 'finance', 'ap'])}@{company.domain}"
        reg = company.reg_no_old if rng.random() < cfg.ERP_OLD_REG_FORMAT_RATE else company.reg_no
        group_key = company.brand.upper().replace(" ", "")[:10] if rng.random() < 0.2 else ""
        row = {
            "KUNNR": kunnr, "KTOKD": account_group, "SOLD_TO_KUNNR": sold_to,
            "NAME1": name1, "NAME2": name2, "STRAS": street, "ORT01": addr.city.upper(),
            "PSTLZ": addr.postcode, "REGIO": ref.SAP_REGION[addr.state], "LAND1": "MY",
            "TELF1": cx.phone_display(company.phone, rng).replace("+60 ", "0").replace(" ", ""),
            "SMTP_ADDR": email, "STCD1": reg, "KONZS": group_key,
            "ERDAT": self.date(2012).replace("-", ""),
        }
        self.out.erp_customers.append(row)
        self.out.link("erp_customers", kunnr, "organization", company.company_id)

    # --- Marketing -------------------------------------------------------------------
    def marketing(self) -> None:
        acme_ids = {c.company_id for c in self.t.companies if c.brand == "Acme"}
        acme_domain_people = [p for p in self.t.people
                              if p.company_id in acme_ids and p.work_email.endswith("@acme.com.my")]
        must = {p.person_id for p in acme_domain_people[:3]}  # the story's three Acme leads
        movers = {p.person_id for p in self.t.people if p.previous_home_address_id}
        for person in self.t.people:
            forced = person.person_id in must or person.person_id in movers
            if not forced and not self.covered(cfg.MKT_PERSON_COVERAGE):
                continue
            n = 1
            if self.covered(cfg.MKT_REREGISTER_RATE):
                n = self.rng.choice([2, 2, 3])
            if person.person_id in movers:
                n = max(n, 2)
            consent = person.email_consent
            for k in range(n):
                # A repeat registration may tick the consent box differently.
                if k > 0 and self.rng.random() < 0.5:
                    consent = not consent
                old_address = person.person_id in movers and k == 0
                self.mkt_row(person, consent, old_address, first=(k == 0))

    def mkt_row(self, p: Person, consent: bool, old_address: bool, first: bool) -> None:
        rng = self.rng
        company = self.t.company(p.company_id)
        self._hs_id += rng.randint(1, 4000)
        email = p.personal_email if rng.random() < cfg.MKT_PERSONAL_EMAIL_RATE else p.work_email
        firstname = go_by_name(p.given_name, p.english_name) if rng.random() < 0.6 else cx.given_variant(p.given_name, rng)
        lastname = p.family_name
        if rng.random() < 0.15:  # whole name typed into the first box
            firstname, lastname = f"{firstname} {lastname}", ""
        if rng.random() < 0.1:
            firstname, lastname = firstname.lower(), lastname.lower()
        company_text = ""
        if rng.random() < 0.92:
            name = company.former_name if company.former_name and rng.random() < 0.5 else company.name
            company_text = cx.free_text_company(name, company.brand, rng)
        if rng.random() < cfg.MKT_TYPO_RATE:
            target = rng.choice(["email", "firstname", "lastname"])
            if target == "email":
                local, _, domain = email.partition("@")
                email = f"{cx.typo(local, rng)}@{domain}"
            elif target == "firstname":
                firstname = cx.typo(firstname, rng)
            else:
                lastname = cx.typo(lastname, rng)
        home_id = p.previous_home_address_id if old_address else p.home_address_id
        home = self.t.address(home_id)
        has_home = old_address or rng.random() < 0.75
        if old_address:
            # registered before the move, so always older than any later registration
            created = self.date(2019, end=date(2022, 12, 31))
        else:
            created = self.date(2021 if first else 2023)
        row = {
            "hs_object_id": str(self._hs_id),
            "email": email,
            "firstname": firstname,
            "lastname": lastname,
            "phone": cx.phone_display(p.mobile, rng) if rng.random() < 0.7 else "",
            "company": company_text,
            "jobtitle": p.job_title if rng.random() < 0.5 else "",
            "address": cx.address_variant(home.line1, rng) if has_home else "",
            "city": home.city if has_home else "",
            "zip": home.postcode if has_home else "",
            "state": home.state if has_home and rng.random() < 0.7 else "",
            "marketing_consent": "yes" if consent else "no",
            "opened_last_campaign": str(consent and rng.random() < 0.35).lower(),
            "recent_conversion_event_name": rng.choice(ref.FORMS),
            "createdate": created,
            "lastmodifieddate": self.date(int(created[:4])) if not old_address else created,
        }
        row["lastmodifieddate"] = max(row["lastmodifieddate"], created)
        self.out.mkt_contacts.append(row)
        self.out.link("mkt_contacts", row["hs_object_id"], "person", p.person_id)

    # --- Step 3: planted rule breaks for SHACL -----------------------------------
    def plant_issues(self) -> None:
        rng, out = self.rng, self.out
        used: set[tuple[str, str]] = set()

        def pick(rows: list[dict], table: str, id_field: str, value_field: str, n: int):
            candidates = [r for r in rows if r[value_field] and (table, r[id_field]) not in used]
            chosen = rng.sample(candidates, n)
            for r in chosen:
                used.add((table, r[id_field]))
            return chosen

        def record(table, row_id, fld, issue, value):
            out.planted_issues.append({"source_table": table, "source_row_id": row_id,
                                       "field": fld, "issue_type": issue, "bad_value": value})

        half = cfg.N_INVALID_EMAILS // 2
        for table, rows, id_f, email_f, n in [
            ("crm_contacts", out.crm_contacts, "Id", "Email", half),
            ("mkt_contacts", out.mkt_contacts, "hs_object_id", "email", cfg.N_INVALID_EMAILS - half),
        ]:
            for r in pick(rows, table, id_f, email_f, n):
                r[email_f] = cx.bad_email(r[email_f], rng)
                record(table, r[id_f], email_f, "invalid_email", r[email_f])

        for r in pick(out.crm_accounts, "crm_accounts", "Id", "Id", cfg.N_SELF_PARENT):
            r["ParentId"] = r["Id"]
            record("crm_accounts", r["Id"], "ParentId", "self_parent", r["Id"])

        for r in pick(out.crm_contacts, "crm_contacts", "Id", "AccountId", cfg.N_CONTACT_WITHOUT_COMPANY):
            r["AccountId"] = ""
            record("crm_contacts", r["Id"], "AccountId", "contact_without_company", "")

        third = cfg.N_BAD_PHONES // 3
        for table, rows, id_f, phone_f, n in [
            ("crm_accounts", out.crm_accounts, "Id", "Phone", third),
            ("crm_contacts", out.crm_contacts, "Id", "MobilePhone", third),
            ("mkt_contacts", out.mkt_contacts, "hs_object_id", "phone", cfg.N_BAD_PHONES - 2 * third),
        ]:
            for r in pick(rows, table, id_f, phone_f, n):
                r[phone_f] = cx.bad_phone(rng)
                record(table, r[id_f], phone_f, "bad_phone", r[phone_f])


def build_exports(truth: TruthSet, rng: random.Random) -> Exports:
    e = _Exporter(truth, rng)
    e.crm()
    e.erp()
    e.marketing()
    e.plant_issues()
    return e.out
