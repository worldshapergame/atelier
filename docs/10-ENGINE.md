# Part A: the engine and the app

The whole project at a glance: `00-PROJECT.md`. This document is about version 1.2.0, with the real parts B, C, D and E.

Everything that thinks or draws is written in **Blood v0.0.26** (pinned in `workspace.blood`). The pictures are made by the graphics chip through Vulkan 1.1.

## Folders

| Folder | What it is |
|---|---|
| `native/core` | clock, governor, statistics, places inside a pixel, the fingers (`touch.blood`), the loudness (`ear.blood`). No Vulkan, no Android; tested everywhere |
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
blood test native/engine native/core --release # governor, clock, statistics, struct sizes, and the contract with B, C and D
blood run build.main -- desk         # build/desk: pictures on this computer
build/desk --out a.png --time 200 --width 640 --height 1386 --part 1 --scale 0.27        # --dream for the other mode
build/desk --out b.png --time 200 --feel light=40000 --feel gravity=5.5,7.5,3            # what the phone would feel; names as in 13-SENSES.md
build/desk --out c.png --time 200 --feel light=80 --then light=40000 --after 4           # the same journey, and 4 seconds before the picture one sense changes
blood run build.main -- phone        # build/atelier-<version>-a.apk, signed and checked
python3 tests/phone.py on|try|show|morph|feel|touch|ask|live|off    # Android 16 on a virtual phone (not while building: together they need too much memory)
```

The virtual phone has no graphics chip, so the governor there goes down to the smallest picture and everything looks soft. To see what a fast phone
shows, `phone.py show` sets `debug.atelier.fast` to 120: the size of the picture is then fixed at 0.30, and each picture goes forward by a 120th of a
second, however long it took. So it is slow motion, but every single picture is as sharp as on the fast phone. On a normal phone nobody sets this.
Every picture that `phone.py` takes is measured: if it is black or all of one colour, the check fails by itself and shows the log. When the computer has less than 4 GB free, Linux may end the virtual phone; then run it again with nothing beside it.

## What is not Blood, and why

| What | Why |
|---|---|
| `AtelierWallpaper.kt`, `AtelierActivity.kt`, `Painter.kt`, `Native.kt` | Android starts a wallpaper only through a class that extends `WallpaperService`, and a screen only through an `Activity`. `Painter` has the thread that Android wakes for each refresh of the screen and hands the window over. `Native` declares the entries. They decide nothing |
| `Asked.kt` | the height, the steps and the loudness, only with the owner's yes: Android gives them only to Java. The loudness is worked out here and not in Blood, so that the sound never leaves the function that reads it (`14-TOUCH-AND-PERMISSIONS.md`) |
| `Senses.kt` (444 lines) | part D: Android gives the readings of the sensors, the battery and the sound only to Java. It passes raw numbers on |
| `*.glsl`, `*.frag`, `*.vert` | the contract between the parts is GLSL text. It is translated by the `glslc` of the Android NDK. Blood's own shader package speaks WGSL, which cannot be put together with the text of B and C |
| `scripts/*.py`, `tests/phone.py`, `tests/senses/**/*.py`, `tests/*/run.sh` | download of the tools before Blood is there, the test key for the signature, the remote control of the virtual phone, the start of the tests. Nothing of it is in the app |
| **C: none** | One small C file was allowed. It was not needed: the window comes with `ANativeWindow_fromSurface`, called from Blood |

Ways around things that Blood 0.0.26 does not have:

- **No global variables.** The contract functions of the parts get their memory as a value (`FractalState`, `LightState`) or a handle (senses).
- **Its package `jni` cannot be used by an app that calls C** (packages from outside may not hold `std.Unsafe`). Only one JNI function is needed, `NewStringUTF`; the engine calls it through its place in the table of JNI.
- **Entries for Kotlin** come into the library only from the namespace `app` and below, and only if `app` is built. The build tool compares every `external fun` in Kotlin with the library and stops if one is missing.
- **Functions of Android newer than Android 12** are looked up at the start (`dlsym`), so older phones only miss that function.

## One picture

`I` = calculated picture (scale 0.10 to 0.50 of the window), `S` = shown picture (0.75 of the window, 0.625 where the last step alone takes a quarter of a refresh; Android's display hardware makes it large, for free).

| Step | Size | What it does |
|---|---|---|
| thick rays | I / 8 | How far can 8 x 8 rays go together before anything is near? |
| rays | I | How far is it to the shape (B)? Starts where the picture before found the shape, so it needs 6 steps instead of 20. 1 pixel in 16 goes the whole way to find what is new, but never past the old place without a look. After 5 steps a ray need not come quite so near any more |
| light | I | What is seen there: the direction of the surface, light and colour (C). A shader of its own since 1.2.0 |
| surroundings | I | Mean and spread of the colours around each pixel |
| points, movement | I / 2, 80 wide | How did the shape move? It is asked with the numbers of this picture and of the one before (`Globals` lies in memory twice) at the same point. Error: 0.03 of a pixel |
| table of colours | 1024 x 32, or 4096 x 64 | The sliders of the group "Colour", worked out for 32 768 (262 144) colours. Only while one of them is not at home |
| last step | S | Each small picture was measured at other places inside its pixels. The large picture collects them over time, moved along with the shape. It is `gPrev` for the next picture |
| dream | I | takes the place of the first three steps in the Dream mode; no rays, no movement |

Two pictures are on their way at the same time. No memory is taken while it runs. A window that cannot be seen costs nothing: Android's `onVisibilityChanged` stops the thread.

When one picture takes very long, Android may take a window away before the engine let go of it (`VK_ERROR_SURFACE_LOST_KHR`). Then only this window is closed, the journey goes on in the others, and the engine tries it again
every 0.3 seconds until Kotlin brings a new window or none. Only when the chip itself is gone does `Painter` start the whole engine anew: after 1 second, after 2, 3 … when it happens again within a minute.

**The first picture** already knows what the phone feels. The first way of the journey is planned with it, and part B checks that way with the senses as they are. So the engine waits 0.3 seconds for the first readings
(only once, at the start) and lets them glide in (`settle` in `native/engine/studio.blood`) before the journey begins. Until 0.4.0 the first pictures were planned with zeros.

**What comes back from the chip.** Two pictures later the processor reads how long each step took, and every 12th picture also 64 points of the mean picture.
The times go to the governor and, every 30 pictures, to the senses (channel 16: the picture feels how hard the phone works for it). The colours go to
`light_observe`: the light then knows what was really shown and holds back a colour that comes too often.

**The tones** (`engMood` and `engTone` in `shaders/engine/preamble.glsl`) turn light into what the screen can show. Three things move them, all by the mean of red, green and blue, so no colour gains on the others:

- *The light around the phone* (channel 9): in the sun strong light and deep shadow, in a dark room less light, but the shadows stay deep, or it would look milky. Part C keeps the brightness of its light even on purpose, so before 0.4.0
  sun or darkness changed only a quarter of the picture within 4 seconds. Now it is more than half.
- *A phone that gets too hot* (channel 16, from 85 % of the warmth at which Android slows it down): darker, too. Dark and hot together are not darker than dark alone, so the colours always glow. Dark pixels take less power on such a screen.
- *A pale picture* (`native/core/tone.blood`): close to a wide wall everything is bright and nothing has a shadow; it looked like blotches. The engine measures the picture it has shown. When it is brighter than 0.38 on the
  whole, the tones get deeper within a few seconds, until it is not, or they are as deep as they go. Pictures with dark places stay as they are.

**Detail or noise?** One small picture is not what is shown: about 6 of them fill one large picture. So what differs between neighbours is detail. The engine
makes part C's number for noise (`gLight[35].w`) smaller by the share of the pixels that are calculated, `(I / S)²`, and C softens the light of fine ground by its root (12-LIGHT.md).
Detail that is much finer than the measured points lie apart is never seen, only paid for. So the shape is not asked for anything finer than a sixth of their distance (0.7 shown pixels at scale 0.15; from scale 0.24 on the slider "Finest detail" alone decides).

**Holes and blocks.** A distance says how far a ray may jump. At the edges of thin sheets the distance of part B was sometimes 3 to 5 times too long, and a ray jumps
through the wall. When a thick ray does it, all of its 8 x 8 rays do, and the hole gets stairs. Being that careful everywhere would cost three times the
work. But from close by a wall is always found. So every ray looks once at the place where the wall was in the picture before (the nearest of 6 x 6
pixels). A wall that one pixel has found spreads over its neighbours, and the stairs are gone after about 10 pictures. It costs nothing that could be measured.

**On a slow phone** the picture before is of another moment, and there are not many of them to put together. When pictures usually come more than 34 ms
apart, each one counts more and more by itself: it is spread softly between the measured points, and the shape and the light leave out what is finer than
its pixels. Without this, a grid of dots and sparkling points showed at 4 pictures a second. At 30 pictures a second and more nothing changes, and a
single late picture does not count.

**The finished shaders** are kept in the `code_cache` folder of the app, with a checksum, so the next start does not have to make them again. They are written with
`Fs.write_atomic`: Blood's plain `Fs.write` also flushes the folder to the disk, Android refuses that, and the write counts as failed although it was not.

## The governor

After each picture the chip says how long the part took that grows with the pixels, and how long the rest took. So the number of pixels that fit is calculated, not tried.
**The usual one of the last twelve pictures counts** (eight of them took no longer), so a picture that was interrupted by somebody else changes nothing, and a heavier shape is believed after five.

| At 120 Hz (at 60 Hz twice as much) | |
|---|---|
| wish | 5.0 ms of 8.33 ms, so the chip can stay slow and cool |
| allowed before the scale goes below 0.30 | 6.8 ms |
| scale | 0.10 to 0.50; down at once, up slowly (0.4 % for each picture) |
| refreshes without a picture | one alone means nothing. A second one within 200 pictures cuts the time by 3 %, down to three quarters of it; it comes back within a minute or two |
| warmth | from 80 % of the warmth at which Android slows the phone down, the wish falls to 2.8 ms |
| steps of a ray | 96, fewer only when the scale is already 0.10 |

The movement depends on the time only, never on the number of pictures. After a pause, or one long hole, it goes on where it was.
The engine tells Android how long each picture takes (performance hints), and that it should take 72 % of a refresh. Only work is told, not waiting: until 1.1.0 Android heard of a processor that
worked 16.7 ms for each picture, although it only waited for the chip, and a goal of 6 ms on every screen.

## The first real phone

Philipi's Xiaomi 2510ERA8BG (Android 16, Adreno 810, screen 1280 x 2772 at 60 Hz) with 1.1.0, Fractal, auto-drag on, 1042 seconds, 58 320 pictures:

| | usual | slowest 5 % | slowest 1 % | worst |
|---|---|---|---|---|
| between two pictures | 16.65 ms | 33.30 | 49.95 | 191.5 |
| rays and light | 6.49 ms | 17.32 | 18.60 | 81.4 |
| movement | 0.91 ms | 5.29 | 8.46 | 13.1 |
| last step | 8.06 ms | 9.22 | 11.53 | 18.4 |
| processor, with its waiting | 16.67 ms | 30.42 | 42.14 | 184.1 |

47.7 pictures a second, 12 870 refreshes without one, calculated 128 x 277 (scale 0.10, the smallest there is), 50 steps, shown 960 x 2079.

**What was wrong.** To see it, all shaders were translated with the open compiler for this very chip (Mesa 26.3.3, `Adreno (TM) 810`), which tells how many instructions a point costs:

1. *The last step was far too expensive.* It runs for 2 million points, however few are calculated. A third of it were the colour sliders, for each point anew, and all of it in exact numbers, of which such a chip does up to half as many as of short ones. With 9 of 16.7 ms gone, hardly anything was left for the rays.
2. *Rays and light in one shader.* The light keeps many numbers at hand (48 registers), so the chip had room for only 4 groups of rays at once. And a group waits for its slowest ray: on the average a ray took 7 steps, a group 22.
3. *The governor believed the interruptions.* The movement always has the same work, but in 5 % of the pictures it took six times as long: then the chip worked for somebody else. The governor went down at once and up slowly, so it always followed those pictures. It sat at the smallest size and even halved the steps. The same governor on a simulated phone with these numbers ends at scale 0.100 with 60 steps, and 36 % of the pictures take longer than a refresh: just what the report says.

The refreshes without a picture came from the chip being full (15.5 ms of 16.7 ms used in a usual picture), so that every heavier view and every interruption went over the edge. The processor was never the reason: its 16.7 ms were waiting.

**What was changed, and what it does** (instructions counted for the Adreno 810; the picture compared at the same second of the same journey):

| | 1.1.0 | 1.2.0 |
|---|---|---|
| last step: instructions for each point, sliders in use | 333, all exact | 214, two thirds of them half precision |
| last step: points | 1 996 000 | 1 386 000 (800 x 1733) |
| rays: registers, groups at once, instructions in the shader | 48, 4, 9831 | 12, 16, 1557 (the light: 16, 12, 8534) |
| looks at the shape for a group of 8 x 8 rays | 154 | 111 |
| software chip, 218 x 471 on 960 x 2079, auto-drag: rays and light, movement, last step | 221, 33, 137 ms | 154, 19, 83 ms |
| simulated phone: scale, pictures that take longer than a refresh | 0.100, 36 % | 0.137 to 0.149, 5 % (only the interrupted ones) |
| expected there: calculated | 128 x 277 | 175 x 381 to 191 x 413, about twice as many points |

The picture is as good as before at the same size: 18.18 and 18.17 dB away from the mean of many large pictures. The table of colours is on the average 0.0 to 0.4 of 255 steps away from the sliders themselves, at most 27 in a single point.
**The last word has Philipi's phone.** How much faster half precision really is there, only its own report can say. The new report tells work and waiting apart, what the size follows, and where the five sliders for speed stand: in this report "Pictures a second" stood at 59,
and at least 8 of the 11 sliders that the auto-drag never moves were not at home.

Tried and left alone: without the rays that go the whole way (1 in 16) a group would save 5 %, not worth a hole that stays. Three pictures on their way instead of two would only make the finger feel slower.

## The Dream mode

`shaders/engine/dream.frag`. People see faces and animals where two sides are alike, where two dark places lie side by side above a third one, and where a form has a light side and a dark side but no clear edge. So the land of dreams is made of soft masses, each a little mirrored around its own leaning axis and never quite even. Hints of sockets, a ridge and a shadow bend the masses; nothing is drawn. Two lands lie over each other and grow through each other within a minute; when one cannot be seen, it moves on to another place. Light and shadow have different colours of an even wheel.

## What was measured

A computer without a graphics chip did this, so **the times say nothing about a real phone**. That is what "Copy report" in the app is for (see "The first real phone"). The version stands with each line.

| What | Result |
|---|---|
| Tests in the merged whole (1.2.0) | part A 36, B 17, C 17 and its shader check, D 42, E 17: all 130 passed. New: the governor believes the usual picture and not the interrupted one, and a chip that is late again and again gets less to do. They include: each of the 24 channels changes the shape, and 23 of them the light of part C; the loudness turns the colours in part A; no step is counted while the switch is off, and switching off forgets the last count |
| A finger, at the same second of the same journey with and without it (picture 20): which part of the picture is clearly another | held still 80 %, a quick stroke 75 %, a stroke along the right side 91 %, 0.2 seconds after lifting 76 % |
| Virtual phone, Android 16 (1.2.0) | opens in 1.2 seconds, shaders ready after 0.3; both modes; Android's own preview; wallpaper of home and lock screen. Its last step is slow, so after half a minute the engine chose 0.625 of the window by itself and went on without a black picture. 9 touches sent, 9 felt, in the window and on the home screen. The app never ended badly |
| Sliders and auto-drag on the virtual phone (1.2.0), as before the change | the journey held nearly still, one more slider dragged each time: nothing moved 15 % of the picture is clearly another, Growth 82 %, Zoom 97 %, Mirror 58 %, Turn the colours 90 %, Swirl 90 %, Negative 98 %. Auto-drag: 89 of 100 sliders moved, at each of six looks another picture; switched off, all of them stay |
| Who listens to the sensors (1.2.0), by Android's own list, all three switches off | the nine of `13-SENSES.md` that this virtual phone has, and none of its 9 others; with the dark screen none |
| Virtual phone, Android 16 (1.0.0) | opens in 3 to 4 seconds, about 5 pictures a second without a graphics chip; both modes; Android's own preview; wallpaper of home and lock screen; tilting, light and covering change the home screen; 9 touches sent, 9 felt, in the window and on the home screen (picture 21); 55 MB, the same process while the screen went off and on; the app never ended badly |
| Off means off, on the virtual phone (1.1.0) | Steps off: somebody walks with the phone for 12 seconds, and no step is counted; steps on: the same walk is counted; off again: none. The virtual phone has no step counter, so in a throwaway test version its humidity sensor played one: while the switch is off, Android does not list Atelier as a listener, although the permission was given; on, it does; off again, the listener is gone in the same second and the count is dropped. Loudness off: the microphone is closed about 0.1 seconds after the tap. Screen off: the microphone is closed 0.1 seconds after the power button, 1.5 seconds before the screen is dark, and with the dark screen no sensor is listened to either |
| The same again (1.2.0), by Android's own clock | loudness off: the microphone is closed 0.05 and 0.19 seconds after the tap. Steps off: somebody walks for 12 seconds, no step is counted. All off and the app ended once: Android has taken the permissions back, and it is still the wallpaper. Dark screen: no microphone, no sensor |
| Permissions on the virtual phone (1.0.0) | Android lists only the five of `14-TOUCH-AND-PERMISSIONS.md`, no `INTERNET`. Refused: nothing is allowed, nobody listens, the picture goes on. Allowed: height and microphone work in the window and as wallpaper without a foreground service. Microphone on: Android's dot is shown; off: gone (read from Android's own state, because screenshots leave the dot out). Screen off: nobody listens. Switches off: nobody listens, and after the process ended Android had taken the permissions back |
| Not checked, because the virtual phone cannot do it | real steps (it has no step counter), real sound (it has no microphone behind it), the speed of a real graphics chip |
| Memory (0.3.0) while the screen went off and on and the app came and went | 4 rounds: 57 MB in all, 13 to 14 MB of it native, the same process all the time. An earlier build with the parts of all four held 48 MB over 25 rounds |
| Android takes a window away while a picture hangs for 12 seconds (0.3.0, a test build that hangs on purpose), changing from the window of the app to Android's preview | before: the engine started anew with another journey, and the preview was black for 20 seconds more. Now: the preview is there at once, 5 times of 5 |
| The right and the lower edge of the picture (0.3.0) | before: thin layers broke off in the last 2 calculated pixels, because the rays there looked for the wall of the picture before beyond its edge. Now they stay inside; everywhere else the picture is the same (0.02 % of the points differ) |
| A simulated chip, 5 speeds and 4 sizes at the start | always back at 120 pictures a second within 20 seconds |
| Pictures on the chip | 11 MB for a window of 720 x 1560 |
| Vulkan's own checks (validation layer), also with the colours that are read back (1.2.0: Fractal, sliders in use with a finger on it, Dream) | no complaint |
| A slow phone, 4 pictures a second, scale 0.10 (0.3.0) | no grid and no sparkling any more (picture 12 in `images`). At 120 pictures a second not one pixel is different |
| Colours over 10 minutes, four journeys, red / green / blue of 100 | 31.0 / 31.5 / 31.3, 31.3 / 31.5 / 32.3, 32.0 / 32.8 / 31.9, 25.8 / 25.6 / 25.9 |
| Steps in soft colours (banding), 4 moments of 4 journeys | 63 hard steps in about 14,700 soft places, 0.4 % |
| One sense changes, and 4 seconds later: which part of the picture is clearly another (the same second of the same journey, picture 18) | turning quickly 82 %, being pulled 63 %, tilted 80 %, shaken 78 %, another magnetic field 57 %, held another way 83 %, turned to the east 90 %, up a mountain 79 %, falling air pressure 79 %, out into daylight 52 %, into the dark 64 %, covered 77 %, 8000 steps 76 %, battery empty and warm 85 %, midnight in summer 92 %, screen turned 78 %, loud, with music 71 %, hot, memory full 68 %, losing power, saver on 80 %, on for ten days 79 %, screen bright, dark theme, headphones 71 %, sensors without a name 78 %, another, slow connection 47 % |
| Colours of the Dream over 24 moments, red / green / blue of 255 (0.3.0) | 76.5 / 73.2 / 75.0 |
| Does each ray find the right wall? Compared with rays of tiny steps, 8 moments | right in 99 % of the picture and more in six of them. In two (seed 350 at 55 s, seed 64 at 20 s) 6 and 8 % were wrong, with stairs; then 5 and 6 %, without stairs (picture 13). Measured with part B at 5a56917 |
| Movement of the shape (measured with 0.2.0) | wrong by 0.03 of a pixel where it moved 0.40 |
| Looks at the shape for one ray (measured with 0.2.0 and an earlier part B) | 20 before, 9 now |
| Size | APK 0.8 MB, engine in it 0.6 MB |

Still open, because only the real phone can answer it: whether 1.2.0 holds 60 there, warmth, how much battery it takes, and how much of the start the kept shaders save (made anew they took 2.5 seconds with 1.1.0).

Pictures: `images/README.md`, the newest first.

## For the other parts

- **B:** thank you for the dress rehearsal: it checks with our 96 steps and strides of 1.35, so `march.glsl` and your `stride()` must change together. The look at the place where the wall was stays.
- **C:** you were right about the blocks of 8 x 8 pixels, they were from the thick rays. They are gone (picture 13). `gLight[35].w` is scaled as you
  describe it, up to 1 on slow phones. `gFine` is gone. The test of the 24 channels no longer runs close to its limit.
  New in 0.4.0: before `engTone` the picture goes through `engMood` (see "The tones" above). `light_shown` in your part does not know it; it changes brightness and depth, not the balance, and
  `light_observe` sees the result. Measured over 10 minutes it is as even as before.
- **B, C:** `gRes.w` is a 32-bit number and gets coarse after hours. Whatever must stay smooth is calculated in Blood with `time: f64` and handed over in
  `gFractal` / `gLight`.
- **D:** all five entries for `Senses.kt` are in the library, because the engine is built as `app` (your second way). The build stops if one is missing.
