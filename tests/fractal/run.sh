#!/bin/sh
# Everything about the fractal: packs the shader, runs all tests, then measures or draws.
#   tests/fractal/run.sh                            tests only
#   tests/fractal/run.sh cost SEED WAYS MOMENTS     what a pixel costs
#   tests/fractal/run.sh journey SEED SECONDS EVERY how a long journey behaves
#   tests/fractal/run.sh film out/x.png SEED FROM EVERY COLS ROWS HEIGHT   the wallpaper, one picture every so many seconds
# Needs: Blood 0.0.26 with Clang 16 or newer, glslangValidator, and any Vulkan 1.3 driver (Mesa's lavapipe is enough).
set -e
cd "$(dirname "$0")/../.."
mkdir -p out
sed -e '/^\/\/FRACTAL$/{r shaders/fractal/fractal.glsl' -e 'd}' tests/fractal/bench.comp > out/bench.comp
${GLSLANG:-glslangValidator} -V --target-env vulkan1.3 -o out/bench.spv out/bench.comp > out/glslang.txt || { cat out/glslang.txt; exit 1; }
if [ $# -eq 0 ]; then
  blood test native/fractal --release
  blood test tests/fractal --release
else
  blood build bench.main -o out/bench
  out/bench "$@"
fi
