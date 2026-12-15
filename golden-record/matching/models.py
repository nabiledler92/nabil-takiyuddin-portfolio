"""Splink 5 model settings: what each model compares, and how pairs are blocked.

Organizations: name, registration number, phone, address, web domain, legal suffix.
People: given-name words, family name, work email, personal email, mobile, employer,
work domain, home address.
"""

import splink.comparison_level_library as cll
import splink.comparison_library as cl
from splink import SettingsCreator, block_on

# --- organizations --------------------------------------------------------------
# Registration numbers come in two formats. A new number and an old number for
# the same company don't match as text, so treat that pair as "no evidence".
REG_NO = cl.CustomComparison(
    output_column_name="reg_no",
    comparison_levels=[
        cll.CustomLevel(
            "reg_no_l is null or reg_no_r is null or reg_no_format_l <> reg_no_format_r",
            label_for_charts="Missing, or different formats",
        ).configure(is_null_level=True),
        cll.ExactMatchLevel("reg_no"),
        cll.ElseLevel(),
    ],
)

ORG_SETTINGS = SettingsCreator(
    link_type="dedupe_only",
    unique_id_column_name="unique_id",
    comparisons=[
        cl.JaroWinklerAtThresholds("org_name_core", [0.95, 0.88]),
        REG_NO,
        cl.ExactMatch("phone_e164"),
        cl.JaroWinklerAtThresholds("address_key", [0.95]),
        cl.ExactMatch("org_domain"),
        cl.ExactMatch("org_suffix"),
    ],
    blocking_rules_to_generate_predictions=[
        block_on("phone_e164"),
        block_on("reg_no"),
        block_on("name_first_token"),
        block_on("address_key"),
    ],
    additional_columns_to_retain=["source_system", "display_name", "reg_no_format"],
    retain_intermediate_calculation_columns=True,
)

# EM learns whatever latent class its training pairs hold. Blocking on the first
# name word fills that class with sister companies (same brand, same domain), so
# EM learned "same group", not "same company". Train on pairs that are mostly the
# same company instead: same phone, or the same exact core name.
ORG_TRAINING_BLOCKS = [block_on("phone_e164"), block_on("org_name_core")]
ORG_DETERMINISTIC_RULES = ["l.phone_e164 = r.phone_e164", "l.reg_no = r.reg_no"]
ORG_DETERMINISTIC_RECALL = 0.8

# --- people -----------------------------------------------------------------------
PERSON_SETTINGS = SettingsCreator(
    link_type="dedupe_only",
    unique_id_column_name="unique_id",
    comparisons=[
        cl.ArrayIntersectAtSizes("given_tokens", [2, 1]),
        cl.JaroWinklerAtThresholds("family_name_key", [0.92]).configure(term_frequency_adjustments=True),
        # Exact only: a fuzzy score on a whole address is dominated by the shared
        # company domain, so hafiz@ and hafizk@ (two colleagues) looked "nearly equal".
        cl.ExactMatch("work_email"),
        cl.ExactMatch("personal_email"),
        cl.ExactMatch("mobile_e164"),
        cl.JaroWinklerAtThresholds("employer_core", [0.95, 0.85]),
        cl.ExactMatch("work_domain"),
        cl.ExactMatch("home_address_key"),
    ],
    blocking_rules_to_generate_predictions=[
        block_on("mobile_e164"),
        block_on("work_email"),
        block_on("personal_email"),
        block_on("family_name_key"),
        block_on("given_name_key"),
    ],
    additional_columns_to_retain=["source_system", "display_name"],
    retain_intermediate_calculation_columns=True,
)

PERSON_TRAINING_BLOCKS = [block_on("family_name_key"), block_on("mobile_e164"), block_on("work_email")]
PERSON_DETERMINISTIC_RULES = ["l.work_email = r.work_email", "l.personal_email = r.personal_email",
                              "l.mobile_e164 = r.mobile_e164"]
PERSON_DETERMINISTIC_RECALL = 0.6

# A pair at or above this match probability is the same customer. Chosen before
# looking at the scores; eval/ reports precision and recall across thresholds.
MATCH_THRESHOLD = 0.9
# Keep scored pairs down to here, so the evaluation can draw a threshold curve.
KEEP_PAIRS_ABOVE = 0.01
U_SAMPLING_SEED = 42
# No trained m probability goes below this, so one disagreeing field can't veto a match.
M_PROBABILITY_FLOOR = 0.01
# People give about 1.15M possible pairs; sample all of them for the u estimates.
U_MAX_PAIRS = 2e6
