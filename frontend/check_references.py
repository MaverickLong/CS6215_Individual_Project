#!/usr/bin/env python3
"""Check which known (free, use) points the frontend reports.

Usage: check_references.py <reference csv> <pairs dir> <output csv>

The reference points are the bugs the CRED paper shows and the warnings of
the baseline. A point counts as reported when a pair has the free line on its
free chain and the use line on its use chain. The chains include the call
sites between the common caller and the leaf, because the baseline reports a
use at the call that passes the freed pointer, not inside the callee.
"""

import argparse
import csv
import json
import os
import pathlib
import sys


def chain_lines(steps):
    return {(os.path.basename(file), line) for _, file, line in steps}


def find_tier(bundles, free, use):
    """Return the best tier of a pair that covers the two points, or 0."""
    best = 0
    for bundle in bundles:
        for pair in bundle["uses"]:
            if free in chain_lines(pair["free_chain"]) and \
                    use in chain_lines(pair["use_chain"]):
                best = pair["tier"] if not best else min(best, pair["tier"])
    return best


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("reference_csv", type=pathlib.Path)
    parser.add_argument("pairs_dir", type=pathlib.Path)
    parser.add_argument("output_csv", type=pathlib.Path)
    args = parser.parse_args()

    loaded = {}
    rows = []
    with args.reference_csv.open() as handle:
        for point in csv.DictReader(handle):
            subject = point["subject"]
            if subject not in loaded:
                path = args.pairs_dir / subject / "pairs.json"
                loaded[subject] = json.loads(path.read_text())["free_sites"]
            tier = find_tier(
                loaded[subject],
                (point["free_file"], int(point["free_line"])),
                (point["use_file"], int(point["use_line"])))
            point["reported"] = "tier %d" % tier if tier else "no"
            rows.append(point)

    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print("%-8s %-16s %s:%s -> %s:%s  %s" % (
            row["subject"], row["source"], row["free_file"], row["free_line"],
            row["use_file"], row["use_line"], row["reported"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
