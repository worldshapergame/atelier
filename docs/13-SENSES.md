# 13 · Senses

What the phone feels, as 24 calm channels of four numbers for the picture (`gSense[24]`). As of Atelier 1.1.0.

Most senses need no permission. **Location, steps and microphone are off until the owner turns them on**, see "Permissions".

| Where | What |
|---|---|
| `native/senses/` | the senses, in Blood. Works without Android: push readings by name, read the table |
| `android/app/src/main/java/com/brainiac/atelier/Senses.kt` | listens to the phone and passes raw numbers on |
| `Asked.kt` beside it, `native/core/ear.blood` (part A) | the three senses that need a permission |
| `tests/senses/` | the tests, and a test wallpaper for a virtual phone |

Pinned to **Blood 0.0.26**. No C, no C++, no Rust, no other packages. Nothing here needed C glue.

## Into the library

The app is built with `blood build app`, which takes the exports of every package in the namespace `app` or below. The four
functions `Senses.kt` calls are there (`app.senses`, in `native/senses/jni.blood`), and `tools/build` stops if one is missing.
`blood build engine` would leave them out without a message, and the app would feel nothing.

## Use

```
let h = senses.senses_open()                                   // Senses.start(ctx) does this on the phone
senses.senses_push(h, "light", [320.0], seconds)               // any thread
senses.senses_update(h, time)                                  // once a frame
senses.senses_fill(h, mut table)                               // 96 numbers, channel i at 4 * i
senses.senses_reset(h)                                         // all channels to zero; they fade in anew
senses.senses_close(h)
```

- `senses_push` answers `false` and changes nothing for an unknown name, too few numbers, a number that is not finite,
  or a reading older than the last one of that name. A reading with **no numbers** means "this source is gone".
- `Senses.start` and `Senses.stop` count: with the wallpaper and its preview both visible, the last `stop` ends the
  listening. The number `start` gives is the same for the life of the app, and 0 when there is no library.
- `Senses.report()` lists every sensor of the phone and whether it is listened to.

## Reading the table (for the fractal and the light)

- **w = 0 means the phone does not have it, or its switch is off**, and x, y, z are 0 too. A channel that appears or goes
  away fades over about a second, so a shader may simply multiply by w. **Exceptions: in 5, 12 and 13 all four numbers are values**, and in 0 to 4
  and 14 w is a value as well (the length, or whether the phone is in use).
- **Phases** run 0..1 and go from 1 straight to 0: all of 13, `6.y` and `14.x`. Never use them bare; use
  `sin(6.2831853 * p)` and `cos(6.2831853 * p)`. For the time of day without any wrap take channel 18.
- Every number is finite and within −1..1.

## The 24 channels

"Soft(a)" is `a / sqrt(1 + a²)`: straight near zero, never past 1. "Most per second" is the rate limit: the most the number
can change in a second, whatever the sensor does. "Lag" is about how long it trails behind.

| i | x, y, z, w | Source | Lag | Most per second |
|---|---|---|---|---|
| 0 gyroscope | soft(rad/s ÷ 3) per axis, w the same of the length | `gyro` | 0.10 s | 6 |
| 1 accelerometer | m/s² ÷ 19.61 (2 g), w length | `accel` | 0.15 s | 4 |
| 2 gravity | m/s² ÷ 9.807, w length | `gravity`, else `accel` smoothed over 1 s | 0.20 s | 3 |
| 3 linear acceleration | soft(m/s² ÷ 5), w length | `linear`, else accelerometer − gravity | 0.10 s | 6 |
| 4 magnetic field | µT ÷ 100, w length | `magnet` | 0.50 s | 1 |
| 5 turn | quaternion x, y, z, w | `rotvec`, else `gamerot`, else gravity and field | 0.15 s | 4 rad |
| 6 compass | x = −sin(heading), y = heading as phase (0 north, 0.25 east), z = cos(heading), w = 1 when north is reliable | `rotvec`, else gravity and field | 0.35 s | 0.35 turns |
| 7 height | x = (m + 100) ÷ 9100, y = soft(change against the last 10 min ÷ 15 m), z = soft(climb ÷ 1.5 m/s), w known | `pressure`, and `height` if switched on | 0.8 s | x 0.3, y z 0.8 |
| 8 air pressure | x = (hPa − 300) ÷ 800, y = soft(change against the last 10 min ÷ 1.5 hPa), w known | `pressure` | 0.8 s | x 0.3, y 0.8 |
| 9 light | x = log₁₀(1 + lux) ÷ 5, w known | `light` | 0.5 s | 0.9 |
| 10 near | x = 1 covered, w known | `near` | 0.2 s | 3 |
| 11 steps | x = 1 − exp(−steps ÷ 10000), y = steps per s ÷ 3, z = liveliness, w known | `steps`, `step`, or our own count, all three only if switched on; z always | 1.0, 0.6, 0.5 s | 0.3, 0.8, 1.5 |
| 12 battery | level, (°C − 20) ÷ 30, charging 0 · 0.5 plugged but not charging · 1, plug 0 · 0.33 USB · 0.67 mains · 1 wireless | `battery` | 1.2 s | 0.4 |
| 13 time | phases: second in the minute, minute in the hour, hour in the day, day in the year | `clock`, then runs by itself | 0.3 s | 0.3 turns |
| 14 device | x = screen rotation ÷ 360 as phase, y = uprightness (0 flat, 1 upright), z = screen on, w = in use | `screen`, gravity | 0.3 s | 0.8, 1.5, 2.5, 2.5 |
| 15 sound | media volume, ringer 0 silent · 0.5 vibrate · 1 on, music playing, w known | `audio` | 0.3 s | 1.5 |
| 16 system | load, heat, memory in use, w known | `system`, `frame` | 1.0 s | 0.5 |
| 17 loudness | how loud (0 a quiet room, 1 loud music), louder or quieter than usual, the usual, w microphone on | part A, if switched on | about 0.2 s | a soft spring |
| 18 clock without wraps | sin of the second circle, sin of the minute circle, daylight (−1 midnight, 1 noon), w known | from 13 | as 13 | as 13 |
| 19 power | (V − 3) ÷ 1.5, soft(A ÷ 2) (+ in, − out), power saver, w known | `power` | 1.5 s | 0.4 |
| 20 uptime | 1 − exp(−seconds since boot ÷ a week), share of that time awake, 0, w known | `uptime` | 2.0 s | 0.2 |
| 21 room | screen brightness, dark theme, headphones, w known | `room` | 0.6 s | 0.9 |
| 22 everything else | **empty since 1.2.0**, all zero. Until then up to 16 of the maker's own sensors, blended. The channel stays in the contract | `other`, which nobody pushes any more | 0.5 s | 0.8 |
| 23 connection | 0 none · 0.33 mobile · 0.67 Wi-Fi · 1 other, log₁₀(1 + Mbit/s) ÷ 4, free storage, w known | `link` | 1.5 s | 0.4 |

Channels 18 to 23 were spare in the design; this is what they are used for.

**Notes**

- **5**: with only `gamerot` the turn is smooth but its north is anywhere.
- **6**: north counts as reliable after 1 s of good signs (Android calls the field at least "medium", its own error is
  below 0.6 rad, the field is 20 to 75 µT) and stops after 2 s of bad ones (unreliable, above 1 rad, or below 12 or above
  110 µT: a magnet, a car). In between the last answer stands, so it never flickers. Lying flat, "ahead" is the top edge;
  held upright it is where the back looks. Looking straight up or down there is no heading and the last one stays.
- **7**: the height follows the weather, so y and z are the useful ones: they show a staircase. Without a barometer
  the height comes from the location, when the picture appears and then every ten minutes; z stays 0.
- **10**: two borders (40 % and 70 % of the range, at most 5 cm) keep a hand at the edge from flickering.
- **11**: switched off, x and y are 0 and nobody counts. Switched on, but on a phone without a counter, Atelier counts steps from
  the movement sensors while it is visible. Liveliness (z) is no step and needs no switch: it is 0 on a table, small in a quiet hand and near 1 when shaken.
- **16**: load is frame time ÷ budget as the engine pushes it (`frame`), else the app's share of one core. Heat is the largest
  of Android's thermal status ÷ 3, its thermal headroom (1 = about to slow down) and the battery's warmth.

## Names to push

| Name | Numbers | From Android |
|---|---|---|
| `gyro` `accel` `gravity` `linear` `magnet` | x, y, z in Android's units | the sensor |
| `rotvec` | x, y, z, w, and its own error in radians (0 or less: none) | rotation vector, or the geomagnetic one |
| `gamerot` | x, y, z, w | only on a phone without either |
| `northacc` | 0..3 | accuracy of the magnetometer |
| `pressure` `light` | hPa · lux | the sensor |
| `near` | distance, largest range | proximity |
| `steps` `step` | steps since boot · none | step counter and detector, only if switched on |
| `nudge` | none | nobody pushes it since 1.2.0 (was: significant motion) |
| `height` | metres | the location (`Asked.kt`), only if switched on |
| `battery` | level 0..1, °C, charging, plug (as in channel 12) | battery broadcast |
| `power` | V, A (+ in), power saver | battery |
| `clock` | minute of the day, second, day of the year, days in the year | every 10 s, and when the owner changes it |
| `screen` | degrees, on, in use | display, on change |
| `audio` | volume 0..1, ringer (as in 15), music | once a second |
| `system` | load, thermal status 0..6, headroom, memory in use | every 5 s |
| `uptime` | seconds since boot, share awake | every 10 s |
| `room` | brightness, dark theme, headphones | every 5 s |
| `link` | kind (as in 23), Mbit/s, free storage 0..1 | once a minute |
| `other` | place 0..15, then up to three numbers | nobody pushes it since 1.2.0 (was: every sensor without a name) |
| `frame` | frame time, budget (same unit) | the engine, every 30 pictures |

## Why nothing jumps

- **Two soft steps in a row, then the limit.** A channel starts and stops without a jerk and never moves faster than
  the table says. Circles go the short way round. The turn moves as one quaternion, on the short side.
- **A slow frame** counts for at most 0.05 s. **After a pause** (more than 0.25 s without a frame) the next one counts
  as one ordinary frame: the picture glides on from exactly where it was.
- **No waiting between threads.** The sensor thread writes the newest reading over the last one. A frame that catches a reading
  half written keeps the one it had. Neither side can hold up the other.
- **No memory** is taken from the heap by a reading, an update or a fill.

## Battery

- One picture costs about 3 millionths of a second on a desktop processor, with all its readings (2 million pictures in 5.7 s).
- Motion sensors at 50 readings a second, 12 once the phone has lain still for 15 s, and 50 again when it moves or wakes.
  The magnetometer 10, all others at most 5.
- **Not visible or screen off: nothing listens.** Sensors, broadcasts, the one-second beat, location and microphone all end.
- **Only the sensors of the next section** are listened to. On Philipi's phone that is 8 instead of 25, and 10 instead of 27 with the steps on.

## What is listened to, and what never is

The report of 1.1.0 from Philipi's phone listed 27 sensors with a "+" in front. That was not the phone's list of what it has: **the app really had
all of them on.** 8 were the ones the picture is made of, 2 the step sensors, because Steps was switched on, and 17 were extras: for channel 22 the
app took whatever the maker had built in, and Android's "significant motion" woke the picture. Some of those tell a lot about the owner without
asking: walking or driving (`activity_recognition`, `har`, `traffic_detect`), in a pocket (`pocket_mode`), held in the hand (`sar`), on a treadmill.
Nothing of it was kept or sent, but the picture gained next to nothing from it. **Since 1.2.0 none of the 17 is touched.**

| Listened to while the picture is visible | For | Switch |
|---|---|---|
| gyroscope, accelerometer, gravity, movement without gravity, rotation | tilting and shaking the picture | none: this is the picture |
| magnetometer | compass | none |
| light, proximity | day, night, a hand over the phone | none |
| barometer, if there is one (not on Philipi's phone) | height, weather | none |
| step counter, step detector | channel 11 | Steps |

Everything else a phone has is never listened to: no list of names that must be kept up, but the other way round, a list of eleven that may
(`NAMED` in `Senses.kt`). The report shows them with "+" (on now) or "-" (off, and why), and says how many others there are that nobody touches.

## Permissions

Three senses need the owner's yes. Each has a switch in the app under "More senses". Part A made them;
`14-TOUCH-AND-PERMISSIONS.md` has the details.

| Switch | Android's permission | What is read | While it is off |
|---|---|---|---|
| Height | exact location | the metres above the sea, never where the phone is | channel 7 needs a barometer, else it is empty |
| Steps | physical activity | the phone's count of steps | no steps at all: x and y of channel 11 are zero, and Atelier does not count either |
| Loudness | microphone | one number, ten times a second; the sound itself is wiped at once | channel 17 is zero |

- **Off until turned on.** Android asks in that moment, never before. **Refused is fine:** the switch goes back to off and
  the rest of the app carries on. The approximate location counts as refused, because it has no height.
- **Only while the picture is visible.** There is no permission for the background and no service. Android shows its green
  dot while the microphone is on.
- **Nothing is sent, and nothing the phone feels is stored.** The app has no `INTERNET` permission, so Android refuses it any
  connection, and `tools/build` stops if that ever changes. The app keeps only its settings and finished shaders.
  `ACCESS_NETWORK_STATE` (channel 23) asks nobody, and tells only the kind and speed of the connection.
- **Turned off again,** the listening ends at once, and what was heard last is dropped; the picture glides back within a few
  seconds. The permission goes back to Android when the app next ends (Android 13 and newer), but nothing uses it until then.
- **How the switch for the steps works** (1.1.0, by part A): `Senses.steps(on)` takes the two step sensors on or off, and
  `senses_steps` in Blood opens or shuts the counting. It is shut from the start. While it is shut, `senses_push` refuses `steps`
  and `step`, `walk.blood` looks for no step, and both old counts are gone. A maker's own step counter under another name (`pedometer`,
  `oem_treadmill`) is not on the list, so it is never listened to.

## Philipi's phone

2510ERA8BG, Android 16. Read from its own report (1.1.0): gyroscope and accelerometer `icm4x6xx`, magnetometer `mmc56x3x`, light `stk_stk6a2x`, proximity,
step counter and detector ("pedometer"), gravity, movement and rotation worked out by the phone. **No barometer**, so 8 stays empty and 7 needs the
Height switch; it was on, and the height was felt. The compass, the light, the battery, the warmth and all the others gave sensible numbers.
**Still open:** the report was made with Steps on. That they are silent when the switch is off is shown on the virtual phone only.

## Tests

`sh tests/senses/run.sh` (Linux, needs `blood` and Python): 42 tests, then the finished library called the way Kotlin calls it.
They cover the scale of every channel, missing sensors and what takes their place, the compass beside a magnet, walking against
trembling, threads writing at once, no heap memory, and random wild readings with pauses that never make a channel move
faster than its limit.

`sh tests/senses/phone/build.sh out.apk` builds a wallpaper that only listens, with the real arm64 library, and
`tests/senses/phone/tour.py` leads it through everything on a virtual phone (about 4 minutes).

**Tried on Android 16** (Google's virtual phone, x86-64, which translates the arm64 library), 29 December 2026, all good:

- the library loads, Kotlin finds its functions (four then, five since 1.1.0), 10 of 10 sensors are heard (9 of them since 1.2.0, by Android's own list of listeners, see above), and the values are right for tilt,
  compass, a magnet nearby, light, cover, air pressure, battery, charger, power saver, volume, ringer, dark theme, heat and rotation
- screen off or another app on top: no listener is left. On again: the first picture is where the last one was, then it glides
- ten quick screen changes leave one listener and one thread
- after a minute of rest, when Android calls an app idle, the visible wallpaper still feels everything

The three switches were checked by part A on the same virtual phone: refused, allowed, screen off, turned off (`10-ENGINE.md`).

**Not tried yet:** the power drawn, the step count on a real walk, and Steps off on a real phone. The virtual phone has no step sensor and no real sound.
