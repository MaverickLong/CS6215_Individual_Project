#!/usr/bin/env python3
"""Summarise the agent runs on the real-world subjects.

Usage: report_projects.py <frontend results dir> <agent results dir>
                          <reference csv> <cred csv> <output dir>

Writes projects.csv with the counts per subject next to the numbers the CRED
paper reports, and references.csv with what happened to every reference
point. Tier 1 pairs are reported as they are. Tier 2 pairs are reported when
the agent keeps them or gives no verdict. The outcomes are defined in
score_juliet.py.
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

from check_references import chain_lines  # noqa: E402
from score_juliet import outcome  # noqa: E402


def load_cases(run_dir):
    return [json.loads(path.read_text())
            for path in sorted((run_dir / "cases").glob("*.json"))]


def write_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def subject_row(subject, frontend, cases, cred):
    """Count the pairs and free sites of one subject at every step."""
    counts = collections.Counter()
    sites = collections.defaultdict(set)
    for bundle in frontend["free_sites"]:
        site = (bundle["free"]["file"], bundle["free"]["line"])
        for use in bundle["uses"]:
            counts["tier%d" % use["tier"]] += 1
            sites["tier%d" % use["tier"]].add(site)
    for case in cases:
        site = (case["free"]["file"], case["free"]["line"])
        for use in case["uses"]:
            result = outcome(use)
            counts[result] += 1
            sites[result].add(site)
    reported = sites["tier1"] | sites["kept"] | sites["unresolved"]
    return collections.OrderedDict([
        ("subject", subject),
        ("tier1_pairs", counts["tier1"]),
        ("tier2_pairs", counts["tier2"]),
        ("tier2_free_sites", len(sites["tier2"])),
        ("agent_cases", len(cases)),
        ("agent_kept_pairs", counts["kept"]),
        ("agent_kept_free_sites", len(sites["kept"])),
        ("agent_rejected_pairs", counts["rejected"]),
        ("agent_unverified_pairs", counts["unverified"]),
        ("agent_unresolved_pairs", counts["unresolved"]),
        ("reported_pairs", counts["tier1"] + counts["kept"]
         + counts["unresolved"]),
        ("reported_free_sites", len(reported)),
        ("cred_candidate_pairs", cred.get("candidate_pairs", "")),
        ("cred_warnings", cred.get("warnings", "")),
        ("cred_bugs", cred.get("bugs", "")),
    ])


def reference_row(point, frontend, cases):
    """Say what the frontend and the agent did with a reference point."""
    free = (point["free_file"], int(point["free_line"]))
    use = (point["use_file"], int(point["use_line"]))

    def covers(pair):
        return free in chain_lines(pair["free_chain"]) and \
            use in chain_lines(pair["use_chain"])

    tiers = {pair["tier"] for bundle in frontend["free_sites"]
             for pair in bundle["uses"] if covers(pair)}
    outcomes = {outcome(pair) for case in cases for pair in case["uses"]
                if covers(pair)}
    if not tiers:
        final = "not a candidate"
    elif 1 in tiers:
        final = "reported, tier 1"
    elif "kept" in outcomes:
        final = "reported, kept by the agent"
    elif "unresolved" in outcomes:
        final = "reported, unresolved"
    elif "unverified" in outcomes:
        final = "not reported, the witness did not hold"
    elif outcomes:
        final = "rejected by the agent"
    else:
        final = "candidate, not judged"
    return collections.OrderedDict(
        list(point.items()) + [
            ("frontend", "tier %d" % min(tiers) if tiers else "no"),
            ("final", final)])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("frontend_dir", type=pathlib.Path)
    parser.add_argument("agent_dir", type=pathlib.Path)
    parser.add_argument("reference_csv", type=pathlib.Path)
    parser.add_argument("cred_csv", type=pathlib.Path)
    parser.add_argument("output_dir", type=pathlib.Path)
    args = parser.parse_args()

    with args.cred_csv.open() as handle:
        cred = {row["subject"]: row for row in csv.DictReader(handle)}
    with args.reference_csv.open() as handle:
        points = list(csv.DictReader(handle))

    frontend, cases = {}, {}
    for subject in cred:
        frontend[subject] = json.loads(
            (args.frontend_dir / subject / "pairs.json").read_text())
        cases[subject] = load_cases(args.agent_dir / subject)
    rows = [subject_row(subject, frontend[subject], cases[subject],
                        cred[subject]) for subject in cred]
    references = [reference_row(point, frontend[point["subject"]],
                                cases[point["subject"]])
                  for point in points]

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "projects.csv", rows)
    write_csv(args.output_dir / "references.csv", references)
    lines = []
    for row in rows:
        lines.append(
            "%-8s tier 1 %d, tier 2 %d pairs at %d free sites; agent kept "
            "%d pairs at %d free sites, rejected %d, unverified %d, "
            "unresolved %d; reported %d pairs at %d free sites; CRED %s "
            "warnings, %s bugs"
            % (row["subject"], row["tier1_pairs"], row["tier2_pairs"],
               row["tier2_free_sites"], row["agent_kept_pairs"],
               row["agent_kept_free_sites"], row["agent_rejected_pairs"],
               row["agent_unverified_pairs"],
               row["agent_unresolved_pairs"], row["reported_pairs"],
               row["reported_free_sites"], row["cred_warnings"],
               row["cred_bugs"]))
    for row in references:
        lines.append("%-8s %-16s %s:%s -> %s:%s  frontend %s, %s" % (
            row["subject"], row["source"], row["free_file"],
            row["free_line"], row["use_file"], row["use_line"],
            row["frontend"], row["final"]))
    text = "\n".join(lines) + "\n"
    (args.output_dir / "projects.txt").write_text(text)
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
