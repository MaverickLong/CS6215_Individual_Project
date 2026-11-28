#!/usr/bin/env python3
"""Run the Clang Static Analyzer baseline on the Juliet CWE-416 C test cases.

Each file is analysed unmodified as its own translation unit. A use-after-free
warning is attributed to the function that contains it: Juliet names flawed
functions "*bad*" and fixed functions "*good*", so a warning in a flawed
function is a true positive and a warning in a fixed function is a false
positive.

Usage: csa_juliet.py <juliet C dir> <output csv> [--clang PATH]
"""

import argparse
import collections
import concurrent.futures
import csv
import pathlib
import re
import subprocess
import sys

CWE_DIR = "testcases/CWE416_Use_After_Free"
SUPPORT_DIR = "testcasesupport"
CASE_RE = re.compile(r"^(?P<case>.+_\d+)[a-e]?\.c$")
WARNING_RE = re.compile(
    r"^(?P<file>[^:]+):(?P<line>\d+):\d+: warning: (?P<msg>.*) "
    r"\[(?P<checker>[\w.]+)\]$")
ERROR_RE = re.compile(r"^[^:]+:\d+:\d+: (?:fatal )?error: ")
# Juliet function definitions start in column 0 and end the line with ")".
FUNCTION_RE = re.compile(r"^[A-Za-z_][\w \*]*?\b(?P<name>\w+)\([^;]*\)\s*$")
UAF_MESSAGES = ("Use of memory after it is freed",)


def group_cases(cwe_dir):
    """Map each test-case id to the sorted list of its C files."""
    cases = collections.defaultdict(list)
    for path in sorted(cwe_dir.glob("*.c")):
        match = CASE_RE.match(path.name)
        if match:
            cases[match.group("case")].append(path)
    return cases


def enclosing_functions(path):
    """Return a list giving, for each 1-based line, its enclosing function."""
    owner, current = [None], None
    for text in path.read_text(errors="replace").splitlines():
        match = FUNCTION_RE.match(text)
        if match:
            current = match.group("name")
        owner.append(current)
    return owner


def analyse(clang, support_dir, path):
    """Return (flawed-code warnings, fixed-code warnings, other, errors)."""
    cmd = [clang, "--analyze", "-Xclang", "-analyzer-output=text",
           "-o", "/dev/null", "-I", str(support_dir), str(path)]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    owner = enclosing_functions(path)
    flawed, fixed, other, errors = [], [], [], 0
    for line in proc.stderr.splitlines():
        if ERROR_RE.match(line):
            errors += 1
        match = WARNING_RE.match(line)
        if not match or match.group("msg") not in UAF_MESSAGES:
            continue
        function = owner[int(match.group("line"))] or ""
        where = "%s:%s:%s" % (path.name, match.group("line"), function)
        if "bad" in function.lower():
            flawed.append(where)
        elif "good" in function.lower():
            fixed.append(where)
        else:
            other.append(where)
    return flawed, fixed, other, errors


def run_case(args):
    clang, support_dir, case, files = args
    row = {"case": case, "files": len(files), "flawed_code_warnings": [],
           "fixed_code_warnings": [], "unattributed_warnings": [],
           "compile_errors": 0}
    for path in files:
        flawed, fixed, other, errors = analyse(clang, support_dir, path)
        row["flawed_code_warnings"] += flawed
        row["fixed_code_warnings"] += fixed
        row["unattributed_warnings"] += other
        row["compile_errors"] += errors
    for key in ("flawed_code_warnings", "fixed_code_warnings",
                "unattributed_warnings"):
        row[key] = ";".join(row[key])
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("juliet_c_dir", type=pathlib.Path)
    parser.add_argument("output_csv", type=pathlib.Path)
    parser.add_argument("--clang", default="clang")
    opts = parser.parse_args()

    cases = group_cases(opts.juliet_c_dir / CWE_DIR)
    support_dir = opts.juliet_c_dir / SUPPORT_DIR
    jobs = [(opts.clang, support_dir, case, files)
            for case, files in sorted(cases.items())]
    with concurrent.futures.ThreadPoolExecutor() as pool:
        rows = list(pool.map(run_case, jobs))

    opts.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with opts.output_csv.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    detected = sum(1 for row in rows if row["flawed_code_warnings"])
    false_alarms = sum(1 for row in rows if row["fixed_code_warnings"])
    unattributed = sum(1 for row in rows if row["unattributed_warnings"])
    errors = sum(row["compile_errors"] for row in rows)
    print("cases: %d" % len(rows))
    print("cases with a warning in flawed code (detected): %d" % detected)
    print("cases with no warning in flawed code (missed): %d"
          % (len(rows) - detected))
    print("cases with a warning in fixed code (false alarm): %d"
          % false_alarms)
    print("cases with an unattributed warning: %d" % unattributed)
    print("compile errors: %d" % errors)
    return 1 if errors or unattributed else 0


if __name__ == "__main__":
    sys.exit(main())
