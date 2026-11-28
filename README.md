# Use-After-Free Detection: Symbolic Baseline versus Neuro-Symbolic Analysis

Individual project for CS6215 Advanced Topics in Program Analysis, NUS, Fall
2026.

The project compares a symbolic static analyzer with a self-designed
neuro-symbolic analyzer on one task: finding use-after-free bugs in C code. The
task and the subjects follow the CRED paper (Yan, Sui, Chen and Xue, ICSE
2018). CRED has no public release, so the symbolic baseline is the Clang Static
Analyzer, one of the tools that paper compares against.

## Status

The baseline and the evaluation subjects are in place. The neuro-symbolic
analyzer is not in the repository yet.

## Layout

| Path | Content |
|---|---|
| `baseline/` | Scripts that run the Clang Static Analyzer baseline |
| `docker/` | Dockerfile of the analysis environment |
| `subjects/src/` | Sources of the evaluation subjects |
| `subjects/juliet_stripped/` | Juliet test cases with the ground-truth labels removed |
| `subjects/juliet_labels.csv` | Mapping from the stripped units back to Juliet |
| `subjects/strip_juliet_labels.py` | Script that produces the stripped units |
| `results/baseline/` | Baseline output |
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

## Reproducing the baseline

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

3. Read the results. Each directory under `results/baseline/` has a
   `summary.txt`. The real-world subjects also have `warnings.csv`, `build.log`
   and the raw SARIF files. Juliet has `verdicts.csv`.

Expected output:

| Subject | Result |
|---|---|
| Juliet CWE-416 | 36 of 138 detected, no false alarms |
| ed | 0 use after free warnings |
| sed | 5 use after free warnings |
| gzip | 1 use after free warning |
| redis | 0 use after free warnings |
| phptrace | 1 use after free warning |

Every subject should report 0 compile errors. The result files are
deterministic, so `git status` should show no changes after the run.

To run one subject only:

```sh
docker run --rm -v "$PWD":/work cs6215-uaf baseline/csa_project.sh sed subjects/src/sed/sed-4.2 /tmp/build/sed results/baseline/sed
```

To regenerate the stripped Juliet units:

```sh
docker run --rm -v "$PWD":/work cs6215-uaf python3 -I subjects/strip_juliet_labels.py subjects/src/juliet/C subjects/juliet_stripped subjects/juliet_labels.csv
```
