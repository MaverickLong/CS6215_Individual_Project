#!/usr/bin/env python3
"""Let agents judge the tier 2 pairs of the frontend.

Usage:
  run_agents.py project <name> <pairs.json> <facts dir> <source dir> <out dir>
                        [--strip-prefix PREFIX] [--skip-pairs OTHER.json]
  run_agents.py juliet <facts dir> <units dir> <support dir> <out dir>
                       [frontend switches]

With --review the same command line starts the second pass: for every case
in which the first agent kept a pair, a new agent tries to refute it.

Every case runs in its own Docker sandbox. The model is reached through the
OpenAI compatible endpoint named by SOCLAAS_BASE_URL, SOCLAAS_API_KEY and
SOCLAAS_MODEL. Finished cases are kept, so an interrupted run can be started
again and only does what is missing.
"""

import argparse
import collections
import concurrent.futures
import csv
import json
import os
import pathlib
import shutil
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "frontend"))

from cases import build_cases, check_submission, rename_files  # noqa: E402
from cases import render_case  # noqa: E402
from facts_index import FactsIndex  # noqa: E402
from find_pairs import add_switches, bundle, collect_fact_files  # noqa: E402
from find_pairs import find_pairs, options_from  # noqa: E402
from prompts import REVIEW_SYSTEM, REVIEW_TOOLS, SYSTEM, TOOLS  # noqa: E402
from review import check_review, finish_review, kept_uses  # noqa: E402
from review import render_review, write_review_summary  # noqa: E402
from sandbox import Sandbox  # noqa: E402

MAX_REJECTIONS = 3
NOTES = "[My reasoning in this turn]\n%s\n[End of my reasoning]\n"
API_ATTEMPTS = 20  # with the waits below, an outage of 15 minutes
SUPPORT_FILES = ("io.c", "std_testcase.h", "std_testcase_io.h")
print_lock = threading.Lock()


def say(text):
    with print_lock:
        print(text, flush=True)


def call_model(client, opts, messages, tools):
    """Ask the model for the next turn, retrying on transient errors.

    The answer is streamed. A long turn then never looks idle to a proxy,
    and a broken connection is noticed at once.
    """
    for attempt in range(1, API_ATTEMPTS + 1):
        try:
            return read_stream(client.chat.completions.create(
                model=opts.model, messages=messages, tools=tools,
                reasoning_effort=opts.reasoning_effort, stream=True,
                stream_options={"include_usage": True},
                max_completion_tokens=opts.max_tokens))
        except Exception as error:  # the client raises many kinds
            if attempt == API_ATTEMPTS:
                raise
            say("  model call failed (%s), attempt %d" % (
                type(error).__name__, attempt))
            time.sleep(min(60, 10 * attempt))


def read_stream(stream):
    """Collect a streamed answer into one turn."""
    turn = {"content": "", "reasoning": "", "calls": [], "finish": "",
            "prompt_tokens": 0, "completion_tokens": 0}
    calls = {}
    for chunk in stream:
        if chunk.usage:
            turn["prompt_tokens"] = chunk.usage.prompt_tokens or 0
            turn["completion_tokens"] = chunk.usage.completion_tokens or 0
        for choice in chunk.choices:
            delta = choice.delta
            turn["content"] += delta.content or ""
            turn["reasoning"] += getattr(delta, "reasoning", None) or \
                getattr(delta, "reasoning_content", None) or ""
            for part in delta.tool_calls or []:
                call = calls.setdefault(
                    part.index, {"id": "", "name": "", "arguments": ""})
                call["id"] = call["id"] or part.id or ""
                if part.function:
                    call["name"] = call["name"] or part.function.name or ""
                    call["arguments"] += part.function.arguments or ""
            turn["finish"] = choice.finish_reason or turn["finish"]
    turn["calls"] = [calls[number] for number in sorted(calls)]
    return turn


def run_tool(name, args, sandbox, index):
    """Run one tool call of the agent and return its output as text."""
    try:
        if name == "read_file":
            start = args.get("start", 1)
            return sandbox.read_file(args["path"], start,
                                     args.get("end", int(start) + 120))
        if name == "search":
            return sandbox.search(args["pattern"], args.get("path", "."))
        if name == "shell":
            return sandbox.run(args["command"])
        if name == "definition":
            return index.definition(args["name"])
        if name == "callers":
            return index.callers_of(args["name"])
    except (KeyError, TypeError, ValueError) as error:
        return "error: bad arguments for %s: %s" % (name, error)
    return "error: unknown tool %s" % name


def dialogue(messages, tools, check, noun, sandbox, index, client, opts,
             log):
    """Run one agent until it submits or runs out of budget.

    `check` takes the arguments of a submit call and returns what was
    accepted and the list of problems. `noun` names what is submitted, for
    the messages to the model. `log` is called after every turn with the
    transcript so far and a line for the progress file. Returns (accepted,
    status, turns, rejections, usage).
    """
    transcript = list(messages)
    usage = collections.Counter()
    accepted, status, rejections, turns = {}, "out_of_turns", 0, 0
    started, warned = time.time(), False
    for turn in range(1, opts.max_turns + 1):
        turns = turn
        turn_started = time.time()
        reply = call_model(client, opts, messages, tools)
        usage["prompt_tokens"] += reply["prompt_tokens"]
        usage["completion_tokens"] += reply["completion_tokens"]
        entry = {"role": "assistant", "content": reply["content"]}
        calls = reply["calls"]
        if calls:
            entry["tool_calls"] = [
                {"id": call["id"], "type": "function",
                 "function": {"name": call["name"],
                              "arguments": call["arguments"]}}
                for call in calls]
        transcript.append(dict(entry, reasoning=reply["reasoning"]))
        # The endpoint does not keep the reasoning of earlier turns. Without
        # it the model derives everything again in every turn, so it is
        # handed back as part of the answer text.
        if reply["reasoning"].strip():
            entry = dict(entry, content=NOTES % reply["reasoning"].strip()
                         + reply["content"])
        messages.append(entry)
        done = False
        for call in calls:
            try:
                args = json.loads(call["arguments"] or "{}")
            except ValueError:
                args = None
            if not isinstance(args, dict):
                output = "error: the arguments are not a JSON object"
            elif reply["finish"] == "length":
                # The turn hit the output limit, so the call is incomplete.
                output = ("error: your turn was cut off before this call "
                          "was complete. Call it again. Think less in this "
                          "turn, and let uses that share one witness share "
                          "one entry.")
            elif call["name"] == "submit":
                accepted, problems = check(args)
                if problems and rejections < MAX_REJECTIONS:
                    rejections += 1
                    output = ("Not accepted. Repair the following and call "
                              "submit again with all %s:\n- " % noun
                              + "\n- ".join(problems))
                else:
                    done, status = True, "submitted"
                    output = "Accepted."
            else:
                output = run_tool(call["name"], args, sandbox, index)
            tool_message = {"role": "tool", "tool_call_id": call["id"],
                            "content": output}
            messages.append(tool_message)
            transcript.append(tool_message)
        elapsed = time.time() - started
        log(transcript, "turn %d, %.0f s, %d tokens out, %s" % (
            turn, time.time() - turn_started, reply["completion_tokens"],
            " ".join(call["name"] for call in calls) or reply["finish"]))
        if done:
            break
        if elapsed > 1.5 * opts.max_seconds:
            status = "out_of_time"
            break
        note = None
        if reply["finish"] == "length":
            note = ("Your last turn was cut off because it was too long. "
                    "Think less per turn and go on.")
        elif not calls:
            note = "Go on with the tools, or call submit with your %s." \
                % noun
        if turn == opts.max_turns - 3 or \
                (elapsed > opts.max_seconds and not warned):
            warned = True
            note = ("You are almost out of budget. Call submit now with "
                    "your best %s." % noun)
        if note:
            messages.append({"role": "user", "content": note})
            transcript.append(messages[-1])
    return accepted, status, turns, rejections, usage


def converse(case, sandbox, index, client, opts, log):
    """Let the judging agent work on one case. Return its result."""
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": render_case(
                    case, opts.max_turns, getattr(opts, "temporal", True))}]
    verdicts, status, turns, rejections, usage = dialogue(
        messages, TOOLS,
        lambda args: check_submission(case, args.get("verdicts"), index),
        "verdicts", sandbox, index, client, opts, log)
    return finish(case, verdicts, status, turns, rejections, usage)


def finish(case, verdicts, status, turns, rejections, usage):
    """Join the verdicts with the uses of the case."""
    uses = []
    for use in case["uses"]:
        verdict = verdicts.get(use["id"]) or {
            "verdict": "unresolved", "reason": "", "confidence": "",
            "explanation": "", "witness": [], "witness_valid": False}
        uses.append(dict(use, **verdict))
    return {"id": case["id"], "subject": case["subject"],
            "free": case["free"], "common_caller": case["common_caller"],
            "status": status, "turns": turns, "rejections": rejections,
            "usage": dict(usage), "uses": uses}


def make_log(opts, case, folder, progress):
    """Return the function that stores the transcript after each turn."""
    path = opts.work / folder / (case["id"] + ".json")

    def log(transcript, line):
        path.write_text(json.dumps(transcript, indent=1) + "\n")
        with print_lock, (opts.work / progress).open("a") as handle:
            handle.write("%s %s %s\n" % (
                time.strftime("%H:%M:%S"), case["id"], line))
    return log


def run_case(job, client, opts):
    case, source_dir, index = job
    result_path = opts.out / "cases" / (case["id"] + ".json")
    if result_path.exists() and not opts.force:
        return json.loads(result_path.read_text())
    started = time.time()
    log = make_log(opts, case, "transcripts", "progress.log")
    name = "uafagent-%d-%s" % (os.getpid(), case["id"])
    try:
        with Sandbox(opts.image, source_dir, name, opts.memory) as sandbox:
            result = converse(case, sandbox, index, client, opts, log)
    except Exception as error:  # keep the other cases running
        say("%s failed: %s: %s" % (case["id"], type(error).__name__, error))
        result = finish(case, {}, "error", 0, 0, {})
    result["seconds"] = round(time.time() - started, 1)
    if result["status"] != "error":
        result_path.write_text(json.dumps(result, indent=1) + "\n")
    tally = collections.Counter(use["verdict"] for use in result["uses"])
    say("%s %s:%d %s in %d turns, %.0f s: %s" % (
        case["id"], case["free"]["file"], case["free"]["line"],
        result["status"], result["turns"], result["seconds"],
        ", ".join("%d %s" % (count, verdict)
                  for verdict, count in sorted(tally.items()))))
    return result


def review_case(job, client, opts):
    """Let a second agent try to refute the pairs the first one kept."""
    case, source_dir, index = job
    judged_path = opts.out / "cases" / (case["id"] + ".json")
    if not judged_path.exists():
        return None
    judged = json.loads(judged_path.read_text())
    kept = kept_uses(judged)
    if not kept:
        return None
    result_path = opts.out / "reviews" / (case["id"] + ".json")
    if result_path.exists() and not opts.force:
        return json.loads(result_path.read_text())
    started = time.time()
    log = make_log(opts, case, "review_transcripts", "review_progress.log")
    messages = [{"role": "system", "content": REVIEW_SYSTEM},
                {"role": "user", "content": render_review(
                    judged, kept, opts.max_turns,
                    getattr(opts, "temporal", True))}]
    name = "uafreview-%d-%s" % (os.getpid(), case["id"])
    try:
        with Sandbox(opts.image, source_dir, name, opts.memory) as sandbox:
            reviews, status, turns, rejections, usage = dialogue(
                messages, REVIEW_TOOLS,
                lambda args: check_review(kept, args.get("reviews"), index),
                "reviews", sandbox, index, client, opts, log)
    except Exception as error:  # keep the other cases running
        say("%s failed: %s: %s" % (case["id"], type(error).__name__, error))
        reviews, status, turns, rejections, usage = {}, "error", 0, 0, {}
    result = finish_review(judged, kept, reviews, status, turns, rejections,
                           usage)
    result["seconds"] = round(time.time() - started, 1)
    if status != "error":
        result_path.write_text(json.dumps(result, indent=1) + "\n")
    tally = collections.Counter(use["review"] for use in result["uses"])
    say("%s %s:%d review %s in %d turns, %.0f s: %s" % (
        case["id"], case["free"]["file"], case["free"]["line"], status,
        turns, result["seconds"],
        ", ".join("%d %s" % (count, review)
                  for review, count in sorted(tally.items()))))
    return result


def tiers_of(opts):
    return (1, 2) if opts.all_tiers else (2,)


def project_jobs(opts):
    """Cases of a real-world subject, read from the frontend's pairs."""
    bundles = json.loads(opts.pairs.read_text())["free_sites"]
    if opts.skip_pairs:  # judge only what the other pair file does not hold
        known = {(other["free"]["file"], other["free"]["line"],
                  use["use"]["file"], use["use"]["line"])
                 for other in json.loads(
                     opts.skip_pairs.read_text())["free_sites"]
                 for use in other["uses"]}
        for entry in bundles:
            entry["uses"] = [
                use for use in entry["uses"]
                if (entry["free"]["file"], entry["free"]["line"],
                    use["use"]["file"], use["use"]["line"]) not in known]
    prefix = opts.strip_prefix

    def rename(path):
        return path[len(prefix):] if prefix and path.startswith(prefix) \
            else path
    index = FactsIndex(collect_fact_files([str(opts.facts)]), rename)
    cases = build_cases(bundles, "c", tiers_of(opts))
    for case in cases:
        case["subject"] = opts.name
    return [(case, opts.source.resolve(), index) for case in cases], None


def juliet_jobs(opts):
    """Cases of the Juliet units. The pairs are computed here per unit."""
    support = collect_fact_files([str(opts.facts / "support")])
    stage_root = (opts.work / "stage").resolve()
    jobs, pairs_of = [], {}
    for unit_dir in sorted(opts.facts.glob("unit_*")):
        unit = unit_dir.name
        files = collect_fact_files([str(unit_dir)]) + support
        pairs = rename_files(find_pairs(files, options_from(opts)),
                             os.path.basename)
        pairs_of[unit] = bundle(pairs)
        cases = build_cases(pairs_of[unit], unit + "_c", tiers_of(opts))
        if not cases:
            continue
        stage = stage_root / unit
        stage.mkdir(parents=True, exist_ok=True)
        for source in sorted((opts.units / unit).glob("*.c")):
            shutil.copy(source, stage / source.name)
        for name in SUPPORT_FILES:
            shutil.copy(opts.support / name, stage / name)
        index = FactsIndex(files, os.path.basename)
        for case in cases:
            case["subject"] = unit
            jobs.append((case, stage, index))
    return jobs, pairs_of


def write_summary(opts, results):
    """Write one row per judged pair and the totals of the run."""
    rows = []
    for result in results:
        for use in result["uses"]:
            rows.append({
                "subject": result["subject"], "case": result["id"],
                "free_file": result["free"]["file"],
                "free_line": result["free"]["line"],
                "use_file": use["use"]["file"],
                "use_line": use["use"]["line"],
                "use_function": use["use"]["function"],
                "kind": use["use"]["kind"], "rule": use["rule"],
                "verdict": use["verdict"], "reason": use["reason"],
                "confidence": use["confidence"],
                "witness_valid": int(use["witness_valid"]),
                "status": result["status"],
            })
    with (opts.out / "verdicts.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle, lineterminator="\n",
            fieldnames=list(rows[0]) if rows else ["subject"])
        writer.writeheader()
        writer.writerows(rows)
    kept = [row for row in rows
            if row["verdict"] == "uaf" and row["witness_valid"]]
    totals = collections.OrderedDict([
        ("cases", len(results)),
        ("pairs_judged", len(rows)),
        ("pairs_kept", len(kept)),
        ("pairs_kept_free_sites", len({
            (row["subject"], row["free_file"], row["free_line"])
            for row in kept})),
        ("pairs_unverified", sum(
            1 for row in rows
            if row["verdict"] == "uaf" and not row["witness_valid"])),
        ("pairs_rejected", sum(
            1 for row in rows if row["verdict"] == "not_uaf")),
        ("pairs_unresolved", sum(
            1 for row in rows if row["verdict"] == "unresolved")),
        ("turns", sum(result["turns"] for result in results)),
        ("prompt_tokens", sum(result["usage"].get("prompt_tokens", 0)
                              for result in results)),
        ("completion_tokens", sum(
            result["usage"].get("completion_tokens", 0)
            for result in results)),
    ])
    text = "".join("%s: %d\n" % item for item in totals.items())
    (opts.out / "summary.txt").write_text(text)
    say(text.rstrip())


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    modes = parser.add_subparsers(dest="mode", required=True)
    project = modes.add_parser("project")
    project.add_argument("name")
    project.add_argument("pairs", type=pathlib.Path)
    project.add_argument("facts", type=pathlib.Path)
    project.add_argument("source", type=pathlib.Path)
    project.add_argument("out", type=pathlib.Path)
    project.add_argument("--strip-prefix", default="")
    project.add_argument("--skip-pairs", type=pathlib.Path,
                         help="leave out the pairs of this other pair file")
    juliet = modes.add_parser("juliet")
    juliet.add_argument("facts", type=pathlib.Path)
    juliet.add_argument("units", type=pathlib.Path)
    juliet.add_argument("support", type=pathlib.Path)
    juliet.add_argument("out", type=pathlib.Path)
    add_switches(juliet)
    for mode in (project, juliet):
        mode.add_argument("--work", type=pathlib.Path,
                          help="directory for transcripts, the progress "
                          "log and sandbox sources, default "
                          "build/agent/<name of the out dir>")
        mode.add_argument("--jobs", type=int, default=12,
                          help="agents that run at the same time")
        mode.add_argument("--max-turns", type=int, default=40)
        mode.add_argument("--max-seconds", type=int, default=1500,
                          help="time after which a case is told to finish")
        mode.add_argument("--max-tokens", type=int, default=16000,
                          help="output limit of one turn")
        mode.add_argument("--timeout", type=int, default=300,
                          help="seconds to wait for the next piece of an "
                          "answer. A busy endpoint queues requests, and a "
                          "retry goes to the back of the queue")
        mode.add_argument("--image", default="cs6215-uaf")
        mode.add_argument("--memory", default="1g",
                          help="memory limit of one sandbox")
        mode.add_argument("--model",
                          default=os.environ.get("SOCLAAS_MODEL", ""))
        mode.add_argument("--reasoning-effort", default="max")
        mode.add_argument("--all-tiers", action="store_true",
                          help="judge tier 1 pairs as well, which are "
                          "otherwise reported without the agent")
        mode.add_argument("--review", action="store_true",
                          help="do not judge. Let a second agent try to "
                          "refute the pairs an earlier run kept")
        mode.add_argument("--only", nargs="*",
                          help="run only the cases with these ids")
        mode.add_argument("--reverse", action="store_true",
                          help="start with the last case, so that a second "
                          "process can help a running one from the other end")
        mode.add_argument("--force", action="store_true",
                          help="run cases again that already have a result")
    opts = parser.parse_args()

    from openai import OpenAI  # imported late so --help needs no package
    client = OpenAI(base_url=os.environ["SOCLAAS_BASE_URL"],
                    api_key=os.environ["SOCLAAS_API_KEY"],
                    timeout=opts.timeout, max_retries=0)

    if opts.work is None:
        opts.work = HERE.parent / "build" / "agent" / opts.out.name
    for folder in ("cases", "reviews"):
        (opts.out / folder).mkdir(parents=True, exist_ok=True)
    for folder in ("transcripts", "review_transcripts"):
        (opts.work / folder).mkdir(parents=True, exist_ok=True)
    jobs, pairs = project_jobs(opts) if opts.mode == "project" \
        else juliet_jobs(opts)
    if pairs is not None:  # Juliet pairs are not stored anywhere else
        (opts.out / "pairs.json").write_text(
            json.dumps(pairs, indent=1) + "\n")
    if opts.only:
        jobs = [job for job in jobs if job[0]["id"] in opts.only]
    if opts.reverse:
        jobs.reverse()
    say("%d cases, %d pairs, %d at a time" % (
        len(jobs), sum(len(job[0]["uses"]) for job in jobs), opts.jobs))
    work = review_case if opts.review else run_case
    with concurrent.futures.ThreadPoolExecutor(opts.jobs) as pool:
        results = list(pool.map(lambda job: work(job, client, opts), jobs))
    if opts.review:
        results = [result for result in results if result]
        say("%d cases reviewed" % len(results))
        if not opts.only:
            say(write_review_summary(opts.out, results))
    elif not opts.only:
        write_summary(opts, results)
    return 0


if __name__ == "__main__":
    sys.exit(main())
