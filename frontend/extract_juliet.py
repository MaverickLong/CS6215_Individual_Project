#!/usr/bin/env python3
"""Dump the facts of every label-stripped Juliet unit and of the support file.

Usage: extract_juliet.py <stripped units dir> <juliet C dir> <plugin .so>
                         <output dir>

The support file io.c defines printLine and the other helpers the test cases
call. Its facts are joined with every unit, so the frontend learns from the
code, not from a list of names, that these helpers dereference their argument.
"""

import argparse
import concurrent.futures
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent


def to_facts(job):
    plugin, output, source, include = job
    subprocess.run([str(HERE / "c_to_facts.sh"), str(plugin), str(output),
                    str(source), "-I", str(include), "-w"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("units_dir", type=pathlib.Path)
    parser.add_argument("juliet_c_dir", type=pathlib.Path)
    parser.add_argument("plugin", type=pathlib.Path)
    parser.add_argument("output_dir", type=pathlib.Path)
    opts = parser.parse_args()

    support = opts.juliet_c_dir / "testcasesupport"
    jobs = [(opts.plugin, opts.output_dir / "support" / "io.json",
             support / "io.c", support)]
    for source in sorted(opts.units_dir.glob("unit_*/*.c")):
        output = opts.output_dir / source.parent.name / (source.stem + ".json")
        jobs.append((opts.plugin, output, source, support))
    with concurrent.futures.ThreadPoolExecutor() as pool:
        list(pool.map(to_facts, jobs))
    print("wrote facts for %d files to %s" % (len(jobs), opts.output_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
