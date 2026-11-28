#!/usr/bin/env python3
"""Summarise the SARIF files that scan-build writes for one project.

Prints the number of warnings per checker, then every memory-lifetime warning
(use after free and double free) with its location.

Usage: sarif_summary.py <scan-build output dir> [--csv FILE] [--root DIR]
"""

import argparse
import collections
import csv
import json
import pathlib
import sys

LIFETIME_MESSAGES = {
    "Use of memory after it is freed": "use-after-free",
    "Attempt to free released memory": "double-free",
}


def load_results(root, strip_prefix):
    """Yield (checker, message, file, line) for every distinct result."""
    seen = set()
    for path in sorted(root.rglob("*.sarif")):
        data = json.loads(path.read_text())
        for run in data.get("runs", []):
            for result in run.get("results", []):
                location = result["locations"][0]["physicalLocation"]
                uri = location["artifactLocation"]["uri"]
                uri = uri.removeprefix("file://").removeprefix(strip_prefix)
                line = location["region"]["startLine"]
                key = (result.get("ruleId", "?"), result["message"]["text"],
                       uri, line)
                if key not in seen:
                    seen.add(key)
                    yield key


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("output_dir", type=pathlib.Path)
    parser.add_argument("--csv", type=pathlib.Path)
    parser.add_argument("--root", default="",
                        help="build directory to strip from reported paths")
    opts = parser.parse_args()

    strip_prefix = opts.root.rstrip("/") + "/" if opts.root else ""
    results = sorted(load_results(opts.output_dir, strip_prefix))
    sarif_files = len(list(opts.output_dir.rglob("*.sarif")))
    by_checker = collections.Counter(checker for checker, *_ in results)
    print("sarif files: %d, distinct warnings: %d"
          % (sarif_files, len(results)))
    for checker, count in by_checker.most_common():
        print("  %4d  %s" % (count, checker))

    lifetime = [(LIFETIME_MESSAGES[message], uri, line)
                for _, message, uri, line in results
                if message in LIFETIME_MESSAGES]
    print("memory-lifetime warnings: %d" % len(lifetime))
    for kind, uri, line in lifetime:
        print("  %-14s %s:%d" % (kind, uri, line))

    if opts.csv:
        opts.csv.parent.mkdir(parents=True, exist_ok=True)
        with opts.csv.open("w", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["checker", "message", "file", "line"])
            writer.writerows(results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
