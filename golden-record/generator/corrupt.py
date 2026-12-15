"""Damage functions: the ways each system really mangles the same fact.

Each takes a clean value and a random.Random, and returns a messier version.
Keeping them small and separate makes the mess easy to explain in the write-up.
"""

from __future__ import annotations

import random
import string

from . import reference as ref


# --- generic -------------------------------------------------------------------
def typo(text: str, rng: random.Random) -> str:
    """One keyboard slip: swap, drop or double a letter."""
    letters = [i for i, ch in enumerate(text) if ch.isalpha()]
    if len(letters) < 4:
        return text
    i = rng.choice(letters[1:-1])
    kind = rng.choice(["swap", "drop", "double"])
    if kind == "swap" and i + 1 < len(text) and text[i + 1].isalpha():
        return text[:i] + text[i + 1] + text[i] + text[i + 2:]
    if kind == "drop":
        return text[:i] + text[i + 1:]
    return text[:i] + text[i] + text[i:]


# --- people's names ------------------------------------------------------------
def given_variant(given: str, rng: random.Random) -> str:
    """'Muhammad Hafiz' -> 'Mohd Hafiz', 'Nur Aisyah' -> 'Noor Aisyah'."""
    words = given.split()
    if words and words[0] in ref.NAME_VARIANTS:
        words[0] = rng.choice(ref.NAME_VARIANTS[words[0]])
    return " ".join(words)


# --- company names -------------------------------------------------------------
def company_variant(name: str, rng: random.Random) -> str:
    """How a sales rep might type a company name."""
    stem, suffix = _split_suffix(name)
    options = {
        "Sdn Bhd": ["Sdn. Bhd.", "Sdn Bhd.", "S/B", "SB", "(M) Sdn Bhd", "Sdn Bhd"],
        "Bhd": ["Berhad", "Bhd.", "Bhd"],
    }.get(suffix, [suffix])
    return f"{stem} {rng.choice(options)}".strip()


def erp_company_name(name: str) -> str:
    """SAP habit: all upper case, 'SDN. BHD.' with dots."""
    stem, suffix = _split_suffix(name)
    suffix = {"Sdn Bhd": "SDN. BHD.", "Bhd": "BHD."}.get(suffix, suffix.upper())
    return f"{stem.upper()} {suffix}".strip()


def free_text_company(name: str, brand: str, rng: random.Random) -> str:
    """What people type into a 'Company' box on a web form."""
    stem, _ = _split_suffix(name)
    choice = rng.random()
    if choice < 0.30:
        return stem
    if choice < 0.45:
        return brand
    if choice < 0.55:
        return stem.lower()
    if choice < 0.65:
        return stem.upper()
    if choice < 0.80:
        return typo(stem, rng)
    return name


def _split_suffix(name: str) -> tuple[str, str]:
    for suffix in ("Sdn Bhd", "Bhd"):
        if name.endswith(" " + suffix):
            return name[: -len(suffix) - 1], suffix
    return name, ""


# --- phones --------------------------------------------------------------------
def phone_display(e164: str, rng: random.Random) -> str:
    """'+60378901234' -> one of the ways Malaysians write it."""
    national = e164.removeprefix("+60")  # 378901234 or 123456789
    if national.startswith("3"):
        rest = national[1:]
        options = [f"03-{rest[:4]} {rest[4:]}", f"+60 3-{rest[:4]} {rest[4:]}", f"03{rest}", f"603-{rest}", e164]
    else:
        area, rest = national[:2], national[2:]
        split = 4 if len(rest) == 8 else 3  # 011 numbers have 8 digits: 011-3939 1133
        options = [f"0{area}-{rest[:split]} {rest[split:]}", f"+60 {area}-{rest[:split]} {rest[split:]}",
                   f"0{area}{rest}", f"60{area}{rest}", e164]
    return rng.choice(options)


def bad_phone(rng: random.Random) -> str:
    return rng.choice(["12345", "+60 3-ABCD 1234", "0000000000", "6012", "n/a", "03-1234"])


# --- emails --------------------------------------------------------------------
def bad_email(email: str, rng: random.Random) -> str:
    local, _, domain = email.partition("@")
    return rng.choice([
        f"{local}.{domain}",            # missing @
        f"{local}@@{domain}",           # double @
        f"{local}@{domain.split('.')[0]}",  # no top-level domain
        f"{local} {local[:3]}@{domain}",  # space inside
    ])


# --- addresses -----------------------------------------------------------------
def address_variant(line1: str, rng: random.Random) -> str:
    out = line1
    if rng.random() < 0.5:
        out = out.replace("Jalan", "Jln")
    if rng.random() < 0.3:
        out = out.replace(",", "")
    if rng.random() < 0.2:
        out = out.replace("No. ", "").replace("Lot ", "Lot")
    return out


# --- ids -----------------------------------------------------------------------
def salesforce_id(prefix: str, rng: random.Random) -> str:
    alphabet = string.ascii_letters + string.digits
    return prefix + "5g" + "".join(rng.choice(alphabet) for _ in range(10)) + "AAA"
