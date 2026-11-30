#!/usr/bin/env python3
"""Check what the stored agent results can and cannot show.

Usage: audit.py <agent results dir> <units dir> <labels csv> <output txt>

Three checks. All of them read files that are kept in the repository.

1. The label cue. The stripped Juliet units keep a hint of their variant: a
   fixed unit holds more generated function names than a flawed one. The
   script counts the names, applies the rule "at most two names means
   flawed" to the units and to the pairs of the run without pruning, and
   sets what the rule would report next to what the agent reported.
2. Recognition. It counts the Juliet transcripts in which the model names
   the suite.
3. Shared witnesses. One verdict may cover several uses with one witness,
   and the witness check only asks for a use step of one of them. The script
   counts the kept pairs whose witness has no use step on their own use
   chain, and what the reviewer did with them.
"""

import collections
import csv
import json
import pathlib
import re
import statistics
import sys
import tarfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from facts_index import chain_points, same_file  # noqa: E402
from review import load_reviews  # noqa: E402
from score_juliet import outcome  # noqa: E402

NAME_RE = re.compile(r"\bfunc_\d+\b")
SUITE_RE = re.compile(r"juliet", re.IGNORECASE)
JULIET_RUNS = ("juliet", "juliet_unpruned", "juliet_unpruned_all")
PASSES = (("first agent", "transcripts.tar.gz"),
          ("reviewer", "review_transcripts.tar.gz"))
MOST_NAMES_OF_A_FLAWED_UNIT = 2


def unit_shapes(units_dir):
    """Return {unit: (distinct function names, lines)}."""
    shapes = {}
    for unit in sorted(path for path in units_dir.iterdir()
                       if path.is_dir()):
        names, lines = set(), 0
        for path in sorted(unit.rglob("*")):
            if path.is_file():
                text = path.read_text(errors="replace")
                names |= set(NAME_RE.findall(text))
                lines += text.count("\n")
        shapes[unit.name] = (len(names), lines)
    return shapes


def cue_lines(agent_dir, units_dir, labels_csv):
    """Describe the cue and what a rule built on it would report."""
    with labels_csv.open() as handle:
        variant = {row["unit"]: row["variant"]
                   for row in csv.DictReader(handle)}
    shapes = unit_shapes(units_dir)
    lines = ["label cue: distinct generated function names per unit"]
    wrong = []
    for kind in ("flawed", "fixed"):
        units = [unit for unit in shapes if variant[unit] == kind]
        tally = collections.Counter(shapes[unit][0] for unit in units)
        lengths = [shapes[unit][1] for unit in units]
        lines.append("  %s units: %s; lines min %d, median %d, max %d" % (
            kind, ", ".join("%d with %d" % (tally[count], count)
                            for count in sorted(tally)),
            min(lengths), statistics.median(lengths), max(lengths)))
    for unit, (names, _) in sorted(shapes.items()):
        guess = "flawed" if names <= MOST_NAMES_OF_A_FLAWED_UNIT else "fixed"
        if guess != variant[unit]:
            wrong.append(unit)
    lines.append("  the rule 'at most %d names means flawed' is right on %d "
                 "of %d units, wrong on: %s" % (
                     MOST_NAMES_OF_A_FLAWED_UNIT, len(shapes) - len(wrong),
                     len(shapes), ", ".join(wrong) or "none"))

    with (agent_dir / "juliet_unpruned_all" / "scored.csv").open() as handle:
        pairs = list(csv.DictReader(handle))
    rule, agent, where = (collections.Counter() for _ in range(3))
    for pair in pairs:
        real = pair["real"] == "1"
        accepted = shapes[pair["unit"]][0] <= MOST_NAMES_OF_A_FLAWED_UNIT
        kept = pair["outcome"] in ("kept", "unresolved")
        rule["false kept" if accepted and not real else
             "real lost" if real and not accepted else "right"] += 1
        agent["false kept" if kept and not real else
              "real lost" if real and not kept else "right"] += 1
        if not real and not kept:
            where[variant[pair["unit"]]] += 1
    lines.append("  on the %d pairs of the run without pruning, both tiers:"
                 % len(pairs))
    for name, tally in (("the rule", rule), ("the first agent", agent)):
        lines.append("    %s: false pairs kept %d, real pairs lost %d" % (
            name, tally["false kept"], tally["real lost"]))
    lines.append("    false pairs the first agent rejects: %d in flawed "
                 "units, %d in fixed units" % (
                     where["flawed"], where["fixed"]))
    return lines, variant


def recognition_lines(agent_dir, variant):
    """Count the transcripts in which the model names the suite."""
    lines = ["recognition: Juliet transcripts in which the model writes "
             "'Juliet'"]
    total, named, by_variant = 0, 0, collections.Counter()
    for label, archive in PASSES:
        count, hits = 0, 0
        for run in JULIET_RUNS:
            with tarfile.open(agent_dir / run / archive) as tar:
                for member in tar.getmembers():
                    name = pathlib.PurePath(member.name).name
                    if not member.isfile() or name.startswith("._"):
                        continue
                    messages = json.load(tar.extractfile(member))
                    count += 1
                    if any(message.get("role") == "assistant"
                           and SUITE_RE.search(json.dumps(message))
                           for message in messages):
                        hits += 1
                        by_variant[variant[name[:len("unit_000")]]] += 1
        lines.append("  %s: %d of %d" % (label, hits, count))
        total, named = total + count, named + hits
    lines.append("  both passes: %d of %d, %d in flawed units and %d in "
                 "fixed units" % (named, total, by_variant["flawed"],
                                  by_variant["fixed"]))
    return lines


def witness_lines(agent_dir):
    """Count the kept pairs that have no use step of their own."""
    lines = ["shared witnesses: kept pairs with no use step on their own "
             "use chain"]
    kept_total, bare_total, other_copy = 0, 0, []
    for run in sorted(path for path in agent_dir.iterdir()
                      if (path / "cases").is_dir()):
        reviews = load_reviews(run)
        for path in sorted((run / "cases").glob("*.json")):
            case = json.loads(path.read_text())
            kept = [use for use in case["uses"] if outcome(use) == "kept"]
            bare = [use for use in kept if not any(
                step["kind"] == "use"
                and chain_points([(None, step["file"], step["line"])])
                <= chain_points(use["use_chain"])
                for step in use["witness"])]
            kept_total, bare_total = (kept_total + len(kept),
                                      bare_total + len(bare))
            # The check compares base names. Look for a use step that only
            # fits the pair because of that.
            other_copy += [
                "%s %s %s" % (run.name, case["id"], use["id"])
                for use in kept if use not in bare and not any(
                    step["kind"] == "use" and step["line"] == line
                    and same_file(step["file"], file)
                    for step in use["witness"]
                    for _, file, line in use["use_chain"])]
            if bare:
                tally = collections.Counter(
                    reviews.get((case["id"], use["id"]), "not reviewed")
                    for use in bare)
                lines.append("  %s %s, free at %s:%d: %d of %d kept pairs; "
                             "reviewer: %s" % (
                                 run.name, case["id"], case["free"]["file"],
                                 case["free"]["line"], len(bare), len(kept),
                                 ", ".join("%d %s" % (tally[key], key)
                                           for key in sorted(tally))))
    lines.append("  all runs: %d of %d kept pairs" % (bare_total, kept_total))
    lines.append("  kept pairs whose use step names another copy of the "
                 "file: %d (%s)" % (len(other_copy),
                                    ", ".join(other_copy) or "none"))
    return lines


def main(argv):
    if len(argv) != 5:
        print(__doc__, file=sys.stderr)
        return 2
    agent_dir, units_dir, labels_csv, output = map(pathlib.Path, argv[1:])
    lines, variant = cue_lines(agent_dir, units_dir, labels_csv)
    lines += recognition_lines(agent_dir, variant)
    lines += witness_lines(agent_dir)
    text = "\n".join(lines) + "\n"
    output.write_text(text)
    print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
