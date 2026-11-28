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

mkdir -p "$out" "$(dirname "$build")"
out=$(cd "$out" && pwd)
rm -rf "$build" "$out/sarif"
cp -R "$src" "$build"
build=$(cd "$build" && pwd)
# Git does not record timestamps, so a checkout has them in arbitrary order
# and make would try to regenerate the shipped autotools files. Give every
# file in the build copy the same timestamp.
find "$build" -exec touch -h -d '2000-01-01 00:00:00' {} +
log=$out/build.log
: > "$log"

# The bundled config.guess/config.sub predate Linux/arm64. Replace them in the
# build copy with the versions shipped in the image.
refresh_config_scripts() {
    for name in config.guess config.sub; do
        find . -name "$name" -exec cp "/usr/share/misc/$name" {} \;
    done
}

# gnulib releases before 2018 refuse to compile against glibc >= 2.28, which
# hid the stdio internals they probe. Apply gnulib's own upstream fix to the
# build copy.
patch_gnulib_stdio() {
    for file in $(grep -l IO_ftrylockfile lib/*.c); do
        sed 's/IO_ftrylockfile/IO_EOF_SEEN/' "$file" > "$file.tmp"
        mv "$file.tmp" "$file"
    done
    echo '#define _IO_IN_BACKUP 0x100' >> lib/stdio-impl.h
}

# Build under scan-build. A failing build step must not abort the run: the
# compile errors are counted from the log afterwards.
analyse() {
    scan-build -sarif -o "$out/sarif" --use-cc=clang "$@" >> "$log" 2>&1 ||
        echo "csa_project: build command exited non-zero: $*" >> "$log"
}

cd "$build"
case "$project" in
ed)
    ./configure CC=clang >> "$log" 2>&1
    analyse make -k
    ;;
gzip)
    refresh_config_scripts
    patch_gnulib_stdio
    ./configure CC=clang >> "$log" 2>&1
    analyse make -k
    ;;
sed)
    refresh_config_scripts
    # Force the bundled regex so that lib/regexec.c is analysed; configure
    # would otherwise pick the glibc regex.
    ./configure CC=clang --with-included-regex >> "$log" 2>&1
    analyse make -k
    ;;
redis)
    # libc malloc keeps zfree() a direct wrapper of free().
    analyse make -k MALLOC=libc
    ;;
phptrace)
    # The Makefile hard-codes CC, so hand it the analyzer's compiler wrapper.
    # -fcommon lets the tentative definitions in its headers link.
    (cd cmdtool && analyse sh -c 'make -k CC="$CC -fcommon"')
    (cd extension && phpize >> "$log" 2>&1 &&
        ./configure CC=clang >> "$log" 2>&1 && analyse make -k)
    ;;
*)
    echo "unknown project: $project" >&2
    exit 2
    ;;
esac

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
