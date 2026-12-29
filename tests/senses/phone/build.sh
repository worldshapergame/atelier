#!/bin/sh
# Builds the test wallpaper: tests/senses/phone/build.sh OUT.apk
# Needs blood, ANDROID_NDK_HOME (API 28), JAVA_HOME, KOTLIN (folder of the compiler), BUILD_TOOLS and ANDROID_JAR.
set -eu
root=$(cd "$(dirname "$0")/../../.." && pwd)
out=$(realpath -m "$1")
work=$(mktemp -d "${TMPDIR:-/tmp}/atelier-probe.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/blood/native/probe" "$work/apk/lib/arm64-v8a"
cp -R "$root/native/senses" "$work/blood/native/senses"
# Blood leaves packages in a folder named "tests" out of a library, so here the probe stands beside the senses.
cp "$root"/tests/senses/phone/*.blood "$work/blood/native/probe/"
echo 'Workspace { members: ["native/*"] }' > "$work/blood/workspace.blood"
(cd "$work/blood" && env -u BLOOD_CC blood build app --emit cdylib --target android-arm64 -o "$work/apk/lib/arm64-v8a/libatelier.so")
java="$JAVA_HOME/bin/java"
stdlib="$KOTLIN/lib/kotlin-stdlib.jar"
"$java" -cp "$KOTLIN/lib/*" org.jetbrains.kotlin.cli.jvm.K2JVMCompiler -no-jdk -no-stdlib -no-reflect -jvm-target 17 -Werror \
    -cp "$ANDROID_JAR:$stdlib" -d "$work/classes.jar" \
    "$root/android/app/src/main/java/com/brainiac/atelier/Senses.kt" "$root/tests/senses/phone/Probe.kt"
"$java" -cp "$BUILD_TOOLS/lib/d8.jar" com.android.tools.r8.D8 --release --min-api 29 --lib "$ANDROID_JAR" --output "$work/apk" "$work/classes.jar" "$stdlib"
"$BUILD_TOOLS/aapt2" compile --dir "$root/tests/senses/phone/res" -o "$work/res.zip"
"$BUILD_TOOLS/aapt2" link -I "$ANDROID_JAR" --manifest "$root/tests/senses/phone/AndroidManifest.xml" -o "$work/raw.apk" "$work/res.zip"
(cd "$work/apk" && python3 -c "
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1], 'a')
z.write('classes.dex')
z.write('lib/arm64-v8a/libatelier.so', compress_type=zipfile.ZIP_STORED)" "$work/raw.apk")
"$BUILD_TOOLS/zipalign" -P 16 -f 4 "$work/raw.apk" "$work/aligned.apk"
"$JAVA_HOME/bin/keytool" -genkeypair -keystore "$work/key" -storepass testtest -alias a -keyalg RSA -dname CN=test -validity 9000 2>/dev/null
"$java" -jar "$BUILD_TOOLS/lib/apksigner.jar" sign --ks "$work/key" --ks-pass pass:testtest --out "$out" "$work/aligned.apk"
echo "built $out"
