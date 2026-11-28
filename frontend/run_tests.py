#!/usr/bin/env python3
"""Run the pair frontend on the small test cases in frontend/tests.

Usage: run_tests.py <plugin .so> <work dir>

Each test case marks the pairs it expects in comments:

    free(p);        /* free a */
    return *p;      /* use a tier 1 */

A line can hold both comments when a free is also a use, as in a double
free. A use can be limited to one switch setting: "only --no-kill" expects
the pair just when that switch is given, "except --no-externs" expects it
unless that switch is given. Each case runs with the default settings and
with every switch its comments mention. The reported pairs must match
exactly.
"""

import argparse
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from find_pairs import find_pairs  # noqa: E402
from pairs_core import Options  # noqa: E402

FREE_RE = re.compile(r"/\* free (\w+) \*/")
USE_RE = re.compile(
    r"/\* use (\w+) tier (\d)(?: (only|except) (--[\w-]+))? \*/")


def expectations(source):
    """Return ({name: free line}, [(name, line, tier, mode, switch)])."""
    frees, uses = {}, []
    for number, text in enumerate(source.read_text().splitlines(), start=1):
        match = FREE_RE.search(text)
        if match:
            frees[match.group(1)] = number
        match = USE_RE.search(text)
        if match:
            uses.append((match.group(1), number, int(match.group(2)),
                         match.group(3), match.group(4)))
    return frees, uses


def expected_pairs(frees, uses, switch):
    pairs = set()
    for name, line, tier, mode, wanted in uses:
        if mode == "only" and switch != wanted:
            continue
        if mode == "except" and switch == wanted:
            continue
        pairs.add((frees[name], line, tier))
    return pairs


def options_for(switch):
    if switch is None:
        return Options()
    if switch.startswith("--no-"):
        return Options(**{switch[len("--no-"):]: False})
    return Options(**{switch[len("--"):]: True})


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("plugin", type=pathlib.Path)
    parser.add_argument("work_dir", type=pathlib.Path)
    args = parser.parse_args()

    failures = runs = 0
    for source in sorted((HERE / "tests").glob("*.c")):
        facts = args.work_dir / (source.stem + ".json")
        subprocess.run([str(HERE / "c_to_facts.sh"), str(args.plugin),
                        str(facts), str(source)], check=True)
        frees, uses = expectations(source)
        switches = [None] + sorted({use[4] for use in uses if use[4]})
        for switch in switches:
            runs += 1
            found = {(pair["free"]["line"], pair["use"]["line"], pair["tier"])
                     for pair in find_pairs([str(facts)], options_for(switch))
                     if os.path.basename(pair["use"]["file"]) == source.name}
            wanted = expected_pairs(frees, uses, switch)
            status = "ok" if found == wanted else "FAIL"
            failures += found != wanted
            print("%-4s %-22s %s" % (status, source.stem, switch or "default"))
            if found != wanted:
                print("       expected (free line, use line, tier): %s"
                      % sorted(wanted))
                print("       reported (free line, use line, tier): %s"
                      % sorted(found))
    print("%d runs, %d failures" % (runs, failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
