# Agent

The agent is the second half of step 2. It reads the tier 2 pairs of the
[pair frontend](frontend.md) and decides which of them are real. Tier 1 pairs
are reported without it.

It works in two passes with two kinds of agent.

1. The first agent judges every tier 2 pair. A pair it keeps needs a witness
   that passes a mechanical check.
2. The reviewer is a second, independent agent. It tries to refute every pair
   the first agent kept.

The final report of the analyzer is the tier 1 pairs plus the tier 2 pairs
that the first agent keeps and the reviewer does not refute.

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

For a Juliet unit the sandbox holds the label-stripped unit and the support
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

The check has two limits that matter in the results.

1. One verdict may cover several uses with one witness. Rule 4 then asks for
   a use step of at least one of these uses, not of each.
2. Files are compared by base name. The check cannot tell two copies of a
   file apart.

A submission that fails is handed back with the list of problems. After three
failed repairs the submission is taken as it is. Every pair then has one of
four outcomes.

| Outcome | Meaning | Goes on |
|---|---|---|
| Kept | `uaf` and the witness holds | To the reviewer |
| Rejected | `not_uaf` | Not reported |
| Unverified | `uaf`, but the witness never held | Not reported |
| Unresolved | No verdict: out of turns, out of time, or an error | Reported |

## The reviewer

The first agent is noisy on large code. It sometimes keeps a use that the
program cannot reach. The reviewer is there to remove these.

For every case in which the first agent kept a pair, a new agent starts with a
fresh sandbox and the same tools. It gets the kept pairs with the explanation
and the numbered witness of the first agent, and nothing else from that
conversation. Its task is to break each claim. A claim is refuted when the
reviewer can show one of the following with a line of code.

1. Control cannot go from one step of the witness to the next.
2. The pointer or its location is overwritten between the free and the use.
3. The free does not release the block that is used.
4. The use does not access the freed block.

A rare path, a failing allocation or hostile input is no reason to refute. A
doubt that cannot be tied to a line is no reason either. If the reviewer
cannot break a claim it confirms it.

A refutation must name its evidence: the file, line and function of the code
that breaks the claim. `submit` checks that this line lies inside that
function, as for a witness step. The reasoning itself is not checked.

| Decision | Meaning | Reported |
|---|---|---|
| Confirmed | The reviewer could not break the claim | Yes |
| Refuted | The reviewer names the code that breaks it | No |
| Not reviewed | The reviewer gave no decision | Yes |

The instructions of the reviewer were written after the redis results of the
first pass were known, and changed once after a trial on six cases. The change
added two facts: every listed line exists in the analysed build, and a pair
can name the copy of a file that is not linked into the program at hand. So
the reviewer was not tested blind on redis.

## Limits

| Limit | Value |
|---|---|
| Agents at the same time | 12 by default. The committed runs overlapped, with 19 at most |
| Turns per case | 40 |
| Time per case | Told to finish after 25 minutes, stopped after 37 |
| Output per turn | 16000 tokens |
| Tool output | 8000 characters |
| Rejected submissions | 3 |
| Failed model calls | Tried again up to 20 times, which covers an outage of 15 minutes |

The limits are the same for both kinds of agent.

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
| Judged by the first agent | none | 12 |
| Kept | | 12 |
| Refuted by the reviewer | | 0 |
| Reported | 126 | 12 |
| False pairs reported | 0 | 0 |

| | Analyzer | Baseline |
|---|---|---|
| Known bugs found | 138 of 138 | 36 of 138 |
| Known bugs missed | 0 | 102 |
| False pairs or false warnings | 0 | 0 |

With pruning on the frontend leaves no false pair on Juliet. Before any model
call it holds exactly the 138 real pairs. Tier 1 reports 126 of them and the
agents are asked about the other 12. So here the agents can only keep or lose
those 12. Both keep all 12. This result shows how the work is divided. It does
not show that the agents can filter.

### Pruning off

With the four pruning rules off the frontend only matches pointers. Juliet
then has 522 false pairs. Two runs measure whether the agents remove them.

| Run | Pairs judged | Real | False | Real kept | False rejected | False kept | Real lost |
|---|---|---|---|---|---|---|---|
| Tier 2 only | 48 | 12 | 36 | 12 | 36 | 0 | 0 |
| Both tiers | 660 | 138 | 522 | 138 | 522 | 0 | 0 |

The first run follows the workflow: only tier 2 goes to the agents. The second
run is an extra. It also hands the tier 1 pairs to the agents, which the
workflow never does. In both runs the first agent removes every false pair and
keeps every real one. Of the 522 rejections, 520 give the reason `no_path`
and 2 give `reassigned`. The reviewer then confirms every kept pair: 12 of 12
and 138 of 138.

What reaches the output without pruning depends on the routing.

| Routing | Real pairs reported | False pairs reported |
|---|---|---|
| The workflow: tier 1 reported as it is, tier 2 to the agents | 138 | 486 |
| The extra run: both tiers to the agents | 138 | 0 |

In the workflow the 486 false tier 1 pairs never meet an agent, so they are
reported. The filtering of the first agent shows only in the extra run.

So on Juliet the first agent alone does what the four pruning rules do. The
rules do it in seconds and without a model. The agent needs 360 cases and
about 3.2 million tokens.

### What the stripped units still tell

The units are label-stripped, not blind. `agent/audit.py` measures what is
left. Its output is `results/agent/audit.txt`.

1. The number of generated function names tells the variant. Every fixed unit
   has at least three `func_N` names. 137 of the 138 flawed units have one or
   two. The rule is right on 275 of 276 units. The exception is `unit_180`.
2. Fixed units are longer: 105 lines in the median against 31.
3. The support files keep their names, so the suite can be recognised. The
   model writes "Juliet" in 24 of the 558 Juliet transcripts: 4 of 396 of the
   first agent and 20 of 162 of the reviewer. The model has most likely seen
   Juliet in training.

Whether the model used the cue is not known. No transcript counts functions.
The cue alone does not explain the result. On the 660 pairs of the extra run
the rule on function names would keep 214 false pairs and lose one real pair.
The first agent keeps no false pair and loses none. 216 of the 522 false pairs
lie in flawed units, beside the real pair of the same unit, and the agent
rejects all of them. For the 306 false pairs in fixed units the cue cannot be
ruled out as a help.

## Results on the real-world subjects

Pruning on. A pair is one free site with one use site.

| Subject | Tier 1 pairs | Tier 2 pairs | Tier 2 free sites | Kept by the first agent | Refuted by the reviewer | Reported pairs | Reported free sites |
|---|---|---|---|---|---|---|---|
| ed | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| sed | 1 | 49 | 5 | 41 | 1 | 41 | 3 |
| gzip | 0 | 223 | 5 | 1 | 0 | 1 | 1 |
| redis | 0 | 1715 | 67 | 113 | 96 | 17 | 13 |
| phptrace | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

No pair is unverified, unresolved or left without a review.

The reasons of the 1832 pairs the first agent rejects:

| Reason | sed | gzip | redis |
|---|---|---|---|
| `no_path` | 0 | 222 | 591 |
| `reassigned` | 8 | 0 | 504 |
| `different_object` | 0 | 0 | 311 |
| `not_freed` | 0 | 0 | 181 |
| `not_a_use` | 0 | 0 | 15 |

### Hand check

Every free site of sed and gzip, and every redis free site the first agent
keeps, was checked by reading the code. Nothing was run. The verdicts are in
`subjects/hand_triage.csv`.

| Subject | Free site | First agent | Reviewer | By hand |
|---|---|---|---|---|
| sed | `lib/regexec.c:4282` | Kept, 39 pairs | Confirms all 39 | Real. The bug the paper shows. `bkref_ents` is freed on a failed `realloc` and not cleared. `get_subexp` drops the error at line 2855, so the array is used again and freed again at line 4262 |
| sed | `lib/regcomp.c:3720` | Kept, 1 pair | Confirms | Real. `free_charset` runs a second time at line 3305 when `create_token_tree` fails. Tier 1 reports the same bug at line 3289 |
| sed | `lib/regcomp.c:3713` | Kept, 1 pair | Refutes | False. On the path that calls `free_charset` twice, `mbchars` is null, so this line frees nothing |
| sed | `lib/regcomp.c:1733` | Rejected, 5 pairs | | False. The set is assigned again in every iteration |
| sed | `sed/execute.c:780` | Rejected, 3 pairs | | False. `ck_mkstemp` assigns `out_file_name` again before the next use |
| gzip | `lib/vasnprintf.c:5199` | Kept, 1 pair | Confirms | Real. `dp` points into the directive array that `CLEANUP` has freed |
| gzip | `lib/printf-parse.c:619`, `621`, `627`, `629` | Rejected, 222 pairs | | False. The function frees and returns an error, and the caller returns at once |
| redis | `deps/hiredis/sds.c:157` under `clusterReadHandler` | Kept, 17 pairs | Confirms 5, refutes 12 | Wrong copy. The server links `src/sds.c`, so this free does not run there. The path the agent gives is the one of the next row |
| redis | `src/sds.c:157` under `clusterReadHandler` | Rejected, 17 pairs | | Real by the code. A gossip entry can make `clusterProcessGossipSection` free the link that is being processed at line 1343, and `clusterSendPing` uses it at line 1681. It needs a misbehaving cluster peer |
| redis | `src/redis-benchmark.c`, 12 of 17 frees of `cmd` | Kept, 96 pairs | Confirms 12, refutes 84 | 12 pairs are real, 9 name the wrong copy of `sds.c`, 75 are false. See below |

Two hand labels were corrected later.

1. The `regcomp.c:3713` pair was first labelled real. The reviewer refuted
   it, and its reason holds in the source. So the agreement between the
   reviewer and this label is not independent. The same check was made for
   every other pair the reviewer refutes against a hand label. There is none.
2. The cluster link site in the hiredis copy was first labelled real, and its
   five surviving pairs were counted as a detection. A check of the report
   showed that their free site is in the copy the server does not link. The
   site now has the label `twin`.

The benchmark pattern: `redisFormatCommand` leaves `cmd` unchanged when an
allocation fails, and its result is not checked. In a looping run `cmd` then
still points to the block freed before, and `sdscatlen` reads it. That read
is real, on an allocation failure only. The read copies a huge length and
crashes, so the frees after it are never reached. The 75 kept pairs whose use
is a later `free(cmd)` are therefore false.

The wrong copy: `sds.c` exists twice, in `src` and in `deps/hiredis`, and each
program links one of them. The frontend joins files by function name and
cannot tell which. So a pair can name the copy that the program at hand does
not contain. The benchmark links the hiredis copy and the server links the
`src` copy. In the result files such a pair has the label `twin`. A pair is
a twin when its use is in the wrong copy, or when its free is.

### What the reviewer changes

The hand labels of the pairs the first agent keeps, and of the ones the
reviewer then refutes:

| | Pairs | Real | Wrong copy | False |
|---|---|---|---|---|
| sed, kept by the first agent | 41 | 40 | 0 | 1 |
| sed, refuted by the reviewer | 1 | 0 | 0 | 1 |
| gzip, kept by the first agent | 1 | 1 | 0 | 0 |
| gzip, refuted by the reviewer | 0 | 0 | 0 | 0 |
| redis, kept by the first agent | 113 | 12 | 26 | 75 |
| redis, refuted by the reviewer | 96 | 0 | 21 | 75 |
| Juliet, three runs, kept | 162 | 162 | 0 | 0 |
| Juliet, three runs, refuted | 0 | 0 | 0 | 0 |

Of the 26 wrong copy pairs, 9 belong to the benchmark and 17 are the cluster
link case. All 17 have their free in the hiredis copy, which the server does
not link. The reviewer refutes the 8 whose use is in the hiredis copy as well,
and 4 of the other 9. For those 4 it argues that the send buffer always has
one header type, so the code for the other types is not reached with it. It
confirms 5 pairs whose use is in the `src` copy. It did not see that their
free is in the wrong copy.

1. The reviewer removes all 76 pairs labelled false. 75 are the one benchmark
   pattern. The other is the sed pair whose label was corrected after the
   reviewer refuted it.
2. It removes 21 of the 26 wrong copy pairs.
3. It refutes none of the 215 pairs labelled real.
4. After the review, 54 of the 59 reported real-world pairs are labelled
   real. They lie at 16 free sites and go back to four bugs. The other 5 are
   the cluster pairs with the wrongly located free. None is labelled false.

14 of the 75 false pairs passed the witness check without a use step of
their own. They belong to one benchmark case, `c080`. Its agent gave one
witness for 15 later frees, and the use step of that witness is only the
first of them. The reviewer refuted all 15.

The reviewer cannot bring back what the first agent rejected. The 6 real redis
free sites the first agent dropped stay dropped. Five are benchmark frees. The
sixth is the cluster link bug in the `src` copy, which is the copy the server
links. The agent of that case rejected all 17 pairs. So the analyzer reports
that bug only through its hiredis twin. This is a lead for a reader, not a
correctly located pair.

The reviewer is kept as part of the analyzer.

### How stable the verdicts are

Redis gives two natural repeat measurements of the first agent.

1. `sds.c` is compiled twice, so 9 cases exist twice and two agents judge the
   same code. They agree on 8 of the 9. They differ on the cluster link: the
   agent with the hiredis copy finds the route through the gossip section and
   keeps 17 pairs. The agent with the `src` copy, the one the server links,
   only checks the route the frontend gave and rejects all 17.
2. The 17 frees of `cmd` in the benchmark are the same pattern. 12 agents
   report it and 5 reject it. Of the 12, 7 keep only the real read and 5 also
   keep the 15 or 16 later frees.

So the first agent is stable on sed, gzip and Juliet, and noisy on redis. It
misses a real pattern in about one case out of three there, and it
over-reports uses in about one out of three.

The reviewer is steadier on the same cases. In all 12 benchmark cases it
confirms exactly the one read through the linked copy and refutes the rest. It
is not deterministic either: in the trial before the final run it confirmed the
`regcomp.c:3713` pair, and in the final run it refuted it.

## Compared with the paper

The CRED paper reports warnings and bugs as pairs. The frontend lists every
dereferencing line as its own use, so it has more pairs per bug than CRED.
Free sites and root causes are the fairer units.

| Subject | CRED warnings | CRED bugs | Reported pairs | Reported free sites | Root causes by hand |
|---|---|---|---|---|---|
| ed | 2 | 0 | 0 | 0 | 0 |
| sed | 29 | 26 | 41 | 3 | 2 |
| gzip | 1 | 1 | 1 | 1 | 1 |
| redis | 20 | 16 | 17 | 13 | 1 |
| phptrace | 1 | 1 | 0 | 0 | 0 |

The redis root cause is the benchmark bug, with 12 pairs at 12 free sites.
The other 5 redis pairs, at one free site, are the cluster link lead. They
are not counted as a root cause because their free site is in the wrong copy
of `sds.c`. In total the analyzer reports four correctly located bugs.

The cases the paper shows:

| Case | Frontend | First agent | Reviewer |
|---|---|---|---|
| sed, `regexec.c` 4282 to 4292, 4294, 4295 | Tier 2 | Keeps all three | Confirms all three |
| redis, `strbuf.c` 113 to `strbuf.h` 119 | Removed by `noreturn` | Not asked. In a probe it rejects the pair | |

1. sed. The analyzer reports the bug of the paper, with a witness, and one
   more bug: the double free in `regcomp.c`.
2. gzip. Same single bug as CRED.
3. ed. CRED has 2 false warnings. The analyzer reports nothing.
4. redis. The example of the paper is not reported. The free is followed by
   `luaL_error`, which never returns. The probe hands the 36 pairs that only
   `noreturn` removes to the first agent anyway. It rejects all 36 with the
   reason `no_path`, so the two halves of the analyzer agree. The paper does
   not list its other 15 redis bugs, so they cannot be matched.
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

| Run | Pass | Cases | Pairs | Turns | Input tokens | Output tokens | Time per case |
|---|---|---|---|---|---|---|---|
| Juliet, pruning on | First | 12 | 12 | 29 | 0.09 M | 0.01 M | 44 s |
| | Review | 12 | 12 | 40 | 0.14 M | 0.02 M | 43 s |
| Juliet, pruning off, tier 2 | First | 24 | 48 | 78 | 0.24 M | 0.03 M | 117 s |
| | Review | 12 | 12 | 45 | 0.15 M | 0.02 M | 89 s |
| Juliet, pruning off, both tiers | First | 360 | 660 | 962 | 2.83 M | 0.33 M | 111 s |
| | Review | 138 | 138 | 519 | 1.76 M | 0.17 M | 51 s |
| sed | First | 5 | 49 | 49 | 1.43 M | 0.21 M | 15 min |
| | Review | 3 | 41 | 31 | 1.02 M | 0.10 M | 19 min |
| gzip | First | 5 | 223 | 34 | 0.52 M | 0.08 M | 7 min |
| | Review | 1 | 1 | 8 | 0.10 M | 0.01 M | 3 min |
| redis | First | 116 | 1715 | 1131 | 31.06 M | 3.25 M | 13 min |
| | Review | 13 | 113 | 176 | 6.09 M | 0.57 M | 20 min |
| redis probe | First | 4 | 36 | 23 | 0.23 M | 0.02 M | 5 min |

The first pass used 36.4 million input tokens and 3.9 million output tokens.
The review added 9.3 million and 0.9 million, about a quarter. The pair
frontend needs 32 seconds for all five subjects and no tokens.

In the first pass redis ran with 12 agents at a time and took 132 minutes. The
other runs ran beside it with 4 to 9 agents, so that at most 19 agents were
active in total. The review ran with 15 agents at most and took about 50
minutes. The endpoint was unreachable twice during the review, for 5 and for
15 minutes. The review times of sed and redis include that waiting.

Over all runs 22 submissions of the first agent and 10 of the reviewer were
handed back by the mechanical checks and repaired. An earlier version of the
witness check had no control flow rule. On the Juliet pairs without pruning
the first agent then kept 2 false pairs: it claimed that two lines before the
free ran after it. Rule 5 was added for that and rejects such a witness.

## Not implemented, and why

1. Path conditions in the witness check. The check covers functions, call
   edges and control flow order. It does not check that the branch conditions
   along the witness can hold together. A constraint solver would be needed.
   The 75 false redis pairs pass the check for this reason. The reviewer now
   catches them, but by reading, not by proof.
2. A witness per pair. One witness can stand for several uses. A replay of
   all stored witnesses with a rule that asks every pair for a use step of
   its own drops 14 of the 317 kept pairs. All 14 are labelled false. The
   rule was not built in, because the runs were finished.
3. A check of the reviewer's reasoning. Only the location of its evidence is
   checked. A wrong refutation would remove a real pair unnoticed. None was
   found among the labelled pairs.
4. A review of rejected pairs. The reviewer only sees what the first agent
   kept, so it cannot recover a real pair that was rejected. On redis the
   first agent drops about one real pattern in three.
5. Link information. The frontend does not know which copy of a file a
   program links. The reviewer works this out from the Makefiles case by
   case. It did so for the use sites, not for the free site of the
   cluster case.
6. Shared knowledge between agents. The 17 benchmark cases are judged 17
   times from scratch.
7. Tier 1 through the agents. Tier 1 pairs are reported as they are. The
   extra Juliet run shows the agents would handle them, at a cost.
8. Running code. The sandbox cannot execute anything, so no verdict is
   confirmed by a run.
9. The route to the free. An agent may reach the free site by another route
   than the frontend gave, as in the redis cluster case. The check accepts
   this as long as the free and the use are the ones of the pair.

## Running it

```sh
agent/run_all.sh
```

The script and its requirements are described in the
[README](../README.md). It runs the first pass, then the review. Results go to
`results/agent`.

| File | Content |
|---|---|
| `<run>/cases/*.json` | One file per case: every use with verdict, reason, explanation and witness |
| `<run>/verdicts.csv` | One row per judged pair |
| `<run>/summary.txt` | Totals of the first pass |
| `<run>/reviews/*.json` | One file per reviewed case: every kept use with decision, explanation and evidence |
| `<run>/reviews.csv` | One row per reviewed pair |
| `<run>/review_summary.txt` | Totals of the review |
| `<run>/transcripts.tar.gz`, `review_transcripts.tar.gz` | The full conversations of both passes, with the reasoning of the model |
| `juliet*/pairs.json` | The Juliet pairs the frontend proposed in that run |
| `juliet*/score.txt`, `scored.csv` | The Juliet score per run and per pair, before and after the review |
| `projects.csv`, `references.csv` | The real-world subjects next to the paper, and the reference points |
| `audit.txt` | The hint of the variant that the stripped Juliet units keep, how often the model names the suite, and the kept pairs without a use step of their own |
| `tests.txt` | The tests of the mechanical checks |

The runs are `juliet`, `juliet_unpruned`, `juliet_unpruned_all`, one per
real-world subject, and `redis_noreturn` for the probe.
