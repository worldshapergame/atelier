# Atelier — fractal live wallpaper: design and shared contract

## What Philipi asked (2026-12-29, his words, shortened)

"add a fractal mode that makes my background a never ending smooth morphing between never
ending radically different types of fractals (not hardcoded), so that it interpolates
between fractals it never endingly generates, it uses iridescent chromic light splitting
caustics etc so its color neutral yet very colorful (color neutral as in it doesnt have a
bias towards any particular color), the fractal itself should always have as many
iterations as to its smallest detail never be bigger than a pixel and yet it runs extremely
fast, use the code from Kontinuum and specter to make it super fast and cool looking,
anything can alter the fractal and its colors, every alteration comes visually through
color AND fractal shape, an alteration could be phone giroscopic function, direction to
north south west east etc, height, make it so that literally every single information the
phone gives has some type of feedback into how the fractal looks in shape and color"

## Product

- Atelier is an Android live wallpaper app, phone first (Philipi's Xiaomi 2510ERA8BG,
  Android 16, SM7635, Adreno 810, 1280x2772, 120 Hz, Vulkan 1.3). It also has a full-screen
  preview/test activity so it can be run and checked as a normal app.
- Two wallpaper modes:
  1. **Dream**: the original idea: a slow moving blended picture in the style of very early
     AI art, made to raise pareidolia. Keep it simple and cheap.
  2. **Fractal** (new, the main work here): a live, never-ending smooth morph through
     fractals that the app generates itself, lit by spectral light with dispersion,
     iridescence and caustics, colour neutral over time yet vivid, driven by every sensor
     and state the phone gives.
- The app is a live wallpaper: it keeps moving on the home screen and behind apps, draws on
  the wallpaper surface, uses as little battery as it can while staying smooth at 120 Hz.

## Hard rules from Philipi (all chats)

- C++17 for all native code. No per-frame heap allocation, no locks in the frame path.
- Before building anything non-trivial read the skills (voxel-*, procedural-gen,
  brainstorming, writing-plans, verification-before-completion) and the account
  instructions: update docs constantly, embed all docs in the APK, bump version, delete the
  old APK, screenshots in `images/` newest first named for what they check, painstaking
  visual analysis of your own screenshots, always actually run/emulate what you built and
  read logs and errors.
- Report to Philipi in a short non-technical list. No jargon.
- Root folder of the delivered package holds what he touches; the only thing he installs
  is the APK.

## Code to learn from

- `worldshapergame/kontinuum` (public): Android + Vulkan plumbing, JNI, shader loading,
  tests on a virtual phone with SwiftShader/Lavapipe, APK build and docs embedding,
  measuring frame time on a virtual phone. Reuse the proven patterns, do not copy the game.
- `worldshapergame/specter` (public, Rust): spectral rendering ideas: wavelength sampling,
  dispersion, caustics, iridescence. Port the maths to C++/GLSL; do not bring Rust in.

## How the four parts fit (nobody edits another part's files)

| Part | Branch | Owns | Doc |
|---|---|---|---|
| A Engine | `atelier/engine` | `android/`, `native/engine/`, `native/core/atelier_api.h`, `shaders/engine/`, build scripts, APK | `docs/10-ENGINE.md` |
| B Fractal | `atelier/fractal` | `native/fractal/`, `shaders/fractal/`, `tests/fractal/` | `docs/11-FRACTAL.md` |
| C Light | `atelier/light` | `native/light/`, `shaders/light/`, `tests/light/` | `docs/12-LIGHT.md` |
| D Senses | `atelier/senses` | `native/senses/`, `android/.../Senses.kt` (one Kotlin file), `tests/senses/` | `docs/13-SENSES.md` |
| E Settings (since 1.1.0) | `atelier/settings` | `native/settings/`, `shaders/settings/`, `tests/settings/`, `android/.../Sliders.kt`, and the files `tuned.blood`, `sliders.blood`, `page.blood`, `tour.blood` in the folders of the others | `docs/14-SETTINGS.md` |

- Base everything on `main` of `worldshapergame/atelier`. Push your branch to GitHub.
  Never push to `main`, never merge other branches. After the four parts are done, the
  engine chat merges B, C and D into `main`, builds the APK and tests the whole app.

## Render pipeline (A owns, everyone depends on)

- Native C++17, Vulkan 1.3, renders the wallpaper into an offscreen image at an internal
  scale, then blits and upscales it to the ANativeWindow (wallpaper surface or activity
  surface). One frame in flight per stage, no allocations after start.
- A governor in A scales the internal resolution and the step budget to hold 120 Hz and
  keeps the phone cool; it never stops the motion.
- One fragment shader is assembled at build/start by concatenating text chunks IN THIS
  ORDER: A preamble and main, then B's fractal chunk, then C's light chunk. B and C write
  GLSL as C++ raw string constants in their own module (`shaders/fractal/fractal.glsl` and
  `shaders/light/light.glsl` kept as real files and embedded by the build, single source).

### Shared GLSL globals (declared by A in the preamble, read by B and C)

```glsl
layout(set = 0, binding = 0) uniform Globals {
  vec4 gRes;      // xy = internal render size in pixels, z = pixel angle (radians per pixel at distance 1), w = time in seconds (never wraps)
  vec4 gMeta;     // x = frame index, y = max march steps this frame, z = internal scale (0..1), w = mode (0 dream, 1 fractal)
  vec4 gSense[24];// fixed sense channels 0..23, see below; 18..23 are filled too (part D, docs/13-SENSES.md)
  vec4 gFractal[48]; // 192 floats, B's own layout, B fills it on the CPU each frame
  vec4 gLight[40];   // 160 floats, C's own layout, C fills it on the CPU each frame
};
layout(set = 0, binding = 1) uniform sampler2D gPrev; // previous frame as displayed (sRGB), for temporal work and colour neutrality
```

### Functions each chunk provides

```glsl
// B (fractal chunk), all in world space where the camera is at the origin of the ray:
float mapFractal(vec3 p, float foot); // signed/unsigned distance estimate; foot = world size of one pixel at p (t * gRes.z). B must stop iterating once remaining detail is below foot (detail never bigger than a pixel) and never return a value smaller than ~0.25*foot that would stall the march.
// (optional helpers inside B)

// C (light chunk):
vec3 shadeSurface(vec3 p, vec3 n, vec3 rd, float foot); // radiance leaving the fractal surface toward the camera, linear RGB, may exceed 1
vec3 shadeBackground(vec3 rd);                           // radiance for rays that hit nothing, linear RGB
```

### A's main (in the preamble)

Ray from the camera, march with `mapFractal(p, t * gRes.z)` up to `gMeta.y` steps, surface
normal from the gradient of `mapFractal`, then `shadeSurface` on a hit and
`shadeBackground` on a miss. Fixed tonemap (filmic, no colour tint) then sRGB, write to the
offscreen image; blit and upscale to the window. Dream mode (gMeta.w = 0) is drawn by A
with its own cheap shader and ignores B and C chunks.

### Sense channels (D fills, B and C read; A copies gSense into the buffer)

Each channel is 4 floats, normalised to about [-1, 1] or [0, 1], smoothed and rate limited
by D so they never jump or spin the picture wildly. Fixed indices:

| i | gSense[i] |
|---|---|
| 0 | gyroscope (rad/s, scaled) xyz, w = magnitude |
| 1 | accelerometer xyz, w = magnitude |
| 2 | gravity vector xyz, w = magnitude |
| 3 | linear acceleration xyz, w = magnitude |
| 4 | magnetometer xyz, w = magnitude |
| 5 | rotation vector quaternion xyz,w |
| 6 | compass: x, z = direction to north on screen plane, y = heading 0..1 (N=0, E=.25, S=.5, W=.75), w = 1 when north is reliable |
| 7 | altitude: x = metres scaled (0..1 over -100..9000), w = 1 when known |
| 8 | pressure hPa scaled 0..1, w = 1 when known |
| 9 | light sensor lux (log scaled) x, w = 1 when known |
| 10 | proximity x (1 = covered), w = 1 when known |
| 11 | steps: x = steps since boot scaled, y = step rate (both 0 while the switch for the steps is off), z = motion activity 0..1, w = 1 when known |
| 12 | battery: x = level 0..1, y = temperature 0..1 (20..50 C), z = charging (0, .5, 1), w = plug type 0..1 |
| 13 | time: x = second of minute, y = minute of hour, z = hour of day, w = day of year / 365 |
| 14 | device: x = screen rotation 0..1 (0,90,180,270), y = device upright-ness 0..1, z = screen on 0/1, w = 1 when interactive |
| 15 | audio/media volume 0..1 and ringer mode, w = 1 when known |
| 16 | system: x = CPU load 0..1 (own process frame time / budget), y = device temperature from battery/thermal, z = memory pressure 0..1, w = 1 |
| 17 | microphone: always zero (it would need a permission) |
| 18 | clock without wraps: x = sine of the second circle, y = sine of the minute circle, z = daylight (-1 midnight, 1 noon), w = 1 when known |
| 19 | power: x = (volts - 3) / 1.5, y = current (+ in, - out), z = power saver, w = 1 when known |
| 20 | uptime: x = time since boot (1 - exp(-s / week)), y = share of it awake, z = 0, w = 1 when known |
| 21 | room: x = screen brightness, y = dark theme, z = headphones, w = 1 when known |
| 22 | empty since 1.2.0, all zero (until then: up to 16 sensors nobody named, blended). The place stays |
| 23 | connection: x = kind (0 none, .33 mobile, .67 Wi-Fi, 1 other), y = speed (log), z = free storage, w = 1 when known |

Channels 18 to 23 were spare in the first design. Part D filled them; the exact scales, delays and limits of all 24 are in
docs/13-SENSES.md. When a channel fades in or out, w runs from 0 to 1 within 1.2 s, so a shader may simply multiply by it.
In 5, 12 and 13 all four numbers are values; in 0 to 4 and 14 w is a value as well.

- A does not interpret channels beyond copying them. D produces them, documents every one
  and its source sensor, and must degrade gracefully when a sensor is missing.
- B must make EVERY channel with a non-zero `w` change the fractal shape (and only through
  the fractal); C must make every channel with a non-zero `w` change colour. B also adds
  its own slow internal evolution clock so the morph never stops when the phone is still.

## CPU-side contract between modules

- All native modules are plain C++17 in namespace `atelier`, compiled into one shared
  library by A's CMake. A's CMake adds `native/fractal/*.cpp`, `native/light/*.cpp`,
  `native/senses/*.cpp` when those directories exist, and links built-in placeholders when
  they do not, so A can build and test alone.
- B exports (header `native/fractal/fractal.h`):
  ```cpp
  namespace atelier {
  struct FractalInputs { double time; float sense[24][4]; float pixelAngle; uint32_t seed; };
  void fractal_reset(uint32_t seed);                 // new random sequence from seed
  void fractal_update(const FractalInputs& in);      // advance morph by in.time; no allocation
  void fractal_fill(float out[48][4]);               // fill gFractal for this frame
  const char* fractal_glsl();                        // the B shader chunk
  // test helpers: current fractal name/family, morph state, deterministic seed
  }
  ```
- C exports (header `native/light/light.h`):
  ```cpp
  namespace atelier {
  struct LightInputs { double time; float sense[24][4]; float renderScale; };
  void light_reset(uint32_t seed);
  void light_update(const LightInputs& in);          // no allocation
  void light_fill(float out[40][4]);                 // fill gLight for this frame
  const char* light_glsl();                          // the C shader chunk
  }
  ```
- D exports (header `native/senses/senses.h`):
  ```cpp
  namespace atelier {
  void senses_push(const char* name, const float* values, int count, double timestampSeconds); // called from Kotlin/JNI, any thread
  void senses_update(double time);                   // call once per frame on the render thread
  void senses_fill(float out[24][4]);                // fill gSense for this frame
  void senses_reset();
  }
  ```
  Kotlin side: `android/app/src/main/java/com/brainiac/atelier/Senses.kt` registers every
  sensor the phone has and pushes readings through the JNI function `senses_push_native`.
  D owns that one Kotlin file and the JNI glue for it; A leaves a call `Senses.start(ctx)`
  and `Senses.stop()` in the service/activity.
- Each module's CPU code must build and pass its own unit tests on a normal Linux machine
  with g++ (no Android needed). Each module keeps its tests in `tests/<part>/` with a
  `run.sh` that builds and runs them.

## Quality bars (all four)

- B: "not hardcoded" means the fractal generator produces families and parameters from a
  seeded random source, keeps a plan of future fractals, and morphs continuously from one
  to the next with no visible reset, no snap, no seam; consecutive fractals must be
  radically different (different family or structure, measured), and the space of
  fractals must be large (at least millions of distinct shapes). Morph speed is mellow
  (minutes per fractal), never stops. The picture must stay rich and fractal at every
  moment of the morph: no moment where it collapses to a blob, a blank or noise. Prove all
  of this with rendered frame sequences and numbers.
- C: colour is neutral over time (running average of the output over many frames has
  R≈G≈B, and each of many fractal epochs averages neutral) yet the picture is highly
  colourful at each moment (high chroma present). Light must show spectral splitting:
  rainbow fringes on edges/refraction, iridescent thin-film or interference colour, and
  caustics that concentrate light on the fractal. No constant tint, no flat plastic look.
- A: hold 120 Hz on the real phone shape (1280x2772 at 120 Hz = 1/120 s per frame budget),
  smooth, no hitches, no memory growth over an hour, survives wallpaper start/stop, screen
  off/on, rotation not needed (wallpaper is portrait plus landscape crop), and the preview
  activity works. Reads of phone frame timing go into the app report like Kontinuum's
  (a "Copy report" button with measured fps, frame times, steps, scale, version).
- D: every listed channel implemented where the phone offers it, robust to missing
  sensors, smoothed, documented.

## Delivery

- Each chat pushes its branch with working, tested code and its docs, then reports in a
  short non-technical list what it built, what it measured, and anything it needs.
- The engine chat merges the four parts into `main` at the end, builds and signs
  `atelier-1.0.0.apk` (package `com.brainiac.atelier`) with ALL docs in `assets/docs/`,
  uploads it to gofile.io as a guest, gives size and md5, removes the old file, and
  reports. Philipi installs it on his Xiaomi and sets it as live wallpaper.

## Amendment 2026-12-29 11:57 (overrides "C++17" above)
Philipi: "make it in rust with blood".
- All native code is Rust, not C++. Cargo workspace with four crates: native/engine (atelier-engine),
  native/fractal (atelier-fractal), native/light (atelier-light), native/senses (atelier-senses).
  Same function names, same file ownership, same GLSL chunk contract, tests with `cargo test` on Linux.
  Android native library built with cargo + Android NDK. Kotlin shell stays thin.
- Blood: a visible living element: deep red, wet, organic surfaces and veins flowing through the light,
  blood-red transmission in thin parts, red cells in the light, organic vein/vessel shapes in the fractal
  morph plan, and a pulse driven by the phone's own life signs (motion, heat, battery, day rhythm).
  The long-run neutral balance R≈G≈B still holds; blood comes and goes, never a constant red tint.
  Split: A the grade and main, B the shape, C the light and colour, D the pulse.

## Amendment 2026-12-29 12:00 (overrides the blood part of the 11:57 amendment)
Philipi: "blood is a programming thing". All blood art ideas are CANCELLED (no red theme, no veins,
no blood cells, no pulse). The look returns to the original design only: neutral balanced spectral
colour, iridescent splitting, caustics. Rust order stands. Waiting for Philipi to say what blood
means as a programming thing.

## Amendment 2026-12-29 12:01 (overrides all language lines above)
Philipi: "everything in blood". All native code is written in the Blood programming language
(blood-lang.org, github.com/anomalyco/blood), not C++, not Rust.
- Read the Blood skill and docs in the repo (skills/blood, docs/targets.md, docs/guide, pkg/README.md)
  and install the blood toolchain. Useful facts: target android-arm64; pkg/ui has an Android host with
  a Vulkan 1.1 renderer and C23 host shells; extern service = FFI to C; @export exports to C/JNI;
  pkg/shader is WGSL that also runs on the CPU; pkg/gpu, pkg/noise, pkg/color exist.
- Everything that can be written in Blood is written in Blood: the renderer/Vulkan frame loop and
  governor, the fractal generator and its GLSL chunk text, the light/colour maths, the senses
  mapping. Blood is early pre-alpha, so small C or Kotlin glue is allowed ONLY where Blood cannot
  reach Android APIs: the WallpaperService subclass and JNI entry are Kotlin (Senses.kt stays D's),
  and any C shim needed to bridge them (Blood @export functions called from Kotlin via JNI, and one
  C file for the ANativeWindow from the wallpaper service if needed). Keep that glue as small as
  possible and list it in docs/10-ENGINE.md.
- Each part keeps its crate/module boundary as a Blood package: native/engine, native/fractal,
  native/light, native/senses with the same function names and the same GLSL gGlobals contract.
  Tests run with `blood test` on Linux; frame pictures and virtual phone checks stay as planned.
- Shaders: GLSL chunks stay as the contract text; compile to SPIR-V with glslangValidator (or use
  Blood's shader package if it fits better; say which and why in docs).
- No blood art theme (cancelled). Look stays as the original design: neutral balanced spectral
  colour, iridescent splitting, caustics.

## Amendment 2026-12-29 22:15: version 1.0.0, permissions and touch
Philipi says yes to: the merge into `main` as 1.0.0; the location, the step counter and the microphone. His words: "make sure it's
super safe so i cant get hacked and these things accessed through that". And: both the shape and its colours react to touch, to its
place, movement, speed and acceleration, and settle softly when the finger lifts. How it is made: `14-TOUCH-AND-PERMISSIONS.md`.
This changes the line about channel 17 above: the microphone gives the loudness of the room, if its owner turned it on.

## Amendment 2026-12-29: version 1.1.0, 100 sliders and the auto-drag (part E)
Philipi's order, shortened: a Settings screen with **exactly 100 sliders** in clear groups. Every slider is real and makes a visible change
in the picture or in how the app behaves; none is fake, no two do the same. Each has a clear name, its default and a short line about what
it changes. Safe defaults, one button that resets all. They are kept over a restart, and the live wallpaper uses them too, at once. And an
**auto-drag**: when it is on, the app itself drags the sliders for ever, in random patterns, at random speeds that melt into each other, small
patterns joining into larger ones, endless and never the same, without a jump or a seam. The picture follows smoothly, colours, shapes and speed
all flow together, and it stays cheap. When it is off, every slider keeps its place and can be dragged by hand. Still no internet, nothing leaves
the phone. How it is made, and what each slider does: `14-SETTINGS.md`.

The contract grew by two doors and one block of numbers, all three neutral while the sliders are at home:

- `fractal_tune` (`native/fractal/tuned.blood`) and `light_tune` (`native/light/tuned.blood`): what the sliders want from the shape and the light. Without a call nothing changes.
- `vec4 engTune[10]` at the end of the engine's own block (`preamble.glsl`): the mirrors, the swirl and the group Colour.
- What part B calls `mapFractal` is renamed by the build to `mapWhole`; `mapFractal` is now the thin layer of `shaders/settings/view.glsl` around it. In the same way part C's `shadeSurface` and `shadeBackground` get the layer of `mirror.glsl`. Nothing changes for B and C: they write and call these names as before.

## Privacy and safety

| Sense | What is read | Why it is safe |
|---|---|---|
| Height (location) | one number: metres above the sea | where the phone is, is never looked at |
| Steps (physical activity) | how many steps the phone has counted | one number. Switched off, nobody counts, not even Atelier itself from the movement |
| Loudness (microphone) | one number, ten times a second: how loud it is | the sound itself is overwritten after a tenth of a second and never recorded |

- **Nothing is sent.** The app has no permission for the internet, so Android refuses it any connection. No analytics, no crash reports, no accounts. The build stops if anybody adds it.
- **Nothing is kept.** None of these numbers is written to the phone, and "Copy report" leaves them out.
- **Off until its owner turns it on** in the app, one by one; only then Android asks. Refused: that sense stays quiet, all else goes on. Turned off: the listening ends at once, and what was heard last is dropped.
- **Only while the picture can be seen,** never in the background. While the loudness is on, Android shows its green dot.

---

# Added by A (engine): conventions, so that the four parts fit without asking

The whole project at a glance is in `00-PROJECT.md`. All documents from the table above are there.

Everything above is Philipi's design. Only the list of the sense channels was completed, with what part D built. This part only says what A decides. The language is Blood, pinned to **v0.0.26** (`workspace.blood` on `atelier/engine`).

## The functions of the contract in Blood

Held by a test with the real parts: `native/engine/contract_tests.blood`. It also checks that each of the 24 channels changes both the shape and the light, and that a picture takes no memory.

Blood has no global variables. So what a part remembers between two pictures is a value that the engine keeps and hands back: `FractalState`, `LightState`. The readings of the phone come from other threads, so part D gives a handle (`u64`) that is safe from any thread.

```blood
// B: folder native/fractal, Package { name: "fractal" }, namespace fractal
pub struct FractalInputs { pub time: f64, pub sense: [f32; 96], pub pixel_angle: f32, pub seed: u32 }   // sense: channel i is at 4 * i .. 4 * i + 3
pub struct FractalState { .. }                                                                          // B's own
pub fn fractal_reset(seed: u32) -> FractalState
pub fn fractal_update(mut s: FractalState, inputs: FractalInputs)
pub fn fractal_fill(s: FractalState, mut out: [f32])        // 192 numbers

// C: folder native/light, Package { name: "light" }, namespace light
pub struct LightInputs { pub time: f64, pub sense: [f32; 96], pub render_scale: f32 }
pub struct LightState { .. }
pub fn light_reset(seed: u32) -> LightState
pub fn light_update(mut s: LightState, inputs: LightInputs)
pub fn light_fill(s: LightState, mut out: [f32])            // 160 numbers
pub fn light_observe(mut s: LightState, mean: [f32; 3], dt: f32)    // about ten times a second: the mean colour of the picture as it was drawn

// D: folder native/senses, Package { name: "senses" }, namespace senses
pub fn senses_open() -> u64                                                               // Senses.kt calls it (over JNI) and gives the number to the engine
pub fn senses_push(h: u64, name: str, values: [f32], timestamp_seconds: f64) -> bool      // any thread
pub fn senses_update(h: u64, time: f64)                                                   // the thread of the pictures
pub fn senses_fill(h: u64, mut out: [f32])                                                // 96 numbers
pub fn senses_close(h: u64)
```

**The four entries between the phone and the library.** `Senses.kt` calls them, and they carry every reading of the phone into `gSense`. They stand in `native/senses/jni.blood` in the namespace `app.senses`; the engine's own stand in `app.engine`. The library is built with `blood build app`, which takes the exports of all packages in `app` and below. Built as `engine` they would be missing without a word, so the build tool compares every `external fun` in Kotlin with the finished library.

| Kotlin | In the library | What it does |
|---|---|---|
| `senses_open_native(): Long` | `Java_com_brainiac_atelier_Senses_senses_1open_1native` | opens the senses, gives the handle for the engine |
| `senses_inbox_native(senses): Long` | `..._senses_1inbox_1native` | the number of the side that takes readings, for the thread of the sensors |
| `senses_push_native(inbox, key, count, a..e, timestamp): Boolean` | `..._senses_1push_1native` | one reading |
| `senses_rate_native(inbox): Int` | `..._senses_1rate_1native` | how many readings a second are worth having now: 50, or 12 when the phone lies still |

- No `needs` and no `fails` on these functions, and no memory taken from the heap in `update` and `fill` (test it with `std.perf.heap_allocs()`).
- **Shader text:** `shaders/fractal/fractal.glsl` and `shaders/light/light.glsl` are the only source. A's build reads these two files, so `fractal_glsl()` and `light_glsl()` are not needed.
- **`workspace.blood`** at the root belongs to A. For your own tests, give your branch a `workspace.blood` with only your folder in it. A puts them together at the end.
- **D and Kotlin:** `object Senses { fun start(ctx: Context): Long; fun stop() }`. `start` returns the handle. The library is `System.loadLibrary("atelier")`; D's JNI functions are Blood `@export`s in `native/senses`, no C and no other package needed.

## Conventions of A's main

- **Camera:** at the origin, looks along **+z**, **+x** is right, **+y** is up. `rd = normalize(vec3(x * gRes.z, y * gRes.z, 1))` with x, y in pixels from the middle of the picture. The long side of the screen covers 1.2 at distance 1 (62 degrees), so upright the short side covers 0.55 (31 degrees).
- **March:** from t = 0, steps by exactly what `mapFractal` returns, a hit is `d < 0.5 * foot`, a miss is `t > 40`. All movement of the "camera" (flying, turning, zooming) is done by B inside `mapFractal`.
- **`foot`** may be larger than one pixel: A first walks with thick rays (8 x 8 pixels) to skip empty space, with the same `mapFractal`. So `mapFractal` must work for any `foot`, and with a larger one it should be cheaper, never further away.
- **`gPrev`:** `texture(gPrev, uv)` gives the numbers as they were displayed (sRGB encoded, 0..1), uv (0,0) is the top left. It can be larger than the internal picture. A smooths over time by itself: B and C need no filter of their own.
- **Shader language:** `#version 460`, Vulkan 1.1, fragment. Names that A uses at the top level start with `eng`, so please use `frac...` and `light...` for your own helpers.

## Amendment 2026-12-30: version 1.2.0, the first real phone
Philipi's own phone (Adreno 810, 60 Hz) reached 47.7 pictures a second with 1.1.0, at the smallest calculated size. His order: hold 60 at a clearly sharper size,
find the real cause, leave the sliders and the auto-drag as they are, and listen to nothing that is not needed. The cause, the numbers before and after, and what
only his phone can answer: `10-ENGINE.md`, "The first real phone". Which sensors are listened to, and which never: `13-SENSES.md`.

The contract stays as it is. Two things moved inside part A: `mapFractal` and `shadeSurface` are now called by two shaders, one after the other (rays, light), and the
group Colour is looked up in a table that part E's own function fills. Part A changed `Senses.kt` and `13-SENSES.md` of part D for this order: channel 22 is empty now.
