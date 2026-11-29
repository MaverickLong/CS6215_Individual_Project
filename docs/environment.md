# Environment

All numbers of the baseline and of the pair frontend come from the Docker image
defined in `docker/Dockerfile`.
Why Docker and not the host is explained in
[baseline-exploration.md](baseline-exploration.md).
The agents are driven from the host. Every agent gets a container of the same
image as its sandbox.

## Versions

| Component | Version |
|---|---|
| Host | macOS 27.2.1 on Apple Silicon (arm64) |
| Docker | 28.5.1, with 40 GB of memory and 18 CPUs for its virtual machine |
| Container platform | linux/arm64 |
| Base image | `ubuntu:24.04` (Ubuntu 24.04.5 LTS) |
| C library | glibc 2.39 (package 2.39-0ubuntu8.12) |
| Analyzer | Clang Static Analyzer, clang 18.1.3 (package 1:18.1.3-1ubuntu1) |
| Analyzer driver | `scan-build` from clang-tools-18 |
| LLVM tools and headers | llvm-18 and llvm-18-dev (package 1:18.1.3-1ubuntu1) |
| C++ standard library | libstdc++ 13 (package 13.3.0-6ubuntu2~24.04.1) |
| Python | 3.12.3 |
| GNU Make | 4.3 |
| Autoconf, Automake | 2.71, 1.16.5 |
| PHP headers | 5.6.40, copied from `php:5.6-cli` |
| Host Python for the agent | 3.12.16, started through uv 0.12.6 |
| Model client | `openai` Python package 3.60.0 |

Image digests at the time of the run:

| Image | Digest |
|---|---|
| `ubuntu:24.04` | `sha256:562111b88caa79c71391c0c4d3c2114a7d5c35915c20561fd893cb1e07929e6b` |
| `php:5.6-cli` | `sha256:6ce95208609dc66df163ab936c970b3b34cd901b85c747102c5999f08ade9143` |

The Dockerfile refers to tags, not digests. A later build may install newer
package revisions. Only arm64 has been tested.

## Analyzer settings

1. Default checkers. Nothing is enabled or disabled.
2. Each source file is analysed as its own translation unit. Cross translation
   unit analysis is off.
3. Output format is SARIF.
4. Two messages count as memory lifetime warnings: "Use of memory after it is
   freed" and "Attempt to free released memory".
5. For Juliet, a warning is attributed to the function that contains it. Juliet
   names flawed functions `bad` and fixed functions `good`.
6. The result files are deterministic. `scan-build` gives its SARIF files
   random names, so the script renumbers them in order of their checksum.

## Subjects

Sources are extracted unmodified into `subjects/src`.

| Subject | Version | Lines (.c and .h) | Archive |
|---|---|---|---|
| ed | 1.1 | 3,061 | https://ftp.gnu.org/gnu/ed/ed-1.1.tar.bz2 |
| sed | 4.2 | 35,164 | https://ftp.gnu.org/gnu/sed/sed-4.2.tar.gz |
| gzip | 1.6 | 48,436 | https://ftp.gnu.org/gnu/gzip/gzip-1.6.tar.gz |
| redis | 3.2.6 | 129,516 | https://download.redis.io/releases/redis-3.2.6.tar.gz |
| phptrace | 0.3.0 | 6,123 | https://github.com/Qihoo360/phptrace/archive/refs/tags/v0.3.0.tar.gz |
| Juliet C/C++ | 1.3 | 138 C test cases | https://samate.nist.gov/SARD/downloads/test-suites/2017-10-01-juliet-test-suite-for-c-cplusplus-v1-3.zip |

SHA-256 of the archives:

| Archive | SHA-256 |
|---|---|
| ed-1.1.tar.bz2 | `a6ac771381ac2bdc4e9637c3e828d474640189f660a6540cf29d7b2940b03342` |
| sed-4.2.tar.gz | `db45cd63fd010e650537d65d5dfce7689a652745236606e5e5c782937267d983` |
| gzip-1.6.tar.gz | `97eb83b763d9e5ad35f351fe5517e6b71521d7aac7acf3e3cacdb6b1496d8f7e` |
| redis-3.2.6.tar.gz | `2e1831c5a315e400d72bda4beaa98c0cfbe3f4eb8b20c269371634390cf729fa` |
| phptrace v0.3.0 tarball | `f226e4da0ab3f12b07840f10faf498ff080c1e79acb15344291a86ede9b82c22` |
| Juliet 1.3 zip | `ada9d7e1c323d283446df3f55bdee0d00bda1fed786785fe98764d58688f38eb` |

Only part of Juliet is kept: `testcases/CWE416_Use_After_Free`,
`testcasesupport` and the changelog. Three files in `testcasesupport` are left
out (`main.cpp`, `main_linux.cpp`, `testcases.h`). They are drivers for the
whole suite, take 43 MB, and are not used here.

## Pair frontend settings

1. Each C file is compiled a second time with `-g -O0 -Xclang
   -disable-O0-optnone -emit-llvm`. The original flags of the build are kept,
   except the optimisation level.
2. `opt` runs `mem2reg` and then the plugin built from
   `frontend/UafFacts.cpp`. The plugin is built in the image with `clang++`
   against the LLVM 18 headers.
3. The analysis is plain Python 3 with no third-party package.
4. The switches and their defaults are listed in [frontend.md](frontend.md).

## Build settings

The scripts never change `subjects/src`. Each run copies a subject to a scratch
directory and builds it there. The recipe is `subjects/build_subject.sh`. The
baseline and the pair frontend both use it, so both see the same configuration
of every subject.

| Subject | Setting | Reason |
|---|---|---|
| sed, gzip | Replace `config.guess` and `config.sub` with the image's versions | The bundled ones do not know Linux on arm64 |
| sed | `--with-included-regex` | Otherwise glibc's regex is used and the bundled `lib/regexec.c` is not analysed |
| gzip | Apply gnulib's upstream fix for glibc 2.28 and later | Three gnulib files refuse to compile without it |
| redis | `MALLOC=libc` | `zfree` then wraps `free` directly. jemalloc is not analysed |
| phptrace | `-fcommon` | The command line tool does not link without it |
| all | Give every file in the build copy the same timestamp | Git does not keep timestamps. Otherwise make tries to regenerate autotools files |

## Agent settings

1. The agent uses SoCLaaS through its OpenAI-compatible API. The model id is
   `x-test-2` (DeepSeek V4.1 Flash 1017) with reasoning effort `max`. No
   temperature or seed is set.
2. Answers are streamed. One turn may produce at most 16000 tokens.
3. The endpoint is read from the variables `SOCLAAS_BASE_URL`,
   `SOCLAAS_API_KEY` and `SOCLAAS_MODEL`.
4. Each agent has a sandbox container with no network, a read-only file
   system, 1 GB of memory and one CPU. An idle sandbox uses about 1 MB.
5. 12 agents run at the same time. The endpoint, not the host, is the limit:
   with more than about 12 open requests each one gets slower.
6. The first agent and the reviewer use the same model and settings.
7. A failed model call is tried again up to 20 times, with waits that grow to
   one minute. The endpoint was unreachable twice during the committed runs.
8. The other limits are listed in [agent.md](agent.md).

The baseline and the pair frontend do not use the endpoint.
