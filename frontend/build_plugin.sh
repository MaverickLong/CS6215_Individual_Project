#!/bin/sh
# Build the fact extractor plugin. Runs inside the Docker image.
#
# Usage: build_plugin.sh <output .so>
set -eu

if [ "$#" -ne 1 ]; then
    sed -n '2,4p' "$0" >&2
    exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$(dirname "$1")"
# shellcheck disable=SC2046
clang++ -shared -fPIC -O1 -Wall -Wextra -Wno-unused-parameter \
    $(llvm-config --cxxflags) "$here/UafFacts.cpp" -o "$1"
