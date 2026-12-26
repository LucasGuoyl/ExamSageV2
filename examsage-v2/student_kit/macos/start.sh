#!/bin/sh
# Finder wrappers run this file from the extracted kit.
set -eu
umask 077
cd -P "$(dirname "$0")/.."
kit=$(pwd -P)
if [ "$(/usr/bin/uname -s)" != Darwin ]; then
    echo 'This launcher requires macOS. On Windows, use the Windows student ZIP.' >&2
    exit 1
fi
if [ "$(/usr/bin/sw_vers -productVersion | /usr/bin/cut -d. -f1)" -lt 13 ]; then
    echo 'The Mac student kit requires macOS 13 or later.' >&2
    exit 1
fi
arch=$(/usr/bin/uname -m)
# A Terminal running under Rosetta can still launch the native arm64 interpreter.
if [ "$(/usr/sbin/sysctl -in hw.optional.arm64 2>/dev/null || true)" = 1 ]; then
    arch=arm64
fi
runtime_list="$kit/macos/python-runtime.tsv"
requirements="$kit/macos/requirements.txt"
url=$(/usr/bin/awk -v arch="$arch" '$1 == arch {print $3}' "$runtime_list")
digest=$(/usr/bin/awk -v arch="$arch" '$1 == arch {print $2}' "$runtime_list")
if [ -z "$url" ] || [ -z "$digest" ]; then
    echo "Unsupported Mac processor: $arch" >&2
    exit 1
fi
runtime_id=$(/bin/cat "$runtime_list" "$requirements" | /usr/bin/shasum -a 256 | /usr/bin/cut -d' ' -f1)
cache="$HOME/Library/Application Support/ExamSage/runtimes"
runtime="$cache/$arch-$runtime_id"
if [ ! -f "$runtime/.examsage-ready" ]; then
    /bin/mkdir -p "$cache"
    stage=$(/usr/bin/mktemp -d "$cache/.setup.XXXXXXXX")
    trap '/bin/rm -rf "$stage"' EXIT
    trap 'exit 1' HUP INT TERM
    echo 'Preparing the ExamSage runtime for this Mac. The first launch downloads Python and the course-reading libraries.'
    /usr/bin/curl -q --fail --location --silent --show-error --proto '=https' --proto-redir '=https' \
        --connect-timeout 15 --max-time 300 --retry 2 --output "$stage/runtime.tar.gz" "$url"
    actual=$(/usr/bin/shasum -a 256 "$stage/runtime.tar.gz" | /usr/bin/cut -d' ' -f1)
    if [ "$actual" != "$digest" ]; then
        echo 'The downloaded runtime did not match the release checksum. Launch again to retry.' >&2
        exit 1
    fi
    /usr/bin/tar -xzf "$stage/runtime.tar.gz" -C "$stage"
    python="$stage/python/bin/python3.12"
    /usr/bin/env -i HOME="$stage" PATH=/usr/bin:/bin PIP_CONFIG_FILE=/dev/null \
        "$python" -I -B -m pip --isolated --disable-pip-version-check install --no-cache-dir --no-deps \
        --only-binary=:all: --require-hashes --index-url https://pypi.org/simple \
        --target "$stage/python/lib/python3.12/site-packages" -r "$requirements"
    "$python" -I -B -c 'import sqlite3, pypdf, pypdfium2, PIL.Image; from pydantic import BaseModel, model_validator'
    /usr/bin/touch "$stage/python/.examsage-ready"
    # Rename on the same filesystem. Two first launches may finish together.
    "$python" -I -B -c '
import errno, os, sys
source, destination = sys.argv[1:]
try:
    os.rename(source, destination)
except OSError as exc:
    if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY) or not os.path.isfile(os.path.join(destination, ".examsage-ready")):
        raise
' "$stage/python" "$runtime"
    /bin/rm -rf "$stage"
    trap - EXIT HUP INT TERM
fi
# Only the optional plugin commands need a writable kit directory.
case "${1:-}" in
    prepare|register)
        kit=$("$runtime/bin/python3.12" -I -B -X utf8 "$kit/macos/plugin_copy.py" "$kit" \
            "$HOME/Library/Application Support/ExamSage/plugin-kits")
        ;;
esac
exec /usr/bin/env -i HOME="$HOME" PATH="${PATH:-/usr/bin:/bin}:/opt/homebrew/bin:/usr/local/bin" \
    TMPDIR="${TMPDIR:-/tmp}" LANG=en_US.UTF-8 "$runtime/bin/python3.12" -I -B -X utf8 "$kit/kit.py" "$@"
