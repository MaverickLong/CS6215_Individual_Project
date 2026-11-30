#!/usr/bin/env python3
"""Score the pair frontend on the label-stripped Juliet units.

Usage: eval_juliet.py <facts dir> <labels csv> <flaws csv> <output csv>
                      [switches]

Every flawed unit holds one known use after free: a flawed free and a flawed
use, listed in the flaws file. A pair is real when the flawed free is on its
free chain and the flawed use is on its use chain. Every other pair is a
false pair, and so is any pair in a fixed unit. A known use after free with
no real pair is missed. Results are split by tier.
"""

import argparse
import collections
import csv
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from check_references import chain_lines  # noqa: E402
from find_pairs import add_switches, find_pairs, options_from  # noqa: E402


def load_flaws(flaws_csv):
    """Return unit -> {role: (file, line)} for the flawed units."""
    flaws = collections.defaultdict(dict)
    with flaws_csv.open() as handle:
        for row in csv.DictReader(handle):
            flaws[row["unit"]][row["role"]] = (row["file"], int(row["line"]))
    return flaws


def is_real(pair, flaw):
    """Tell whether a pair is the known use after free of its unit."""
    return bool(flaw) and flaw["free"] in chain_lines(pair["free_chain"]) \
        and flaw["use"] in chain_lines(pair["use_chain"])


def evaluate(facts_dir, labels_csv, flaws_csv, options):
    """Return one row per unit with its pair counts per tier."""
    support = sorted(str(path)
                     for path in (facts_dir / "support").glob("*.json"))
    flaws = load_flaws(flaws_csv)
    rows = []
    with labels_csv.open() as handle:
        for label in csv.DictReader(handle):
            unit_dir = facts_dir / label["unit"]
            files = sorted(str(path) for path in unit_dir.glob("*.json"))
            counts = collections.Counter()
            for pair in find_pairs(files + support, options):
                real = is_real(pair, flaws.get(label["unit"]))
                counts[(pair["tier"], real)] += 1
            rows.append(dict(
                label,
                tier1_pairs=counts[(1, True)] + counts[(1, False)],
                tier1_real=counts[(1, True)],
                tier2_pairs=counts[(2, True)] + counts[(2, False)],
                tier2_real=counts[(2, True)]))
    return rows


def summarise(rows):
    """Count pairs per tier and the known bugs each tier finds."""
    flawed = [row for row in rows if row["variant"] == "flawed"]
    total = collections.Counter()
    for row in rows:
        for name in ("tier1_pairs", "tier1_real", "tier2_pairs",
                     "tier2_real"):
            total[name] += row[name]
    by_tier1 = sum(1 for row in flawed if row["tier1_real"])
    by_tier2 = sum(1 for row in flawed
                   if row["tier2_real"] and not row["tier1_real"])
    return collections.OrderedDict([
        ("known_uafs", len(flawed)),
        ("tier1_pairs", total["tier1_pairs"]),
        ("tier1_real_pairs", total["tier1_real"]),
        ("tier1_false_pairs", total["tier1_pairs"] - total["tier1_real"]),
        ("tier2_pairs", total["tier2_pairs"]),
        ("tier2_real_pairs", total["tier2_real"]),
        ("tier2_false_pairs", total["tier2_pairs"] - total["tier2_real"]),
        ("uafs_found_by_tier1", by_tier1),
        ("uafs_found_only_by_tier2", by_tier2),
        ("uafs_missed", len(flawed) - by_tier1 - by_tier2),
        ("fixed_units_with_a_pair", sum(
            1 for row in rows if row["variant"] == "fixed"
            and row["tier1_pairs"] + row["tier2_pairs"])),
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("facts_dir", type=pathlib.Path)
    parser.add_argument("labels_csv", type=pathlib.Path)
    parser.add_argument("flaws_csv", type=pathlib.Path)
    parser.add_argument("output_csv", type=pathlib.Path)
    add_switches(parser)
    args = parser.parse_args()

    rows = evaluate(args.facts_dir, args.labels_csv, args.flaws_csv,
                    options_from(args))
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
