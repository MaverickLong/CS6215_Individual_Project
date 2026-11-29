# Agent

The agent is the second half of step 2. It reads the tier 2 pairs of the
[pair frontend](frontend.md) and decides which of them are real. Tier 1 pairs
are reported without it. The final report of the analyzer is the tier 1 pairs
plus the tier 2 pairs the agent keeps.

The frontend runs with its default switches, so all four pruning rules are on.

## Cases

A case is one free site, one common caller, and every tier 2 use the frontend
paired with that free under that caller. The uses of one free site share the
code around the free, so one agent judges them together. Each case gets its own
agent and its own conversation. Agents do not share anything.

The agent sees what the frontend knows about each pair: the free site, the
common caller, the call chain to the free, and for each use its site, its
kind, the rule that matched it, the access path of the pointer and the call
chain to the use.

## Sandbox

Every agent works in its own Docker container, made from the image of the
project and removed when the agent ends.

| Setting | Value |
|---|---|
| Sources | Mounted read only at `/src` |
| Network | None |
| File system | Read only. `/tmp` is writable, 64 MB, and mounted `noexec` |
| User | Unprivileged, all capabilities dropped |
| Memory | 1 GB |
| Processes | 256 |

Nothing writable is executable, so the agent can read and search the code but
cannot build and run the program. The agent stays a static analysis.

For a Juliet unit the sandbox holds the label-free unit and the support
files. For a real-world subject it holds the unmodified source tree.

## Tools

| Tool | What it does | Answered by |
|---|---|---|
| `read_file` | Numbered lines of a file | Sandbox |
| `search` | `grep -rnE` over the sources | Sandbox |
| `shell` | Any shell command | Sandbox |
| `definition` | File and line span of a function | Frontend facts |
| `callers` | Call sites of a function | Frontend facts |
| `submit` | The final verdicts | Checker |

`definition` and `callers` are the symbolic side helping the neural side. They
come from the LLVM facts, so macros and formatting do not confuse them.

## Verdicts and the witness check

The agent gives one verdict per use.

1. `uaf`: a feasible execution runs the free, then the use, and the pointer
   still refers to the freed block. A second free counts.
2. `not_uaf`, with one reason: `reassigned`, `no_path`, `different_object`,
   `not_freed`, `not_a_use` or `other`.

Error paths count as feasible. A failing allocation is the usual one.

A `uaf` verdict must carry a witness: the ordered steps of the execution, each
with a file, a line and the function that contains the line. `submit` checks
the witness against the frontend facts.

1. Every step lies inside the function it names.
2. Every call step is a call that exists at that line, to the named callee.
3. One step is the free of the pair, or a call on its free chain.
4. A later step is the use, or a call on its use chain.
5. Two steps in the same call of a function are in an order that its control
   flow graph allows. A call step into the function in between starts a new
   call.

A submission that fails is handed back with the list of problems. After three
failed repairs the submission is taken as it is. Every pair then has one of
four outcomes.

| Outcome | Meaning | Reported |
|---|---|---|
| Kept | `uaf` and the witness holds | Yes |
| Rejected | `not_uaf` | No |
| Unverified | `uaf`, but the witness never held | No |
| Unresolved | No verdict: out of turns, out of time, or an error | Yes |

## Limits

| Limit | Value |
|---|---|
| Agents at the same time | 12 by default. The committed runs overlapped, with 19 at most |
| Turns per case | 40 |
| Time per case | Told to finish after 25 minutes, stopped after 37 |
| Output per turn | 16000 tokens |
| Tool output | 8000 characters |
| Rejected submissions | 3 |

The model is `x-test-2`, DeepSeek V4.1 Flash, with reasoning effort `max`. The
endpoint does not keep the reasoning of earlier turns, so the harness hands it
back to the model as text. Without that the model derived everything again in
every turn.

The model is not deterministic. A second run can give other verdicts. The
committed results are one run.

## Results on Juliet

Juliet holds 138 known bugs. How a pair is labelled real or false is described
in [frontend.md](frontend.md).

### Pruning on

This is the configuration of the analyzer.

| | Tier 1 | Tier 2 |
|---|---|---|
| Pairs from the frontend | 126 | 12 |
| Judged by the agent | none | 12 |
| Kept | | 12 |
| Rejected | | 0 |
| Reported | 126 | 12 |
| False pairs reported | 0 | 0 |

| | Analyzer | Baseline |
|---|---|---|
| Known bugs found | 138 of 138 | 36 of 138 |
| Known bugs missed | 0 | 102 |
| False pairs or false warnings | 0 | 0 |

With pruning on the frontend leaves no false pair on Juliet. So here the agent
can only keep or lose the 12 real tier 2 pairs. It keeps all 12.

### Pruning off

With the four pruning rules off the frontend only matches pointers. Juliet
then has 522 false pairs. Two runs measure whether the agent removes them.

| Run | Pairs judged | Real | False | Real kept | False rejected | False kept | Real lost |
|---|---|---|---|---|---|---|---|
| Tier 2 only | 48 | 12 | 36 | 12 | 36 | 0 | 0 |
| Both tiers | 660 | 138 | 522 | 138 | 522 | 0 | 0 |

The first run follows the workflow: only tier 2 goes to the agent. The second
run is an extra. It also hands the tier 1 pairs to the agent, which the
workflow never does. In both runs the agent removes every false pair and
keeps every real one. Of the 522 rejections, 520 give the reason `no_path`
and 2 give `reassigned`.

So on Juliet the agent alone does what the four pruning rules do. The rules
do it in seconds and without a model. The agent needs 360 cases and about
3.2 million tokens.

## Results on the real-world subjects

Pruning on. A pair is one free site with one use site.

| Subject | Tier 1 pairs | Tier 2 pairs | Tier 2 free sites | Kept | Rejected | Reported pairs | Reported free sites |
|---|---|---|---|---|---|---|---|
| ed | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sed | 1 | 49 | 5 | 41 | 8 | 42 | 4 |
| gzip | 0 | 223 | 5 | 1 | 222 | 1 | 1 |
| redis | 0 | 1715 | 67 | 113 | 1602 | 113 | 13 |
| phptrace | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

No pair is unverified or unresolved. Every agent submitted before its limits.

The reasons of the 1832 rejected pairs:

| Reason | sed | gzip | redis |
|---|---|---|---|
| `no_path` | 0 | 222 | 591 |
| `reassigned` | 8 | 0 | 504 |
| `different_object` | 0 | 0 | 311 |
| `not_freed` | 0 | 0 | 181 |
| `not_a_use` | 0 | 0 | 15 |

### Hand check

Every free site of sed and gzip, and every redis free site the agent
reports, was checked by reading the code. Nothing was run. The verdicts are in
`subjects/hand_triage.csv`.

| Subject | Free site | Agent | By hand |
|---|---|---|---|
| sed | `lib/regexec.c:4282` | Kept, 39 pairs | Real. The bug the paper shows. `bkref_ents` is freed on a failed `realloc` and not cleared. `get_subexp` drops the error at line 2855, so the array is used again and freed again at line 4262 |
| sed | `lib/regcomp.c:3713`, `3720` | Kept, 1 pair each | Real. `free_charset` runs a second time at line 3305 when `create_token_tree` fails. Tier 1 reports the same bug at line 3289 |
| sed | `lib/regcomp.c:1733` | Rejected, 5 pairs | False. The set is assigned again in every iteration |
| sed | `sed/execute.c:780` | Rejected, 3 pairs | False. `ck_mkstemp` assigns `out_file_name` again before the next use |
| gzip | `lib/vasnprintf.c:5199` | Kept, 1 pair | Real. `dp` points into the directive array that `CLEANUP` has freed |
| gzip | `lib/printf-parse.c:619`, `621`, `627`, `629` | Rejected, 222 pairs | False. The function frees and returns an error, and the caller returns at once |
| redis | `deps/hiredis/sds.c:157` under `clusterReadHandler` | Kept, 17 pairs | Real by the code. A gossip entry can make `clusterProcessGossipSection` free the link that is being processed at line 1343, and `clusterSendPing` uses it at line 1681. It needs a misbehaving cluster peer |
| redis | `src/redis-benchmark.c`, 12 of 17 frees of `cmd` | Kept, 96 pairs | 21 pairs are real, 75 are false. See below |

On sed and gzip the agent agrees with the hand check on all 10 free sites,
and the reasons it gives for its rejections match the code.

The benchmark pattern: `redisFormatCommand` leaves `cmd` unchanged when an
allocation fails, and its result is not checked. In a looping run `cmd` then
still points to the block freed before, and `sdscatlen` reads it. That read
is real, on an allocation failure only. The read copies a huge length and
crashes, so the frees after it are never reached. The 75 kept pairs whose use
is a later `free(cmd)` are therefore false.

By hand, 38 of the 113 pairs reported for redis are real and 75 are false.
All 13 reported free sites hold a real pair. The 48 redis free sites the
agent rejects completely were not checked by hand.

### How stable the verdicts are

Redis gives two natural repeat measurements.

1. `sds.c` is compiled twice, for redis and for hiredis. The frontend joins
   files by symbol name, so 9 cases exist twice and two agents judge the
   same code. They agree on 8 of the 9. They differ on the cluster link: one
   agent finds the route through the gossip section and keeps 17 pairs, the
   other only checks the route the frontend gave and rejects all 17.
2. The 17 frees of `cmd` in the benchmark are the same pattern. 12 agents
   report it and 5 reject it. Of the 12, 7 keep only the real read and 5 also
   keep the 15 or 16 later frees.

So the agent is stable on sed, gzip and Juliet, and noisy on redis. It misses
a real pattern in about one case out of three there, and it over-reports
uses in about one out of three.

## Compared with the paper

The CRED paper reports warnings and bugs as pairs. The frontend lists every
dereferencing line as its own use, so it has more pairs per bug than CRED.
Free sites and root causes are the fairer units.

| Subject | CRED warnings | CRED bugs | Reported pairs | Reported free sites | Root causes by hand |
|---|---|---|---|---|---|
| ed | 2 | 0 | 0 | 0 | 0 |
| sed | 29 | 26 | 42 | 4 | 2 |
| gzip | 1 | 1 | 1 | 1 | 1 |
| redis | 20 | 16 | 113 | 13 | 2 |
| phptrace | 1 | 1 | 0 | 0 | 0 |

The cases the paper shows:

| Case | Frontend | Agent |
|---|---|---|
| sed, `regexec.c` 4282 to 4292, 4294, 4295 | Tier 2 | Kept, all three |
| redis, `strbuf.c` 113 to `strbuf.h` 119 | Removed by `noreturn` | Not asked. In a probe it rejects the pair |

1. sed. The analyzer reports the bug of the paper, with a witness, and one
   more bug: the double free in `regcomp.c`.
2. gzip. Same single bug as CRED.
3. ed. CRED has 2 false warnings. The analyzer reports nothing.
4. redis. The example of the paper is not reported. The free is followed by
   `luaL_error`, which never returns. The probe hands the 36 pairs that only
   `noreturn` removes to the agent anyway. It rejects all 36 with the reason
   `no_path`, so the two halves of the analyzer agree. The paper does not
   list its other 15 redis bugs, so they cannot be matched.
5. phptrace. CRED reports one bug. The frontend has no candidate there, so
   the analyzer misses it.

## Compared with the baseline

The baseline warnings were checked by hand as well. The verdicts are in
`subjects/reference_points.csv`.

| Subject | Baseline warnings | Real by hand | Analyzer on the same points |
|---|---|---|---|
| sed | 5 | 3 | Rejects the 2 false ones. Has no candidate for the 3 real ones |
| gzip | 1 | 1 | Reports it |
| phptrace | 1 | 0 | No candidate |
| ed, redis | 0 | 0 | |

On sed the two tools find different bugs. The baseline finds two bugs in
`sed/utils.c` that need a linked list or a `realloc` to be followed, which the
frontend does not do. The analyzer finds the two regex bugs, which need three
to six calls between the free and the use.

## Cost

One run of everything.

| Run | Cases | Pairs | Turns | Input tokens | Output tokens | Time per case | Wall clock |
|---|---|---|---|---|---|---|---|
| Juliet, pruning on | 12 | 12 | 29 | 0.09 M | 0.01 M | 44 s | 2 min |
| Juliet, pruning off, tier 2 | 24 | 48 | 78 | 0.24 M | 0.03 M | 117 s | 7 min |
| Juliet, pruning off, both tiers | 360 | 660 | 962 | 2.83 M | 0.33 M | 111 s | 97 min |
| sed | 5 | 49 | 49 | 1.43 M | 0.21 M | 15 min | 29 min |
| gzip | 5 | 223 | 34 | 0.52 M | 0.08 M | 7 min | 11 min |
| redis | 116 | 1715 | 1131 | 31.06 M | 3.25 M | 13 min | 132 min |
| redis probe | 4 | 36 | 23 | 0.23 M | 0.02 M | 5 min | 6 min |

redis ran with 12 agents at a time. The other runs ran beside it with 4 to 9
agents, so that at most 19 agents were active in total. Their wall clock times
are longer than they would be alone.

The whole evaluation used 36.4 million input tokens and 3.9 million output
tokens. The pair frontend needs 32 seconds for all five subjects and no
tokens.

Over all runs 22 submissions were handed back by the witness check and
repaired. An earlier version of the check had no control flow rule. On the
Juliet pairs without pruning the agent then kept 2 false pairs: it claimed
that two lines before the free ran after it. Rule 5 was added for that and
rejects such a witness.

## Not implemented, and why

1. Path conditions in the witness check. The check covers functions, call
   edges and control flow order. It does not check that the branch conditions
   along the witness can hold together. A constraint solver would be needed.
   The 75 false redis pairs pass the check for this reason.
2. A second opinion. Each case is judged once. The repeat measurements on
   redis show that a vote of several agents, or a reviewer agent that tries to
   refute a witness, would remove noise. It was left out for time and tokens.
3. Shared knowledge between agents. The 17 benchmark cases are judged 17
   times from scratch.
4. Tier 1 through the agent. Tier 1 pairs are reported as they are. The extra
   Juliet run shows the agent would handle them, at a cost.
5. Running code. The sandbox cannot execute anything, so no verdict is
   confirmed by a run.
6. The route to the free. The agent may reach the free site by another route
   than the frontend gave, as in the redis cluster case. The check accepts
   this as long as the free and the use are the ones of the pair.

## Running it

```sh
agent/run_all.sh
```

The script and its requirements are described in the
[README](../README.md). Results go to `results/agent`.

| File | Content |
|---|---|
| `<run>/cases/*.json` | One file per case: every use with verdict, reason, explanation and witness |
| `<run>/verdicts.csv` | One row per judged pair |
| `<run>/summary.txt` | Totals of the run |
| `<run>/transcripts.tar.gz` | The full conversations, with the reasoning of the model |
| `juliet*/pairs.json` | The Juliet pairs the frontend proposed in that run |
| `juliet*/score.txt`, `scored.csv` | The Juliet score per run and per pair |
| `projects.csv`, `references.csv` | The real-world subjects next to the paper, and the reference points |
| `tests.txt` | The tests of the witness check |

The runs are `juliet`, `juliet_unpruned`, `juliet_unpruned_all`, one per
real-world subject, and `redis_noreturn` for the probe.
