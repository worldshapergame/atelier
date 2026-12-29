#!/bin/sh
# Builds and runs the tests of the light, on Linux, with Blood 0.0.26. `run.sh frames ...` draws frames instead (docs/12-LIGHT.md).
# Needs: blood, clang 16 or newer, glslangValidator; for frames and the GPU test also a Vulkan driver (Mesa's lavapipe does).
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
work=${ATELIER_LIGHT_WORK:-$root/build/light}
here=$(pwd)
mkdir -p "$work/ws/native" "$work/ws/tests" "$work/ws/shaders" "$work/spv"
echo '*' > "$work/.gitignore"
# A workspace of only these two packages, so that the light can be tested without the other three parts
for part in native tests shaders; do
    rm -rf "$work/ws/$part/light"
    cp -r "$root/$part/light" "$work/ws/$part/light"
done
printf 'Workspace {\n    members: ["native/light", "tests/light"]\n    toolchain: "0.0.26"\n}\n' > "$work/ws/workspace.blood"
cd "$work/ws"
if [ "${1:-}" = embed ]; then
    blood run atelier.light_tests.embed.main -- shaders/light/light.glsl "$root/native/light/glsl.blood"
    exit
fi
cat tests/light/preamble.glsl tests/light/main.glsl tests/light/standin.glsl shaders/light/light.glsl > "$work/spv/frame.frag"
glslangValidator -V --quiet --target-env vulkan1.3 "$work/spv/frame.frag" -o "$work/spv/frame.spv"
glslangValidator -V --quiet tests/light/full.vert -o "$work/spv/full.spv"
case "${1:-test}" in
    test) blood test ;;
    check) blood check && blood lint ;;
    build) blood build atelier.light_tests.frames.main -o "$work/frames" ;;
    frames)
        shift
        [ -x "$work/frames" ] || blood build atelier.light_tests.frames.main -o "$work/frames"
        cd "$here"
        ATELIER_SPV=$work/spv "$work/frames" "$@"
        ;;
esac
