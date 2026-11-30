# Pair frontend

The pair frontend is the mechanical first half of the neuro-symbolic analyzer.
It uses no language model. It reads the C sources of a program and proposes
candidate pairs: a place where memory is freed and a later place where the same
memory may be used. Each pair comes with a witness: the common caller and the
call chains down to the free and to the use. Two agents filter the tier 2
pairs afterwards. They are described in [agent.md](agent.md).

Versions and build settings are in [environment.md](environment.md).

## Terms

| Term | Meaning |
|---|---|
| Step 1 | Strict mechanical pairs with few false ones. They are reported without an agent |
| Step 2 | Loose mechanical pairs that miss little, followed by the agents that filter them |
| Tier 1 | The pairs that step 1 produces |
| Tier 2 | The pairs that the mechanical half of step 2 produces |
| Pruning rules | `noreturn`, `kill`, `temporal` and `redefine`. They drop a pair when the use cannot come after the free. They apply to both tiers |
| Pass | One of the four internal passes of the analysis, listed below |

A pair has exactly one tier. A pair that qualifies for tier 1 is not listed in
tier 2. This note covers both tiers. The agent half of step 2 is in
[agent.md](agent.md).

## How it works

1. Every C file is compiled to LLVM bitcode without optimisation and put into
   SSA form with `mem2reg`.
2. A plugin for `opt`, `frontend/UafFacts.cpp`, dumps facts per file as JSON:
   the block graph, the calls, loads, stores and returns in order, and how
   each pointer is derived (parameter, global, field address, load, phi).
3. `frontend/pairs_core.py` joins the files of a program by symbol name. No
   linking is needed, so programs with several `main` functions are fine.
4. The analysis runs four passes over the joined facts.

| Pass | What it computes |
|---|---|
| 1 | The functions that never return |
| 2 | For every function, the locations it overwrites on every returning path |
| 3 | For every function, a summary: which pointers it frees, which it dereferences, whether it returns a freed pointer |
| 4 | Pairs: in every function, each free is matched with the uses it can reach |

Summaries describe a pointer relative to the function's parameters and to
globals, for example "the pointer stored in field 9 of the struct that
parameter 0 points to". A caller translates the description to its own values.
So the free and the use of a pair can sit in different functions, several
calls below their common caller.

A use is one of: a load or store through the pointer, passing it to a callee
that dereferences it, passing it to a modelled library function, or freeing it
again. The library model is `frontend/libc_model.py`.

## The two tiers

Tier 1 is meant to have few false pairs. Tier 2 is meant to miss little.

Tier 1 requires both of the following.

1. The free is unconditional. It is a call to `free`, or to a wrapper that
   frees its argument on every returning path. A null check before the free is
   allowed. Such a wrapper is reported as the free site itself.
2. The use is on the same SSA value. The value is followed through phi and
   select nodes along the edges the free can reach. A function that returns a
   pointer it freed makes the call result a freed value in the caller.

Tier 2 holds every other pair the frontend finds.

1. Same value, but the free is conditional inside a wrapper, such as a
   reference count that reaches zero.
2. Same value, but the use is a call to a function with no body and no model.
3. Same location: the use loads the pointer again from the location it was
   freed through. This covers struct fields, globals, and a local whose
   address is passed to a callee.
4. Stored before: the freed value was stored in a location earlier, and the
   use loads it from there.
5. Derived pointer: the used pointer was computed, through phi nodes, from a
   pointer loaded from the freed location. A cursor that walks an array is
   the usual case.

A call that both frees and uses a location pairs with itself when it sits in a
loop. This finds a free in one call of a function and a use in the next call
of the same function.

## Switches

Every pruning rule can be switched off, and every widening rule can be
switched on, so that each can be measured alone.

| Switch | Default | Rule |
|---|---|---|
| `noreturn` | on | A function that cannot return ends the path. This is propagated over the call graph. A free is only exported to callers if the function can return after it |
| `kill` | on | A store to the location ends a location pair. So does a store to a pointer loaded on the way to it, a callee that overwrites the location on every returning path, and `memset` or `memcpy` over the enclosing object |
| `temporal` | on | The use must be reachable from the free in the control flow graph |
| `redefine` | on | Running the definition of a value again, as in the next loop iteration, gives a new pointer |
| `externs` | on | Passing a pointer to a function with no body and no model is a tier 2 use |
| `indirect` | off | Indirect calls are resolved to every address-taken function with the same signature |
| `elements` | off | All elements of an array count as one location |
| `realloc` | off | `realloc` may free its argument |
| `cursors` | off | The mirror of tier 2 rule 5 on the free side: freeing a cursor also frees the location it was first loaded from |

## Results

Counts of candidate pairs with the default switches, which means all four
pruning rules on. A pair is one free site with one use site.

| Subject | Tier 1 pairs | Tier 2 pairs | False pairs | Missed bugs |
|---|---|---|---|---|
| Juliet | 126 | 12 | 0 | 0 of 138 |
| ed | 0 | 0 | not labelled | not labelled |
| sed | 1 | 49 | not labelled | not labelled |
| gzip | 0 | 223 | not labelled | not labelled |
| redis | 0 | 1715 | not labelled | not labelled |
| phptrace | 0 | 0 | not labelled | not labelled |

Only Juliet has ground truth, so only Juliet has a false and a missed count.

### Juliet

Juliet holds 138 known bugs, one in each flawed unit. The 138 fixed units hold
none. The units are the label-stripped ones described in
[baseline-exploration.md](baseline-exploration.md). Juliet marks the flawed
free and the flawed use of every bug. `subjects/juliet_flaws.csv` lists these
two lines per flawed unit. A pair is real when the flawed free is on its free
chain and the flawed use is on its use chain. Every other pair is false. A
known bug with no real pair is missed.

| | Tier 1 | Tier 2 |
|---|---|---|
| Pairs | 126 | 12 |
| Real pairs | 126 | 12 |
| False pairs | 0 | 0 |
| Known bugs found | 126 | the other 12 |

No bug is missed and no pair is false. The 12 bugs that need tier 2 are flow
variants 63 and 64. There the callee reaches the freed pointer through the
address of a local.

The support file `io.c` is analysed with every unit. The frontend learns from
its code that `printLine` and the other helpers dereference their argument. No
helper name is hardcoded.

### With the pruning rules off

With all four pruning rules off the frontend only matches a free and a use of
the same pointer. It does not ask which comes first.

| Subject | Tier 1 pairs | Tier 2 pairs | False pairs | Missed bugs |
|---|---|---|---|---|
| Juliet | 612 | 48 | 486 in tier 1, 36 in tier 2 | 0 of 138 |
| ed | 3 | 45 | not labelled | not labelled |
| sed | 955 | 1451 | not labelled | not labelled |
| gzip | 146 | 904 | not labelled | not labelled |
| redis | 4548 | 8531 | not labelled | not labelled |
| phptrace | 27 | 136 | not labelled | not labelled |

So the pruning rules remove all 522 false pairs of Juliet and lose no real one.
On Juliet 120 of the 138 fixed units have a pair without pruning and none has
one with it.

For scale, the CRED paper reports the following for the same subjects. The
units differ, so only the order of magnitude can be compared. CRED's candidate
pairs are closest to the table above, and its final warnings to the default.

| Subject | CRED candidate pairs | After its context stage | Final warnings | Bugs |
|---|---|---|---|---|
| ed | 34 | 32 | 2 | 0 |
| sed | 2258 | 441 | 29 | 26 |
| gzip | 382 | 117 | 1 | 1 |
| redis | 11019 | 395 | 20 | 16 |
| phptrace | 268 | 5 | 1 | 1 |

### Real-world subjects

With the default switches the pairs sit at few free sites. A free site usually
has several use sites.

| Subject | Free sites | Tier 1 pairs | Tier 2 pairs |
|---|---|---|---|
| ed | 0 | 0 | 0 |
| sed | 6 | 1 | 49 |
| gzip | 5 | 0 | 223 |
| redis | 67 | 0 | 1715 |
| phptrace | 0 | 0 | 0 |

Extraction and pairing of all five subjects take 32 seconds in total.

### Pairs checked by hand

Every free site of sed and gzip has been read against the source. For redis
only the free sites the agent reports were checked. They are listed in
[agent.md](agent.md). The verdicts are in `subjects/hand_triage.csv`.

| Subject | Free site | Verdict |
|---|---|---|
| sed | `lib/regexec.c:4282` | Real. The bug the paper shows. Reported in tier 2 with uses at lines 4292, 4294 and 4295 |
| sed | `lib/regcomp.c:3289` | Real. The only tier 1 pair. `free_charset` is called again at line 3305 when `create_token_tree` fails |
| sed | `lib/regcomp.c:3720` | Real. The same double free, seen on the field `char_classes` |
| sed | `lib/regcomp.c:3713` | False. On the path that frees twice the field `mbchars` is null, so nothing is freed here |
| sed | `lib/regcomp.c:1733` | False. The freed set is assigned again in every iteration before its use |
| sed | `sed/execute.c:780` | False. `ck_mkstemp` assigns the name again before the next use |
| gzip | `lib/vasnprintf.c:5199` | Real. `dp->conversion` is read at line 5203 after the directive array is freed |
| gzip | `lib/printf-parse.c:619`, `621`, `627`, `629` | False. The function frees and returns an error, and the caller returns at once on that error |

So 4 of the 11 free sites of sed and gzip hold a real pair and 7 do not. The
false ones need a branch to be related to an earlier one, a store on some
paths only, or the value of a field. This is what the agents are for.

The witness for the sed bug matches the path in the paper's figure: the loop in
`re_search_internal` calls `check_matching` at line 862, and five calls further
down `match_ctx_add_entry` frees at line 4282 and, on the next call, uses.

### Reference points

The reference points are the bugs the paper shows and the seven baseline
warnings. They are listed in `subjects/reference_points.csv`, with a verdict
from reading the code.

| Subject | Source | Free to use | By hand | Reported |
|---|---|---|---|---|
| sed | Paper | `regexec.c` 4282 to 4292, 4294, 4295 | Real | Yes, tier 2 |
| redis | Paper | `strbuf.c` 113 to `strbuf.h` 119 | Not reachable | Only with `noreturn` off |
| gzip | Baseline | `vasnprintf.c` 5199 to 5203 | Real | Yes, tier 2 |
| sed | Baseline | `execute.c` 780 to 775, 779 | False | Yes, tier 2 |
| sed | Baseline | `utils.c` 501 to 112 | Real | No |
| sed | Baseline | `utils.c` 470 to 366, 391 | Real | No |
| phptrace | Baseline | `trace_count.c` 208 to 207 | False | Only with `cursors` on |

1. The redis point is pruned on purpose. The free is followed by `luaL_error`,
   which never returns. With `noreturn` off the frontend reports it.
2. The `utils.c` 501 point goes through a linked list of open files. The
   frontend does not follow list links. So this real bug is missed.
3. The `utils.c` 470 points start at a `realloc` inside a wrapper. The
   frontend does not count `realloc` as a free by default, and the `realloc`
   switch does not reach these two either. So this real bug is missed too.
4. Of CRED's 44 bugs in these five subjects, the paper only shows the sed and
   redis ones. The paper says the single bug Clang finds in gzip is also found
   by CRED, which is probably the `vasnprintf.c` one. The frontend reports
   nothing in phptrace, where CRED reports one bug, so that one is likely
   missed.

## Ablation

One row per configuration. All columns count pairs. The Juliet columns give
the pairs of a tier and, in brackets, how many of them are false. "No pruning"
switches the four pruning rules off together.

| Configuration | Juliet tier 1 | Juliet tier 2 | Juliet missed | References | ed | sed | gzip | redis | phptrace |
|---|---|---|---|---|---|---|---|---|---|
| default | 126 (0) | 12 (0) | 0 | 6 of 11 | 0 | 50 | 223 | 1715 | 0 |
| no pruning | 612 (486) | 48 (36) | 0 | 8 of 11 | 48 | 2406 | 1050 | 13079 | 163 |
| no noreturn | 126 (0) | 12 (0) | 0 | 7 of 11 | 0 | 50 | 223 | 1751 | 0 |
| no kill | 126 (0) | 12 (0) | 0 | 6 of 11 | 32 | 380 | 223 | 3500 | 76 |
| no temporal | 612 (486) | 48 (36) | 0 | 8 of 11 | 46 | 2254 | 876 | 13019 | 103 |
| no redefine | 157 (31) | 12 (0) | 0 | 7 of 11 | 6 | 121 | 238 | 3650 | 24 |
| no externs | 126 (0) | 12 (0) | 0 | 6 of 11 | 0 | 50 | 223 | 1715 | 0 |
| with indirect | 126 (0) | 12 (0) | 0 | 6 of 11 | 0 | 50 | 223 | 5852 | 0 |
| with elements | 126 (0) | 12 (0) | 0 | 6 of 11 | 0 | 81 | 223 | 1785 | 0 |
| with realloc | 126 (0) | 12 (0) | 0 | 6 of 11 | 87 | 520 | 473 | 1839 | 2 |
| with cursors | 126 (0) | 12 (0) | 0 | 7 of 11 | 5 | 54 | 223 | 1900 | 3 |

`results/frontend/ablation.csv` splits every subject by tier as well.

What the rows show:

1. `temporal` matters most. Without it Juliet has 522 false pairs and redis
   goes from 1715 to 13019 pairs.
2. `kill` halves the redis pairs and removes all pairs of ed and phptrace. It
   costs no Juliet bug and no reference point.
3. `redefine` halves the redis pairs as well. Without it Juliet has 31 false
   pairs, all in tier 1.
4. `noreturn` removes 36 redis pairs. Among them is the redis example of the
   paper, which is the seventh reference point in that row.
5. `externs` has no effect on these subjects.
6. `indirect` more than triples the redis pairs. `realloc` adds many pairs in
   ed, sed and gzip. Both stay off.
7. `cursors` adds 15 free sites over all subjects and reports the phptrace
   baseline warning. The added pairs come from list traversals.

No configuration misses a Juliet bug. The redis example is the only reference
point that a pruning rule removes for a sound reason. With `temporal` or
`redefine` off the phptrace baseline warning also appears, but only because the
next loop iteration is then taken to hold the same pointer.

## Tests

`frontend/tests` holds 22 small C files, one per rule. Each marks the pairs it
expects in comments, for the default switches and for the switch it is about.
`frontend/run_tests.py` checks that the reported pairs match exactly. All 33
runs pass.

## Not implemented, and why

1. Path feasibility. The frontend does not relate a branch to an earlier
   branch or to a return code. The gzip `printf-parse.c` pairs are of this
   kind. This is left to the agent.
2. Heap aliasing beyond identical access paths. Two pointers match only if
   they are the same value or are loaded through the same root and fields.
   Linked lists and containers are not followed. A pointer analysis such as
   SVF would cover this. It was left out for time.
3. A kill through a different pointer. A store only ends a pair if it goes
   through the same root and fields as the free. The ed pairs that `cursors`
   adds are of this kind.
4. Access paths longer than 4 steps. They are dropped, which keeps the
   summaries of recursive functions finite.
5. Size of a `memset`. Any `memset` or `memcpy` counts as overwriting the
   whole object. A partial one can hide a pair.
6. `longjmp`. It ends the path like any function that never returns. A use
   after the matching `setjmp` returns is missed.
7. Union members. They share one field number, so two pointers stored in a
   union can be confused.
8. Indirect calls, `realloc`, array elements and freed cursors. They exist as
   switches and are off, because each adds many pairs.
9. C++. Only the C test cases of Juliet are used.
10. More than 32 leaf sites per summary entry. The rest are dropped from the
    report, not from the analysis.

## Running it

```sh
docker run --rm -v "$PWD":/work cs6215-uaf frontend/run_all.sh
```

Results go to `results/frontend`. Each subject has `pairs.json`, grouped by
free site, with the tier, the rule, the pointer description and both call
chains of every pair.
