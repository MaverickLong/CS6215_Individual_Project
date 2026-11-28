#!/bin/sh
# Compile one C file and dump its facts. Runs inside the Docker image.
#
# Usage: c_to_facts.sh <plugin .so> <output .json> <source .c> [clang flags]
#
# The file is compiled without optimisation, with debug information, and
# without the optnone attribute so that mem2reg can build SSA form.
set -eu

if [ "$#" -lt 3 ]; then
    sed -n '2,7p' "$0" >&2
    exit 2
fi
plugin=$1
output=$2
source=$3
shift 3

mkdir -p "$(dirname "$output")"
bitcode=${output%.json}.bc
clang -g -O0 -Xclang -disable-O0-optnone -emit-llvm -c "$@" \
    "$source" -o "$bitcode"
UAF_FACTS_OUT=$output opt -load-pass-plugin="$plugin" \
    -passes='function(mem2reg),uaf-facts' -disable-output "$bitcode"
rm -f "$bitcode"
