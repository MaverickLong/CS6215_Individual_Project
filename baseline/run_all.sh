#!/bin/sh
# Run the whole Clang Static Analyzer baseline: Juliet CWE-416 and the five
# real-world subjects. Results go to results/baseline/.
#
# Usage, from the repository root:
#   docker run --rm -v "$PWD":/work cs6215-uaf baseline/run_all.sh
set -eu

cd "$(dirname "$0")/.."

mkdir -p results/baseline/juliet
python3 -I baseline/csa_juliet.py subjects/src/juliet/C \
    results/baseline/juliet/verdicts.csv | tee results/baseline/juliet/summary.txt

for entry in ed:ed-1.1 sed:sed-4.2 gzip:gzip-1.6 redis:redis-3.2.6 \
    phptrace:phptrace-0.3.0; do
    name=${entry%%:*}
    start=$(date +%s)
    baseline/csa_project.sh "$name" "subjects/src/$name/${entry##*:}" \
        "/tmp/build/$name" "results/baseline/$name"
    # Printed only: the result files stay identical between runs.
    echo "wall time: $(($(date +%s) - start))s"
done
