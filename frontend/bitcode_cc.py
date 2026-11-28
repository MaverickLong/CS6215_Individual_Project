#!/usr/bin/env python3
"""Compiler wrapper that also dumps the facts of every C file it compiles.

Use it as CC in a normal build. It runs clang with the given arguments, so
the build proceeds as usual. For each compile command it first compiles the
same file a second time, unoptimised, to LLVM bitcode and runs the fact
extractor on it.

Environment:
  UAF_PLUGIN     path of the fact extractor plugin
  UAF_FACTS_DIR  directory that receives one JSON file per source file
  UAF_SRC_ROOT   build root; fact files mirror the paths below it
"""

import os
import subprocess
import sys

# Flags of the original command that must not reach the second compile.
DROP = {"-c", "-MD", "-MMD", "-MP", "-MG"}
DROP_WITH_VALUE = {"-o", "-MF", "-MT", "-MQ"}
NOT_A_COMPILE = {"-E", "-S", "-M", "-MM"}


def split(args):
    """Return (sources, flags to keep) of a compile command."""
    sources, kept = [], []
    skip = False
    for arg in args:
        if skip:
            skip = False
        elif arg in DROP_WITH_VALUE:
            skip = True
        elif arg in DROP or arg.startswith(("-O", "-flto")):
            continue
        elif arg.endswith(".c") and not arg.startswith("-"):
            sources.append(arg)
        else:
            kept.append(arg)
    return sources, kept


def dump_facts(source, flags):
    root = os.environ["UAF_SRC_ROOT"]
    path = os.path.realpath(source)
    relative = os.path.relpath(path, root) if path.startswith(root) \
        else path.lstrip("/")
    output = os.path.join(os.environ["UAF_FACTS_DIR"], relative + ".json")
    os.makedirs(os.path.dirname(output), exist_ok=True)
    bitcode = output[:-len(".json")] + ".bc"
    subprocess.run(
        ["clang"] + flags + ["-g", "-O0", "-Xclang", "-disable-O0-optnone",
                             "-emit-llvm", "-w", "-c", source, "-o", bitcode],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    subprocess.run(
        ["opt", "-load-pass-plugin=" + os.environ["UAF_PLUGIN"],
         "-passes=function(mem2reg),uaf-facts", "-disable-output", bitcode],
        check=True, env=dict(os.environ, UAF_FACTS_OUT=output),
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    os.remove(bitcode)


def main():
    args = sys.argv[1:]
    if "-c" in args and not NOT_A_COMPILE.intersection(args):
        sources, flags = split(args)
        for source in sources:
            if os.path.basename(source).startswith("conftest"):
                continue  # a configure probe, not part of the program
            try:
                dump_facts(source, flags)
            except subprocess.CalledProcessError as error:
                log = os.path.join(os.environ["UAF_FACTS_DIR"], "errors.log")
                with open(log, "a") as handle:
                    handle.write("%s: %s\n" % (
                        source, error.stderr.decode(errors="replace")[-500:]))
    os.execvp("clang", ["clang"] + args)


if __name__ == "__main__":
    main()
