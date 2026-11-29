#!/usr/bin/env python3
"""Test the mechanical checks of the agents on a small C file.

Usage: run_tests.py <plugin .so> <work dir>

The facts of agent/tests/order.c are built with the fact extractor of the
frontend. Each test is a witness of the first agent or a review of the
second, and the problem the check must report for it, or no problem at all.
"""

import argparse
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from facts_index import FactsIndex  # noqa: E402
from review import check_review  # noqa: E402

SOURCE = "order.c"
FREE, USES = {(SOURCE, 9)}, {(SOURCE, 10), (SOURCE, 4), (SOURCE, 8),
                             (SOURCE, 12), (SOURCE, 13)}


def step(function, line, kind="other", callee=""):
    return {"file": SOURCE, "line": line, "function": function,
            "kind": kind, "callee": callee}


# name, witness, text the reported problems must contain ("" for none)
TESTS = [
    ("valid path through a call",
     [step("order", 9, "free"), step("order", 10, "call", "sink"),
      step("sink", 4, "use")], ""),
    ("use before the free in the same call",
     [step("order", 9, "free"), step("order", 8, "use")],
     "cannot execute after line 9"),
    ("use listed before the free",
     [step("order", 8, "use"), step("order", 9, "free")],
     "comes before the free step"),
    ("later line in a loop",
     [step("order", 9, "free"), step("order", 13, "use"),
      step("order", 12, "use")], ""),
    ("call that does not exist",
     [step("order", 9, "free"), step("order", 12, "call", "sink"),
      step("sink", 4, "use")], "no call at"),
    ("call to another callee",
     [step("order", 9, "free"), step("order", 10, "call", "malloc"),
      step("sink", 4, "use")], "goes to sink"),
    ("line outside the function",
     [step("order", 9, "free"), step("sink", 12, "use")],
     "is not inside sink"),
    ("unknown function",
     [step("order", 9, "free"), step("nothing", 4, "use")],
     "no function nothing"),
    ("free at another line",
     [step("order", 10, "free"), step("order", 12, "use")],
     "is not the free site"),
    ("no use step",
     [step("order", 9, "free")], "no valid step of kind use"),
]


def review(decision, uses=("U1",), explanation="because", evidence=None):
    entry = {"uses": list(uses), "decision": decision,
             "explanation": explanation}
    if evidence:
        entry["evidence"] = dict(zip(("function", "line"), evidence),
                                 file=SOURCE)
    return entry


KEPT = [{"id": "U1"}, {"id": "U2"}]
# name, reviews, text the reported problems must contain ("" for none)
REVIEW_TESTS = [
    ("confirm one and refute one with evidence",
     [review("confirmed"),
      review("refuted", ["U2"], evidence=("order", 9))], ""),
    ("refutation without evidence",
     [review("confirmed"), review("refuted", ["U2"])], "needs evidence"),
    ("evidence outside its function",
     [review("confirmed"),
      review("refuted", ["U2"], evidence=("sink", 12))],
     "is not inside sink"),
    ("a use without a review", [review("confirmed")], "no review for: U2"),
    ("a use reviewed twice",
     [review("confirmed", ["U1", "U2"]), review("confirmed")],
     "already has a review"),
    ("no explanation",
     [review("confirmed", ["U1", "U2"], explanation="")],
     "an explanation is needed"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("plugin", type=pathlib.Path)
    parser.add_argument("work_dir", type=pathlib.Path)
    args = parser.parse_args()

    facts = args.work_dir / "order.json"
    subprocess.run([str(HERE.parent / "frontend" / "c_to_facts.sh"),
                    str(args.plugin), str(facts),
                    str(HERE / "tests" / SOURCE), "-w"], check=True)
    index = FactsIndex([str(facts)], lambda path: pathlib.Path(path).name)

    failures = 0
    for name, witness, expected in TESTS:
        problems = index.check_witness(witness, FREE, USES)
        ok = not problems if not expected else \
            any(expected in problem for problem in problems)
        failures += not ok
        print("%-4s %s" % ("ok" if ok else "FAIL", name))
        if not ok:
            print("     got: %s" % (problems or "no problem"))
    for name, reviews, expected in REVIEW_TESTS:
        _, problems = check_review(KEPT, reviews, index)
        ok = not problems if not expected else \
            any(expected in problem for problem in problems)
        failures += not ok
        print("%-4s %s" % ("ok" if ok else "FAIL", name))
        if not ok:
            print("     got: %s" % (problems or "no problem"))
    print("%d tests, %d failures" % (len(TESTS) + len(REVIEW_TESTS),
                                     failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
