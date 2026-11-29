#!/usr/bin/env python3
"""Measure the effect of every switch of the pair frontend.

Usage: ablation.py <facts root> <labels csv> <flaws csv> <reference csv>
                   <output csv>

The facts root holds one directory per real-world subject and one named
juliet. Each row of the output is one configuration: the default, the
default with all four pruning rules switched off, the default with one rule
switched off, or the default with one extension switched on. It gives the
Juliet pairs per tier with the false and missed ones, the number of
reference points reported, and the pairs per tier of every subject.
"""

import argparse
import csv
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from check_references import find_tier  # noqa: E402
from eval_juliet import evaluate, summarise  # noqa: E402
from find_pairs import (EXTENSIONS, SWITCHES, bundle, collect_fact_files,  # noqa: E402
                        count, find_pairs)
from pairs_core import Options  # noqa: E402

SUBJECTS = ("ed", "sed", "gzip", "redis", "phptrace")


PRUNING = ("noreturn", "kill", "temporal", "redefine")


def configurations():
    yield "default", Options()
    yield "no pruning", Options(**{name: False for name in PRUNING})
    for name in SWITCHES:
        yield "no " + name, Options(**{name: False})
    for name in EXTENSIONS:
        yield "with " + name, Options(**{name: True})


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("facts_root", type=pathlib.Path)
    parser.add_argument("labels_csv", type=pathlib.Path)
    parser.add_argument("flaws_csv", type=pathlib.Path)
    parser.add_argument("reference_csv", type=pathlib.Path)
    parser.add_argument("output_csv", type=pathlib.Path)
    args = parser.parse_args()

    with args.reference_csv.open() as handle:
        references = list(csv.DictReader(handle))

    rows = []
    for label, options in configurations():
        juliet = summarise(evaluate(args.facts_root / "juliet",
                                    args.labels_csv, args.flaws_csv,
                                    options))
        row = {
            "configuration": label,
            "juliet_tier1_pairs": juliet["tier1_pairs"],
            "juliet_tier1_false": juliet["tier1_false_pairs"],
            "juliet_tier2_pairs": juliet["tier2_pairs"],
            "juliet_tier2_false": juliet["tier2_false_pairs"],
            "juliet_missed": juliet["uafs_missed"],
        }
        reported = 0
        for subject in SUBJECTS:
            files = collect_fact_files([args.facts_root / subject])
            pairs = find_pairs(files, options, "/tmp/build/%s/" % subject)
            counts = count(pairs)
            row[subject + "_tier1_pairs"] = counts["tier1_pairs"]
            row[subject + "_tier2_pairs"] = counts["tier2_pairs"]
            row[subject + "_free_sites"] = counts["free_sites"]
            bundles = bundle(pairs)
            reported += sum(
                1 for point in references if point["subject"] == subject and
                find_tier(bundles,
                          (point["free_file"], int(point["free_line"])),
                          (point["use_file"], int(point["use_line"]))))
        row["references_reported"] = reported
        rows.append(row)
        print("%-16s juliet tier 1 %d pairs (%d false), tier 2 %d pairs "
              "(%d false), %d missed; references %d of %d; pairs as "
              "tier 1 + tier 2: %s" % (
                  label, row["juliet_tier1_pairs"],
                  row["juliet_tier1_false"], row["juliet_tier2_pairs"],
                  row["juliet_tier2_false"], row["juliet_missed"],
                  reported, len(references),
                  " ".join("%s=%d+%d" % (
                      subject, row[subject + "_tier1_pairs"],
                      row[subject + "_tier2_pairs"])
                      for subject in SUBJECTS)))

    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
