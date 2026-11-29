#!/bin/sh
# Test the witness check, then let the agent judge every tier 2 pair and
# score the outcome: the Juliet units with the default pruning, the Juliet
# units with the pruning rules off (tier 2 only, then both tiers), the five
# real-world subjects, and a probe on redis. Results go to results/agent/.
#
# Run it on the host, from the repository root, after frontend/run_all.sh:
#   agent/run_all.sh
# It needs Docker with the cs6215-uaf image, the variables SOCLAAS_BASE_URL,
# SOCLAAS_API_KEY and SOCLAAS_MODEL, and a Python 3 with the openai package.
# AGENT_PYTHON names that Python, for example "uv run --with openai python".
# AGENT_JOBS is the number of agents that run at the same time.
set -eu

cd "$(dirname "$0")/.."
python=${AGENT_PYTHON:-python3}
jobs=${AGENT_JOBS:-12}
facts=build/frontend/facts
results=results/agent
support=subjects/src/juliet/C/testcasesupport

mkdir -p "$results"
docker run --rm -v "$PWD":/work cs6215-uaf python3 agent/run_tests.py \
    build/frontend/UafFacts.so build/agent/tests | tee "$results/tests.txt"

$python agent/run_agents.py juliet "$facts/juliet" subjects/juliet_stripped \
    "$support" "$results/juliet" --jobs "$jobs"
$python agent/run_agents.py juliet "$facts/juliet" subjects/juliet_stripped \
    "$support" "$results/juliet_unpruned" --jobs "$jobs" \
    --no-noreturn --no-kill --no-temporal --no-redefine
# The same without pruning, but the agent judges the tier 1 pairs as well.
$python agent/run_agents.py juliet "$facts/juliet" subjects/juliet_stripped \
    "$support" "$results/juliet_unpruned_all" --jobs "$jobs" --all-tiers \
    --no-noreturn --no-kill --no-temporal --no-redefine
for run in juliet juliet_unpruned juliet_unpruned_all; do
    $python agent/score_juliet.py "$results/$run" subjects/juliet_labels.csv \
        subjects/juliet_flaws.csv
done

for entry in ed:ed-1.1 sed:sed-4.2 gzip:gzip-1.6 redis:redis-3.2.6 \
    phptrace:phptrace-0.3.0; do
    name=${entry%%:*}
    $python agent/run_agents.py project "$name" \
        "results/frontend/$name/pairs.json" "$facts/$name" \
        "subjects/src/$name/${entry##*:}" "$results/$name" \
        --strip-prefix "/tmp/build/$name/" --jobs "$jobs"
done
# A probe: the redis pairs that only the noreturn rule removes. The example
# of the CRED paper is one of them.
$python frontend/find_pairs.py "$facts/redis" --no-noreturn \
    --strip-prefix /tmp/build/redis/ --out build/agent/redis_no_noreturn.json
$python agent/run_agents.py project redis build/agent/redis_no_noreturn.json \
    "$facts/redis" subjects/src/redis/redis-3.2.6 "$results/redis_noreturn" \
    --strip-prefix /tmp/build/redis/ --jobs "$jobs" \
    --skip-pairs results/frontend/redis/pairs.json

$python agent/report_projects.py results/frontend "$results" \
    subjects/reference_points.csv subjects/cred_reported.csv "$results" \
    --probe "redis=$results/redis_noreturn" --triage subjects/hand_triage.csv
