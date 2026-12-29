# 13 · Senses

What the phone feels, as 24 calm channels of four numbers for the picture (`gSense[24]`).

| Where | What |
|---|---|
| `native/senses/` | the senses, in Blood. Works without Android: push readings by name, read the table |
| `android/app/src/main/java/com/brainiac/atelier/Senses.kt` | the only Kotlin: listens to the phone and passes raw numbers on |
| `tests/senses/` | the tests, and a test wallpaper for a virtual phone |

Pinned to **Blood 0.0.26**. No C, no C++, no Rust, no other packages. Nothing here needed C glue.

## Into the library (for the engine)

`blood build engine` keeps only the exports of the package `engine`. **The four functions `Senses.kt` calls then
go missing without any message from the build**; the app runs, logs `senses: no native library`, and feels nothing.
There are two ways to have them, and one is enough:

1. **Four entries in the engine.** Tried with `atelier/engine` at 5f0d827: all 12 entries are in the library and the
   engine's tests pass. Put this into `native/engine/phone/senses.blood`, and `"Java_com_brainiac_atelier_Senses_*"`
   into the `symbols` of `native/engine/package.blood`:

   ```
   namespace engine

   @export("Java_com_brainiac_atelier_Senses_senses_1open_1native")
   pub fn feel_open(env: u64, me: u64) -> u64 { let _ = (env, me); senses.senses_open() }

   @export("Java_com_brainiac_atelier_Senses_senses_1inbox_1native")
   pub fn feel_inbox(env: u64, me: u64, h: u64) -> u64 { let _ = (env, me); senses.senses_inbox(h) }

   @export("Java_com_brainiac_atelier_Senses_senses_1push_1native")
   pub fn feel_push(env: u64, me: u64, inbox: u64, key: u64, count: i32, a: f32, b: f32, c: f32, d: f32, e: f32, timestamp: f64) -> bool {
       let _ = (env, me)
       senses.inbox_take(inbox, key, count, a, b, c, d, e, timestamp)
   }

   @export("Java_com_brainiac_atelier_Senses_senses_1rate_1native")
   pub fn feel_rate(env: u64, me: u64, inbox: u64) -> i32 { let _ = (env, me); senses.inbox_rate(inbox) }
   ```

2. **`blood build app`** instead of `blood build engine`. It takes the exports of every package that stand in the
   namespace `app` or below. Mine do (`app.senses`, in `native/senses/jni.blood`); the engine's would have to move
   from `namespace engine` to one like `app.engine`.

To check a library: `llvm-nm -D --defined-only libatelier.so | grep Senses` must list four lines.

In `workspace.blood` the line `"native/engine/standin/senses"` becomes `"native/senses"`. Blood leaves packages below a
folder named `tests` out of libraries.

**Manifest.** Nothing is required. One line is worth adding, it asks the owner nothing:
`<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />` (channel 23, kind and speed of the connection).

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

- **w = 0 means the phone does not have it**, and x, y, z are 0 too. A channel that appears or goes away fades over
  1.2 s, so a shader may simply multiply by w. **Exceptions: in 5, 12 and 13 all four numbers are values**, and in 0 to 4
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
| 7 height | x = (m + 100) ÷ 9100, y = soft(change against the last 10 min ÷ 15 m), z = soft(climb ÷ 1.5 m/s), w known | `pressure`, and `height` | 0.8 s | x 0.3, y z 0.8 |
| 8 air pressure | x = (hPa − 300) ÷ 800, y = soft(change against the last 10 min ÷ 1.5 hPa), w known | `pressure` | 0.8 s | x 0.3, y 0.8 |
| 9 light | x = log₁₀(1 + lux) ÷ 5, w known | `light` | 0.5 s | 0.9 |
| 10 near | x = 1 covered, w known | `near` | 0.2 s | 3 |
| 11 steps | x = 1 − exp(−steps ÷ 10000), y = steps per s ÷ 3, z = liveliness, w known | own count, or `steps`, `step` | 1.0, 0.6, 0.5 s | 0.3, 0.8, 1.5 |
| 12 battery | level, (°C − 20) ÷ 30, charging 0 · 0.5 plugged but not charging · 1, plug 0 · 0.33 USB · 0.67 mains · 1 wireless | `battery` | 1.2 s | 0.4 |
| 13 time | phases: second in the minute, minute in the hour, hour in the day, day in the year | `clock`, then runs by itself | 0.3 s | 0.3 turns |
| 14 device | x = screen rotation ÷ 360 as phase, y = uprightness (0 flat, 1 upright), z = screen on, w = in use | `screen`, gravity | 0.3 s | 0.8, 1.5, 2.5, 2.5 |
| 15 sound | media volume, ringer 0 silent · 0.5 vibrate · 1 on, music playing, w known | `audio` | 0.3 s | 1.5 |
| 16 system | load, heat, memory in use, w known | `system`, `frame` | 1.0 s | 0.5 |
| 17 microphone | always zero, see below | – | – | – |
| 18 clock without wraps | sin of the second circle, sin of the minute circle, daylight (−1 midnight, 1 noon), w known | from 13 | as 13 | as 13 |
| 19 power | (V − 3) ÷ 1.5, soft(A ÷ 2) (+ in, − out), power saver, w known | `power` | 1.5 s | 0.4 |
| 20 uptime | 1 − exp(−seconds since boot ÷ a week), share of that time awake, 0, w known | `uptime` | 2.0 s | 0.2 |
| 21 room | screen brightness, dark theme, headphones, w known | `room` | 0.6 s | 0.9 |
| 22 everything else | up to 16 sensors nobody gave a name, blended, each against the most it has shown | `other` | 0.5 s | 0.8 |
| 23 connection | 0 none · 0.33 mobile · 0.67 Wi-Fi · 1 other, log₁₀(1 + Mbit/s) ÷ 4, free storage, w known | `link` | 1.5 s | 0.4 |

Channels 18 to 23 were spare in the design; this is what they are used for.

**Notes**

- **5**: with only `gamerot` the turn is smooth but its north is anywhere.
- **6**: north counts as reliable after 1 s of good signs (Android calls the field at least "medium", its own error is
  below 0.6 rad, the field is 20 to 75 µT) and stops after 2 s of bad ones (unreliable, above 1 rad, or below 12 or above
  110 µT: a magnet, a car). In between the last answer stands, so it never flickers. Lying flat, "ahead" is the top edge;
  held upright it is where the back looks. Looking straight up or down there is no heading and the last one stays.
- **7**: the height follows the weather, so y and z are the useful ones: they show a staircase. Without a barometer
  the height is the last known place, and then z stays 0.
- **10**: two borders (40 % and 70 % of the range, at most 5 cm) keep a hand at the edge from flickering.
- **11**: liveliness is 0 on a table, small in a quiet hand and near 1 when shaken.
- **16**: load is frame time ÷ budget if the engine pushes `frame`, else the app's share of one core. Heat is the largest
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
| `steps` `step` | steps since boot · none | step counter and detector, need a permission |
| `nudge` | none | significant motion |
| `height` | metres | last known place, needs a permission |
| `battery` | level 0..1, °C, charging, plug (as in channel 12) | battery broadcast |
| `power` | V, A (+ in), power saver | battery |
| `clock` | minute of the day, second, day of the year, days in the year | every 10 s, and when the owner changes it |
| `screen` | degrees, on, in use | display, on change |
| `audio` | volume 0..1, ringer (as in 15), music | once a second |
| `system` | load, thermal status 0..6, headroom, memory in use | every 5 s |
| `uptime` | seconds since boot, share awake | every 10 s |
| `room` | brightness, dark theme, headphones | every 5 s |
| `link` | kind (as in 23), Mbit/s, free storage 0..1 | once a minute |
| `other` | place 0..15, then up to three numbers | every sensor without a name |
| `frame` | frame time, budget (same unit) | nobody yet: the engine may push it |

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
  The magnetometer 10, all others at most 5. Unnamed ones are collected and come once a second.
- **Not visible or screen off: nothing listens.** Sensors, broadcasts and the one-second beat all end.
- Passed over: sensors that would wake the phone by themselves (except proximity, which many phones have only that way), and
  unnamed ones drawing more than 3 mA. Uncalibrated twins of a named sensor are skipped.

## Permissions

None is needed. Three things would need one that asks the owner:

| Would give | Permission | Without it |
|---|---|---|
| the phone's own step count (goes on with the screen off) | `ACTIVITY_RECOGNITION` | Atelier counts steps itself while it is visible |
| height on a phone without a barometer | location | channels 7 and 8 stay empty |
| sound of the room (channel 17) | `RECORD_AUDIO` | zero |

The first two work by themselves as soon as the app has the permission. **The microphone is a possible later addition**: it
needs the permission, shows Android's green dot all the time, and draws power.

## Philipi's phone

2510ERA8BG is a Redmi Note 15 Pro+ 5G. From public listings, not yet read from the phone itself: accelerometer and
gyroscope, magnetometer, light and proximity, gravity and the other calculated ones. **No barometer**, so 7 and 8 stay
empty without the location permission. `Senses.report()` will show the true list.

## Tests

`sh tests/senses/run.sh` (Linux, needs `blood` and Python): 40 tests, then the finished library called the way Kotlin calls it.
They cover the scale of every channel, missing sensors and what takes their place, the compass beside a magnet, walking against
trembling, threads writing at once, no heap memory, and random wild readings with pauses that never make a channel move
faster than its limit.

`sh tests/senses/phone/build.sh out.apk` builds a wallpaper that only listens, with the real arm64 library, and
`tests/senses/phone/tour.py` leads it through everything on a virtual phone (about 4 minutes).

**Tried on Android 16** (Google's virtual phone, x86-64, which translates the arm64 library), 29 December 2026, all good:

- the library loads, Kotlin finds its four functions, 10 of 10 sensors are heard, and the values are right for tilt,
  compass, a magnet nearby, light, cover, air pressure, battery, charger, power saver, volume, ringer, dark theme, heat and rotation
- screen off or another app on top: no listener is left. On again: the first picture is where the last one was, then it glides
- ten quick screen changes leave one listener and one thread
- after a minute of rest, when Android calls an app idle, the visible wallpaper still feels everything

**Not tried yet:** a real phone. So the true sensor list, the power drawn, the step count on a real walk and the compass in a real
room are still open. The virtual phone has no step sensor and no significant motion.
