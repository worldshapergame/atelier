# Part B: the endless fractal generator

What it is, how it works, what was measured, what is open. Folders: `native/fractal`, `shaders/fractal`, `tests/fractal`, this file, `images/fractal-*`.

**In one sentence:** the app dreams up a fractal nobody listed, looks at it through a very small picture, looks for a way there on which every moment is worth seeing, and slides over; long before it arrives, the next one is ready.

- Nothing is hardcoded: no list, no names, no presets. A seed gives an endless journey, the same seed the same journey.
- Two fractals in a row never grow in the same way.
- The detail stops at one pixel: never larger, never finer.
- All 24 channels of the senses change the **shape**. Colours are part C.

## For part A: how to call it

Take the folders `native/fractal`, `shaders/fractal` and `tests/fractal` whole, and this file in place of the one you wrote. Then nothing in your code has to change:

```blood
let shape = fractal.fractal_reset(seed)                       // once: finds the first fractal

// for every picture
fractal.fractal_update(mut shape, fractal.FractalInputs { time, sense, pixel_angle, seed })
fractal.fractal_fill(shape, mut numbers)                      // 192 numbers, that is gFractal
```

In the shader, after your preamble with `gGlobals` and `gSense`: `float mapFractal(vec3 p, float foot)`. `foot` is the size of a pixel at that distance.

1. **The contract did not change.** `FractalInputs`, `FractalState`, the three functions, `mapFractal`, `gGlobals` and `gSense` are as in `DESIGN.md`.
2. **The shader did not change** since 5a56917: `shaders/fractal/fractal.glsl` is byte for byte the one you have.
3. **You have 9ed3f66. Newer than that, and worth a new merge:** no large shape rests for five minutes any more, no flat walls seen from the front and far fewer rays that give up.
4. **Give `fractal_update` the real senses from the very first picture**, if they are there. The first way is planned within seconds and reckons with them.
5. **`time` in seconds, as f64, going on evenly.** The planner's work goes by time: at 120 pictures a second 24 rays for each picture until two ways are in store, then none; 96 while nothing is in store, 192 before the first way of all. With fewer pictures each one does more, at most three times as much. So a slow phone gets its next fractal as soon as a fast one, down to 40 pictures a second.
6. **`fractal_reset` took 23 to 290 ms** on one core of the computer here. It looks for a first fractal that looks good while it waits.
7. **No memory from the heap** in `fractal_update` and `fractal_fill` (a test counts it), no `needs`, no `fails`, `caps: []`.
8. **`pixel_angle` and `seed` in `FractalInputs`** are not used: the shader gets the size of a pixel with every call, and the seed counts at `fractal_reset`.
9. **Your 96 steps and strides of 1.35** (`march.glsl`) are what the planner checks with. If you change them, change `stride()` in `native/fractal/machine.blood` too.
10. **Your holes** (10-ENGINE.md, "For the other parts") are rarer now, not gone: see "Rays that give up or leap". Please keep your look at the place where the wall was.
11. **The same seed shows other fractals than before**, because the planner is stricter. Seconds noted in older documents show something else now.
12. **`workspace.blood` on this branch is only for my own tests.** Keep yours.

## The language

Everything is **Blood, pinned to 0.0.26** (`workspace.blood`: `toolchain: "0.0.26"`).

| In Blood | |
|---|---|
| The generator | `rand` `vec` numbers and geometry, `genes` what a fractal is made of, `dream` invents, `judge` looks, `plan` finds the way, `morph` walks it, `feel` the senses, `fractal` the three functions of the contract |
| The twin of the shader | `machine`: the same formula for the processor. With it the generator sees what the chip will draw |
| The test bench | `tests/fractal`: starts Vulkan, runs the real shader, measures, draws pictures, writes PNG |
| All tests | `blood test`, 15 for the generator and 2 with the real shader |

Not in Blood: `shaders/fractal/fractal.glsl`, because graphics chips take GLSL, and `run.sh`, 19 lines that put the shader into the bench and start the tests.

**No C, no C++, no Rust, no glue of our own.**

What Blood 0.0.26 did not give, and the honest way around it:

| What was missing | The way inside Blood |
|---|---|
| No ready package for a shader that only calculates | `extern service Vk` names the 26 functions of Vulkan that are needed. Its records are written by hand into one block of memory, at the offsets of the C headers (`gpu.blood`). The two foreign functions besides Vulkan are `malloc` and `free`, to get that block |
| No global variables that change | What it remembers between two pictures is a value that the engine keeps: `FractalState` |
| Tests run without `LD_LIBRARY_PATH`, so a test of the pure package cannot load Vulkan | Tests that need the real shader stand in their own package, `tests/fractal`. Those of the generator need no Vulkan, because it has the twin |
| Tests end after 30 seconds | `@timeout(ms: 180000)` on the long ones |
| `blood fmt` does not exist in this version | formatted by hand |
| A single package cannot be built for Android ARM64 by itself | part A's build does it with the whole app. I did not prove it alone |

## How it works

### The machine

`mapFractal` repeats levels. Each folds space and makes it larger: box fold, one plane mirror, one special operation, sphere fold, then turn, scale and shift. Two kinds of levels take turns. **Every operation has numbers at which it does nothing**, so any fractal can slide into any other without a cut.

It stops when what is left is smaller than `foot`, the size of a pixel at that place. The last level comes in by degrees while it grows from smaller than a pixel to a pixel, so no edge shows where neighbours stop at different levels. With a thicker ray it stops earlier and is cheaper.

`gFractal`, 48 x 4 numbers:

| | |
|---|---|
| 0 to 2 | from the world to the fractal: turn, scale, shift |
| 3 | x size of 1 in the world, times how far distances are believed; y most levels; z the level that changes now; w special operations |
| 4 | the smallest stone: half sides, roundness |
| 5 | x radius of the whole; y where a place has got away; z how much it grows like a power; w pixels of the finest detail |
| 6, 7 | slow waves through all of space, and the free room around the eye |
| 8 to 47 | five level kinds of 8 rows: two before the changing level, two after it, and the changing level itself |

### Five ways of growing

| | What it looks like | May be followed by |
|---|---|---|
| Mirrors | crystals, towers, lattices | all others |
| Returning | shells, folds, coral: each level remembers where it began | all but itself and rooms |
| Rooms | endless halls, facades, arches, on all sides | Mirrors only |
| Square | feathers, terraces, wings | all but itself and rooms |
| Bulb | buds and flowers with powers 2 to 9 | all but itself and rooms |

A fractal has one or two of them. The next one never has any that the last one had.

### The morph

It walks through the sizes like a wave: at any moment only **one** level is on its way, all others belong to a whole fractal, the old one or the new one. So the picture is rich at every moment. After a wave from the largest shapes to the finest the next one starts at the largest again; otherwise one large shape would rest for five minutes. One way takes about 200 seconds, longer where much changes, in rooms up to three times as long. The pace is measured, so the change looks equally fast everywhere. On top of it lies an inner life of 24 slow swings between 61 and 307 seconds that do not meet again in the same way.

### The planner

It always works on the fractals after the next, a few rays per picture.

1. **Dream** a fractal from the random stream, measure its size and how far its distances may be believed.
2. **Look** at it through a picture of 7 x 15 rays. The judge asks: is it filled? Is there near and far? Forms, or only grain, or a flat wall seen from the front? Is the surface related to itself a few pixels further, or is it sandpaper? Does the detail reach down to a pixel? How dear is it?
3. **Find the way**: at 15 stops it searches a good place to stand. Each place is looked at twice, the second time pushed a little, as a hand would. What was good only by luck falls out.
4. **Prove it**: the whole way is judged once more at 33 moments, exactly as it will be shown, every second one pushed. Weak stretches are mended or the way is dropped.
5. **Set the pace** from how much the picture changes at each 64th. A way that would flicker at any pace is dropped here.
6. **The dress rehearsal**: the finished way every 3 seconds, exactly as it will be shown. At most one in ten may be weak, never longer than 12 seconds, and never more than 9 of 100 rays lost.

**Dead ends.** From some fractals it is hard to get on. Then, in this order:

- A kind that brings nothing within 150,000 rays makes room for another kind.
- If the way to the dead end still waits in the store, nobody has seen it yet. It is dropped, and the planner starts again from where that way began.
- It asks for a little less (never for lost rays), tries fractals from long ago by a new way, and takes the best new way that nearly passed.
- While nothing is in store it gets four times the rays, so it can search on for as long as the present way lasts.
- Only after 3 million rays it goes back along the way it came. That would show pictures a second time, in the other order. It happened twice in the journeys measured below.

The planner's work goes by time and not by pictures: with 30 pictures a second each one does three times as much, so the journey flows on slower phones too.

### Rays that give up or leap

Two faults showed only when the pictures were compared with a true one, made of tiny steps:

- **Giving up.** In places full of narrow gaps, rays do not come to their end within the 96 steps of part A. It then draws them where they stopped.
- **Leaping.** At thin edges the distance is several times too long, and a ray leaps through. Part A found this.

Both are rare on average but gathered in single moments, and there up to 77 of 100 rays gave up. Three reasons were found and repaired:

1. **The proof looked at the way, not at the time.** Its 33 moments lie evenly on the way, but the journey goes slowly where much changes. Half a minute could lie between two of them. Now there is a **dress rehearsal**: the finished way is looked at once more, every 3 seconds of what will be shown, with 32 rays of real pixels, 96 when two of them go wrong. If more than 9 of 100 are lost at any of these moments, another place is searched for that stretch, or the way is dropped.
2. **The planner did not know at the start what the phone feels.** It learned that slowly, but it plans the first way within seconds. So the first ways were shown otherwise than they were checked. Now it knows from the first picture.
3. **The care against leaps made rays give up.** When the feeler notices leaps, distances count less for a while. They counted 45 % less, and then the steps no longer reached. Now it is 20 %.

| Rays that gave up, of 100 | At the start of the work | Now |
|---|---|---|
| Seed 38, at rest: on average | 1.7 | 0.9 |
| the worst moment | 55.4 | 7.9 |
| Seed 51, in a hand: on average | 1.6 | 1.1 |
| the worst moment | 11.9 | 14.3 |

**What is left:** the rehearsal knows the slow average of what the phone feels, not what a hand will do in ten minutes. So the limit of 9 of 100 holds for the way as it was rehearsed. In a moving hand it can be more for a moment; the table under "What was measured" has the worst one. The next step would be to let the feeler notice such rays too, and to let the senses step back towards the rehearsed way, as they already do near walls.

Endless rooms had most of these moments. Few ways into them pass the dress rehearsal, so **rooms are rare now**.

**Where the leaps come from:** the distance of a place that got away counts from a whole of radius 1.05. That is true for a finished fractal. In front of the level that is changing right now, mirrors can show the whole once more, farther out (2.5 was measured), and then the distance is up to three times too long. I tried to measure that radius and hand it to the shader. The distances became truer, but good ways became much harder to find (up to 37 seconds of waiting at the start) and rays needed more steps. So it is not in, and the proof and the feeler do the work.

### The senses

Each channel moves numbers of the shape in its own way (`feel.blood`); a test turns each of them alone and looks whether the shape answers.

| | |
|---|---|
| 0 turning | twists the levels against each other |
| 1, 2 pull, what is down | moves the first level, lets the second hang |
| 3 shaking | waves through space, swelling spheres |
| 4 magnetic field | moves the waves, leans the second level |
| 5 how it is held | the eye moves as behind a window |
| 6 north | a compass needle inside the fractal |
| 7, 8 height, air | levels grow, spheres are pressed |
| 9, 10 light, a hand close by | open and close the sides |
| 11 steps | the waves walk |
| 12, 19 battery, power | growth, spheres, turns |
| 13 time | seconds, minutes, hours and the day are hands inside the levels |
| 14 the screen | turned or standing: leans and shifts |
| 15 sound | special operations swell, everything opens a little |
| 16, 20 work, heat, how long awake | turns, waves, it winds itself up |
| 17, 18 microphone (never used), clock without wraps | rock the first level |
| 21, 22, 23 the room, unnamed sensors, the connection | sides, stones, shells, shifts |

One sense alone goes through as it is. **All together stay softly within bounds**, or they would carry the eye into a wall or out into nothing. When something comes close to the eye, or less than half of the picture is filled, the senses step back for a while towards the proven way, and the eye turns to where there is more to see.

## What was measured

On a computer, with the real shader on Mesa's software chip, one look every 20 seconds, eight journeys of half an hour: four at rest, four in a hand that turns, tilts, shakes and changes every sense all the time. That is 4 hours of wallpaper and 720 looks.

| What was judged | Result |
|---|---|
| Journeys and looks | 8 journeys of half an hour, 720 looks, 67 new fractals |
| Filled part of the picture, least | 35 of 100 |
| Changed after 20 seconds | 83 of 100 on average, never less than 37 |
| Changed from one picture to the next, seen coarsely | 0.6 of 100 on average, at most 19 |
| A seam where one way ends and the next begins | at most 0.8 of 100 more than the picture after it |
| The eye makes the picture move | 3 of 100 of its height in a second on average, at most 64 |
| Flat walls | 12 of 720 looks |
| Weak looks | 76 of 720 |
| Looks that show nearly the same as one long before | 1 of 720 |
| Ways back | 2 in 67 ways |
| Rays that gave up, with the 96 steps of part A | 0.9 of 100 on average, **at most 14.3 of 100 at one moment** |
| Wrong part of the picture, against rays of tiny steps | 0.9 of 100 on average, at most 18.5 |
| Steps of a mean ray at the dearest moment | 45 of 96 |
| Stood still for want of a way, after the start | 50 seconds in all |

"Weak" means that the judge would not have taken this picture for a place to stand: too much of one thing, a little flat, a little too fine. It does not mean empty or broken.

**Two in a row are really different:** they share about 20 of 100 parts of their surface, at most 40. A fractal and itself, turned by 5 degrees, share 87.

### What it costs

Seed 5, three ways, with the real shader. A step is one call of `mapFractal`, a level one round of its loop.

| | Full size | Half size |
|---|---|---|
| Steps for a pixel | 21.7 | 19.2 |
| Levels for a pixel | 182 | 152 |
| 99 of 100 rays below | 75 steps | 65 steps |

Before the stricter planner it was 28.5 to 30.4 steps at full size, measured on other fractals. Part A measured that it needs 9 steps where 20 are needed from the eye, because it starts where the wall was.

**The processor**, for one picture, on one core of the computer here (`ticks 38 300`): 0.9 ms on average, half of them below 0.5 ms, 99 of 100 below 4.3 ms. The dear ones come while nothing is in store, above all before the first way. Once two ways are in store the planner rests.

Not measured, because only the phone can answer it: milliseconds on the Adreno 810, warmth, battery.

## The pictures

Newest first. All drawn by the bench with plain light, so that only the shape is judged.

| | What it checks | What I saw |
|---|---|---|
| `fractal-6` | Half an hour at rest, one picture every 48 seconds (seed 38) | 40 different pictures, none empty, none a second time. Two or three are rather plain |
| `fractal-5` | One change, every 6 seconds (seed 21) | It flows, nothing is cut |
| `fractal-4` | Four whole pictures of 1280 x 2772, four seeds, two of them in a moving hand | Four different worlds |
| `fractal-3`, `fractal-2` | Cut out of them, each pixel as it is | Detail down to single pixels, no blur, no bands |
| `fractal-1` | **An open fault**, each pixel as it is (seed 51 at 610 s, in a hand) | A patch of ripples and sand in the background |

## How to run it

```sh
bash tests/fractal/run.sh                              # all tests
bash tests/fractal/run.sh journey 51 1800 20 0 1       # seed 51, half an hour, a look every 20 s, from 0, in a moving hand
bash tests/fractal/run.sh cost 5 4 8                   # what a pixel costs
bash tests/fractal/run.sh film out/x.png 38 0 48 10 4 280 0   # one picture every 48 s, 10 x 4 of them
```

Needs Blood 0.0.26 with Clang 16 or newer, `glslangValidator`, and any Vulkan 1.3 driver (Mesa's lavapipe is enough).

## Open

- **The real phone:** speed, warmth, battery.
- **Weak looks:** 11 of 100 looks. Mostly a little too calm or too fine for a moment.
- **Patches of sand:** in one of four pictures of the size of the phone, about a twentieth of it was ripples and grain. The judge looks through 7 x 15 rays and 12 fine ones, so it misses such a small patch. It needs a look at several small places with fine rays.
- **Rooms are rare now:** none came in the journeys measured above. They are allowed and tested, but hardly any way into them passes the dress rehearsal. To bring them back, their levels 7 to 10 must become cheaper for the rays.
- **Ways back:** rare, but not gone (see the table). From some fractals nothing good leads on, even after 3 million rays.
- **The start:** in the journeys above the first way was ready after 4 to 27 seconds. Once, in another measurement, it took 32. Until then the first fractal only lives and breathes.
