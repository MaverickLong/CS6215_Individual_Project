#!/bin/sh
# Run the Clang Static Analyzer baseline (scan-build) on one real-world subject.
# Runs inside the Docker image defined in docker/Dockerfile.
#
# Usage: csa_project.sh <project> <source dir> <build dir> <output dir>
#   project     one of: ed sed gzip redis phptrace
#   source dir  pristine extracted sources (left untouched)
#   build dir   scratch copy that is configured and built (recreated)
#   output dir  receives sarif/, build.log, warnings.csv and summary.txt
set -eu

if [ "$#" -ne 4 ]; then
    sed -n '2,9p' "$0" >&2
    exit 2
fi
project=$1
src=$(cd "$2" && pwd)
build=$3
out=$4
here=$(cd "$(dirname "$0")" && pwd)

mkdir -p "$out"
out=$(cd "$out" && pwd)
rm -rf "$out/sarif"
log=$out/build.log

# Build under scan-build. A failing build step must not abort the run: the
# compile errors are counted from the log afterwards.
analyse() {
    scan-build -sarif -o "$out/sarif" --use-cc=clang "$@" >> "$log" 2>&1 ||
        echo "csa_project: build command exited non-zero: $*" >> "$log"
}

# scan-build passes its compiler wrapper to make as CC. Extra compiler flags
# have to be appended to that wrapper by hand.
run_make() {
    flags=$1
    shift
    if [ -n "$flags" ]; then
        analyse sh -c "make $* CC=\"\$CC $flags\""
    else
        analyse make "$@"
    fi
}

. "$here/../subjects/build_subject.sh"

# scan-build names its output directory after the time and its files at
# random. The file contents are deterministic, so number the files in order of
# their checksum and drop the one log line that names the directory. A rerun
# then reproduces the output tree exactly.
count=0
find "$out/sarif" -name '*.sarif' -exec sha256sum {} + | sort |
    while read -r _ file; do
        count=$((count + 1))
        mv "$file" "$out/sarif/$(printf 'report-%03d.sarif' "$count")"
    done
find "$out/sarif" -mindepth 1 -type d -empty -delete
grep -v '^scan-build: Analysis results' "$log" > "$log.tmp"
mv "$log.tmp" "$log"

{
    echo "project: $project"
    echo "analyzer: $(clang --version | head -n 1)"
    echo "platform: $(uname -sm)"
    echo "translation units analysed: $(find "$out/sarif" -name '*.sarif' |
        wc -l | tr -d ' ')"
    echo "compile errors: $(grep -c ' error: ' "$log" || true)"
    echo "failed build steps: $(grep -c '^csa_project: ' "$log" || true)"
    python3 -I "$here/sarif_summary.py" "$out/sarif" --root "$build" \
        --csv "$out/warnings.csv"
} | tee "$out/summary.txt"
