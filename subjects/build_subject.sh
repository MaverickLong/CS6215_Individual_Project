# Shared build recipe of the real-world subjects. Source this file; do not run
# it. The baseline and the pair frontend both use it, so both see the same
# configuration of every subject.
#
# The caller sets:
#   project   one of: ed sed gzip redis phptrace
#   src       pristine source directory (left untouched)
#   build     scratch directory (recreated)
#   log       file that collects the build output
# and defines:
#   run_make <extra compiler flags> <make arguments...>
#             runs make with the caller's compiler in place of CC

rm -rf "$build"
mkdir -p "$(dirname "$build")"
cp -R "$src" "$build"
build=$(cd "$build" && pwd)
# Git does not record timestamps, so a checkout has them in arbitrary order
# and make would try to regenerate the shipped autotools files. Give every
# file in the build copy the same timestamp.
find "$build" -exec touch -h -d '2000-01-01 00:00:00' {} +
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

cd "$build"
case "$project" in
ed)
    ./configure CC=clang >> "$log" 2>&1
    run_make "" -k
    ;;
gzip)
    refresh_config_scripts
    patch_gnulib_stdio
    ./configure CC=clang >> "$log" 2>&1
    run_make "" -k
    ;;
sed)
    refresh_config_scripts
    # Force the bundled regex so that lib/regexec.c is analysed; configure
    # would otherwise pick the glibc regex.
    ./configure CC=clang --with-included-regex >> "$log" 2>&1
    run_make "" -k
    ;;
redis)
    # libc malloc keeps zfree() a direct wrapper of free().
    run_make "" -k MALLOC=libc
    ;;
phptrace)
    # -fcommon lets the tentative definitions in its headers link.
    (cd cmdtool && run_make "-fcommon" -k)
    (cd extension && phpize >> "$log" 2>&1 &&
        ./configure CC=clang >> "$log" 2>&1 && run_make "" -k)
    ;;
*)
    echo "unknown project: $project" >&2
    exit 2
    ;;
esac
