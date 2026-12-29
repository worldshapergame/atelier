# Part A: the engine and the app

The whole project at a glance: `00-PROJECT.md`. This document is about version 0.3.0, with the real parts B, C and D.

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
| `shaders/engine` | the shaders of part A. `fractal.glsl` (B) and `light.glsl` (C) are put behind `preamble.glsl` and `march.glsl` |
| `android/app` | the thin shell in Kotlin |
| `tools/build` | the build tool, in Blood |
| `scripts`, `tests` | downloads the pinned tools; the virtual phone (Python) |

## How to build and look

```
. scripts/env.sh                     # downloads the pinned tools once, about 1.5 GB in the temporary folder
blood test native/engine native/core # governor, clock, statistics, struct sizes, and the contract with B, C and D
blood run build.main -- desk         # build/desk: pictures on this computer
build/desk --out a.png --time 200 --width 640 --height 1386 --part 1 --scale 0.27        # --dream for the other mode
build/desk --out b.png --time 200 --feel light=40000 --feel gravity=5.5,7.5,3            # what the phone would feel; names as in 13-SENSES.md
blood run build.main -- phone        # build/atelier-<version>-a.apk, signed and checked
python3 tests/phone.py on|try|show|morph|feel|live|off    # Android 16 on a virtual phone (not while building: together they need too much memory)
```

The virtual phone has no graphics chip, so the governor there goes down to the smallest picture and everything looks soft. To see what a fast phone
shows, `phone.py show` sets `debug.atelier.fast` to 120: the size of the picture is then fixed at 0.30, and each picture goes forward by a 120th of a
second, however long it took. So it is slow motion, but every single picture is as sharp as on the fast phone. On a normal phone nobody sets this.

## What is not Blood, and why

| What | Why |
|---|---|
| `AtelierWallpaper.kt`, `AtelierActivity.kt`, `Painter.kt`, `Native.kt` (284 lines) | Android starts a wallpaper only through a class that extends `WallpaperService`, and a screen only through an `Activity`. `Painter` has the thread that Android wakes for each refresh of the screen and hands the window over. `Native` declares the entries. They decide nothing |
| `Senses.kt` (456 lines) | part D: Android gives the readings of the sensors, the battery and the sound only to Java. It passes raw numbers on |
| `*.glsl`, `*.frag`, `*.vert` | the contract between the parts is GLSL text. It is translated by the `glslc` of the Android NDK. Blood's own shader package speaks WGSL, which cannot be put together with the text of B and C |
| `scripts/*.py`, `tests/phone.py`, `tests/senses/**/*.py`, `tests/*/run.sh` | download of the tools before Blood is there, the test key for the signature, the remote control of the virtual phone, the start of the tests. Nothing of it is in the app |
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

**What comes back from the chip.** Two pictures later the processor reads how long each step took, and every 12th picture also 64 points of the mean picture.
The times go to the governor and, every 30 pictures, to the senses (channel 16: the picture feels how hard the phone works for it). The colours go to
`light_observe`: the light then knows what was really shown and holds back a colour that comes too often.

**Detail or noise?** Part C makes light softer where the way a surface faces changes within a pixel. But one small picture is not what is shown: about 6 of
them fill one large picture. So the engine makes C's number for this (`gLight[35].w`) smaller by the share of the pixels that are calculated, `(I / S)²`.
The large picture comes closer to the best possible one (table below).

**On a slow phone** the picture before is of another moment, and there are not many of them to put together. When pictures usually come more than 34 ms
apart, each one counts more and more by itself: it is spread softly between the measured points, and the shape and the light leave out what is finer than
its pixels. Without this, a grid of dots and sparkling points showed at 4 pictures a second. At 30 pictures a second and more nothing changes, and a
single late picture does not count.

**The finished shaders** are kept in the `code_cache` folder of the app, with a checksum, so the next start does not have to make them again. They are written with
`Fs.write_atomic`: Blood's plain `Fs.write` also flushes the folder to the disk, Android refuses that, and the write counts as failed although it was not.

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

## What was measured (version 0.3.0)

A computer without a graphics chip did this, so **the times say nothing about a real phone**. That is what "Copy report" in the app is for.

| What | Result |
|---|---|
| Tests in the merged whole | part A 18, B 13, C 17, D 40: all passed. They include: each of the 23 channels that can speak changes the shape and the light |
| Virtual phone, Android 16, the same APK | opens in 4 seconds; both modes; Android's own preview; wallpaper of home and lock screen; 23 of 24 channels arrive (the microphone is off); tilting, light and covering change the home screen; the app never ended badly |
| Memory while the screen went off and on and the app came and went | 4 rounds: 53 MB in all, 13 to 14 MB of it native, the same process all the time. An earlier build with the parts of all four held 48 MB over 25 rounds |
| A simulated chip, 5 speeds and 4 sizes at the start | always back at 120 pictures a second within 20 seconds |
| Pictures on the chip | 11 MB for a window of 720 x 1560 |
| Vulkan's own checks (validation layer), also with the colours that are read back | no complaint |
| Large picture out of small ones, compared with the best possible picture (SSIM, 1 = equal), three moments | 0.71 / 0.65 / 0.75; without the smaller number for detail 0.67 / 0.64 / 0.69 |
| The same on a slow phone | 4 pictures a second, scale 0.10: no grid and no sparkling any more (picture 12 in `images`). At 120 pictures a second not one pixel is different |
| Colours over 10 minutes, three journeys, red / green / blue of 100 | 43.3 / 42.9 / 43.6, 30.7 / 30.2 / 30.3, 25.1 / 25.0 / 24.9 |
| Colours of the Dream over 24 moments, red / green / blue of 255 | 76.5 / 73.2 / 75.0 |
| Rays that stop after 96 steps instead of 1500 tiny ones | up to 0.6 % of a picture is different in four of five moments; see "For the other parts" for the fifth. Not measured again with the newest part B |
| Movement of the shape (measured with 0.2.0) | wrong by 0.03 of a pixel where it moved 0.40 |
| Looks at the shape for one ray (measured with 0.2.0 and an earlier part B) | 20 before, 9 now |
| Size | APK 0.7 MB, engine in it 0.55 MB |

Still open, because only the real phone can answer it: speed, warmth, how much battery it takes, and how much of the start the kept shaders save.

Pictures: `images/`, the newest has the highest number.

## For the other parts

- **B:** your answer about rays that get lost is in (480015f). Before it, at seed 40, 300 s, about 8 % of the picture differed from one with tiny steps: the
  distance was sometimes too long and rays slipped through thin walls. In the four other moments that were compared it was 0.6 % or less.
- **C:** `light_observe` is connected. The blocks of 8 x 8 pixels at seed 11, 60 s came from distances of an older version of B; they are gone, and the
  stairs that are left there are real shape (they are the same with tiny steps).
- **B, C:** `gRes.w` is a 32-bit number and gets coarse after hours. Whatever must stay smooth is calculated in Blood with `time: f64` and handed over in
  `gFractal` / `gLight`.
- **D:** all four entries for `Senses.kt` are in the library, because the engine is built as `app` (your second way). The build stops if one is missing.
