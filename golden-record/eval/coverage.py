"""Score concept and relationship coverage (scorecard measures 1 and 2): `python -m eval.coverage`.

Reads the hand review in track_b/coverage_review.json, made against the
phase 4 reference model, and writes data/metrics/track_b_coverage.json.
"""

from __future__ import annotations

import json
import sys
from collections import Counter

from generator import config as cfg

REVIEW = cfg.ROOT / "track_b" / "coverage_review.json"


def score() -> dict:
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    reference = json.loads((cfg.TRUTH_DIR / "answer_key" / "reference_model.json").read_text(encoding="utf-8"))
    concepts = {c["name"] for c in reference["concepts"]}
    links = {l["name"] for l in reference["links"]}
    assert set(review["concepts"]) == concepts, "review must cover every reference concept"
    assert set(review["links"]) == links, "review must cover every reference link"
    c = Counter(v["verdict"] for v in review["concepts"].values())
    l = Counter(v["verdict"] for v in review["links"].values())
    extra = Counter(v["kind"] for v in review["extra_terms"].values())
    return {
        "concepts": {"reference": len(concepts), "covered": c["covered"], "partial": c["partial"],
                     "missing": c["missing"], "share_covered": round(c["covered"] / len(concepts), 4)},
        "extra_terms": {"count": sum(extra.values()), **dict(extra)},
        "links": {"reference": len(links), "covered": l["covered"], "partial": l["partial"],
                  "missing": l["missing"], "share_covered": round(l["covered"] / len(links), 4)},
    }


def main() -> int:
    result = score()
    out = cfg.DATA_DIR / "metrics" / "track_b_coverage.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
