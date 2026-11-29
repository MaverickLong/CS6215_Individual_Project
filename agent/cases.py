"""Turn the tier 2 pairs of the frontend into cases for the agent.

A case is one free site together with one common caller and every tier 2 use
the frontend paired with that free under that caller. The uses share the code
around the free, so one agent judges them together.
"""

import collections

from facts_index import chain_points


def build_cases(bundles, prefix, tiers=(2,)):
    """Return the cases of the free-site bundles of one program.

    Tier 1 pairs are reported without the agent, so by default only tier 2
    pairs become cases.
    """
    cases = []
    for bundle in bundles:
        groups = collections.OrderedDict()
        for use in bundle["uses"]:
            if use["tier"] not in tiers:
                continue
            caller = use["common_caller"]
            key = (caller["function"], caller["file"])
            groups.setdefault(key, []).append(use)
        for (function, file), uses in groups.items():
            cases.append({
                "free": bundle["free"],
                "common_caller": {"function": function, "file": file},
                "uses": [dict(use, id="U%d" % number)
                         for number, use in enumerate(uses, start=1)],
            })
    for number, case in enumerate(cases, start=1):
        case["id"] = "%s%03d" % (prefix, number)
    return cases


def rename_files(pairs, rename):
    """Apply `rename` to every file name inside a list of pairs."""
    for pair in pairs:
        for site in (pair["free"], pair["use"], pair["common_caller"]):
            site["file"] = rename(site["file"])
        for name in ("free_chain", "use_chain"):
            pair[name] = [[function, rename(file), line]
                          for function, file, line in pair[name]]
    return pairs


def render_chain(steps):
    return " -> ".join("%s (%s:%d)" % tuple(step) for step in steps)


ORDER_CHECKED = (
    "Order: the frontend found a control flow path from the free to each "
    "use inside the common caller, possibly through a loop. It did not "
    "check that this path is feasible.")
ORDER_UNCHECKED = (
    "Order: the frontend did not check the order. It only matched the "
    "pointers. A use may well run only before the free.")


def render_case(case, max_turns, ordered=True):
    """Describe a case to the model."""
    free, caller = case["free"], case["common_caller"]
    chains = collections.OrderedDict()
    for use in case["uses"]:
        chains.setdefault(render_chain(use["free_chain"]),
                          "F%d" % (len(chains) + 1))
    lines = [
        "Free site: %s:%d in %s" % (free["file"], free["line"],
                                    free["function"]),
        "Common caller: %s in %s" % (caller["function"], caller["file"]),
        ORDER_CHECKED if ordered else ORDER_UNCHECKED,
        "",
        "Paths from the common caller to the free:",
    ]
    lines += ["  %s: %s" % (name, chain) for chain, name in chains.items()]
    lines += ["", "Use sites to judge (%d):" % len(case["uses"])]
    for use in case["uses"]:
        site = use["use"]
        lines.append("  %s: %s:%d in %s, kind %s, rule %s, pointer %s%s" % (
            use["id"], site["file"], site["line"], site["function"],
            site["kind"], use["rule"], use["pointer"],
            "" if use["unconditional_free"] else ", the free is conditional"))
        lines.append("      free path %s, use path: %s" % (
            chains[render_chain(use["free_chain"])],
            render_chain(use["use_chain"])))
    lines += ["", "You have at most %d turns. Call submit before they run "
              "out." % max_turns]
    return "\n".join(lines)


def check_submission(case, verdicts, index):
    """Check a submission. Return (verdict per use id, problems)."""
    uses = {use["id"]: use for use in case["uses"]}
    results, problems = {}, []
    if not isinstance(verdicts, list):
        return results, ["verdicts must be a list"]
    for number, entry in enumerate(verdicts, start=1):
        where = "verdict %d" % number
        if not isinstance(entry, dict):
            problems.append("%s is not an object" % where)
            continue
        ids = entry.get("uses") or []
        if isinstance(ids, str):
            ids = [ids]
        verdict = entry.get("verdict")
        if verdict not in ("uaf", "not_uaf"):
            problems.append("%s: verdict must be uaf or not_uaf" % where)
            continue
        known = [use_id for use_id in ids if use_id in uses]
        for use_id in ids:
            if use_id not in uses:
                problems.append("%s: unknown use id %s" % (where, use_id))
            elif use_id in results:
                problems.append("%s: use %s already has a verdict" % (
                    where, use_id))
        known = [use_id for use_id in known if use_id not in results]
        witness = entry.get("witness") or []
        witness_problems = []
        if verdict == "uaf":
            witness = normalise_witness(witness)
            free_points, use_points = set(), set()
            for use_id in known:
                free_points |= chain_points(uses[use_id]["free_chain"])
                use_points |= chain_points(uses[use_id]["use_chain"])
            if not witness:
                witness_problems = ["a uaf verdict needs a witness"]
            else:
                witness_problems = index.check_witness(
                    witness, free_points, use_points)
            problems += ["%s: %s" % (where, problem)
                         for problem in witness_problems]
        elif not entry.get("reason"):
            problems.append("%s: a not_uaf verdict needs a reason" % where)
        for use_id in known:
            results[use_id] = {
                "verdict": verdict,
                "reason": entry.get("reason", "") if verdict == "not_uaf"
                else "",
                "confidence": entry.get("confidence", ""),
                "explanation": entry.get("explanation", ""),
                "witness": witness if verdict == "uaf" else [],
                "witness_valid": verdict == "uaf" and not witness_problems,
            }
    missing = [use_id for use_id in uses if use_id not in results]
    if missing:
        problems.append("no verdict for: " + ", ".join(missing))
    return results, problems


def normalise_witness(witness):
    """Coerce the steps of a witness to the expected types."""
    steps = []
    for step in witness if isinstance(witness, list) else []:
        if not isinstance(step, dict):
            continue
        try:
            line = int(step.get("line", 0))
        except (TypeError, ValueError):
            line = 0
        steps.append({
            "file": str(step.get("file", "")),
            "line": line,
            "function": str(step.get("function", "")),
            "kind": str(step.get("kind", "other")),
            "callee": str(step.get("callee", "") or ""),
            "note": str(step.get("note", "") or ""),
        })
    return steps
