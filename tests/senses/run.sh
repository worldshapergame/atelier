#!/bin/sh
# Builds and runs every test of the senses on a normal Linux computer.
#   tests/senses/run.sh            all tests, then the library as Kotlin sees it
#   tests/senses/run.sh -k steps   only the tests with "steps" in their name
# Needs Blood 0.0.26 (github.com/anomalyco/blood), clang 16 or newer (or BLOOD_CC), and python3.
set -eu
here=$(cd "$(dirname "$0")/../.." && pwd)
command -v blood >/dev/null || { echo "blood 0.0.26 is not on the PATH" >&2; exit 1; }
# A workspace of its own, so it never depends on the files of the other parts.
work=$(mktemp -d "${TMPDIR:-/tmp}/atelier-senses.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/native" "$work/tests"
cp -R "$here/native/senses" "$work/native/senses"
mkdir "$work/tests/senses"
cp "$here"/tests/senses/*.blood "$work/tests/senses/"
echo 'Workspace { members: ["native/*", "tests/*"] }' > "$work/workspace.blood"
cd "$work"
blood check
blood test "$@"
[ $# -eq 0 ] || exit 0
blood build app.senses --emit cdylib -o "$work/libsenses.so"
# python3 -I "$here/tests/senses/as_kotlin.py" "$work/libsenses.so"
