#!/usr/bin/env python3
"""Score the pair frontend on the label-free Juliet units.

Usage: eval_juliet.py <facts dir> <labels csv> <output csv> [switches]

A flawed unit counts as found when the frontend reports at least one pair in
it. Any pair in a fixed unit is a false alarm. Results are split by tier.
"""

import argparse
import collections
import csv
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from find_pairs import add_switches, find_pairs, options_from  # noqa: E402


def evaluate(facts_dir, labels_csv, options):
    """Return one row per unit with its pair counts per tier."""
    support = sorted(str(path)
                     for path in (facts_dir / "support").glob("*.json"))
    rows = []
    with labels_csv.open() as handle:
        for label in csv.DictReader(handle):
            unit_dir = facts_dir / label["unit"]
            files = sorted(str(path) for path in unit_dir.glob("*.json"))
            pairs = find_pairs(files + support, options)
            tiers = collections.Counter(pair["tier"] for pair in pairs)
            rows.append(dict(label, tier1_pairs=tiers[1],
                             tier2_pairs=tiers[2]))
    return rows


def summarise(rows):
    """Count units per variant by the best tier that reports a pair."""
    counts = collections.Counter()
    for row in rows:
        if row["tier1_pairs"]:
            best = "tier1"
        elif row["tier2_pairs"]:
            best = "tier2_only"
        else:
            best = "none"
        counts[(row["variant"], best)] += 1
    return {
        "flawed_units": sum(1 for row in rows if row["variant"] == "flawed"),
        "flawed_found_by_tier1": counts[("flawed", "tier1")],
        "flawed_found_by_tier2_only": counts[("flawed", "tier2_only")],
        "flawed_missed": counts[("flawed", "none")],
        "fixed_units": sum(1 for row in rows if row["variant"] == "fixed"),
        "fixed_flagged_by_tier1": counts[("fixed", "tier1")],
        "fixed_flagged_by_tier2_only": counts[("fixed", "tier2_only")],
        "fixed_clean": counts[("fixed", "none")],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("facts_dir", type=pathlib.Path)
    parser.add_argument("labels_csv", type=pathlib.Path)
    parser.add_argument("output_csv", type=pathlib.Path)
    add_switches(parser)
    args = parser.parse_args()

    rows = evaluate(args.facts_dir, args.labels_csv, options_from(args))
    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for name, value in summarise(rows).items():
        print("%s: %d" % (name, value))
    return 0


if __name__ == "__main__":
    sys.exit(main())
