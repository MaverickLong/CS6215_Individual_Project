#!/usr/bin/env python3
"""Measure the effect of every switch of the pair frontend.

Usage: ablation.py <facts root> <labels csv> <reference csv> <output csv>

The facts root holds one directory per real-world subject and one named
juliet. Each row of the output is one configuration: the default, the
default with one pruning rule switched off, or the default with one
extension switched on. It gives the Juliet score, the number of reference
points reported, and the pairs and free sites per subject.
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


def configurations():
    yield "default", Options()
    for name in SWITCHES:
        yield "no " + name, Options(**{name: False})
    for name in EXTENSIONS:
        yield "with " + name, Options(**{name: True})


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("facts_root", type=pathlib.Path)
    parser.add_argument("labels_csv", type=pathlib.Path)
    parser.add_argument("reference_csv", type=pathlib.Path)
    parser.add_argument("output_csv", type=pathlib.Path)
    args = parser.parse_args()

    with args.reference_csv.open() as handle:
        references = list(csv.DictReader(handle))

    rows = []
    for label, options in configurations():
        juliet = summarise(evaluate(args.facts_root / "juliet",
                                    args.labels_csv, options))
        row = {
            "configuration": label,
            "juliet_found_tier1": juliet["flawed_found_by_tier1"],
            "juliet_found_tier2_only": juliet["flawed_found_by_tier2_only"],
            "juliet_missed": juliet["flawed_missed"],
            "juliet_false_alarms": juliet["fixed_flagged_by_tier1"] +
            juliet["fixed_flagged_by_tier2_only"],
        }
        reported = 0
        for subject in SUBJECTS:
            files = collect_fact_files([args.facts_root / subject])
            pairs = find_pairs(files, options, "/tmp/build/%s/" % subject)
            counts = count(pairs)
            row[subject + "_pairs"] = counts["pairs"]
            row[subject + "_tier1_pairs"] = counts["tier1_pairs"]
            row[subject + "_free_sites"] = counts["free_sites"]
            bundles = bundle(pairs)
            reported += sum(
                1 for point in references if point["subject"] == subject and
                find_tier(bundles,
                          (point["free_file"], int(point["free_line"])),
                          (point["use_file"], int(point["use_line"]))))
        row["references_reported"] = reported
        rows.append(row)
        print("%-16s juliet %d+%d of %d, false alarms %d, references %d of "
              "%d, pairs %s" % (
                  label, row["juliet_found_tier1"],
                  row["juliet_found_tier2_only"],
                  juliet["flawed_units"], row["juliet_false_alarms"],
                  reported, len(references),
                  " ".join("%s=%d" % (subject, row[subject + "_pairs"])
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
