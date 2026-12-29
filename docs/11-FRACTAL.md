# The fractals (part B)

How Atelier invents fractals, changes one into the next, and lets the phone's senses move them. Part B built all of this and
wrote no document. This one was written by part A from part B's code (state 1301791 of `atelier/fractal`). If the two ever
disagree, the code is right.

There is **no list of fractals** anywhere. There is one machine with 192 numbers. A dreamer makes up the numbers, a judge looks
at the result before anybody else does, and a planner keeps only ways that are worth seeing from beginning to end.

| File | What it is |
|---|---|
| `shaders/fractal/fractal.glsl` | the machine for the graphics chip: how far is the nearest surface? |
| `native/fractal/machine.blood` | the same machine for the processor, number for number. A test compares the two |
| `native/fractal/genes.blood` | the numbers of one fractal, and how they are written into `gFractal` |
| `native/fractal/dream.blood` | the dreamer |
| `native/fractal/judge.blood` | the judge |
| `native/fractal/plan.blood` | the planner |
| `native/fractal/morph.blood` | the way from one fractal to the next |
| `native/fractal/feel.blood` | what the senses do to the shape |
| `native/fractal/hand.blood` | what a moving hand looks like, for tests |
| `native/fractal/fractal.blood` | the entry for part A: `fractal_reset`, `fractal_update`, `fractal_fill` |
| `tests/fractal/` | the shader against its twin, a quarter of an hour of journey, and tools to measure and draw |

## The machine

A point in space goes through levels. Each level folds space and makes it larger:

1. box fold
2. one plane mirror
3. one **special operation**: 1 square, 2 bulb, 3 endless mirrored rooms, 4 waves, 5 a fold in a pipe, 6 a second plane mirror
4. sphere fold
5. turn, scale, shift

Two kinds of levels take turns, so one fractal is two rules that keep interrupting each other. For every operation there are
numbers at which it does nothing. That is why any fractal can slide into any other without a cut.

- **Levels:** up to 18, in endless rooms 8.5 to 11.5. It stops as soon as what is left is smaller than a pixel, and the last
  level fades in by degrees, so nothing pops up while the eye moves. That is also why it is sharp at every distance.
- **Distance:** the step a ray may take is scaled by how far this fractal's distances may be believed (measured for each one).
  The smallest distance is a quarter of a pixel.
- **The eye** always has a free ball around it with a radius of 0.18, so it never stands inside a wall.
- **Waves** go through the whole space before the levels: that is how shaking and steps are seen.

## The dreamer

It draws the numbers from a random stream. The same seed gives the same journey, on a slow phone and on a fast one. There are
five ways of growing:

| Way | How often | What it looks like |
|---|---|---|
| Mirrors | 27 % | folded boxes, towers, crystals |
| Returning | 16 % | keeps adding where it came from: sponges, shells |
| Rooms | 24 % | endless halls of mirrors |
| Square | 17 % | squares its numbers: seams, spirals, feathers |
| Bulb | 16 % | doubles both angles and squares the radius: round bodies with buds |

Two in a row never grow in the same way, and rooms come only next to mirrors. Two in a row may share at most 40 % of their
surface (a fractal and itself, a little turned, share 85 %).

## The judge

It looks through a picture of 7 x 15 rays, and with 12 more rays as fine as a pixel of the phone. It measures: how much of the
picture is filled, how near things are, whether there is relief, how many ways the surfaces look, whether there is fine
detail, whether it is grain or mud, how many rays get lost, and what it costs. All this makes one score.

Before that, 48 rays find out how large the fractal is and 24 how far its distances may be believed.

## The planner

It works in single rays: 12 with each picture at 120 pictures a second, 96 while nothing is planned yet (the first seconds).
With fewer pictures a second each one does more, up to three times as many, so a slower phone does not wait. The search never
costs a frame. It is always two fractals ahead. Its stages:

| Stage | What happens |
|---|---|
| Dream | make up a fractal |
| Size, Trust | measure it |
| View | 6 places to look from, the best one stays |
| Way | up to 3 ways from the last fractal to this one (6 into rooms or out of them, each with another size) |
| WayTrust | how far may distances be believed on the way? |
| WayLook | 15 stops on the way, at each up to 7 places for the eye |
| Proof | 33 moments of the way, exactly as they will be shown |
| Pace | 65 places, 20 rays each: how much does the picture change there? |

A way is **dropped** when

- a moment is empty, flat, grain, or the eye is stuck, and moving the eye does not mend it
- more than 8 % of the rays get stuck or leap through something. It follows its rays as part A follows them, so it sees the
  faults that would be seen. Where rays leap it first believes the distances 30 % less
- it rushes: more than two places where the picture is suddenly another one, or too much change on the whole. Most ways through
  endless rooms are like that; the calm ones stay
- the eye would have to hurry, compared with how near things are

A picture that is hardly more than one wall seen from the front (filled, but all of it facing one way) gets a low score
wherever it is met: such a wall has no depth, only colour.

**Dead ends.** The usual search takes about 110,000 rays; one way is used up every 290,000. If nothing is found for long, it
becomes content with less, then takes a way with a few weaker moments rather than none, and tries new ways to the 8 fractals it
remembers from long ago. It does not cling to one way of growing either: after 60 dreams or 150,000 rays without luck it draws
another one. A dead end nobody has seen yet is dropped and it goes on from before it. Only after ten times its
patience would it go back the way it came.

## The way from one to the next

- **One level changes at a time**, as a wave through the sizes: first the large forms and then the small ones, or the other way
  round. So at every moment the picture is a whole fractal and not two that are mixed. A way that ended at the finest shapes is
  followed by one that begins with the large ones, so that no large shape rests for five minutes.
- One way takes **200 seconds**, 0.75 to 2 times that where it changes little or much, up to 3 times in endless rooms. The pace
  follows what the stage "Pace" measured, so that the change looks equally fast everywhere. There is no pause between two ways.
- The eye goes along a smooth curve through 17 places. Where one way ends the next begins exactly there.
- Beside it runs a slow inner life, so the picture never stands still, whatever the way does.

## What the senses do to the shape

`feel.blood` turns the 24 channels of `gSense` into a few movements of the machine. All of them are small enough that the
fractal stays itself, and `Way.held()` limits what they may do together. What they do to the light is in `12-LIGHT.md`.

| Channel | What it does to the shape |
|---|---|
| 0 gyroscope | twists the levels against each other |
| 1 acceleration | moves the first level |
| 2 gravity | lets the second level hang to where down is |
| 3 movement | sends waves through space |
| 4 magnetic field | moves the waves, leans the second level |
| 5 turn | moves the eye, as if the screen were a window |
| 6 compass | a needle inside the fractal turns with north |
| 7 height | a level grows; climbing leans it |
| 8 air pressure | presses the spheres; when the weather changes, levels shift |
| 9 light | opens the sides, makes the stones larger |
| 10 near | a hand in front of it closes the sides |
| 11 steps | the waves walk on with each step |
| 12 battery | level: size. Warmth: spheres. Charging: turn |
| 13 time | seconds move the waves; minutes and hours are hands that turn levels; the day shifts everything |
| 14 device | turning the screen and holding it upright turn and lean levels |
| 15 sound | volume swells the special operations, music opens |
| 16 system | load, heat and memory turn, shift, make waves |
| 17 microphone | nothing: always zero, it would need a permission |
| 18 clock without wraps | rocks the first level, day and night |
| 19 power | volts, amperes and the power saver shift and turn |
| 20 uptime | winds it up slowly |
| 21 room | brightness opens the sides, the dark theme makes heavier stones, headphones close a shell |
| 22 other sensors | shift and turn |
| 23 connection | kind, speed and free storage turn and shift |

**It must not break in a moving hand.** With every picture one ray feels ahead, 24 of them make a small look at what is really
shown. If less than half is filled, or something comes nearer than 0.12, the influence of the senses steps back (by up to 90 %),
the eye steps aside and turns to what is left to see. If rays leap, distances are believed up to 45 % less. Endless halls take
only half of the movement.

## gFractal

48 x 4 numbers. `ZOOM` is 4: a fractal of size one is four units large for the engine.

| | x | y | z | w |
|---|---|---|---|---|
| 0, 1, 2 | from the engine's space into the fractal's: one row of a turn, | | | and the shift |
| 3 | the size of 1 in the world, times how far distances may be believed | how many levels; the part behind the point is how much of the last one counts | which level is changing now | the special operation of each of the five kinds of levels, 3 bits each |
| 4 | the smallest stone: half its size x | y | z | how round it is |
| 5 | radius of the whole | from this distance (squared) on a point has got away | how much it grows like a power | how many pixels wide the finest detail is |
| 6 | waves through space: strength x | y | z | how many |
| 7 | waves: where they are x | y | z | the free ball around the eye |
| 8 + 8 k | five kinds of levels, eight rows each: 0 and 1 before the wave, 2 and 3 after it, 4 the one that is changing | | | |

The eight rows of a level: plane mirror (direction, place); box fold low side, and how much of the starting place is added; box
fold high side; sphere fold (radius squared, least, most) and scale; the numbers of the special operation; three rows of the turn
with the shift.

## Tests

16, run with `tests/fractal/run.sh`: the same seed gives the same journey; a picture takes no memory; nothing ever jumps, also
where one way ends; a night of sleep, a clock that goes back and broken numbers do no harm; two in a row never grow alike and are
radically different shapes; dead ends are dropped; each way begins where the last ended; everything the phone feels changes the
shape and what it does not feel changes nothing; midnight and north are no jump; a thick ray never jumps over what a fine one
meets; a hand that shakes the phone and moves every sense never empties the picture. With the real shader: it sees the same
fractal as its twin; a quarter of an hour is never empty, never flat, never grain for long.

`tests/fractal/run.sh journey SEED SECONDS EVERY` measures a long journey, `film` draws one, `cost` counts what a pixel costs.
