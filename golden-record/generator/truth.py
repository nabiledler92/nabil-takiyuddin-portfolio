"""Step 1: the clean truth set.

Builds corporate groups (group -> subsidiary -> branch), the people who work
there, and the homes they live in. Every entity carries a hidden true id
(C0001, P00001, A00001, H001) that only the evaluation code may read later.
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

from faker import Faker

from . import config as cfg
from . import reference as ref


@dataclass
class Address:
    address_id: str
    line1: str
    line2: str
    postcode: str
    city: str
    state: str
    kind: str  # "business" or "home"


@dataclass
class Company:
    company_id: str
    name: str
    former_name: str
    parent_id: str
    group_id: str
    level: int  # 1 group, 2 subsidiary, 3 branch
    brand: str
    industry: str
    reg_no: str       # 12-digit SSM format, e.g. 201901012345
    reg_no_old: str   # pre-2019 format, e.g. 1234567-K
    domain: str
    phone: str        # E.164
    address_id: str


@dataclass
class Person:
    person_id: str
    ethnicity: str
    gender: str
    given_name: str
    family_name: str
    full_name: str
    english_name: str
    company_id: str
    job_title: str
    previous_job_title: str
    work_email: str
    personal_email: str
    mobile: str  # E.164
    home_address_id: str
    previous_home_address_id: str
    household_id: str
    email_consent: bool


@dataclass
class TruthSet:
    addresses: list[Address] = field(default_factory=list)
    companies: list[Company] = field(default_factory=list)
    people: list[Person] = field(default_factory=list)
    hard_cases: list[dict] = field(default_factory=list)

    def company(self, company_id: str) -> Company:
        return self._companies[company_id]

    def address(self, address_id: str) -> Address:
        return self._addresses[address_id]

    def index(self) -> None:
        self._companies = {c.company_id: c for c in self.companies}
        self._addresses = {a.address_id: a for a in self.addresses}


def go_by_name(given_name: str, english_name: str) -> str:
    """The name a person goes by: 'Muhammad Hafiz' -> 'Hafiz', Chinese -> English name."""
    if english_name:
        return english_name
    words = given_name.split()
    if len(words) > 1 and words[0] in ("Muhammad", "Mohamad", "Nur", "Nurul", "Siti", "Ahmad", "Mohd"):
        return words[1]
    return words[0]


class _Builder:
    def __init__(self, rng: random.Random, fake: Faker):
        self.rng = rng
        self.fake = fake
        self.truth = TruthSet()
        self._address_keys: set[tuple[str, str]] = set()
        self._emails: set[str] = set()
        self._phones: set[str] = set()
        self._reg_seq = 10000

    # --- small generators ---------------------------------------------------
    def new_address(self, kind: str) -> Address:
        while True:
            city, state, postcodes = self.rng.choice(ref.CITIES)
            street = re.sub(r"^Jln\b", "Jalan", self.fake.street_name())
            if kind == "home":
                line1 = f"No. {self.rng.randint(1, 120)}, {street}"
                line2 = self.rng.choice(ref.HOUSING_AREAS)
            else:
                line1 = f"Lot {self.rng.randint(1, 80)}, {street}"
                line2 = self.rng.choice(ref.BUSINESS_AREAS)
            postcode = self.rng.choice(postcodes)
            key = (line1, postcode)
            if key not in self._address_keys:
                break
        self._address_keys.add(key)
        addr = Address(f"A{len(self.truth.addresses) + 1:05d}", line1, line2, postcode, city, state, kind)
        self.truth.addresses.append(addr)
        return addr

    def new_phone(self, mobile: bool) -> str:
        while True:
            if mobile:
                prefix = self.rng.choice(["12", "13", "14", "16", "17", "18", "19", "11"])
                digits = 8 if prefix == "11" else 7
                number = f"+60{prefix}{self.rng.randrange(10 ** (digits - 1), 10 ** digits)}"
            else:
                number = f"+603{self.rng.randrange(10**7, 10**8)}"
            if number not in self._phones:
                self._phones.add(number)
                return number

    def unique_email(self, local: str, domain: str) -> str:
        local = re.sub(r"[^a-z0-9.]", "", local.lower()).strip(".")
        email, n = f"{local}@{domain}", 1
        while email in self._emails:
            n += 1
            email = f"{local}{n}@{domain}"
        self._emails.add(email)
        return email

    def reg_numbers(self) -> tuple[str, str]:
        self._reg_seq += self.rng.randint(1, 900)
        year = self.rng.randint(1985, 2021)
        new = f"{year}01{self._reg_seq:06d}"
        old = f"{100_000 + self._reg_seq * 3}-{chr(65 + self._reg_seq % 26)}"  # monotonic, so unique
        return new, old

    # --- companies --------------------------------------------------------------
    def group_sizes(self) -> list[int]:
        sizes = [5] + [self.rng.choice([2, 3, 4, 5, 6, 7, 8]) for _ in range(cfg.N_GROUPS - 1)]
        while sum(sizes) != cfg.N_COMPANIES:
            i = self.rng.randrange(1, len(sizes))
            step = 1 if sum(sizes) < cfg.N_COMPANIES else -1
            if 2 <= sizes[i] + step <= 9:
                sizes[i] += step
        return sizes

    def brands(self) -> list[str]:
        pool = []
        for firsts, seconds in ref.BRAND_ROOTS:
            pool += [f"{a} {b}" for a in firsts for b in seconds]
        self.rng.shuffle(pool)
        return ["Acme"] + pool[: cfg.N_GROUPS - 1]

    def add_company(self, name, parent, group_id, level, brand, industry, domain) -> Company:
        reg, reg_old = self.reg_numbers()
        company = Company(
            company_id=f"C{len(self.truth.companies) + 1:04d}",
            name=name, former_name="", parent_id=parent.company_id if parent else "",
            group_id=group_id, level=level, brand=brand, industry=industry,
            reg_no=reg, reg_no_old=reg_old, domain=domain,
            phone=self.new_phone(mobile=False), address_id=self.new_address("business").address_id,
        )
        self.truth.companies.append(company)
        return company

    def build_companies(self) -> None:
        for g, (brand, size) in enumerate(zip(self.brands(), self.group_sizes())):
            group_id = f"G{g + 1:03d}"
            slug = brand.lower().replace(" ", "")
            group_domain = f"{slug}.com.my"
            if brand == "Acme":
                self.build_acme(group_id, group_domain)
                continue
            suffix = self.rng.choice(["Holdings Bhd", "Group Bhd", "Bhd"])
            top = self.add_company(f"{brand} {suffix}", None, group_id, 1, brand, "Investment Holding", group_domain)
            n_rest = size - 1
            n_branch = 0 if size < 4 else max(1, round(n_rest * self.rng.uniform(0.2, 0.4)))
            industries = self.rng.sample(ref.INDUSTRIES, n_rest - n_branch)
            subs = []
            for word, industry in industries:
                domain = group_domain if self.rng.random() < 0.6 else f"{slug}{word.lower()}.com.my"
                subs.append(self.add_company(f"{brand} {word} Sdn Bhd", top, group_id, 2, brand, industry, domain))
            cities_used: set[tuple[str, str]] = set()
            for _ in range(n_branch):
                parent = self.rng.choice(subs)
                city = self.rng.choice([c[0] for c in ref.CITIES])
                while (parent.company_id, city) in cities_used:
                    city = self.rng.choice([c[0] for c in ref.CITIES])
                cities_used.add((parent.company_id, city))
                stem = parent.name.removesuffix(" Sdn Bhd")
                self.add_company(f"{stem} ({city}) Sdn Bhd", parent, group_id, 3, brand, parent.industry, parent.domain)

    def build_acme(self, group_id: str, domain: str) -> None:
        """The story company: a fixed shape so the demo is the same every time."""
        top = self.add_company("Acme Holdings Bhd", None, group_id, 1, "Acme", "Investment Holding", domain)
        main = self.add_company("Acme Sdn Bhd", top, group_id, 2, "Acme", "Wholesale", domain)
        logistics = self.add_company("Acme Logistics Sdn Bhd", top, group_id, 2, "Acme", "Transportation & Logistics", domain)
        self.add_company("Acme Technologies Sdn Bhd", top, group_id, 2, "Acme", "Technology", "acmetech.com.my")
        self.add_company("Acme Logistics (Shah Alam) Sdn Bhd", logistics, group_id, 3, "Acme",
                         "Transportation & Logistics", domain)
        assert main.name == "Acme Sdn Bhd"

    def rename_companies(self) -> None:
        candidates = [c for c in self.truth.companies if c.level == 2 and c.brand != "Acme"]
        taken = {c.name for c in self.truth.companies}
        for company in self.rng.sample(candidates, cfg.N_RENAMED_COMPANIES):
            new_name = f"{company.brand} {self.rng.choice(ref.RENAME_WORDS)} Sdn Bhd"
            while new_name in taken:
                new_name = f"{company.brand} {self.rng.choice(ref.RENAME_WORDS)} Sdn Bhd"
            taken.add(new_name)
            company.former_name, company.name = company.name, new_name
            self.truth.hard_cases.append({
                "case_type": "renamed_company", "true_ids": company.company_id,
                "note": f"was '{company.former_name}', now '{company.name}'; same registration number",
            })

    # --- people ----------------------------------------------------------------
    def make_name(self) -> dict:
        r = self.rng.random()
        gender = self.rng.choice(["M", "F"])
        if r < 0.55:
            given = self.rng.choice(ref.MALAY_MALE if gender == "M" else ref.MALAY_FEMALE)
            family = self.rng.choice(ref.MALAY_FATHER)
            link = "bin" if gender == "M" else "binti"
            return dict(ethnicity="Malay", gender=gender, given_name=given, family_name=family,
                        full_name=f"{given} {link} {family}", english_name="")
        if r < 0.82:
            family = self.rng.choice(ref.CHINESE_SURNAME)
            given = self.rng.choice(ref.CHINESE_GIVEN)
            english = ""
            if self.rng.random() < 0.6:
                english = self.rng.choice(ref.CHINESE_ENGLISH_MALE if gender == "M" else ref.CHINESE_ENGLISH_FEMALE)
            return dict(ethnicity="Chinese", gender=gender, given_name=given, family_name=family,
                        full_name=f"{family} {given}", english_name=english)
        if r < 0.92:
            given = self.rng.choice(ref.INDIAN_MALE if gender == "M" else ref.INDIAN_FEMALE)
            family = self.rng.choice(ref.INDIAN_FATHER)
            link = "a/l" if gender == "M" else "a/p"
            return dict(ethnicity="Indian", gender=gender, given_name=given, family_name=family,
                        full_name=f"{given} {link} {family}", english_name="")
        given = self.fake.first_name_male() if gender == "M" else self.fake.first_name_female()
        family = self.fake.last_name()
        return dict(ethnicity="Other", gender=gender, given_name=given, family_name=family,
                    full_name=f"{given} {family}", english_name="")

    def work_email(self, name: dict, company: Company) -> str:
        given = go_by_name(name["given_name"], name["english_name"]).lower()
        family = name["family_name"].split()[-1].lower()
        style = self.rng.random()
        local = f"{given}.{family}" if style < 0.6 else f"{given}{family[0]}" if style < 0.8 else given
        return self.unique_email(local, company.domain)

    def personal_email(self, name: dict) -> str:
        given = go_by_name(name["given_name"], name["english_name"]).lower()
        family = name["family_name"].split()[-1].lower()
        local = self.rng.choice([f"{given}{family}", f"{given}.{family}", f"{given}_{family}", given])
        local += str(self.rng.randint(1, 99)) if self.rng.random() < 0.7 else ""
        return self.unique_email(local, self.rng.choice(ref.PERSONAL_EMAIL_DOMAINS))

    def build_people(self) -> None:
        companies = self.truth.companies
        weights = [{1: 2, 2: 6, 3: 4}[c.level] for c in companies]
        employers = list(companies)  # everyone gets at least one person
        employers += self.rng.choices(companies, weights=weights, k=cfg.N_PEOPLE - len(companies))
        self.rng.shuffle(employers)
        promoted_from = {new: old for old, new in ref.PROMOTIONS.items()}
        for i, company in enumerate(employers):
            name = self.make_name()
            title = self.rng.choice(ref.JOB_TITLES)
            previous = promoted_from.get(title, "") if self.rng.random() < 0.5 else ""
            self.truth.people.append(Person(
                person_id=f"P{i + 1:05d}", **name, company_id=company.company_id,
                job_title=title, previous_job_title=previous,
                work_email=self.work_email(name, company), personal_email=self.personal_email(name),
                mobile=self.new_phone(mobile=True), home_address_id="", previous_home_address_id="",
                household_id="", email_consent=self.rng.random() < 0.7,
            ))

    def build_homes(self) -> None:
        people = list(self.truth.people)
        self.rng.shuffle(people)
        sharers, loners = people[: cfg.N_PEOPLE_IN_SHARED_HOMES], people[cfg.N_PEOPLE_IN_SHARED_HOMES:]
        i, h = 0, 0
        while i < len(sharers):
            size = self.rng.choice([2, 2, 3, 3, 4])
            if len(sharers) - (i + size) == 1:  # never leave one person alone at the end
                size += 1
            members = sharers[i: i + size]
            home = self.new_address("home")
            h += 1
            for person in members:
                person.home_address_id = home.address_id
                person.household_id = f"H{h:03d}"
            i += size
        for person in loners:
            person.home_address_id = self.new_address("home").address_id

    def move_people(self) -> None:
        """Someone leaves a shared home; marketing still has the old address."""
        by_household: dict[str, list[Person]] = {}
        for p in self.truth.people:
            if p.household_id:
                by_household.setdefault(p.household_id, []).append(p)
        big = [members for _, members in sorted(by_household.items()) if len(members) >= 3]
        for members in self.rng.sample(big, cfg.N_MOVED_PEOPLE):
            mover = self.rng.choice(members)
            self.truth.hard_cases.append({
                "case_type": "moved_out_of_household", "true_ids": mover.person_id,
                "note": f"left {mover.household_id} at {mover.home_address_id}; now lives alone",
            })
            mover.previous_home_address_id = mover.home_address_id
            mover.home_address_id = self.new_address("home").address_id
            mover.household_id = ""

    def same_name_pairs(self) -> None:
        """Two different people with the same name at the same company."""
        people = self.truth.people
        chosen = self.rng.sample(range(len(people)), cfg.N_SAME_NAME_PAIRS * 2)
        for a_i, b_i in zip(chosen[::2], chosen[1::2]):
            a, b = people[a_i], people[b_i]
            for f in ("ethnicity", "gender", "given_name", "family_name", "full_name", "english_name"):
                setattr(b, f, getattr(a, f))
            b.company_id = a.company_id
            # New name, so new emails that fit it (the old personal email would
            # still carry B's previous name).
            self._emails.discard(b.work_email)
            self._emails.discard(b.personal_email)
            name = {f: getattr(b, f) for f in ("given_name", "family_name", "english_name")}
            b.work_email = self.work_email(name, self.truth.company(a.company_id))
            b.personal_email = self.personal_email(name)
            self.truth.hard_cases.append({
                "case_type": "same_name_same_company", "true_ids": f"{a.person_id};{b.person_id}",
                "note": f"two people called '{a.full_name}' at {a.company_id}",
            })


def build_truth(rng: random.Random, fake: Faker) -> TruthSet:
    b = _Builder(rng, fake)
    b.build_companies()
    b.rename_companies()
    b.truth.index()
    b.build_people()
    b.build_homes()
    b.move_people()
    b.same_name_pairs()
    b.truth.index()
    return b.truth
