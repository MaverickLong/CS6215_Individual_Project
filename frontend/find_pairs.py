#!/usr/bin/env python3
"""Find candidate (free, use) pairs from the facts of one program.

Usage: find_pairs.py <facts dir or file>... [--out FILE] [switches]

Tier 1 pairs follow one freed value to a later use of the same value. The
free is unconditional. Tier 2 pairs are looser: the free may be conditional,
or the use reloads the pointer from the same location. Every pruning rule can
be switched off to measure its effect.
"""

import argparse
import collections
import json
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pairs_core import ELEMENT, LOAD, Options, Program  # noqa: E402

SWITCHES = {
    "noreturn": "propagate noreturn over the call graph",
    "kill": "a store to the location ends a location pair",
    "temporal": "the use must be reachable from the free",
    "redefine": "running a definition again ends its taint",
    "externs": "unknown external callees use their arguments",
}
EXTENSIONS = {
    "indirect": "resolve indirect calls by signature",
    "elements": "treat all elements of an array as one location",
    "realloc": "realloc may free its argument",
    "cursors": "a freed cursor frees what it was loaded from",
}


def describe(desc):
    """Render a description such as arg0->struct.s#2* for the output."""
    root, path = desc
    names = {"P": "arg%s", "G": "@%s", "L": "local%s", "V": "value%s"}
    name = root[1]
    if root[0] == "G":  # drop the module that qualifies a static global
        name = name.rsplit("::", 1)[-1]
    text = names.get(root[0], root[0] + "%s") % (name,)
    for step in path:
        if step == LOAD:
            text += "*"
        elif step == ELEMENT:
            text += "[]"
        else:
            text += "->%s#%d" % (step[1], step[2])
    return text


def site(origin):
    return {"file": origin[0], "line": origin[1], "function": origin[2]}


def find_pairs(fact_files, options=None, strip_prefix=""):
    """Return the deduplicated pairs of a program, best tier first."""
    program = Program(fact_files, options, strip_prefix)
    best = {}
    for func in program.funcs.values():
        for tier, rule, fact, use in program.pairs_of(func):
            for free_origin, free_link in fact.origins.items():
                for use_origin, use_link in use.origins.items():
                    key = (free_origin[:2], use_origin[:2])
                    if key in best and best[key][0] <= tier:
                        continue
                    best[key] = (tier, rule, func, fact, use, free_origin,
                                 free_link, use_origin, use_link)
    pairs = []
    for (tier, rule, func, fact, use, free_origin, free_link, use_origin,
         use_link) in best.values():
        pairs.append({
            "tier": tier,
            "rule": rule,
            "free": site(free_origin),
            "use": dict(site(use_origin), kind=use.kind),
            "unconditional_free": fact.must,
            "pointer": describe(fact.desc),
            "common_caller": {"function": func.name, "file": func.file},
            "free_chain": program.chain(func, fact.pos, free_origin,
                                        free_link),
            "use_chain": program.chain(func, use.pos, use_origin, use_link),
        })
    pairs.sort(key=lambda pair: (pair["free"]["file"], pair["free"]["line"],
                                 pair["tier"], pair["use"]["file"],
                                 pair["use"]["line"]))
    return pairs


def bundle(pairs):
    """Group the pairs by free site; the first use is the primary one."""
    groups = collections.OrderedDict()
    for pair in pairs:
        key = (pair["free"]["file"], pair["free"]["line"])
        groups.setdefault(key, []).append(pair)
    bundles = []
    for group in groups.values():
        bundles.append({
            "free": group[0]["free"],
            "tier": min(pair["tier"] for pair in group),
            "uses": [{name: pair[name] for name in pair if name != "free"}
                     for pair in group],
        })
    return bundles


def count(pairs):
    """Summarise pairs as counts per tier."""
    sites = collections.defaultdict(lambda: 3)
    for pair in pairs:
        key = (pair["free"]["file"], pair["free"]["line"])
        sites[key] = min(sites[key], pair["tier"])
    return {
        "pairs": len(pairs),
        "tier1_pairs": sum(1 for pair in pairs if pair["tier"] == 1),
        "tier2_pairs": sum(1 for pair in pairs if pair["tier"] == 2),
        "free_sites": len(sites),
        "tier1_free_sites": sum(1 for t in sites.values() if t == 1),
        "tier2_free_sites": sum(1 for t in sites.values() if t == 2),
    }


def collect_fact_files(paths):
    files = []
    for path in map(pathlib.Path, paths):
        files += sorted(path.rglob("*.json")) if path.is_dir() else [path]
    return [str(path) for path in files]


def add_switches(parser):
    for name, text in SWITCHES.items():
        parser.add_argument("--no-" + name, dest=name, action="store_false",
                            help="switch off: " + text)
    for name, text in EXTENSIONS.items():
        parser.add_argument("--" + name, action="store_true",
                            help="switch on: " + text)


def options_from(args):
    return Options(**{name: getattr(args, name)
                      for name in list(SWITCHES) + list(EXTENSIONS)})


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("facts", nargs="+")
    parser.add_argument("--out", type=pathlib.Path)
    parser.add_argument("--strip-prefix", default="",
                        help="leading path removed from reported file names")
    add_switches(parser)
    args = parser.parse_args()

    pairs = find_pairs(collect_fact_files(args.facts), options_from(args),
                       args.strip_prefix)
    result = {"counts": count(pairs), "free_sites": bundle(pairs)}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=1) + "\n")
    for name, value in result["counts"].items():
        print("%s: %d" % (name, value))
    return 0


if __name__ == "__main__":
    sys.exit(main())
