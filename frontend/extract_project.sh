#!/bin/sh
# Build one real-world subject and dump the facts of every C file compiled.
# Runs inside the Docker image.
#
# Usage: extract_project.sh <project> <source dir> <build dir> <plugin .so>
#                           <facts dir>
#   project    one of: ed sed gzip redis phptrace
#   facts dir  receives one JSON file per source file, and build.log
set -eu

if [ "$#" -ne 5 ]; then
    sed -n '2,8p' "$0" >&2
    exit 2
fi
project=$1
src=$(cd "$2" && pwd)
build=$3
here=$(cd "$(dirname "$0")" && pwd)
plugin=$(cd "$(dirname "$4")" && pwd)/$(basename "$4")
rm -rf "$5"
mkdir -p "$5"
facts=$(cd "$5" && pwd)
log=$facts/build.log

# The compiler wrapper compiles normally and dumps facts on the side.
run_make() {
    flags=$1
    shift
    UAF_PLUGIN=$plugin UAF_FACTS_DIR=$facts UAF_SRC_ROOT=$build \
        make "$@" CC="$here/bitcode_cc.py${flags:+ $flags}" >> "$log" 2>&1 ||
        echo "extract_project: make exited non-zero: $*" >> "$log"
}

. "$here/../subjects/build_subject.sh"

echo "project: $project"
echo "fact files: $(find "$facts" -name '*.json' | wc -l | tr -d ' ')"
echo "compile errors: $(grep -c ' error: ' "$log" || true)"
echo "failed build steps: $(grep -c '^extract_project: ' "$log" || true)"
if [ -f "$facts/errors.log" ]; then
    echo "fact extraction errors: $(wc -l < "$facts/errors.log" | tr -d ' ')"
else
    echo "fact extraction errors: 0"
fi
