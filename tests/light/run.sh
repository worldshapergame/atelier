#!/bin/sh
# Builds and runs the tests of the light, on Linux, with Blood 0.0.26:
#     run.sh                 all tests      run.sh check      types, ownership and lint
#     run.sh frames ...      draws frames and measures them (tests/light/frames.blood says how)
# Needs blood, clang 16 or newer, glslangValidator and spirv-opt; for frames and the tests on the GPU also a Vulkan driver (Mesa's
# lavapipe will do). FRACTAL=path/to/fractal.glsl draws with B's fractal instead of the stand-ins.
set -eu
here=$(pwd)
root=$(cd "$(dirname "$0")/../.." && pwd)
export ATELIER_SPV=${ATELIER_SPV:-$root/build/light}
mkdir -p "$ATELIER_SPV" "$root/build"
[ -e "$root/build/.gitignore" ] || echo '*' > "$root/build/.gitignore"
cd "$root"
shader() {
    out=$1
    shift
    cat "$@" shaders/light/light.glsl > "$ATELIER_SPV/$out.frag"
    glslangValidator -V --quiet --target-env vulkan1.1 "$ATELIER_SPV/$out.frag" -o "$ATELIER_SPV/$out.spv"
}
shader frame tests/light/preamble.glsl tests/light/main.glsl "${FRACTAL:-tests/light/standin.glsl}"
shader standin tests/light/preamble.glsl tests/light/main.glsl tests/light/standin.glsl
shader parity tests/light/preamble.glsl tests/light/parity.glsl
# the same with real 16-bit numbers wherever the light says that they will do, as a phone works it out
spirv-opt --target-env=vulkan1.1 --convert-relaxed-to-half "$ATELIER_SPV/parity.spv" -o "$ATELIER_SPV/parity16.spv"
glslangValidator -V --quiet tests/light/full.vert -o "$ATELIER_SPV/full.spv"
case "${1:-test}" in
    test) blood test tests/light native/light ;;
    check) blood check native/light tests/light && blood lint native/light tests/light ;;
    build) blood build light_tests.frames.main -o "$ATELIER_SPV/frames" ;;
    frames)
        shift
        cd "$here"
        "$ATELIER_SPV/frames" "$@"
        ;;
esac
