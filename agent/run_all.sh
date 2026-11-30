#!/bin/sh
# Test the mechanical checks, then run both passes of the agent and score
# the outcome. The first pass judges every tier 2 pair. The second pass
# tries to refute what the first one kept. The runs are: the Juliet units
# with the default pruning, the Juliet units with the pruning rules off
# (tier 2 only, then both tiers), the five real-world subjects, and a probe
# on redis. Results go to results/agent/.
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
unpruned="--no-noreturn --no-kill --no-temporal --no-redefine"

mkdir -p "$results"
docker run --rm -v "$PWD":/work cs6215-uaf python3 agent/run_tests.py \
    build/frontend/UafFacts.so build/agent/tests | tee "$results/tests.txt"

# Usage: juliet <run> [options]
juliet() {
    run=$1
    shift
    $python agent/run_agents.py juliet "$facts/juliet" \
        subjects/juliet_stripped "$support" "$results/$run" --jobs "$jobs" \
        "$@"
}

# Usage: project <name> <source dir> [options]
project() {
    name=$1
    source=$2
    shift 2
    $python agent/run_agents.py project "$name" \
        "results/frontend/$name/pairs.json" "$facts/$name" "$source" \
        "$results/$name" --strip-prefix "/tmp/build/$name/" --jobs "$jobs" \
        "$@"
}

# The first pass judges, the second pass reviews what the first one kept.
for pass in "" --review; do
    juliet juliet $pass
    juliet juliet_unpruned $unpruned $pass
    # The same without pruning, but the agent judges tier 1 pairs as well.
    juliet juliet_unpruned_all --all-tiers $unpruned $pass
    for entry in ed:ed-1.1 sed:sed-4.2 gzip:gzip-1.6 redis:redis-3.2.6 \
        phptrace:phptrace-0.3.0; do
        project "${entry%%:*}" "subjects/src/${entry%%:*}/${entry##*:}" $pass
    done
done
for run in juliet juliet_unpruned juliet_unpruned_all; do
    $python agent/score_juliet.py "$results/$run" subjects/juliet_labels.csv \
        subjects/juliet_flaws.csv
done

# A probe: the redis pairs that only the noreturn rule removes. The example
# of the CRED paper is one of them. The agent keeps none of them, so there
# is nothing to review.
$python frontend/find_pairs.py "$facts/redis" --no-noreturn \
    --strip-prefix /tmp/build/redis/ --out build/agent/redis_no_noreturn.json
$python agent/run_agents.py project redis build/agent/redis_no_noreturn.json \
    "$facts/redis" subjects/src/redis/redis-3.2.6 "$results/redis_noreturn" \
    --strip-prefix /tmp/build/redis/ --jobs "$jobs" \
    --skip-pairs results/frontend/redis/pairs.json

$python agent/report_projects.py results/frontend "$results" \
    subjects/reference_points.csv subjects/cred_reported.csv "$results" \
    --probe "redis=$results/redis_noreturn" --triage subjects/hand_triage.csv

# What the stored results can and cannot show: the hint of the variant that
# the stripped Juliet units keep, how often the model names the suite, and
# the kept pairs that share the witness of another pair.
$python agent/audit.py "$results" subjects/juliet_stripped \
    subjects/juliet_labels.csv "$results/audit.txt"
