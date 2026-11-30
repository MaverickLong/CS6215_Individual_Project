# Baseline exploration

Notes from 28 November 2026. Versions and settings are in
[environment.md](environment.md).

## Choice of baseline

The reference paper is CRED (Yan, Sui, Chen and Xue, ICSE 2018). We found no
public release of CRED, so it cannot be run. The baseline is the Clang Static
Analyzer, one of the four tools the paper compares CRED against. Its
`unix.Malloc` checker reports use after free.

## What we tried

### Native macOS

First attempt: Homebrew LLVM 18.1.8 on macOS 27.2.1, arm64.

| Subject | Result |
|---|---|
| Juliet CWE-416 | Works |
| ed 1.1 | Works |
| sed 4.2 | Works |
| gzip 1.6 | Works |
| redis 3.2.6 | Four source files do not compile |
| phptrace 0.3.0 | The command line tool compiles. The PHP extension does not |

The redis failures are specific to arm64 macOS. `aof.c`, `replication.c` and
`redis-check-aof.c` use `fstat64` and `struct stat64`, which do not exist
there. `debug.c` reads x86 register fields. The phptrace extension needs PHP 5
headers and `phpize`, which the host does not have.

### Docker

Second attempt: Ubuntu 24.04 with clang 18.1.3 and PHP 5.6 headers. The first
run hit five problems. All were fixed in the build copy, not in the sources.

| Problem | Fix |
|---|---|
| sed: `configure` cannot guess the build type on Linux arm64 | Replace the bundled `config.guess` and `config.sub` |
| gzip: make tries to regenerate autotools files and fails | Give every file in the build copy the same timestamp |
| gzip: three gnulib files reject glibc 2.28 and later | Apply gnulib's upstream fix |
| sed: glibc's regex is picked, so `lib/regexec.c` is skipped | Configure with `--with-included-regex` |
| phptrace: the command line tool fails to link | Compile with `-fcommon` |

After the fixes all five subjects build and are analysed with no compile
errors.

The gzip timestamp problem came back when the run was repeated from a fresh
clone, because git does not keep file timestamps. Preserving them during the
copy was not enough. The script now resets them. A run from a fresh clone
reproduces the committed result files exactly.

## Why Docker

1. Only Docker analyses all five subjects completely.
2. Every reported number comes from one environment.
3. Anyone with Docker can reproduce the run.
4. Nothing was lost. Where native worked, the results were identical: all 138
   Juliet verdicts, and the same memory lifetime warnings on every subject,
   including the parts of redis and phptrace that compiled natively.

The native path was removed from the scripts and the results.

## Results

Wall times are from one run. The full run took 3 minutes 8 seconds on 10 CPUs.

Juliet CWE-416: 138 cases, 36 detected, 102 missed, no false alarms.

| Subject | Translation units | Compile errors | Use after free warnings | Wall time |
|---|---|---|---|---|
| ed | 8 | 0 | 0 | 7 s |
| sed | 18 | 0 | 5 | 13 s |
| gzip | 71 | 0 | 1 | 26 s |
| redis | 102 | 0 | 0 | 119 s |
| phptrace | 17 | 0 | 1 | 22 s |

Warning locations:

| Subject | Location |
|---|---|
| sed | `sed/execute.c:775`, `sed/execute.c:779` |
| sed | `sed/utils.c:112`, `sed/utils.c:366`, `sed/utils.c:391` |
| gzip | `lib/vasnprintf.c:5203` |
| phptrace | `cmdtool/trace_count.c:207` |

There were no double free warnings. The seven warnings were later checked
by reading the code: four are real and three are false. The verdicts are in
`subjects/reference_points.csv` and discussed in [agent.md](agent.md).

## Observations

1. Juliet matches the paper. The paper reports that Clang finds 36 of the 138
   bugs. Clang 18 finds the same number here.
2. The 36 detected cases are the `char` and `wchar_t` families, flow variants
   01 to 18.
3. Most misses come from the loop bound. In the `int`, `int64_t`, `long`,
   `struct` and `return_freed_ptr` families a loop runs before the `free`. The
   analyzer gives up on a path after 4 loop iterations. Raising the bound to
   200 makes it report the bug in one sample case from each of `int`, `struct`
   and `return_freed_ptr`.
4. The remaining misses are flow variants 63 and 64 of the `char` and
   `wchar_t` families. The free and the use are in different files, and each
   file is analysed on its own.
5. The baseline misses both bugs that the paper shows as examples. One is in
   sed, `lib/regexec.c`, freed at line 4282 and used at lines 4292 to 4295. The
   other is in redis, `deps/lua/src/lua_cjson.c`. The line numbers in the paper
   match our sources, so the versions are right.
6. The redis example looks unreachable. `json_check_encode_depth` frees the
   buffer and then calls `luaL_error`, which ends in `luaD_throw` and does not
   return. The frontend's `noreturn` rule and the agent later came to the same
   conclusion. The paper's bug counts should be read as a reference, not as
   ground truth.
7. The paper lists gzip at 644 KLOC. We count 48 KLOC. The other four subjects
   are within 10 percent of the paper's figures.

## Label-stripped Juliet units

Juliet reveals its ground truth in the source: function names contain `bad` or
`good`, comments say FLAW or FIX, and fixed code prints "Benign, fixed string".
A language model could answer from these hints.

`subjects/strip_juliet_labels.py` removes them. Each test case becomes two
units, one with only the flawed code and one with only the fixed code. Comments
and the test driver are dropped. Label-bearing identifiers, strings and file
names are replaced. Unit ids are shuffled with a fixed seed.

Checks on the 276 units:

1. A search for bad, good, flaw, fix, benign, CWE and omit finds nothing.
2. Every unit compiles.
3. The baseline verdicts are unchanged: 36 flawed units flagged, no fixed unit
   flagged.
4. The output is identical under Python 3.12 and 3.14.

The mapping back to Juliet is `subjects/juliet_labels.csv`. The analyzer under
test must not be able to read it.

The units are stripped of labels, not blind. Three hints of the variant are
left. They were found after the agent runs.

1. A fixed unit holds more generated function names. Every fixed unit has at
   least three `func_N` names and 137 of 138 flawed units have one or two.
2. A fixed unit is longer: 105 lines in the median against 31.
3. The support files keep their names, such as `std_testcase.h` and
   `printLine`, so a model can recognise the suite.

[agent.md](agent.md) says what this means for the agent results.

## Open points

1. redis is built with libc malloc, so jemalloc is not analysed.
2. Cross translation unit analysis is off. Turning it on may change the
   results for Juliet variants 63 and 64.
3. The Dockerfile uses image tags, not digests.
