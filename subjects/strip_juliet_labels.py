#!/usr/bin/env python3
"""Produce label-stripped copies of the Juliet CWE-416 C test cases.

Juliet marks its ground truth in the source itself: function names contain
"bad"/"good", comments say "FLAW"/"FIX", and file names carry the CWE number.
An LLM could answer from those hints instead of analysing the code.

Each test case is split into two independent units, one holding only the
flawed code and one holding only the fixed code. In every unit the comments
are removed, the test driver main() is dropped, and every identifier, string
and file name that reveals the label is replaced by a neutral one. Units get
shuffled opaque ids; the mapping back to Juliet is written to a separate
labels file that must be kept away from the analyser.

Juliet also marks the flawed free and the flawed use with comments. Their
positions in the stripped files are written to a flaws file, one free and one
use per flawed unit. It is ground truth as well and is kept away likewise.

Usage: strip_juliet_labels.py <juliet C dir> <output dir> <labels csv>
                              <flaws csv>
"""

import argparse
import collections
import csv
import pathlib
import random
import re
import shutil
import sys

CWE_DIR = "testcases/CWE416_Use_After_Free"
CASE_RE = re.compile(r"^(?P<case>.+_\d+)(?P<part>[a-e]?)\.c$")
TOKEN_RE = re.compile(
    r"//[^\n]*|/\*.*?\*/|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'", re.S)
IDENT_RE = re.compile(r"\b[A-Za-z_]\w*\b")
LABEL_RE = re.compile(r"bad|good|G2B|B2G|CWE", re.I)
HELPER_RE = re.compile(r"^static .*\b(helperBad|helperGood)\(")
# The comments that mark a flaw, and what they mark: the role and how many
# code lines after the comment the marked statement stands. One family has no
# comment on the use: it is the statement after the call of the bad helper.
FLAW_RE = re.compile(
    r"/\*\s*(?:POTENTIAL )?FLAW: (?P<free>Free|Freeing)\b.*?\*/"
    r"|/\*\s*POTENTIAL FLAW: (?P<use>Use)\b.*?\*/"
    r"|/\*\s*(?P<call>Call the bad helper function)\s*\*/", re.S)
FLAW_ROLES = {"free": ("free", 1), "use": ("use", 1), "call": ("use", 2)}
MARK_RE = re.compile(r"^@FLAW(\d+)@$")
SEED = 6215


def select_variant(lines, variant):
    """Keep one side of the OMITBAD/OMITGOOD guards and drop main()."""
    dropped_guard = "OMITGOOD" if variant == "flawed" else "OMITBAD"
    kept, skipping_until = [], None
    for line in lines:
        stripped = line.strip()
        if skipping_until:
            if stripped == skipping_until:
                skipping_until = None
            continue
        if stripped == "#ifdef INCLUDEMAIN":
            break  # the driver runs to the end of the file
        if stripped == "#ifndef " + dropped_guard:
            skipping_until = "#endif /* %s */" % dropped_guard
            continue
        if stripped.startswith(("#ifndef OMIT", "#endif /* OMIT")):
            continue  # guard lines of the side that is kept
        kept.append(line)
    return drop_unused_helpers(kept)


def drop_unused_helpers(lines):
    """Remove helperBad/helperGood definitions that nothing kept calls.

    These helpers sit outside the guards, so the fixed unit would otherwise
    still contain the flawed helper (and vice versa) as dead code.
    """
    text = "\n".join(lines)
    unused = {name for name in ("helperBad", "helperGood")
              if len(re.findall(r"\b%s\b" % name, text)) == 1}
    kept, in_dropped_helper = [], False
    for line in lines:
        if in_dropped_helper:
            # Juliet closes a function with a brace in column 0.
            in_dropped_helper = line.rstrip() != "}"
            continue
        helper = HELPER_RE.match(line)
        if helper and helper.group(1) in unused:
            in_dropped_helper = True
            continue
        kept.append(line)
    return kept


def strip_comments_and_strings(text):
    """Remove comments; blank every string literal except header names."""
    def replace(match):
        token = match.group(0)
        if token.startswith(("//", "/*")):
            return " "
        if token.startswith('"') and not token.endswith('.h"'):
            return '"text"'  # e.g. "Benign, fixed string" marks fixed code
        return token
    return TOKEN_RE.sub(replace, text)


def rename_identifiers(text, names):
    """Replace label-bearing identifiers, sharing `names` across a unit."""
    def replace(match):
        name = match.group(0)
        if not LABEL_RE.search(name):
            return name
        if name not in names:
            names[name] = "func_%d" % (len(names) + 1)
        return names[name]
    return IDENT_RE.sub(replace, text)


def flaw_points(text, stripped):
    """Find the flawed statements of a unit file.

    `text` is the selected source with its comments and `stripped` is the
    final label-stripped text. Stripping only removes and merges blank lines, so
    the n-th code line of one is the n-th code line of the other. Returns
    (role, line) pairs with lines numbered as in `stripped`.
    """
    roles = []

    def mark(match):
        roles.append(FLAW_ROLES[match.lastgroup])
        return "\n@FLAW%d@\n" % (len(roles) - 1)

    marked = strip_comments_and_strings(FLAW_RE.sub(mark, text))
    code_lines = [number for number, line
                  in enumerate(stripped.splitlines(), start=1)
                  if line.strip()]
    points, pending, seen = [], [], 0
    for line in marked.splitlines():
        found = MARK_RE.match(line.strip())
        if found:
            role, distance = roles[int(found.group(1))]
            pending.append([role, distance])
        elif line.strip():
            seen += 1
            for entry in pending:
                entry[1] -= 1
                if entry[1] == 0:
                    points.append((entry[0], code_lines[seen - 1]))
            pending = [entry for entry in pending if entry[1] > 0]
    return points


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("juliet_c_dir", type=pathlib.Path)
    parser.add_argument("output_dir", type=pathlib.Path)
    parser.add_argument("labels_csv", type=pathlib.Path)
    parser.add_argument("flaws_csv", type=pathlib.Path)
    opts = parser.parse_args()

    cases = collections.defaultdict(list)
    for path in sorted((opts.juliet_c_dir / CWE_DIR).glob("*.c")):
        match = CASE_RE.match(path.name)
        if match:
            cases[match.group("case")].append((match.group("part"), path))

    units = [(case, variant) for case in sorted(cases)
             for variant in ("flawed", "fixed")]
    random.Random(SEED).shuffle(units)

    if opts.output_dir.exists():
        shutil.rmtree(opts.output_dir)
    labels, flaws = [], []
    for number, (case, variant) in enumerate(units, start=1):
        unit_id = "unit_%03d" % number
        unit_dir = opts.output_dir / unit_id
        unit_dir.mkdir(parents=True)
        names = {}
        unit_flaws = []
        for part, path in cases[case]:
            lines = path.read_text(errors="replace").splitlines()
            selected = "\n".join(select_variant(lines, variant))
            text = strip_comments_and_strings(selected)
            text = rename_identifiers(text, names)
            text = re.sub(r"\n\s*\n+", "\n\n", text).strip() + "\n"
            name = "part_%s.c" % (part or "a")
            (unit_dir / name).write_text(text)
            unit_flaws += [{"unit": unit_id, "role": role, "file": name,
                            "line": line}
                           for role, line in flaw_points(selected, text)]
        labels.append({"unit": unit_id, "juliet_case": case,
                       "variant": variant})
        if variant == "flawed":  # a fixed unit has no flawed pair
            roles = sorted(flaw["role"] for flaw in unit_flaws)
            if roles != ["free", "use"]:
                sys.exit("%s: expected one free and one use, got %s"
                         % (unit_id, roles))
            flaws += unit_flaws

    write_csv(opts.labels_csv, labels)
    write_csv(opts.flaws_csv, flaws)
    print("wrote %d units (%d flawed, %d fixed) to %s"
          % (len(labels), len(cases), len(cases), opts.output_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
