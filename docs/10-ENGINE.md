# Part A: the engine and the app

Everything that thinks or draws is written in **Blood v0.0.26** (pinned in `workspace.blood`). The pictures are made by the graphics chip through Vulkan 1.1.

## Folders

| Folder | What it is |
|---|---|
| `native/core` | clock, governor, statistics, places inside a pixel. No Vulkan, no Android; tested everywhere |
| `native/engine/vk` | Vulkan: functions, structs, the chip, the canvases (one for each window), one picture |
| `native/engine/studio.blood` | puts it together: senses → shape → light → numbers for the chip → picture → governor |
| `native/engine/dream.blood` | the slow waves of the Dream mode |
| `native/engine/phone` | Android: windows, files in the app, log, speed hints, warmth, the report, and the entries for Kotlin |
| `native/engine/desk.blood` | the same picture on a computer, into a PNG |
| `native/engine/standin` | simple stand-ins for the parts B, C and D. The build takes the real parts as soon as their folders are there |
| `shaders/engine` | the shaders of part A. `fractal.glsl` (B) and `light.glsl` (C) are put behind `preamble.glsl` and `march.glsl` |
| `android/app` | the thin shell in Kotlin |
| `tools/build` | the build tool, in Blood |
| `scripts`, `tests` | downloads the pinned tools; the virtual phone (Python) |

## How to build and look

```
. scripts/env.sh                     # downloads the pinned tools once, about 1.5 GB in the temporary folder
blood test                           # governor, clock, statistics, struct sizes, contract
blood run build.main -- desk         # build/desk: pictures on this computer
build/desk --out a.png --time 200 --width 640 --height 1386 --part 1 --scale 0.27        # --dream for the other mode
blood run build.main -- phone        # build/atelier-<version>-a.apk, signed and checked
python3 tests/phone.py on|try|live|off    # Android 16 on a virtual phone (not while building: together they need too much memory)
```

## What is not Blood, and why

| What | Why |
|---|---|
| `AtelierWallpaper.kt`, `AtelierActivity.kt`, `Painter.kt`, `Native.kt` (284 lines) | Android starts a wallpaper only through a class that extends `WallpaperService`, and a screen only through an `Activity`. `Painter` has the thread that Android wakes for each refresh of the screen and hands the window over. `Native` declares the entries. They decide nothing |
| `Senses.kt` | belongs to part D (here is only a stand-in) |
| `*.glsl`, `*.frag`, `*.vert` | the contract between the parts is GLSL text. It is translated by the `glslc` of the Android NDK. Blood's own shader package speaks WGSL, which cannot be put together with the text of B and C |
| `scripts/*.py`, `tests/phone.py` | download of the tools before Blood is there, the test key for the signature, the remote control of the virtual phone. Nothing of it is in the app |
| **C: none** | One small C file was allowed. It was not needed: the window comes with `ANativeWindow_fromSurface`, called from Blood |

Ways around things that Blood 0.0.26 does not have:

- **No global variables.** The contract functions of the parts get their memory as a value (`FractalState`, `LightState`) or a handle (senses).
- **Its package `jni` cannot be used by an app that calls C** (packages from outside may not hold `std.Unsafe`). Only one JNI function is needed, `NewStringUTF`; the engine calls it through its place in the table of JNI.
- **Entries for Kotlin** come into the library only from the namespace `app` and below, and only if `app` is built. The build tool compares every `external fun` in Kotlin with the library and stops if one is missing.
- **Functions of Android newer than Android 12** are looked up at the start (`dlsym`), so older phones only miss that function.

## One picture

`I` = calculated picture (scale 0.10 to 0.50 of the window), `S` = shown picture (0.75 of the window; Android's display hardware makes it large, for free).

| Step | Size | What it does |
|---|---|---|
| thick rays | I / 8 | How far can 8 x 8 rays go together before anything is near? |
| rays | I | The main shader: ray, shape (B), light (C). Starts where the picture before found the shape, so it needs 9 looks at the shape instead of 20. 1 pixel in 16 goes the whole way to find what is new |
| surroundings | I | Mean and spread of the colours around each pixel |
| points, movement | I / 2, 80 wide | How did the shape move? It is asked with the numbers of this picture and of the one before (`Globals` lies in memory twice) at the same point. Error: 0.03 of a pixel |
| last step | S | Each small picture was measured at other places inside its pixels. The large picture collects them over time, moved along with the shape. It is `gPrev` for the next picture |
| dream | I | takes the place of the first two steps in the Dream mode; no rays, no movement |

Two pictures are on their way at the same time. No memory is taken while it runs. A window that cannot be seen costs nothing: Android's `onVisibilityChanged` stops the thread.

**Without B, C and D** the stand-ins are used.

## The governor

After each picture the chip says how long the part took that grows with the pixels, and how long the rest took. So the number of pixels that fit is calculated, not tried.

| At 120 Hz | |
|---|---|
| wish | 5.0 ms of 8.33 ms, so the chip can stay slow and cool |
| allowed before the scale goes below 0.30 | 7.2 ms |
| scale | 0.10 to 0.50; down at once, up slowly (0.4 % for each picture) |
| warmth | from 80 % of the warmth at which Android slows the phone down, the wish falls to 2.8 ms |
| steps of a ray | 96, fewer only when the scale is already 0.10 |

The movement depends on the time only, never on the number of pictures. After a pause, or one long hole, it goes on where it was.
The engine tells Android how long each picture takes (performance hints), so the processor and the chip run no faster than needed.

## The Dream mode

`shaders/engine/dream.frag`. People see faces and animals where two sides are alike, where two dark places lie side by side above a third one, and where a form has a light side and a dark side but no clear edge. So the land of dreams is made of soft masses, each a little mirrored around its own leaning axis and never quite even. Hints of sockets, a ridge and a shadow bend the masses; nothing is drawn. Two lands lie over each other and grow through each other within a minute; when one cannot be seen, it moves on to another place. Light and shadow have different colours of an even wheel.

## What was measured (version 0.2.0)

A computer without a graphics chip did this, so **the times say nothing about a real phone**. That is what "Copy report" in the app is for.

| What | Result |
|---|---|
| Virtual phone, Android 16, the same APK | opens; both modes; Android's own preview; wallpaper of home and lock screen; the app never ended badly |
| A simulated chip, 5 speeds and 4 sizes at the start | always back at 120 pictures a second within 20 seconds |
| Memory while the screen went off and on and the app came and went 25 times | 48 MB in all, 14 MB of it native, the same from the first to the last round; the same process all the time |
| Pictures on the chip | 11 MB for a window of 720 x 1560 |
| Vulkan's own checks (validation layer) | no complaint |
| Large picture out of small ones, compared with the best possible picture (SSIM, 1 = equal) | one small picture 0.33, put together 0.66, both with 171 x 370 calculated points for 640 x 1386 shown |
| Movement of the shape | wrong by 0.03 of a pixel where it moved 0.40 |
| Looks at the shape for one ray, with the real parts B and C | 20 before, 9 now |
| Colours of the Dream over 24 moments, red / green / blue of 255 | 76.5 / 73.2 / 75.0 |
| Size | APK 0.4 MB, engine in it 0.3 MB |

Still open: the speed and the warmth on the real phone; whether the finished shaders that are kept in `code_cache` shorten the start there (the software chip keeps nothing).

Pictures: `images/`, the newest has the highest number.

## For the other parts

- **C:** `gFine` (a macro, `#ifdef gFine`) is the width of a pixel of the screen in calculated pixels. The large picture is put together from many small ones, so what differs between neighbours is detail and not noise. Where the light uses differences between neighbours (`turn` in `light.glsl`), multiply them by `gFine * gFine`: much detail comes back.
- **B, C:** `gRes.w` is a 32-bit number and gets coarse after hours. Whatever must stay smooth is calculated in Blood with `time: f64` and handed over in `gFractal` / `gLight`.
- **D:** entries stand in the namespace `app.<something>`.
