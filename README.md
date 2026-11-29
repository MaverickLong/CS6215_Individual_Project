# Use-After-Free Detection: Symbolic Baseline versus Neuro-Symbolic Analysis

Individual project for CS6215 Advanced Topics in Program Analysis, NUS, Fall
2026.

The project compares a symbolic static analyzer with a self-designed
neuro-symbolic analyzer on one task: finding use-after-free bugs in C code. The
task and the subjects follow the CRED paper (Yan, Sui, Chen and Xue, ICSE
2018). CRED has no public release, so the symbolic baseline is the Clang Static
Analyzer, one of the tools that paper compares against.

## Status

In place: the baseline, the evaluation subjects, and the pair frontend. The
pair frontend is the mechanical first half of the neuro-symbolic analyzer. It
proposes candidate pairs of a free and a later use. The agent that filters
these pairs is not in the repository yet.

## Layout

| Path | Content |
|---|---|
| `baseline/` | Scripts that run the Clang Static Analyzer baseline |
| `frontend/` | The pair frontend: fact extractor, analysis, tests, evaluation scripts |
| `docker/` | Dockerfile of the analysis environment |
| `subjects/src/` | Sources of the evaluation subjects |
| `subjects/build_subject.sh` | Build recipe shared by the baseline and the frontend |
| `subjects/juliet_stripped/` | Juliet test cases with the ground-truth labels removed |
| `subjects/juliet_labels.csv` | Mapping from the stripped units back to Juliet |
| `subjects/juliet_flaws.csv` | The flawed free and the flawed use of every flawed unit |
| `subjects/strip_juliet_labels.py` | Script that produces the stripped units |
| `subjects/reference_points.csv` | Known bugs and baseline warnings used as reference points |
| `results/baseline/` | Baseline output |
| `results/frontend/` | Pair frontend output |
| `docs/` | Notes. Start at [docs/README.md](docs/README.md) |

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

The only requirement is Docker. Tested with Docker 28.5.1 on an arm64 host.
Run the commands from the repository root.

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

The result files are deterministic, so `git status` should show no changes
after either run.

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

| Subject | Result |
|---|---|
| Tests | 31 runs, 0 failures |
| Juliet CWE-416 | 138 of 138 found, 126 by tier 1, no pair in a fixed unit |
| ed | 0 pairs |
| sed | 50 pairs at 6 free sites |
| gzip | 223 pairs at 5 free sites |
| redis | 1715 pairs at 67 free sites |
| phptrace | 0 pairs |

## Other commands

Run the baseline on one subject:

```sh
docker run --rm -v "$PWD":/work cs6215-uaf baseline/csa_project.sh sed subjects/src/sed/sed-4.2 /tmp/build/sed results/baseline/sed
```

Regenerate the stripped Juliet units:

```sh
docker run --rm -v "$PWD":/work cs6215-uaf python3 -I subjects/strip_juliet_labels.py subjects/src/juliet/C subjects/juliet_stripped subjects/juliet_labels.csv subjects/juliet_flaws.csv
```

List the switches of the pair frontend:

```sh
docker run --rm -v "$PWD":/work cs6215-uaf python3 frontend/find_pairs.py --help
```
