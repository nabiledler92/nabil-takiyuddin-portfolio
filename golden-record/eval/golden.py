"""Score the golden record's fields against the truth set: `python -m eval.golden`.

For each rule set in golden/rules.py (naive, planned, alternative) and the
chosen mix, builds the field values and checks each against the real entity
its Splink cluster stands for. Fields with no truth (account owners) are not
scored. Also checks what the steward queue holds. Writes
data/metrics/golden.json.
"""

from __future__ import annotations

import json
import sys

import duckdb

from eval.tracks import setup
from generator import config as cfg
from golden.rules import CHOSEN, FIELDS, lineage_sql

TRUTH_CORE = r"""trim(regexp_replace(trim(regexp_replace(regexp_replace(replace(upper({x}), '.', ''),
    '\s*\(M\)\s*', ' ', 'g'), '\s+', ' ', 'g')), '\s+(SDN BHD|SENDIRIAN BERHAD|S/B|SB|BHD|BERHAD)$', ''))"""
# a person's name as a sorted set of words, without bin/binti/a/l/a/p, so word order doesn't matter
NAME_WORDS = r"""list_sort(list_filter(string_split(lower(regexp_replace({x}, '[^A-Za-z/ ]', '', 'g')), ' '),
    lambda w: w not in ('', 'bin', 'binti', 'bt', 'a/l', 'a/p')))"""
ENGLISH_NAME = "(pe.english_name || ' ' || pe.family_name)"

RIGHT = {
    "legal_name": "l.value_key = " + TRUTH_CORE.format(x="co.name"),
    "registration_no": "l.value = co.reg_no",
    "phone": "l.value = co.phone",
    "website_domain": "lower(l.value) = lower(co.domain)",
    "industry": "lower(l.value) = lower(co.industry)",
    # the legal name, or the English name with the family name ("Karen Ong")
    "full_name": f"{NAME_WORDS.format(x='l.value')} in ({NAME_WORDS.format(x='pe.full_name')}, "
                 f"{NAME_WORDS.format(x=ENGLISH_NAME)})",
    "email": "lower(l.value) in (lower(pe.work_email), lower(pe.personal_email))",
    "mobile": "l.value = pe.mobile",
    "email_consent": "lower(l.value) = lower(pe.email_consent)",
    "job_title": "lower(l.value) = lower(pe.job_title)",
}
# A wrong value that is out of date rather than wrong: the field's known trap.
STALE = {
    "legal_name": "l.value_key = " + TRUTH_CORE.format(x="co.former_name"),
    "registration_no": "l.value = co.reg_no_old",
    "job_title": "lower(l.value) = lower(pe.previous_job_title)",
}


def truth_views(con) -> None:
    for name in ("companies", "people"):
        con.execute(f"create or replace temp view t_{name} as select * from read_csv("
                    f"'{(cfg.TRUTH_DIR / f'{name}.csv').as_posix()}', header = true, all_varchar = true)")


def score_ruleset(con, ruleset) -> dict:
    con.execute(f"create or replace temp table lin as {lineage_sql(ruleset)}")
    out = {}
    for field in RIGHT:
        stale = STALE.get(field, "false")
        scored, right, stale_n = con.sql(f"""
            select count(*), count(*) filter (where coalesce({RIGHT[field]}, false)),
                   count(*) filter (where not coalesce({RIGHT[field]}, false) and coalesce({stale}, false))
            from lin l join cluster_truth ct on ct.cluster_id = l.golden_id
            left join t_companies co on co.company_id = ct.true_id
            left join t_people pe on pe.person_id = ct.true_id
            where l.field = '{field}' and coalesce(co.company_id, pe.person_id) is not null""").fetchall()[0]
        out[field] = {"scored": scored, "right": right, "share_right": round(right / scored, 4) if scored else None,
                      "stale": stale_n}
    # A wrong consent value is not all one kind: "yes" for someone who opted out
    # means emailing them; "no" for someone who agreed only loses a contact.
    says_yes, says_no = con.sql("""
        select count(*) filter (where l.value = 'true' and lower(pe.email_consent) = 'false'),
               count(*) filter (where l.value = 'false' and lower(pe.email_consent) = 'true')
        from lin l join cluster_truth ct on ct.cluster_id = l.golden_id
        join t_people pe on pe.person_id = ct.true_id where l.field = 'email_consent'""").fetchall()[0]
    out["email_consent"].update({"wrong_yes_emailed_without_consent": says_yes, "wrong_no_over_cautious": says_no})
    return out


def steward_check(con) -> dict:
    """Does the steward queue hold the renamed companies?"""
    renamed = con.sql("""select count(distinct ct.cluster_id) from cluster_truth ct
        join t_companies co on co.company_id = ct.true_id where co.former_name is not null""").fetchall()[0][0]
    queued = con.sql("""select count(distinct q.golden_id) from steward_queue q
        join cluster_truth ct on ct.cluster_id = q.golden_id join t_companies co on co.company_id = ct.true_id
        where q.field = 'legal_name' and co.former_name is not null""").fetchall()[0][0]
    total = con.sql("select count(*) from steward_queue where field = 'legal_name'").fetchall()[0][0]
    return {"renamed_companies": renamed, "renamed_in_queue": queued, "legal_name_rows_in_queue": total}


def score(con) -> dict:
    setup(con)
    truth_views(con)
    rulesets = {"naive": "naive", "planned": "planned", "alternative": "alternative", "chosen": CHOSEN}
    result = {name: score_ruleset(con, rs) for name, rs in rulesets.items()}
    result["chosen_rules"] = {f: CHOSEN[f] for f in FIELDS if "alternative" in FIELDS[f]}
    result["steward_queue"] = steward_check(con)
    return result


def main() -> int:
    con = duckdb.connect(str(cfg.GOLDEN_DB), read_only=True)
    result = score(con)
    con.close()
    out = cfg.DATA_DIR / "metrics" / "golden.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"{'field':<16}" + "".join(f"{r:>22}" for r in ("naive", "planned", "alternative", "chosen")))
    for field in RIGHT:
        cells = []
        for r in ("naive", "planned", "alternative", "chosen"):
            s = result[r][field]
            cells.append(f"{s['right']}/{s['scored']} ({s['stale']} stale)")
        print(f"{field:<16}" + "".join(f"{c:>22}" for c in cells))
    print("consent wrong yes / wrong no: " + "  ".join(
        f"{r} {result[r]['email_consent']['wrong_yes_emailed_without_consent']}/"
        f"{result[r]['email_consent']['wrong_no_over_cautious']}" for r in ("naive", "planned", "chosen")))
    print("Steward queue:", result["steward_queue"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
