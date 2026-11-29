#!/usr/bin/env python3
"""Score an agent run on the Juliet units.

Usage: score_juliet.py <run dir> <labels csv> <flaws csv>

Tier 1 pairs are reported as they are. A tier 2 pair is reported when the
agent keeps it: the verdict is uaf and the witness holds. A uaf verdict
whose witness never held is unverified and not reported. A pair with no
verdict is unresolved and stays reported. A pair is real when it is the
known use after free of its unit, as in frontend/eval_juliet.py.

When the run has reviews, the score is given a second time with the pairs
the reviewer refuted taken out.
"""

import argparse
import collections
import csv
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "frontend"))

from eval_juliet import is_real, load_flaws  # noqa: E402
from review import load_reviews  # noqa: E402


OUTCOMES = ("kept", "rejected", "unverified", "unresolved")
REPORTED = ("kept", "unresolved")


def outcome(use):
    """Map the verdict of a judged pair to one of OUTCOMES."""
    if use["verdict"] == "not_uaf":
        return "rejected"
    if use["verdict"] == "uaf":
        return "kept" if use["witness_valid"] else "unverified"
    return "unresolved"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("run_dir", type=pathlib.Path)
    parser.add_argument("labels_csv", type=pathlib.Path)
    parser.add_argument("flaws_csv", type=pathlib.Path)
    args = parser.parse_args()

    flaws = load_flaws(args.flaws_csv)
    with args.labels_csv.open() as handle:
        flawed = {row["unit"] for row in csv.DictReader(handle)
                  if row["variant"] == "flawed"}
    pairs = json.loads((args.run_dir / "pairs.json").read_text())

    counts = collections.Counter()
    passed, found = set(), set()  # units found by tier 1, by a judged pair
    for unit, bundles in pairs.items():
        for bundle in bundles:
            for use in bundle["uses"]:
                real = is_real(use, flaws.get(unit))
                kind = "real" if real else "false"
                counts["tier%d_%s" % (use["tier"], kind)] += 1
                if use["tier"] == 1 and real:
                    passed.add(unit)
    rows = []
    reviews = load_reviews(args.run_dir)
    found_reviewed = set()
    judged_tier1 = collections.Counter()
    for path in sorted((args.run_dir / "cases").glob("*.json")):
        case = json.loads(path.read_text())
        unit = case["subject"]
        for use in case["uses"]:
            real = is_real(use, flaws.get(unit))
            result = outcome(use)
            kind = "real" if real else "false"
            counts["%s_%s" % (result, kind)] += 1
            if use["tier"] == 1:  # only with --all-tiers
                judged_tier1[kind] += 1
            if real and result in REPORTED:
                found.add(unit)
            review = reviews.get((case["id"], use["id"]), "") \
                if result == "kept" else ""
            if review:
                counts["review_%s_%s" % (review, kind)] += 1
            if real and result in REPORTED and review != "refuted":
                found_reviewed.add(unit)
            rows.append({
                "unit": unit, "case": case["id"],
                "free_file": case["free"]["file"],
                "free_line": case["free"]["line"],
                "use_file": use["use"]["file"],
                "use_line": use["use"]["line"],
                "real": int(real), "outcome": result,
                "reason": use["reason"], "review": review})
    with (args.run_dir / "scored.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, lineterminator="\n",
            fieldnames=list(rows[0]) if rows else ["unit"])
        writer.writeheader()
        writer.writerows(rows)

    judged = sum(counts["%s_%s" % (result, kind)] for result in OUTCOMES
                 for kind in ("real", "false"))
    not_judged = counts["tier1_real"] + counts["tier1_false"] \
        + counts["tier2_real"] + counts["tier2_false"] - judged
    # Tier 1 pairs the agent did not judge are reported as they are.
    passed_real = counts["tier1_real"] - judged_tier1["real"]
    passed_false = counts["tier1_false"] - judged_tier1["false"]
    if not judged_tier1:
        found |= passed
        found_reviewed |= passed
    totals = collections.OrderedDict([
        ("known_uafs", len(flawed)),
        ("tier1_pairs", counts["tier1_real"] + counts["tier1_false"]),
        ("tier1_false_pairs", counts["tier1_false"]),
        ("tier2_pairs", counts["tier2_real"] + counts["tier2_false"]),
        ("tier2_real_pairs", counts["tier2_real"]),
        ("tier2_false_pairs", counts["tier2_false"]),
        ("pairs_judged", judged),
        ("pairs_not_judged", not_judged),
        ("agent_kept_real", counts["kept_real"]),
        ("agent_kept_false", counts["kept_false"]),
        ("agent_rejected_real", counts["rejected_real"]),
        ("agent_rejected_false", counts["rejected_false"]),
        ("agent_unverified_real", counts["unverified_real"]),
        ("agent_unverified_false", counts["unverified_false"]),
        ("agent_unresolved_real", counts["unresolved_real"]),
        ("agent_unresolved_false", counts["unresolved_false"]),
        ("final_pairs", passed_real + passed_false
         + counts["kept_real"] + counts["kept_false"]
         + counts["unresolved_real"] + counts["unresolved_false"]),
        ("final_false_pairs", passed_false + counts["kept_false"]
         + counts["unresolved_false"]),
        ("final_uafs_found", len(found & flawed)),
        ("final_uafs_missed", len(flawed - found)),
    ])
    if reviews:
        refuted_real = counts["review_refuted_real"]
        refuted_false = counts["review_refuted_false"]
        totals.update([
            ("review_confirmed_real", counts["review_confirmed_real"]),
            ("review_confirmed_false", counts["review_confirmed_false"]),
            ("review_refuted_real", refuted_real),
            ("review_refuted_false", refuted_false),
            ("review_unreviewed", counts["review_unreviewed_real"]
             + counts["review_unreviewed_false"]),
            ("reviewed_pairs", totals["final_pairs"] - refuted_real
             - refuted_false),
            ("reviewed_false_pairs", totals["final_false_pairs"]
             - refuted_false),
            ("reviewed_uafs_found", len(found_reviewed & flawed)),
            ("reviewed_uafs_missed", len(flawed - found_reviewed)),
        ])
    text = "".join("%s: %d\n" % item for item in totals.items())
    (args.run_dir / "score.txt").write_text(text)
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
