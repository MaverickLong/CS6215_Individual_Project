# Use-After-Free Detection: Symbolic Baseline versus Neuro-Symbolic Analysis

Individual project for CS6215 Advanced Topics in Program Analysis, NUS, Fall
2026.

The project compares a symbolic static analyzer with a self-designed
neuro-symbolic analyzer on one task: finding use-after-free bugs in C code. The
task and the subjects follow the CRED paper (Yan, Sui, Chen and Xue, ICSE
2018). CRED has no public release, so the symbolic baseline is the Clang Static
Analyzer, one of the tools that paper compares against.

## The analyzer

The neuro-symbolic analyzer has two parts.

1. The pair frontend is mechanical. It reads the LLVM IR and proposes
   candidate pairs of a free and a later use, in two tiers. Tier 1 pairs are
   strict and are reported as they are. Tier 2 pairs are loose.
2. The first agent is a language model with tools. It judges every tier 2
   pair in its own sandbox. A verdict of use after free needs a witness path,
   and the witness is checked mechanically against the call graph and the
   control flow graphs.
3. The reviewer is a second agent. It tries to refute every pair the first
   agent kept, and must name the code that breaks the claim.

The report of the analyzer is the tier 1 pairs plus the tier 2 pairs that the
first agent keeps and the reviewer does not refute.

## Layout

| Path | Content |
|---|---|
| `baseline/` | Scripts that run the Clang Static Analyzer baseline |
| `frontend/` | The pair frontend: fact extractor, analysis, tests, evaluation scripts |
| `agent/` | The agents: sandbox, tools, witness check, reviewer, runner, scoring scripts |
| `docker/` | Dockerfile of the analysis environment |
| `subjects/src/` | Sources of the evaluation subjects |
| `subjects/build_subject.sh` | Build recipe shared by the baseline and the frontend |
| `subjects/juliet_stripped/` | Juliet test cases with the ground-truth labels stripped. A hint of the variant is left, see [docs/agent.md](docs/agent.md) |
| `subjects/juliet_labels.csv` | Mapping from the stripped units back to Juliet |
| `subjects/juliet_flaws.csv` | The flawed free and the flawed use of every flawed unit |
| `subjects/strip_juliet_labels.py` | Script that produces the stripped units |
| `subjects/reference_points.csv` | Known bugs and baseline warnings used as reference points |
| `subjects/cred_reported.csv` | The numbers the CRED paper reports for the five subjects |
| `subjects/hand_triage.csv` | Free sites checked by hand, with the verdict |
| `results/baseline/` | Baseline output |
| `results/frontend/` | Pair frontend output |
| `results/agent/` | Agent output: verdicts, witnesses, reviews, scores |
| `docs/` | Notes. Start at [docs/README.md](docs/README.md) |
| `tex/` | The report: `report.tex`, `report.bib` and the ACM class |

## Subjects

| Subject | Version | Size |
|---|---|---|
| Juliet CWE-416 | 1.3 | 138 C test cases |
| ed | 1.1 | 3 KLOC |
| sed | 4.2 | 35 KLOC |
| gzip | 1.6 | 48 KLOC |
| redis | 3.2.6 | 130 KLOC |
| phptrace | 0.3.0 | 6 KLOC |

## Reproducing the results

The baseline and the pair frontend only need Docker. The agents also need
Python 3 with the `openai` package on the host and a model endpoint. Tested
with Docker 28.5.1 on an arm64 host. Run the commands from the repository
root.

1. Build the image.

   ```sh
   docker build -t cs6215-uaf docker
   ```

2. Run the baseline. It takes about three minutes.

   ```sh
   docker run --rm -v "$PWD":/work cs6215-uaf baseline/run_all.sh
   ```

3. Run the pair frontend. It takes about seven minutes, most of it in the
   ablation.

   ```sh
   docker run --rm -v "$PWD":/work cs6215-uaf frontend/run_all.sh
   ```

4. Run the agents. This step runs on the host, because it starts one sandbox
   container per agent. It needs the frontend facts of step 3 in
   `build/frontend`. It runs the first agent on every tier 2 pair and then the
   reviewer on what was kept. With 12 agents at a time it takes about five
   hours and about 50 million tokens.

   ```sh
   export SOCLAAS_BASE_URL=<OpenAI compatible URL>
   export SOCLAAS_API_KEY=<key>
   export SOCLAAS_MODEL=x-test-2
   AGENT_PYTHON="uv run --with openai==3.60.0 python" agent/run_all.sh
   ```

   Without `uv`, install `openai` into the host Python and run
   `agent/run_all.sh`. `AGENT_JOBS` sets the number of agents that run at the
   same time.

The result files of steps 2 and 3 are deterministic, so `git status` should
show no changes after either run. The agents are not deterministic. The script
keeps finished cases and reviews in `results/agent`, so step 4 does nothing
new until that directory is removed, and a fresh run can give other verdicts.

## Expected baseline output

Each directory under `results/baseline/` has a `summary.txt`. The real-world
subjects also have `warnings.csv`, `build.log` and the raw SARIF files. Juliet
has `verdicts.csv`.

| Subject | Result |
|---|---|
| Juliet CWE-416 | 36 of 138 detected, no false alarms |
| ed | 0 use after free warnings |
| sed | 5 use after free warnings |
| gzip | 1 use after free warning |
| redis | 0 use after free warnings |
| phptrace | 1 use after free warning |

Every subject should report 0 compile errors.

## Expected frontend output

`results/frontend/` holds `tests.txt`, `juliet/`, one directory per real-world
subject with `pairs.json` and `summary.txt`, `references.csv` and
`ablation.csv`. The numbers are explained in
[docs/frontend.md](docs/frontend.md).

The tests should report 33 runs and 0 failures.

| Subject | Tier 1 pairs | Tier 2 pairs | False pairs | Missed bugs |
|---|---|---|---|---|
| Juliet CWE-416 | 126 | 12 | 0 | 0 of 138 |
| ed | 0 | 0 | not labelled | not labelled |
| sed | 1 | 49 | not labelled | not labelled |
| gzip | 0 | 223 | not labelled | not labelled |
| redis | 0 | 1715 | not labelled | not labelled |
| phptrace | 0 | 0 | not labelled | not labelled |

## Expected agent output

`results/agent/` holds one directory per run and the files `projects.csv`,
`references.csv` and `audit.txt`. The numbers are explained in
[docs/agent.md](docs/agent.md). The agents are not deterministic, so a fresh
run can differ from these.

| Subject | Tier 1 pairs | Tier 2 pairs | Kept by the first agent | Refuted by the reviewer | Reported pairs | Reported free sites |
|---|---|---|---|---|---|---|
| Juliet CWE-416 | 126 | 12 | 12 | 0 | 138 | |
| ed | 0 | 0 | 0 | 0 | 0 | 0 |
| sed | 1 | 49 | 41 | 1 | 41 | 3 |
| gzip | 0 | 223 | 1 | 0 | 1 | 1 |
| redis | 0 | 1715 | 113 | 96 | 17 | 13 |
| phptrace | 0 | 0 | 0 | 0 | 0 | 0 |

On Juliet the analyzer finds 138 of 138 known bugs with no false pair. The
baseline finds 36. The frontend alone already holds exactly these 138 pairs.
Tier 1 reports 126 and the agents only have to keep the other 12. That the
first agent can filter shows in the runs without pruning, where it rejects all
522 false Juliet pairs.

On the real-world subjects 54 of the 59 reported pairs are real by a hand
check. They lie at 16 free sites and go back to four bugs. The other 5 pairs
point at a fifth bug in redis, but their free site is in a copy of `sds.c`
that the server does not link, so they are not counted as a detection. None
of the 59 is labelled false. The tests of the mechanical checks should report
16 tests and 0 failures.

## Other commands

Run the baseline on one subject:

```sh
docker run --rm -v "$PWD":/work cs6215-uaf baseline/csa_project.sh sed subjects/src/sed/sed-4.2 /tmp/build/sed results/baseline/sed
```

Regenerate the stripped Juliet units:

```sh
docker run --rm -v "$PWD":/work cs6215-uaf python3 -I subjects/strip_juliet_labels.py subjects/src/juliet/C subjects/juliet_stripped subjects/juliet_labels.csv subjects/juliet_flaws.csv
```

Run the first agent on one subject, here sed with 5 agents at a time. The same
command with `--review` added runs the reviewer on what was kept:

```sh
uv run --with openai==3.60.0 python agent/run_agents.py project sed results/frontend/sed/pairs.json build/frontend/facts/sed subjects/src/sed/sed-4.2 results/agent/sed --strip-prefix /tmp/build/sed/ --jobs 5
```

Build the report. It needs a TeX distribution with `latexmk`:

```sh
cd tex && latexmk -pdf report.tex
```

List the switches of the pair frontend:

```sh
docker run --rm -v "$PWD":/work cs6215-uaf python3 frontend/find_pairs.py --help
```
