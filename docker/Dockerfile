# Linux environment for running the Clang Static Analyzer baseline.
# Build:  docker build -t cs6215-uaf docker
# Run:    docker run --rm -v "$PWD":/work cs6215-uaf <command>

# PHP 5.6 is only a source of headers and build scripts for the phptrace
# extension, which targets PHP 5.2-5.6.
FROM php:5.6-cli AS php56

FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      clang-18 clang-tools-18 make autoconf automake libtool \
      python3 ca-certificates curl bzip2 unzip file \
 && rm -rf /var/lib/apt/lists/* \
 && ln -s /usr/bin/clang-18 /usr/local/bin/clang \
 && ln -s /usr/bin/scan-build-18 /usr/local/bin/scan-build

COPY --from=php56 /usr/local/include/php /usr/local/include/php
COPY --from=php56 /usr/local/lib/php/build /usr/local/lib/php/build
COPY --from=php56 /usr/local/bin/phpize /usr/local/bin/php-config \
     /usr/local/bin/

WORKDIR /work
