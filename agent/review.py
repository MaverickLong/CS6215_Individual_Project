"""The second pass: an agent that tries to refute what the first one kept.

The reviewer sees the pairs the first agent kept, with its explanations and
witnesses. It answers confirmed or refuted for every pair. A refutation
must name the code that breaks the claim, and that location is checked
against the frontend facts.
"""

import collections
import csv
import json

from cases import ORDER_CHECKED, ORDER_UNCHECKED, render_chain

DECISIONS = ("confirmed", "refuted")


def kept_uses(judged):
    """The uses of a judged case that the first agent kept."""
    return [use for use in judged["uses"]
            if use["verdict"] == "uaf" and use["witness_valid"]]


def claims_of(kept):
    """Group the kept uses by the explanation and witness they share."""
    claims = collections.OrderedDict()
    for use in kept:
        key = json.dumps([use["explanation"], use["witness"]],
                         sort_keys=True)
        claims.setdefault(key, []).append(use)
    return list(claims.values())


def render_review(judged, kept, max_turns, ordered=True):
    """Describe the claims of a judged case to the reviewer."""
    free, caller = judged["free"], judged["common_caller"]
    chains = collections.OrderedDict()
    for use in kept:
        chains.setdefault(render_chain(use["free_chain"]),
                          "F%d" % (len(chains) + 1))
    claims = claims_of(kept)
    lines = [
        "Free site: %s:%d in %s" % (free["file"], free["line"],
                                    free["function"]),
        "Common caller: %s in %s" % (caller["function"], caller["file"]),
        ORDER_CHECKED if ordered else ORDER_UNCHECKED,
        "",
        "Paths from the common caller to the free, as the frontend found "
        "them:",
    ]
    lines += ["  %s: %s" % (name, chain) for chain, name in chains.items()]
    lines += ["", "Claims to review (%d claims, %d uses):" % (
        len(claims), len(kept))]
    for number, uses in enumerate(claims, start=1):
        lines += ["", "Claim %d. The analyst says these uses are real:"
                  % number]
        for use in uses:
            site = use["use"]
            lines.append(
                "  %s: %s:%d in %s, kind %s, rule %s, pointer %s" % (
                    use["id"], site["file"], site["line"], site["function"],
                    site["kind"], use["rule"], use["pointer"]))
            lines.append("      free path %s, use path: %s" % (
                chains[render_chain(use["free_chain"])],
                render_chain(use["use_chain"])))
        lines.append("  Explanation of the analyst: %s"
                     % uses[0]["explanation"])
        lines.append("  Witness of the analyst:")
        for index, step in enumerate(uses[0]["witness"], start=1):
            callee = ", calls %s" % step["callee"] if step["callee"] else ""
            note = ". %s" % step["note"] if step["note"] else ""
            lines.append("    %d. [%s] %s:%d in %s%s%s" % (
                index, step["kind"], step["file"], step["line"],
                step["function"], callee, note))
    lines += ["", "You have at most %d turns. Call submit before they run "
              "out." % max_turns]
    return "\n".join(lines)


def check_review(kept, reviews, index):
    """Check a review submission. Return (review per use id, problems)."""
    uses = {use["id"]: use for use in kept}
    results, problems = {}, []
    if not isinstance(reviews, list):
        return results, ["reviews must be a list"]
    for number, entry in enumerate(reviews, start=1):
        where = "review %d" % number
        if not isinstance(entry, dict):
            problems.append("%s is not an object" % where)
            continue
        ids = entry.get("uses") or []
        if isinstance(ids, str):
            ids = [ids]
        decision = entry.get("decision")
        if decision not in DECISIONS:
            problems.append("%s: decision must be confirmed or refuted"
                            % where)
            continue
        if not str(entry.get("explanation", "")).strip():
            problems.append("%s: an explanation is needed" % where)
        evidence = entry.get("evidence")
        if decision == "refuted":
            evidence = normalise_evidence(evidence)
            if not evidence:
                problems.append("%s: a refutation needs evidence: the file, "
                                "line and function of the code that breaks "
                                "the claim" % where)
            else:
                problem = index.check_location(
                    evidence["function"], evidence["file"], evidence["line"])
                if problem:
                    problems.append("%s: evidence: %s" % (where, problem))
        for use_id in ids:
            if use_id not in uses:
                problems.append("%s: unknown use id %s" % (where, use_id))
            elif use_id in results:
                problems.append("%s: use %s already has a review" % (
                    where, use_id))
            else:
                results[use_id] = {
                    "review": decision,
                    "review_explanation": str(entry.get("explanation", "")),
                    "evidence": evidence if decision == "refuted" else None,
                }
    missing = [use_id for use_id in uses if use_id not in results]
    if missing:
        problems.append("no review for: " + ", ".join(missing))
    return results, problems


def normalise_evidence(evidence):
    """Coerce the evidence of a refutation to the expected types."""
    if not isinstance(evidence, dict):
        return None
    try:
        line = int(evidence.get("line", 0))
    except (TypeError, ValueError):
        line = 0
    return {"file": str(evidence.get("file", "")), "line": line,
            "function": str(evidence.get("function", ""))}


def finish_review(judged, kept, reviews, status, turns, rejections, usage):
    """Join the reviews with the kept uses of the case."""
    uses = []
    for use in kept:
        review = reviews.get(use["id"]) or {
            "review": "unreviewed", "review_explanation": "",
            "evidence": None}
        uses.append(dict(
            {name: use[name] for name in (
                "id", "tier", "rule", "use", "pointer", "free_chain",
                "use_chain")}, **review))
    return {"id": judged["id"], "subject": judged["subject"],
            "free": judged["free"],
            "common_caller": judged["common_caller"], "status": status,
            "turns": turns, "rejections": rejections, "usage": dict(usage),
            "uses": uses}


def load_reviews(run_dir):
    """Return {(case id, use id): review} for the reviews of a run."""
    reviews = {}
    for path in sorted((run_dir / "reviews").glob("*.json")):
        result = json.loads(path.read_text())
        for use in result["uses"]:
            reviews[(result["id"], use["id"])] = use["review"]
    return reviews


def write_review_summary(out_dir, results):
    """Write one row per reviewed pair and the totals. Return the totals."""
    rows = []
    for result in results:
        for use in result["uses"]:
            evidence = use["evidence"] or {}
            rows.append({
                "subject": result["subject"], "case": result["id"],
                "free_file": result["free"]["file"],
                "free_line": result["free"]["line"],
                "use_file": use["use"]["file"],
                "use_line": use["use"]["line"],
                "use_function": use["use"]["function"],
                "kind": use["use"]["kind"], "review": use["review"],
                "evidence_file": evidence.get("file", ""),
                "evidence_line": evidence.get("line", ""),
                "status": result["status"],
            })
    with (out_dir / "reviews.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, lineterminator="\n",
            fieldnames=list(rows[0]) if rows else ["subject"])
        writer.writeheader()
        writer.writerows(rows)
    tally = collections.Counter(row["review"] for row in rows)
    totals = collections.OrderedDict([
        ("cases_reviewed", len(results)),
        ("pairs_reviewed", len(rows)),
        ("pairs_confirmed", tally["confirmed"]),
        ("pairs_refuted", tally["refuted"]),
        ("pairs_unreviewed", tally["unreviewed"]),
        ("turns", sum(result["turns"] for result in results)),
        ("prompt_tokens", sum(result["usage"].get("prompt_tokens", 0)
                              for result in results)),
        ("completion_tokens", sum(
            result["usage"].get("completion_tokens", 0)
            for result in results)),
    ])
    text = "".join("%s: %d\n" % item for item in totals.items())
    (out_dir / "review_summary.txt").write_text(text)
    return text.rstrip()
