# 14 · Sliders and auto-drag

Part E. 100 sliders with which its owner changes everything about the picture, and an **auto-drag** that moves them by itself, for ever and never twice the same.

In the app: tap the picture, then **Sliders and auto-drag**. The sheet covers the lower part, the living picture stays above it, and fingers on the picture still reach it.

- Each slider shows its name, its value, one line about what it does, its default, and a small mark where that is. **↺** brings one slider home, **Reset all** brings all of them home and stops the auto-drag.
- The row of coloured words at the top jumps to a group. **Taller** gives the list nearly the whole screen.
- The window and the live wallpaper share the same sliders. A change is in both at once, also while the wallpaper is running.
- Everything is kept, and is there again after a restart. It is kept in one small text file in the folder that belongs to the app alone. Nothing of it leaves the phone: the app still has no way to the internet, and part E asks for no permission.
- With every slider at home nothing changes: every number the parts A to D work with is the same **to the last bit** (a test checks it). The finished picture is the same except for rounding in the graphics chip, on average 0.04 of 255 steps of brightness.

## What is where

| Where | What |
|---|---|
| `native/settings/table.blood` | the 100 sliders: name, line, range, default, and how far the auto-drag may go. **The only place where they are listed**, the screen reads them from here |
| `native/settings/board.blood` | the board both sides share, the text that is kept, words for values |
| `native/settings/drift.blood` | the auto-drag: where each slider wants to be at any moment |
| `native/settings/tuner.blood` | follows the sliders softly and turns them into numbers for the shape, the light, the shaders and the governor |
| `native/settings/settings_tests.blood` | 17 tests |
| `native/engine/tuned.blood` | where they take hold of the engine. `tuned_tests.blood`: 4 tests |
| `native/engine/tour.blood` | draws what each slider does and measures it (below) |
| `native/engine/phone/sliders.blood`, `page.blood` | the entries for Kotlin, the file |
| `native/fractal/tuned.blood`, `native/light/tuned.blood` | the doors of parts B and C |
| `shaders/settings/view.glsl`, `mirror.glsl`, `colour.glsl` | mirrors and swirl; the light in the mirrors; the group Colour |
| `android/…/Sliders.kt` | the sheet. It only draws; all numbers come from Blood |
| `tests/settings/try.py` | tries all of it on the virtual phone |

`native/settings` is pure Blood with `caps: []`: no files, no clock, no Android.

## How it works

```
finger → Sliders.kt → desk_drag ─┐
                                 ├─ board: one atomic word for each slider ─→ settings_step, once a picture → Tuned
auto-drag (drift.blood) ─────────┘                                                                             │
                                          the clocks of the journey, the light and the Dream ←─────────────────┤
      fractal_tune, light_tune, `shape`, `shine` (gFractal, gLight), `look` (engTune), `work` (governor) ←─────┘
```

**Nobody waits.** The screen and the picture share only atomic words. Each word holds a place and how often a finger changed it, so a finger always wins over an older place, and neither side ever sees half a change. A picture takes nothing from the heap.

**Soft.** The picture follows a slider in two soft steps (the slider *Softness*, a fifth of a second), so it neither starts nor stops with a jerk, by hand too.

**Safe.** What the group Shape and half of View do goes the same way as what the phone feels (`Touch` in part B). So the planner of the journey reckons with it, and when something comes too close to the eye, or too little is left to see, it steps back a little by itself. Zoom, mirrors, swirl and turning come after that; they cannot bring a wall nearer.

**What bends space** (`view.glsl`) lies around the shape: a point goes through the mirrors and the swirl before part B is asked. So light, shadows and the measured movement see the same bent space, and nothing smears. Two mirrors go through the eye, no ray can hit their edge. What they show is also lit like the thing in front of them (`mirror.glsl`), so the two sides meet without a line. The swirl shears space by at most its own strength, and the distance is made shorter by exactly that much, so no ray leaps through anything.

**The group Colour** (`colour.glsl`) changes only what is shown, never the picture that is remembered for the next one. The balance by which part C stays neutral does not see it either.

## The auto-drag

Every slider has its own way, a function of one number: the time of the hand. Nothing is stored but that number and a seed (each phone gets its own the first time), so nothing can jump, and any moment can be looked at in a test, also one in a thousand years.

- **Smooth:** each way is a cubic spline through random heights. It has no corner, and its bend has no step.
- **Never the same:** the heights come from the number of the place, 64 bits wide, through a mixer. A place never comes back.
- **Speeds that melt into each other:** each way is walked at a speed that is itself a random spline, walked at another random speed: mostly between a quarter and twice as fast, never backwards, never at rest.
- **Small patterns that join into large ones:** four sizes run at the same time: one slider by itself; three to five neighbours, one a little behind the other; a whole group; one long wave through all of them. How much each counts is again a slow curve, in each place by itself. So sliders that went their own way come together to a wave, and fall apart again.
- **Rest:** not all move at once. Sliders come home, rest and return, single ones and whole groups. Those that would be too much for long (mirrors, negative, steps, few worlds) come seldom.
- **The hand of its owner comes first:** a slider under a finger is left alone. 1.5 s after the finger lifted the auto-drag takes it back, and needs 9 s to bring it into the pattern.
- **Off means off:** every slider stays where it is, to the last bit, and can be dragged by hand.
- It moves 89 sliders. It never touches the six about itself and the five about the battery.
- Each slider has a range for the auto-drag that is narrower than its whole way (last column below).
- **It does not get lost in the dark.** When several sliders make the picture darker at once, the auto-drag opens the eyes a little: at most four times brighter, softly over seconds, and only while it is on.
- It stands still while nobody can see a picture, and goes on from there, also after a restart.

## The 100 sliders

### Shape (18)

Fractal mode: what grows, and how.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| Growth | How quickly shapes inside shapes get smaller | −100% | 0% | 100% | −53% … 53% |
| Walls | Moves the walls and edges apart or together | −100% | 0% | 100% | −55% … 55% |
| Flourish | Round things, feathers and buds swell or draw back | −100% | 0% | 100% | −58% … 58% |
| Fold forward | Tips every large shape towards you or away | −23° | 0° | 23° | −11° … 11° |
| Fold sideways | Turns every large shape to the left or right | −23° | 0° | 23° | −11° … 11° |
| Fold round | Winds the large shapes like a wheel | −23° | 0° | 23° | −11° … 11° |
| Inner fold forward | Tips the shapes inside the shapes | −23° | 0° | 23° | −11° … 11° |
| Inner fold sideways | Turns the shapes inside the shapes | −23° | 0° | 23° | −11° … 11° |
| Inner fold round | Winds the shapes inside the shapes | −23° | 0° | 23° | −11° … 11° |
| Slide sideways | Pushes the large shapes through each other, left and right | −100% | 0% | 100% | −55% … 55% |
| Slide up | Pushes the large shapes through each other, up and down | −100% | 0% | 100% | −55% … 55% |
| Slide deep | Pushes the large shapes through each other, near and far | −100% | 0% | 100% | −55% … 55% |
| Part sideways | Pulls the inner shapes apart, left and right | −100% | 0% | 100% | −55% … 55% |
| Part up | Pulls the inner shapes apart, up and down | −100% | 0% | 100% | −55% … 55% |
| Part deep | Pulls the inner shapes apart, near and far | −100% | 0% | 100% | −55% … 55% |
| Worlds in worlds | How often shapes hold smaller shapes. Few: calm and plain | 2.0 | 18.0 | 18.0 | 5.0 … 18.0 |
| Ripples | Bends all of space in long waves | 0% | 0% | 100% | 0% … 56% |
| Ripple length | Long or short waves through space | 0.35× | 1.0× | 3.0× | 0.50× … 1.9× |

### View (10)

Fractal mode: where you look from.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| Zoom | Closer, or more around you | 0.45× | 1.0× | 2.2× | 0.68× … 1.5× |
| Look sideways | Turns your head to the left or right | −33° | 0° | 33° | −14° … 14° |
| Look up | Turns your head up or down | −33° | 0° | 33° | −14° … 14° |
| Step sideways | You stand further to the left or right | −100% | 0% | 100% | −46% … 46% |
| Step up | You stand higher or lower | −100% | 0% | 100% | −46% … 46% |
| Step closer | You stand nearer or further back | −100% | 0% | 100% | −48% … 40% |
| Tilt the picture | Turns the whole picture round | −180° | 0° | 180° | −70° … 70° |
| Mirror from the side | A mirror slides in from the edge to the middle | 0% | 0% | 100% | 0% … 100% |
| Mirror from above | A second mirror slides in from the top | 0% | 0% | 100% | 0% … 100% |
| Swirl | Winds the far away round the near, like water in a drain | −100% | 0% | 100% | −55% … 55% |

### Motion (9)

How fast everything goes.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| Journey | How fast one fractal becomes the next | 0.10× | 1.0× | 3.0× | 0.60× … 2.2× |
| Drifting light | How fast lamps, film and light threads drift | 0.10× | 1.0× | 12.0× | 0.50× … 5.0× |
| Circling lamps | The lamps circle around you | −40.0°/s | 0.00°/s | 40.0°/s | −14.0°/s … 14.0°/s |
| Spinning | The whole picture keeps turning | −20.0°/s | 0.00°/s | 20.0°/s | −5.0°/s … 5.0°/s |
| Colour wheel | All colours keep walking round the wheel | −20.0/min | 0.00/min | 20.0/min | −4.0/min … 4.0/min |
| Sway | You sway softly from side to side | 0% | 0% | 100% | 0% … 70% |
| Breathing | The picture comes closer and goes back, like breath | 0% | 0% | 100% | 0% … 60% |
| Winding | The shapes wind and unwind by themselves | 0% | 0% | 100% | 0% … 70% |
| Running ripples | Lets the waves run through space | 0.00/min | 0.00/min | 20.0/min | 0.00/min … 8.0/min |

### Light (17)

Fractal mode: the lamps, the soap film, the mist.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| Main lamp | The strength of the first lamp | 0.00× | 1.0× | 3.0× | 0.50× … 1.9× |
| Light from all round | Fills the shadows with soft light | 0.00× | 1.0× | 4.0× | 0.30× … 2.4× |
| Rainbows | Lamps shining through the matter, split into colours | 0.00× | 1.0× | 4.0× | 0.30× … 2.6× |
| Shine | Lamps mirrored on the surface | 0.00× | 1.0× | 6.0× | 0.30× … 3.0× |
| Soft lamps | Small sharp lamps, or wide soft ones | 0.15× | 1.0× | 12.0× | 0.40× … 4.0× |
| Lamp direction | From which side the light comes | −180° | 0° | 180° | −120° … 120° |
| Lamp height | Light from above, or from below | −90° | 0° | 90° | −50° … 45° |
| Soap film | A thicker or thinner film: other colours | −400 nm | 0 nm | 400 nm | −330 nm … 330 nm |
| Pearl | How strongly the film shines like mother of pearl | 1.3 | 2.4 | 3.0 | 1.6 … 2.9 |
| Crystal colour | The colours that come from inside | −300 nm | 0 nm | 300 nm | −260 nm … 260 nm |
| Crystal purity | Pale or narrow, pure colours from inside | 0.00× | 1.0× | 8.0× | 0.40× … 4.0× |
| Light threads | Folded lines of light, as on the floor of a pool | 0.00× | 1.0× | 1.6× | 0.40× … 1.5× |
| Thread size | A fine or a wide net of light | 0.25× | 1.0× | 4.0× | 0.45× … 2.4× |
| Shadows | How dark the shadows of the lamps are | 0% | 100% | 100% | 30% … 100% |
| Hollows | How far darkness reaches out of the hollows | 0.25× | 1.0× | 5.0× | 0.50× … 2.4× |
| Inner mirror | A slanted mirror inside, that sends light back | 0% | 42% | 100% | 15% … 80% |
| Mist | How soon the far away sinks into mist | 0.00× | 1.0× | 20.0× | 0.30× … 7.0× |

### Colour (11)

Both modes: the finished picture.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| Brightness | The whole picture, darker or brighter | 0.25× | 1.0× | 2.5× | 0.90× … 1.4× |
| Contrast | Flat and calm, or deep and strong | −100% | 0% | 100% | −25% … 40% |
| Dark places | Opens the dark places, or lets them sink | −100% | 0% | 200% | −30% … 80% |
| Colour strength | From black and white to glowing | 0.00× | 1.0× | 2.5× | 0.75× … 1.8× |
| Turn the colours | Moves every colour round the wheel | −180° | 0° | 180° | −180° … 180° |
| Warmth | Cool like snow, or warm like a fire | −100% | 0% | 100% | −45% … 45% |
| Clarity | Softly blurred, or every edge crisp | −100% | 0% | 250% | −35% … 130% |
| Colour steps | Smooth colours, or flat steps as in a print | 0% | 0% | 100% | 0% … 70% |
| Negative | Turns light into dark and dark into light | 0% | 0% | 100% | 0% … 80% |
| Dark rim | Lets the edges of the picture sink away | 0% | 0% | 100% | 0% … 70% |
| Film grain | Fine grain as in an old film | 0% | 0% | 100% | 0% … 35% |

### Senses (13)

How strongly the picture answers to the phone.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| All senses | How strongly everything the phone feels counts | 0.00× | 1.0× | 3.0× | 0.60× … 2.0× |
| Leaning | Leaning and holding the phone another way | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Turning | Turning the phone in your hand | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Shaking | Shaking and moving it | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Compass | North, and magnets nearby | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Light around you | Sun, lamps and dark rooms | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Hand close by | Something close to the screen | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Walking | Your steps | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Height and air | How high you are, and the weight of the air | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Battery and work | How full it is, how warm, and how hard the phone works | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Clock | Seconds, hours, day and season | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Sound | Volume, music and the sound around | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |
| Screen and connection | Brightness, dark theme, headphones, Wi-Fi and the rest | 0.00× | 1.0× | 4.0× | 0.50× … 2.6× |

### Touch (4)

How the picture answers to your finger.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| Pull | How far the picture comes along with your finger | 0.00× | 1.0× | 1.6× | 0.50× … 1.5× |
| Glow | How much it swells and changes colour under your finger | 0.00× | 1.0× | 2.0× | 0.50× … 1.8× |
| Whirl | How strongly a curved stroke winds the picture up | 0.00× | 1.0× | 2.5× | 0.50× … 2.0× |
| Reach into the shape | How far your finger folds the shape and moves the light | 0.00× | 1.0× | 3.0× | 0.50× … 2.0× |

### Dream (7)

Dream mode: soft masses in which you see things.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| Dream speed | How fast one dream grows into the next | 0.10× | 1.0× | 12.0× | 0.60× … 4.0× |
| Dream size | Many small forms, or few large ones | 0.35× | 1.0× | 3.0× | 0.60× … 1.7× |
| Faces | How clearly eyes and mouths show in the masses | 0.00× | 1.0× | 3.0× | 0.50× … 2.3× |
| Brush | Smooth, or painted with thick strokes | 0.00× | 1.0× | 8.0× | 0.30× … 4.5× |
| Relief | Flat forms, or deep ones | 0.15× | 1.0× | 4.0× | 0.50× … 2.3× |
| Dream colours | Grey as a drawing, or full of colour | 0.00× | 1.0× | 2.2× | 0.50× … 1.9× |
| Leaning forms | How far the forms lean to the side | 0.00× | 1.0× | 4.0× | 0.30× … 2.6× |

### Auto-drag (6)

How the sliders move by themselves. Only your finger moves these six.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| Drag speed | How fast the sliders move by themselves | 0.10× | 1.0× | 6.0× | – |
| Reach | How far each slider goes | 10% | 75% | 130% | – |
| Together | Each slider for itself, or all in great waves | −100% | 0% | 100% | – |
| Change of speed | All alike, or some slow and some quick, always changing | 0% | 85% | 100% | – |
| How many at once | A few sliders on the move, or nearly all | 0% | 75% | 100% | – |
| Softness | How gently the picture follows a slider, by hand too | 0.03 s | 0.20 s | 3.0 s | – |

### Picture and battery (5)

How much work the phone does. Only your finger moves these five.

| Slider | What it does | From | Default | To | Auto-drag |
|---|---|---|---|---|---|
| Pictures a second | Fewer save battery, more are smoother | 15 | 120 | 120 | – |
| Effort | How hard the graphics chip may work | 15% | 60% | 85% | – |
| Sharpest picture | The most points that are worked out, of the screen's width | 12% | 50% | 50% | – |
| Finest detail | The smallest detail that is drawn. Larger is calmer and faster | 0.35 px | 0.50 px | 6.0 px | – |
| Save battery below | Under this charge it works half as hard | 0% | 15% | 100% | – |

## The file

`files/sliders.txt` in the folder of the app:

```
atelier-sliders 1
auto 1                     the auto-drag is on
hand 5312.4                how long it has been dragging, in seconds
seed 81534127733           which of the endless ways
colour.brightness 1.31     every slider that is not at home, in its own measure
```

A line that is unknown, broken, no number, or of a slider that is gone is passed over; too much becomes as much as there is. A new file takes the place of the old one in one step. It is written 0.7 s after the last change, when the sheet closes, and when nobody sees a picture any more. **Never change the name of a slider in `table.blood` (`id`)**, or its owner loses the value. A slider may move to another place in the table.

## Tests and tools

```
. scripts/env.sh
blood test native/settings --release                 17 tests, 3 s
blood test native/engine native/core                 with the four of tuned_tests.blood
blood run build.main -- desk
$VULKAN build/desk --out a.png --slide colour.brightness=1.5 --slide view.swirl=0.5       one picture with sliders
$VULKAN build/desk --out a.png --drag 90                                                  the auto-drag after 90 seconds
$VULKAN build/desk --tour out/tour 0 100                 each slider at both ends, and how much of the picture it changes
$VULKAN build/desk --tour out/film film 3 100 40         twenty moments of the auto-drag, 40 s apart
python3 tests/phone.py on && python3 tests/settings/try.py out/phone                      on the virtual phone
```

The tests say, among other things: there are exactly 100, no two with the same name, line or effect, and none without an effect; at home nothing changes, to the last bit; what is kept comes back; a broken file breaks nothing; the auto-drag never moves a slider by more than 0.6 % of its way from one picture to the next, and its speed never by more than 0.06 %; no moment in three weeks looks like another; no shift of up to 40 minutes gives the same minute again; neighbours go together at times and apart at others; a frame takes nothing from the heap.

## What was measured

| What | Result |
|---|---|
| Tests | 17 of `native/settings`, 4 in `native/engine/tuned_tests.blood`, all others as before: all passed |
| Each slider at both ends, two journeys (`--tour`) | each one changes the picture; those of the group Shape 80 to 99 % of its points |
| Everything at home, against version 1.0.0 | the numbers are the same to the last bit, the picture except for rounding (mean 0.04 of 255) |
| Auto-drag, 792 pictures at four moments, 198 in a row each | the change from picture to picture never stands out from its neighbours by more than 1 of 255: no jump |
| Auto-drag, 20 moments 23 s apart | all clearly different, none black, the graphics chip has 71 to 145 % of its usual work, on average 105 %; the governor evens that out as ever |
| The hand itself | 0.04 ms of the processor for a picture, 0.001 ms when it is off |
| The first start: how long the graphics chip prepares the shaders | on the virtual phone 0.6 s; version 1.0.0 on the same phone 0.5 to 0.8 s |
| Virtual phone, Android 16: the sheet | all 100 names read from the screen, all ten groups, no end missing (picture 22) |
| Virtual phone: one slider after the other, journey held nearly still (picture 23) | nothing moved: 8 % of the picture is clearly another. Growth 93 %, Zoom 97 %, Mirror 63 %, Turn the colours 85 %, Swirl 81 %, Negative 97 % |
| Virtual phone: the app ended the hard way and started again | all sliders where they were |
| Virtual phone: the live wallpaper | has the moved sliders at once, and goes home with "Reset all" |
| Virtual phone: auto-drag (picture 24) | sliders and picture change together at every look; switched off, all sliders stay where they are |
| The line "the thread of the pictures hangs" in the log | It is part A's, since the first app (`wait` in `Painter.kt`): it appears whenever the preparation takes more than 4 s, and nothing else happens. It came once, on a busy computer, because `view.glsl` then asked for the whole shape in two places and made the shaders twice as large. Now it asks in one place (137 instead of 231 KB; part A alone 127 KB), and the line is gone |
| Virtual phone: Dream mode | Dream size and Faces dragged: 94 % of the picture is clearly another |
| Virtual phone: the log | no error, no crash, nothing hangs |
| **Not known** | speed, warmth and battery on the real phone: a virtual phone has no graphics chip, its speeds say nothing. "Copy report" now also says how many sliders were moved and whether the auto-drag is on |

## For part A: how to merge this branch

`atelier/settings` sits right on top of `atelier/engine` and `main` as they were at 1.0.0 (`ed3902c`). If both are still there, nothing has to be decided:

```
git fetch origin
git checkout atelier/engine && git merge --ff-only origin/atelier/settings && git push origin atelier/engine
git checkout main           && git merge --ff-only origin/atelier/settings && git push origin main          # with Philipi's yes
```

If you have gone on since: `git merge origin/atelier/settings`. Nearly all of part E is in new files, which cannot collide. These are the lines in your files. Keep yours and these:

| File | What was added |
|---|---|
| `version.txt`, `native/core/core.blood` | 1.1.0. Take the higher one, the same in both |
| `workspace.blood`, `native/engine/package.blood` | the package `settings`, and `Java_com_brainiac_atelier_Sliders_*` |
| `native/engine/studio.blood` | five fields in `Studio`; in `advance`: `s.tune()` before the fingers, `t.finger` and `t.reach` right after them, the three `t.shape`, `t.shine`, `t.eyes` after the parts have filled their numbers, and `+ t.journey`, `+ t.light`, `+ t.dream` at the three clocks |
| `native/engine/vk/picture.blood`, `vk/gpu.blood` | three fields in `Numbers`; `VIEW * n.wide`; `tune_numbers` written at byte 400 of `Eng`. **If you add something to `Eng`, put it behind `engTune` or move the 400**, and keep `OWN` and `NUMBERS` large enough |
| `native/engine/phone/phone.blood` | one condition in the line with `p.rest` (pictures a second), and `open_canvas` makes room for at least 0.5, so that the slider *Sharpest picture* may go up later |
| `native/engine/phone/report.blood`, `desk.blood` | one line of the report; `--slide`, `--drag`, `--tour` |
| `shaders/engine/preamble.glsl`, `last.frag`, `flow.frag`, `dream.frag` | `engTune[10]` as the last field; `tuneShown(…)` around the shown colour; `was * engTune[1].z`; factors of the group Dream |
| `tools/build/build.blood` | the order of the texts: `view.glsl` after part B, `mirror.glsl` after part C, `colour.glsl` before `last.frag` |
| `AtelierActivity.kt` | one button: "Sliders and auto-drag" |
| `Painter.kt` | `Sliders.join(app, handle)` after the engine is open; `Sliders.keep()` when nobody sees it any more |
| `native/fractal/feel.blood`, `fractal.blood`, `native/light/light.blood` | one factor for each channel, and one more `Touch` added to what is felt |

Not touched: `Asked.kt`, `Senses.kt`, `AtelierWallpaper.kt`, the manifest, `touch.blood`, `ear.blood`, `tests/phone.py`, and the permission check in `tools/build`. Your `14-TOUCH-AND-PERMISSIONS.md` is not touched either; point 6 there ("the only things the app writes") may get the words "and the sliders".

After merging: all tests, `blood run build.main -- phone`, `python3 tests/phone.py on`, `try`, and `python3 tests/settings/try.py`.
