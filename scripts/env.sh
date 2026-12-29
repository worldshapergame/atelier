# Use it with: . scripts/env.sh
# Finds the pinned tools (and downloads them the first time), and puts Blood on the path.
ATELIER=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
part() { python3 "$ATELIER/scripts/fetch_toolchain.py" path "$1"; }
export BLOOD_HOME=$(part blood) ANDROID_NDK_HOME=$(part ndk)
export PATH="$BLOOD_HOME:$PATH"
# Blood needs a clang for programs of this computer. If there is none, the one of the Android NDK does it.
if ! command -v clang > /dev/null; then
    export BLOOD_CC="$ATELIER/build/hostcc/clang"
    mkdir -p "$ATELIER/build/hostcc"
    printf '#!/bin/sh\nexec %s/toolchains/llvm/prebuilt/linux-x86_64/bin/clang --target=x86_64-unknown-linux-gnu --sysroot=/ --gcc-toolchain=/usr -Wno-unused-command-line-argument "$@"\n' "$ANDROID_NDK_HOME" > "$BLOOD_CC"
    chmod +x "$BLOOD_CC"
fi
# Vulkan without a graphics chip, for pictures on this computer: $VULKAN build/desk --out build/picture.png
VULKAN_AT=$(part lavapipe)/usr
export VULKAN="env LD_LIBRARY_PATH=$VULKAN_AT/lib/x86_64-linux-gnu VK_DRIVER_FILES=$VULKAN_AT/share/vulkan/icd.d/lvp_icd.json VK_LAYER_PATH=$VULKAN_AT/share/vulkan/explicit_layer.d"
