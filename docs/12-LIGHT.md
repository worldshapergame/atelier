# 12 · Light and colour

White light, taken apart. Every lamp is white; no colour is painted on anywhere. What you see is that white split by
refraction, by a film thinner than light's waves, by crystal layers, and by caustics that fold each wavelength at its own
place.

| Where | What |
|---|---|
| `shaders/light/light.glsl` | `shadeSurface` and `shadeBackground`: the light of one pixel |
| `native/light/light.blood` | the state: slow clocks, what is felt, the balance; fills `gLight` |
| `native/light/shade.blood` | the same light as the shader, on the CPU, for the balance and the tests |
| `native/light/spectral.blood`, `optics.blood` | wavelengths and exact optics, ported from Specter (MIT) |
| `tests/light/` | 17 tests, and a program that draws frames on a computer and measures their colours |

## What is Blood, and what is not

- **Blood 0.0.26**, pinned as in the rest of the app (sha256 of the Linux download
  `48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6`).
- **In Blood:** the whole state, the senses, the balance, the optics, the mirror of the shader, all tests, and the program that
  draws frames: also its Vulkan and its PNG writer.
- **In GLSL:** `light.glsl`, as the contract says, and small GLSL files for the tests.
- **C, C++, Rust: none.** No glue was needed. `run.sh` is 35 lines of shell that call `glslangValidator`, `spirv-opt` and `blood`.

What Blood blocked, and the way round it inside Blood:

| Blocked | Way round |
|---|---|
| No variable outlives a call, so `light_reset(seed)` cannot keep anything | It answers a `LightState`; the caller keeps it and hands it back (part A's contract) |
| Vulkan's functions are only known when the program runs | `dlopen` and `dlsym` declared in Blood, and Blood's `@indirect` calls through the address |
| Functions that touch memory outside Blood need `std.Unsafe`, which only `main` and tests may grant | Only the test programs have it. `native/light` has `caps: []`: it can touch nothing |
| A named constant cannot be the length of an array | The number is written out (`[f32; 80]`) |

## What the engine does with it

```
let s = light.light_reset(seed)                        // once. The caller keeps the state
light.light_update(mut s, LightInputs { time, sense, render_scale })   // each frame
light.light_fill(s, mut out)                           // 160 numbers for gLight
light.light_observe(mut s, mean, dt)                   // optional, and what makes the balance exact
```

- `update`, `fill` and `observe` allocate nothing and have no `needs` and no `fails`.
- `shadeSurface(p, n, rd, foot)` looks at the fractal four times more, with thick and therefore cheap rays. It uses
  `dFdx` of `n`, so it must be called in a fragment shader.
- When `render_scale` falls below 0.2, the look for the soft shadow fades out; at 0.12 it is gone.

**`light_observe` is connected** (part A, version 0.3.0): 64 points of the picture as shown, about ten times a second, two pictures
late. It wants their mean red, green and blue (sRGB numbers, 0 to 1) and the seconds since the last time. Nothing breaks
without it, but the balance is much steadier with it (numbers below).

**`gLight[35].w`, how much is noise.** The light gives 1, and the engine makes it smaller where many small pictures make up what is
seen: `(I/S)²`, and up to 1 again on slow phones (`LIGHT_SPARKLE` in `picture.blood`). The shader takes its **root**, so `I/S`.
Why not all of it: that is right by the book, but it made coloured sand of rough ground. Nothing to change in the engine; the
macro `gFine` is not used. Measured in finished pictures (seed 31, 36 small ones each; seed 13, 14 each), in steps of 255:

| | 1, all soft | **root: `I/S`** | `(I/S)²` |
|---|---|---|---|
| sand on rough ground (detail of one pixel) | 3.7 | **4.8** | 6.6 |
| relief of rock (detail of 4 to 16 pixels) | 9.5 | **10.6** | 11.4 |

## How one pixel gets its light

0. **The place.** The patterns of film and caustics have the same size on the screen however near the fractal is, for one flies
   into it without end. Nearness only shifts them, by the same for each doubling, so relief of every size bends them.
1. **The form.** Three thick looks round the place, and the place itself (distance nought), give the way the *broad* form
   faces and how open it is. Colour follows the broad form, brightness the fine one. If both followed the finest detail, a
   thousand small colours would lie side by side, and that is grey.
2. **The film.** One layer of index 2.36, 520 to 1300 nm of path, exact for both ways light can swing (Specter's `coated`).
   It is thicker below, in hollows and in slow swells. What it does not let through, it mirrors.
3. **The lamps.** Five white rings and spots. Each of eight wavelengths (417.5 to 660 nm) goes into the matter its own way
   and comes back from a far facet. All ways of a pixel lie in one plane, so eight wavelengths cost little more than one.
   Where wavelengths lie further apart than a lamp is wide, the lamp widens to join them: a rainbow, never eight lines.
4. **The caustics.** The first lamp shines through a sheet of clear matter with four gentle waves, bent by the fractal's own
   surface. How densely light arrives is `1 / |det(1 − depth · curvature)|`, exact for the sheet, for each wavelength at its
   own depth. That is where the bright lines with coloured edges come from.
5. **The body.** Light that gets in comes back in the narrow colours of crystal layers that turn with the angle (as in opal).
6. **To the screen.** Eight wavelengths to red, green and blue; pale colours made fuller, full ones left alone; what no screen
   can show is drawn in at the same brightness.

The background is a dark mist with the lamps' rainbows and the same caustics as fine filaments.

**Against noise:** where a normal turns inside a pixel, mirrors get wider and dimmer, and the normal goes over into that of
the broad form. Part A puts the shown picture together from many small ones, so the engine says how much of that turning is noise
(`gLight[35].w`, above). *Tried and dropped:* four neighbours sharing their looks. Two looks cheaper, but the forms showed steps.

## Neutral over time, vivid at every moment

- Only white lamps, so nothing leans to one side by itself.
- **48 places a frame** are followed on the CPU, spread over all ways a surface can face. If they hold more of one colour, that
  colour is held back a little, over about 5 seconds. All places of a picture get the same, so it is no filter and no grey.
- Shorter wavelengths fold more often in caustics. Each gets the share that brings its mean back to that of the others.
- `light_observe` closes the circle with the real picture, over about half a minute.
- **How bright it is around the phone is the engine's matter** (`engMood`, since 0.4.0). The light itself stays as bright in the dark as in
  a room, and gives a little less in the sun, because the engine's tones lift what is bright most. When both answered, up to
  9.2 % of a picture in the sun reached the top; now it is 2.5 % for the same one.

Measured on drawn frames, with part B's final generator (ffc0d61). "Apart" is the largest of the three means less the smallest, as a
share of their mean. Chroma is CIE Lab: 0 is grey, 20 plainly coloured. Four journeys of 32 minutes, 640 frames each, with
`light_observe` as in the app:

| Seed | 7 | 58 | 201 | 500 |
|---|---|---|---|---|
| mean R G B (of 100) | 30.6 30.6 30.6 | 27.5 27.6 27.6 | 31.9 32.0 31.9 | 26.4 26.3 26.4 |
| **32 minutes, apart** (without `light_observe`) | **0.0 %** (4.3 %) | **0.2 %** (1.3 %) | **0.2 %** (5.4 %) | **0.2 %** (3.8 %) |
| any 10 minutes, worst (mean) | 2.1 % (1.0 %) | 2.4 % (1.1 %) | 2.2 % (1.0 %) | 2.6 % (1.2 %) |
| any 5 minutes, worst (mean) | 4.2 % (2.1 %) | 5.7 % (2.5 %) | 5.8 % (2.2 %) | 4.9 % (2.0 %) |
| any single minute, worst (mean) | 22 % (10 %) | 28 % (12 %) | 28 % (10 %) | 33 % (11 %) |
| mean chroma, and of the palest frame | 36.2, 22.8 | 35.0, 19.7 | 37.6, 19.0 | 33.9, 18.6 |
| share of the picture above chroma 20 | 78 % | 79 % | 82 % | 76 % |
| pixels blown out | 0.0 % | 0.0 % | 0.0 % | 0.0 % |

Black between the forms counts as grey here. No cast: added up as light, the four lie 0.006 to 0.007 from white in u'v' (0.02 begins to
look like one). In Lab the ten pictures below lean by a +6, b +2; an even wheel of colours as strong as these leans by +4 to +6, +2 to +3.

Single minutes may lean: that is what makes them vivid.

**Finished pictures, judged one by one**, in the whole size of the phone (1280 x 2772 shown, 384 x 832 calculated), engine 74c741b (0.4.0),
shapes ffc0d61:

| | hues of 12 | strongest hue | grey or muddy | clipped | chroma of what is lit |
|---|---|---|---|---|---|
| ten moments of ten journeys, a lit room | 8 to 12 | 12 to 28 % | 0.3 to 3.9 % | at most 0.08 % | 33 to 44 |
| four in the sun, 100 000 lux | 10 to 12 | 15 to 22 % | 0.6 to 3.5 % | 0.1 to 2.5 % | 35 to 45 |
| two in the dark, 0.5 lux | 9, 11 | 17, 24 % | 17, 1.2 % | 0 | 26, 36 |

"Clipped": one colour within 1 of 255 of the top. No pixel is burnt to white. One of the two in the dark (seed 500, 68.5 s) is dull; the same
second in a room has 9 %. No bands: in four soft patches of 480 x 400 pixels there is one hard step.

**When the shape changes fast:** the two fastest of 33 minutes in four journeys (seed 58 at 147 s, seed 500 at 68 s) change 2.5 times
as much as usual. Drawn moving, at 120 pictures a second, they look like the same moment held still, only a little softer. From
one picture to the next the whole changes by at most 0.44 of 255, and no field flickers by more than 1.3, not even when the
phone is jolted, turned and carried into the sun at once.

The balance is of the numbers a screen is given. Added up as *light*, the same frames are 13 % apart (green a little
low), because red and blue have the brighter peaks. Both cannot be nought at once.

## What the senses do

All go through two soft steps (0.12 s for how the phone is held, 0.35 s for the rest), on top of part D's.

| Channel | What it moves |
|---|---|
| 0 gyroscope | the lamps lean with the turning; colours part further |
| 1, 2, 3 acceleration, gravity, movement | which way the film runs down, its swells and layers; caustics deepen and shift |
| 4 magnetic field | turns and shifts the caustics; layers |
| 5 turn | the lamps hold to the world; the inner facet tilts |
| 6 compass | the first lamp stands towards the north; the film |
| 7 height | film, how far colours part, filaments; the last ten minutes: layers; climbing: caustics |
| 8 air pressure | film, mist; its change: film |
| 9 light | bright: sharper lamps, a stronger first lamp. Dark: softer ones. (How bright the picture is: the engine) |
| 10 near | covered: darker all over, narrow lamps, and mirrors glow |
| 11 steps | caustics move on with each step; layers, swells |
| 12 battery | level: narrower, purer colours. Warmth: film. Charging and plug: the fifth lamp comes up |
| 13, 18 time | two lamps are the hands for seconds and minutes; the first is high at noon and low at night; the year: film |
| 14 device | rotation turns the lamps; upright: more light from all round; screen on: brighter, more mist; in use: brighter lamps |
| 15 sound | volume: key light and sharper caustics; ringer: light all round; music: caustics and a lamp |
| 16 system | load: softer caustics. Heat: wider lamps, colours part further, layers. Memory: mist |
| 19 power | voltage: layers; current: film; saver: calmer key light |
| 20 uptime | layers, and how much the caustics' waves wind |
| 21 room | brightness: purer colours; dark theme: less light all round; headphones: the facet |
| 22 other sensors | a lamp, the film, the caustics |
| 23 connection | kind and speed: a lamp and how far colours part; storage: film |

A test turns each of these numbers alone and looks for a change of colour. Another moves all of them to their other end in half
a second, as fast as part D lets them, and looks for a jump between two frames (there is none, also after 100 days).

## What it costs

- **Sums:** about 1700 for a pixel on the fractal (a third of them may be done with 16 bits, which phones do twice as fast),
  about 400 for one in the mist. And four thick looks at the fractal.
- **On this computer** (a software driver): the light with its looks is 20 to 26 % of the work for a picture, in part A's engine
  with part B's shapes.
- **On the phone: not measured.** By Kontinuum's figures for the Adreno 810 (1.0 to 3.6 billion sums in 8.33 ms), the sums
  of 384 x 832 pixels take between 0.8 and 2.7 ms. The looks come on top. Part A's report on the phone will tell.
- If it must be cheaper: `LIGHT_LAMPS` 5 to 4 saves about 190 sums a pixel.

## gLight

| | x | y | z | w |
|---|---|---|---|---|
| 0 | film: path (nm) | swell | downwards | in hollows |
| 1 | layers: path (nm) | swell | with the angle | where open |
| 2 | down x | y | z | strength of the key light |
| 3 | film's index | index under it | share of the fine normal in colour | in mirrors |
| 4, 5 | 1 / index of the eight wavelengths | | | |
| 6, 7 | caustic depth of the eight wavelengths | | | |
| 8–12 | a lamp: axis x | y | z | cosine of its ring |
| 13–17 | its width squared | what it mirrors | what goes through | – |
| 18 | caustics: first axis x | y | z | scale |
| 19 | second axis x | y | z | how much waves wind |
| 20–23 | the four waves: x, y, phase, height (one row each) | | | |
| 24–26 | their curvatures: xx, xy, yy | | | |
| 27 | key light x | y | z | how much the surface bends caustics |
| 28 | softness of caustics | depth in the mist | light from all round | darkness between filaments |
| 29 | balance red | green | blue | exposure |
| 30 | inner facet x | y | z | how much it mirrors |
| 31 | phases of the swells | | | |
| 32 | body: least | rest | purity of its colours | fullness of pale colours |
| 33 | mist: width of rings | their brightness | grey | where haze begins |
| 34 | mist: rainbow width | ring | haze | how far filaments part |
| 35 | near look | far look | shadow on | anti-sparkle (the engine scales it) |
| 36–39 | fair share of each wavelength: surfaces, then mist | | | |

## Try it

```
tests/light/run.sh                # 17 tests. Needs blood, clang, glslangValidator, spirv-opt and a Vulkan driver (lavapipe will do)
tests/light/run.sh check          # types, ownership, lint
tests/light/run.sh build
tests/light/run.sh frames still out.png 360 780 10 75 150 210        # pictures at those seconds, side by side
OBSERVE=1 tests/light/run.sh frames long 48 104 960 1.0              # colours over 16 minutes
```

`FRACTAL=path/fractal.glsl SHAPES=numbers.bin EVERY=2` draws with part B's fractal instead of the stand-ins.

What the tests hold: the film against Specter's exact optics · white stays white · nothing below nought · Snell's law ·
caustics make no light · same seed, same light · no allocation in a frame · nonsense from the phone does no harm · every sense
counts · no jumps · a red picture is brought back to grey · neutral and vivid over hours · the shader against its mirror in
Blood (1 %) · the same with 16-bit numbers · 300 drawn frames.

## Known, and what is left

- Not yet seen on the phone: the cost above, and how the 16-bit numbers behave on the Adreno.
- Closed since: the blocks of 8 x 8 pixels (part A), the moment that raced (part B), the test near its limit (part A). In the ten pictures
  above there is none of them.

## Pictures

In `images/`, newest first, made smaller for this page. `light-3` with engine 0.4.0, `light-2` with 0.3.0 and part B's shapes of 480015f.

| Picture | What it checks |
|---|---|
| ![](../images/light-3-the-fastest-moment.webp) | The fastest moment: three pictures within 0.6 seconds, moving, and the last one held still (seed 58, 147.5 s) |
| ![](../images/light-3-in-the-sun-before-and-after.webp) | In the sun, 100 000 lux: before, now (seed 201, 420 s), and another one now (seed 77, 150 s) |
| ![](../images/light-2-terraces-and-caustic-spots.webp) | The brightest: fine relief without glitter, caustics as coloured spots, 0.5 % clipped (seed 13, 200 s) |
| ![](../images/light-2-feathers-and-prisms.webp) | Dispersion: the whole spectrum across one fold, facets below (seed 77, 150 s) |
| ![](../images/light-2-one-rainbow-over-many-strands.webp) | Colour follows the broad form: one rainbow over hundreds of strands (seed 350, 55 s) |
| ![](../images/light-2-silk-with-pearl-lines.webp) | Iridescence on a smooth sheet, no steps, no bands (seed 5, 90 s) |
| ![](../images/light-2-filaments-in-the-mist.webp) | The mist: thin lines with a clean spectrum at their edges, black between them (seed 500, 900 s) |
| ![](../images/light-2-glass-and-hollows.webp) | Hollows and openness turn the colour, so relief shows (seed 201, 420 s) |
| ![](../images/light-2-two-faults-that-are-not-light.webp) | Two faults that are not of the light: with and without thick rays (seed 31, 60 s); moving and held (seed 58, 610 s) |
