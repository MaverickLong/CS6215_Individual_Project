#!/bin/sh
# Run the whole pair frontend: build the fact extractor, run its tests, score
# it on Juliet, find pairs in the five real-world subjects, check the
# reference points and run the ablation. Results go to results/frontend/.
#
# Usage, from the repository root:
#   docker run --rm -v "$PWD":/work cs6215-uaf frontend/run_all.sh
set -eu

cd "$(dirname "$0")/.."
build=build/frontend
results=results/frontend
plugin=$build/UafFacts.so
mkdir -p "$results/juliet"

frontend/build_plugin.sh "$plugin"
python3 frontend/run_tests.py "$plugin" "$build/tests" |
    tee "$results/tests.txt"

python3 frontend/extract_juliet.py subjects/juliet_stripped \
    subjects/src/juliet/C "$plugin" "$build/facts/juliet"
python3 frontend/eval_juliet.py "$build/facts/juliet" \
    subjects/juliet_labels.csv subjects/juliet_flaws.csv \
    "$results/juliet/units.csv" |
    tee "$results/juliet/summary.txt"

for entry in ed:ed-1.1 sed:sed-4.2 gzip:gzip-1.6 redis:redis-3.2.6 \
    phptrace:phptrace-0.3.0; do
    name=${entry%%:*}
    mkdir -p "$results/$name"
    frontend/extract_project.sh "$name" "subjects/src/$name/${entry##*:}" \
        "/tmp/build/$name" "$plugin" "$build/facts/$name" |
        tee "$results/$name/summary.txt"
    python3 frontend/find_pairs.py "$build/facts/$name" \
        --strip-prefix "/tmp/build/$name/" --out "$results/$name/pairs.json" |
        tee -a "$results/$name/summary.txt"
done

python3 frontend/check_references.py subjects/reference_points.csv \
    "$results" "$results/references.csv" | tee "$results/references.txt"
python3 frontend/ablation.py "$build/facts" subjects/juliet_labels.csv \
    subjects/juliet_flaws.csv subjects/reference_points.csv \
    "$results/ablation.csv" |
    tee "$results/ablation.txt"
