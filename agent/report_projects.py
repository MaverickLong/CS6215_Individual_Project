#!/usr/bin/env python3
"""Summarise the agent runs on the real-world subjects.

Usage: report_projects.py <frontend results dir> <agent results dir>
                          <reference csv> <cred csv> <output dir>
                          [--probe SUBJECT=RUN_DIR ...] [--triage CSV]

Writes projects.csv with the counts per subject next to the numbers the CRED
paper reports, and references.csv with what happened to every reference
point. Tier 1 pairs are reported as they are. Tier 2 pairs are reported when
the agent keeps them or gives no verdict. The outcomes are defined in
score_juliet.py. When a run has reviews, the counts are given a second time
with the pairs the reviewer refuted taken out.

A probe is an extra agent run on pairs that the pruning rules remove. It
does not change the counts. It only tells what the agent says about a
reference point that the frontend pruned.

The triage file holds free sites that were checked by hand. A site is real,
false or twin. A twin site is the copy of a real site in a file that the
program at hand does not link, so none of its pairs is correctly located.
For a real site the file can list which uses are real and which only name
the twin copy of code that is compiled into two programs. With it the
report counts the kept and the refuted pairs by their hand label.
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
from review import load_reviews  # noqa: E402
from score_juliet import outcome  # noqa: E402

LABELS = ("real", "twin", "false", "unlabelled", "unchecked")


def load_cases(run_dir):
    return [json.loads(path.read_text())
            for path in sorted((run_dir / "cases").glob("*.json"))]


def write_csv(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def pair_label(entry, use):
    """The hand label of one pair, given the triage entry of its site."""
    if entry is None:
        return "unchecked"
    if entry["verdict"] == "twin":
        return "twin"  # the free itself is in the copy that is not linked
    if entry["verdict"] != "real":
        return "false"
    real, twin = entry["real_uses"].split(), entry["twin_uses"].split()
    if not real:
        return "unlabelled"  # the site is real, its pairs are not labelled
    name = "%s:%d" % (use["use"]["file"], use["use"]["line"])
    if real == ["*"] or name in real:
        return "real"
    return "twin" if name in twin else "false"


def subject_row(subject, frontend, cases, reviews, cred, triage):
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
            if result != "kept":
                continue
            label = pair_label(triage.get(site), use)
            counts["kept_" + label] += 1
            if reviews.get((case["id"], use["id"])) == "refuted":
                counts["refuted"] += 1
                counts["refuted_" + label] += 1
            else:
                sites["confirmed"].add(site)

    def site_counts(reported):
        checked = collections.Counter(
            triage[site]["verdict"] if site in triage else "unchecked"
            for site in reported)
        dropped = sum(1 for site, entry in triage.items()
                      if entry["verdict"] == "real" and site not in reported
                      and site in sites["tier2"])
        return checked, dropped

    before = sites["tier1"] | sites["kept"] | sites["unresolved"]
    after = sites["tier1"] | sites["confirmed"] | sites["unresolved"]
    checked, dropped = site_counts(before)
    checked_after, dropped_after = site_counts(after)
    row = collections.OrderedDict([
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
        ("reported_free_sites", len(before)),
        ("reported_sites_real", checked["real"]),
        ("reported_sites_twin", checked["twin"]),
        ("reported_sites_false", checked["false"]),
        ("reported_sites_unchecked", checked["unchecked"]),
        ("real_sites_dropped", dropped),
    ])
    for label in LABELS:
        row["kept_pairs_" + label] = counts["kept_" + label]
    row["review_refuted_pairs"] = counts["refuted"]
    for label in LABELS:
        row["refuted_pairs_" + label] = counts["refuted_" + label]
    row.update([
        ("reviewed_pairs", counts["tier1"] + counts["kept"]
         - counts["refuted"] + counts["unresolved"]),
        ("reviewed_free_sites", len(after)),
        ("reviewed_sites_real", checked_after["real"]),
        ("reviewed_sites_twin", checked_after["twin"]),
        ("reviewed_sites_false", checked_after["false"]),
        ("reviewed_sites_unchecked", checked_after["unchecked"]),
        ("reviewed_real_sites_dropped", dropped_after),
        ("cred_candidate_pairs", cred.get("candidate_pairs", "")),
        ("cred_warnings", cred.get("warnings", "")),
        ("cred_bugs", cred.get("bugs", "")),
    ])
    return row


def reference_row(point, frontend, cases, reviews, probe):
    """Say what the frontend and the agents did with a reference point."""
    free = (point["free_file"], int(point["free_line"]))
    use = (point["use_file"], int(point["use_line"]))

    def covers(pair):
        return free in chain_lines(pair["free_chain"]) and \
            use in chain_lines(pair["use_chain"])

    tiers = {pair["tier"] for bundle in frontend["free_sites"]
             for pair in bundle["uses"] if covers(pair)}
    outcomes, decisions = set(), set()
    for case in cases:
        for pair in case["uses"]:
            if covers(pair):
                outcomes.add(outcome(pair))
                if outcome(pair) == "kept":
                    decisions.add(reviews.get((case["id"], pair["id"]),
                                              "not reviewed"))
    probed = {outcome(pair) for case in probe for pair in case["uses"]
              if covers(pair)}
    if not tiers and probed:
        final = "pruned by the frontend. In the probe the agent says: " \
            + ", ".join(sorted(probed))
    elif not tiers:
        final = "not a candidate"
    elif 1 in tiers:
        final = "reported, tier 1"
    elif "kept" in outcomes:
        final = "kept by the agent, reviewer: " + ", ".join(sorted(decisions))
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


def describe(row):
    """Render the row of one subject as two lines of text."""
    labels = ", ".join("%d %s" % (row["kept_pairs_" + label], label)
                       for label in LABELS if row["kept_pairs_" + label])
    refuted = ", ".join("%d %s" % (row["refuted_pairs_" + label], label)
                        for label in LABELS if row["refuted_pairs_" + label])
    return [
        "%-8s tier 1 %d, tier 2 %d pairs at %d free sites; agent kept %d "
        "pairs at %d free sites (by hand: %s), rejected %d, unverified %d, "
        "unresolved %d; reported %d pairs at %d free sites, by hand %d "
        "real, %d twin, %d false, %d unchecked, %d real ones dropped; "
        "CRED %s warnings, %s bugs" % (
            row["subject"], row["tier1_pairs"], row["tier2_pairs"],
            row["tier2_free_sites"], row["agent_kept_pairs"],
            row["agent_kept_free_sites"], labels or "none",
            row["agent_rejected_pairs"], row["agent_unverified_pairs"],
            row["agent_unresolved_pairs"], row["reported_pairs"],
            row["reported_free_sites"], row["reported_sites_real"],
            row["reported_sites_twin"], row["reported_sites_false"],
            row["reported_sites_unchecked"], row["real_sites_dropped"],
            row["cred_warnings"], row["cred_bugs"]),
        "%-8s after the review: %d pairs refuted (by hand: %s); reported "
        "%d pairs at %d free sites, by hand %d real, %d twin, %d false, %d "
        "unchecked, %d real ones dropped" % (
            "", row["review_refuted_pairs"], refuted or "none",
            row["reviewed_pairs"], row["reviewed_free_sites"],
            row["reviewed_sites_real"], row["reviewed_sites_twin"],
            row["reviewed_sites_false"], row["reviewed_sites_unchecked"],
            row["reviewed_real_sites_dropped"]),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("frontend_dir", type=pathlib.Path)
    parser.add_argument("agent_dir", type=pathlib.Path)
    parser.add_argument("reference_csv", type=pathlib.Path)
    parser.add_argument("cred_csv", type=pathlib.Path)
    parser.add_argument("output_dir", type=pathlib.Path)
    parser.add_argument("--probe", action="append", default=[],
                        metavar="SUBJECT=RUN_DIR")
    parser.add_argument("--triage", type=pathlib.Path)
    args = parser.parse_args()
    triage = collections.defaultdict(dict)
    if args.triage:
        with args.triage.open() as handle:
            for row in csv.DictReader(handle):
                site = (row["free_file"], int(row["free_line"]))
                triage[row["subject"]][site] = row
    probes = collections.defaultdict(list)
    for entry in args.probe:
        subject, run_dir = entry.split("=", 1)
        probes[subject] += load_cases(pathlib.Path(run_dir))

    with args.cred_csv.open() as handle:
        cred = {row["subject"]: row for row in csv.DictReader(handle)}
    with args.reference_csv.open() as handle:
        points = list(csv.DictReader(handle))

    frontend, cases, reviews = {}, {}, {}
    for subject in cred:
        frontend[subject] = json.loads(
            (args.frontend_dir / subject / "pairs.json").read_text())
        cases[subject] = load_cases(args.agent_dir / subject)
        reviews[subject] = load_reviews(args.agent_dir / subject)
    rows = [subject_row(subject, frontend[subject], cases[subject],
                        reviews[subject], cred[subject], triage[subject])
            for subject in cred]
    references = [
        reference_row(point, frontend[point["subject"]],
                      cases[point["subject"]], reviews[point["subject"]],
                      probes[point["subject"]])
        for point in points]

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "projects.csv", rows)
    write_csv(args.output_dir / "references.csv", references)
    lines = [line for row in rows for line in describe(row)]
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
