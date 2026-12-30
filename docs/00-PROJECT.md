# Atelier: the whole project in one document

Read this first. It says what Atelier is, what is where, how the parts work together, how to build and test, what was measured and what is open.

**Atelier** is a live wallpaper for Android, package `com.brainiac.atelier`, by Philipi Cenataro (developer name Brainiac). It has two modes:

- **Fractal:** an endless smooth change through fractals that nobody listed anywhere. The app invents them. White light is taken apart into its colours on them. Everything the phone can feel changes the shape and the colours, and so do your fingers on the screen.
- **Dream:** slow soft masses in which people see faces and animals.

**100 sliders** change everything about the picture, and the **auto-drag** moves them by itself, for ever and never twice the same.

The first phone is a Xiaomi 2510ERA8BG: Android 16, Adreno 810, 1280 x 2772, 120 pictures a second.

## The documents

| Document | What is in it |
|---|---|
| `00-PROJECT.md` | this overview |
| `DESIGN.md` | what Philipi ordered, in his words, with all changes of order, and the contract between the parts |
| `10-ENGINE.md` | part A: the app, how a picture is drawn, the governor, the Dream mode, the build, what was measured |
| `11-FRACTAL.md` | part B: how fractals are invented, judged and changed into each other |
| `12-LIGHT.md` | part C: the light and the colours |
| `13-SENSES.md` | part D: the 24 channels, sensor by sensor |
| `14-TOUCH-AND-PERMISSIONS.md` | touch, and the three senses that need a permission. Newer than 13 where the two differ |
| `14-SETTINGS.md` | part E: the 100 sliders, one by one, and the auto-drag |

The same documents are in every APK, in `assets/docs/`. The source is `github.com/worldshapergame/atelier`.

**Order of the orders:** later lines in `DESIGN.md` change earlier ones. What counts today: everything in the programming language Blood (blood-lang.org), a thin shell in Kotlin, the shaders in GLSL. Blood is only a language here: no blood in the picture, no red theme.

## Privacy and safety

| Sense | What is read | Why it is safe |
|---|---|---|
| Height (location) | one number: metres above the sea | where the phone is, is never looked at |
| Steps (physical activity) | how many steps the phone has counted | one number. Switched off, nobody counts, not even Atelier itself from the movement |
| Loudness (microphone) | one number, ten times a second: how loud it is | the sound itself is overwritten after a tenth of a second and never recorded |

- **Nothing is sent.** The app has no permission for the internet, so Android refuses it any connection. No analytics, no crash reports, no accounts. The build stops if anybody adds it.
- **Nothing is kept.** None of these numbers is written to the phone, and "Copy report" leaves them out. (What the app does write, in its own folder: the mode, the three switches, the sliders, and the finished shaders.)
- **Off until its owner turns it on** in the app, one by one; only then Android asks. Refused: that sense stays quiet, all else goes on. Turned off: the listening ends at once, and what was heard last is dropped.
- **Only while the picture can be seen,** never in the background. While the loudness is on, Android shows its green dot.

All of it: `14-TOUCH-AND-PERMISSIONS.md`.

## What is where

| Folder | Part | What it is |
|---|---|---|
| `android/app` | A (`Senses.kt`: D) | the thin shell in Kotlin: the wallpaper service, the window with the buttons, the thread for the pictures, the listeners for the sensors. `Sliders.kt` (E): the sheet with the sliders |
| `native/core` | A | clock, governor, statistics. No Vulkan, no Android |
| `native/engine` | A | Vulkan, one picture, the entries for Kotlin, the report |
| `native/fractal`, `shaders/fractal` | B | invents fractals, plans the way from one to the next, and the one formula that draws them all |
| `native/light`, `shaders/light` | C | lamps, film, caustics, and the balance of the colours |
| `native/settings`, `shaders/settings` | E | the 100 sliders: the table, the board that the screen and the picture share, the auto-drag, and what each of them does to the numbers of the others |
| `native/senses` | D | takes the raw readings from any thread and makes 24 calm channels of them |
| `shaders/engine` | A | the frame around the shaders of B and C, putting small pictures together to a large one, the Dream |
| `tests/` | all | the tests of B, C and D, and the virtual phone (`tests/phone.py`; `tests/settings/try.py` for the sliders). The tests of A and E stand beside their code (`*_tests.blood`) |
| `tools/build` | A | the build tool, in Blood |
| `scripts` | A | downloads the pinned tools |
| `images` | all | pictures of checks, listed in `images/README.md`, the newest first. `fractal-*` are those of part B, `light-*` those of part C |

Nobody edits the files of another part.

## From the phone to the picture

```
sensors, battery, clock, sound …         Senses.kt: raw numbers, with a name
        ↓  any thread
native/senses                            24 channels of 4 numbers, smooth, never a jump            gSense
        ↓  once a picture
native/fractal        native/light       where the journey is now, what is felt → numbers          gFractal, gLight
        ↓                   ↓
native/engine                            all numbers into one block for the graphics chip          Globals
        ↓                                    (the 100 sliders change them on the way: native/settings)
shaders: thick rays → rays (shape of B, light of C) → surroundings → movement → the large picture
        ↓
the window                               and back: time of the chip → governor; mean colour → light; load → senses
```

**No part draws alone.** B gives a distance (`mapFractal`: how far is the nearest surface?), C gives the light at a place (`shadeSurface`, `shadeBackground`), A follows the rays, D decides nothing about the picture. A test turns each of the 24 channels alone and checks that both the shape and the light answer (`native/engine/contract_tests.blood`). Channel 17, the loudness of the room, comes from part A and only when its owner turned it on. Fingers bend the rays and the colours (part A) and move the whole shape (B) and the light (C). The sliders reach into all of them, each through a door that does nothing while the slider is at home.

## How the fractals are invented (part B)

In short; all of it is in `11-FRACTAL.md`. There is no list of fractals. There is one machine (`shaders/fractal/fractal.glsl`), and the same in Blood for the processor (`native/fractal/machine.blood`).

- **The machine** repeats levels. Each level folds space and makes it larger: box fold, one mirror, one special operation (square, bulb, endless mirrored rooms, waves, a fold in a pipe, one more mirror), sphere fold, then turn, scale and shift. Two kinds of levels take turns. For every operation there are numbers at which it does nothing, so any fractal can slide into any other without a cut. It stops as soon as what is left is smaller than a pixel.
- **The dreamer** (`dream.blood`) makes up the numbers from a random stream. The same seed gives the same journey. Two fractals in a row never use the same way of growing.
- **The judge** (`judge.blood`) looks at each dreamt fractal through a very small picture before anybody sees it: does it fill the picture, does it have forms and fine detail, is it grain or mud, can its distances be believed, do rays get lost?
- **The planner** (`plan.blood`) also walks the whole way to the next fractal and keeps it only if every part of the way is worth seeing: each way is looked at in 33 moments, and at the end once more every 3 seconds, exactly as it will be shown. It works a few rays with each picture, two fractals ahead. Ways that rush, or where rays get stuck, are dropped. If nothing good is found for long, it takes a way with weaker moments, or a new way to a fractal from long ago, rather than the same way back.
- **The morph** (`morph.blood`) goes through the sizes like a wave: only one level changes at a time, so the picture is a whole fractal at every moment. One way takes about 200 seconds, longer where much changes. The pace is measured, so the change looks equally fast everywhere.
- **What the phone feels** (`feel.blood`) changes a few of the numbers of the machine, each channel in its own way. Beside it runs a slow inner life, so the picture never stands still.

## Build, look, test

Linux, about 4 GB of memory. The tools are pinned and are downloaded once into the temporary folder.

```
. scripts/env.sh                          # the tools
blood test native/engine native/core --release   # part A, and the contract with the real parts
tests/fractal/run.sh                      # part B   (also needs glslangValidator)
tests/light/run.sh                        # part C   (also needs glslangValidator and spirv-opt)
tests/senses/run.sh                       # part D
blood test native/settings --release      # part E
blood run build.main -- desk              # build/desk: the same picture on a computer, into a PNG
build/desk --out a.png --seed 7 --time 200 --feel light=40000 --feel gravity=5.5,7.5,3
build/desk --out a.png --slide colour.brightness=1.5     # with sliders; --drag 90: the auto-drag after 90 seconds
blood run build.main -- phone             # build/atelier-<version>-a.apk, signed and checked
python3 tests/phone.py on|try|feel|live|off    # Android 16 on a virtual phone
python3 tests/settings/try.py             # the sliders and the auto-drag on it
```

For a new version: `version.txt` **and** `native/core/core.blood`, documents, tests, APK, virtual phone, pictures into `images/`.

Rules of Philipi for everyone who works here: documents always up to date and inside the APK; the version rises with each APK and the old one goes; always run what was built and read its log; look at every picture without mercy; report to him in a short list without technical words.

## Where it stands: version 1.2.0

| | |
|---|---|
| Parts | all are in, nothing is a stand-in any more. New in 1.0.0: touch, and the three senses that need a permission. New in 1.1.0: 100 sliders and the auto-drag; switched off, a sense ends at once and steps are not counted at all. New in 1.2.0: much cheaper on the graphics chip of a real phone, so it can calculate about twice as many points at 60 pictures a second; the sensors nobody needs are no longer listened to |
| Branches | 1.2.0 is on `main`, and the same on `atelier/engine`: all parts, the sliders of part E (`atelier/settings`) and part D's new document among them |
| Checked | the tests of all parts, the graphics driver's own checks, and the APK on a virtual phone with Android 16. Numbers in `10-ENGINE.md` |
| **Not known** | whether Philipi's phone now holds 60. With 1.1.0 it reached 47.7 pictures a second at 128 x 277 calculated points. Why, and what was changed: `10-ENGINE.md`, "The first real phone". No computer here has such a chip, so only a new "Copy report" from his phone can say it |

Philipi's decisions of 2026-12-29: the merge into `main` as 1.0.0, the location (for the height; his phone has no air pressure sensor), the step counter and the microphone: all yes, "super safe". See "Privacy and safety" above.
