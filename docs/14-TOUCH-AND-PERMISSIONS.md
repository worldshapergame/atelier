# Touch, and the three senses that need a yes

Part A, since version 1.0.0. Philipi's order of 2026-12-29: both the shape and its colours react to touch; location, steps and microphone may be used, but "make sure it's super safe so i cant get hacked and these things accessed through that".

`13-SENSES.md` (part D) describes all 24 senses, and these three among them.

## What each permission reads, and why it is safe

| Sense | Android's permission | What is read | What is never read |
|---|---|---|---|
| Height | location (exact, because the rough one comes without a height) | one number: metres above the sea | where the phone is. Latitude, longitude, speed and direction of the location are not looked at anywhere in the code |
| Steps | physical activity | how many steps the phone has counted | – |
| Loudness | microphone | one number, ten times a second: how strong the sound was | words, voices, music. A tenth of a second of sound lies in one small place of the memory, becomes the number and is overwritten with zeros. There is no recording and no file |

1. **The app cannot go online.** It does not ask for `INTERNET`. Android itself then refuses the whole app, its Kotlin and its Blood, any connection. So nothing it feels can be sent, not even by a mistake in the app. No analytics, no crash reports, no accounts, no code of anybody else that could do it.
2. **Off until you turn it on.** Each of the three has a switch in the app ("More senses"). Android asks in the moment the switch is turned on, never before.
3. **Off means off, at once.** The microphone is closed in that moment, even in the middle of a tenth of a second. The step counter is let go and its last count is dropped, and Atelier does not count steps by itself either (until 1.1.0 it did, from the movement). A search for the height is broken off. The permission also goes back to Android (Android 13 and newer): Android takes it when the app ends the next time, and until then its settings still show it as allowed, but nothing in Atelier uses it.
4. **Only while the picture can be seen.** When the screen goes off or another app covers the picture, all of it stops. For the screen Atelier does not even wait until Android hides the wallpaper: it hears "the screen goes off" itself and closes the microphone then. It opens nothing while the screen is off. The app does not ask for the location in the background, and it has no service that could listen in the background.
5. **You see it.** While the loudness is on, Android shows its green dot, and names Atelier when you tap on it. Nothing hides that. (Checked on Android 16: dot shown while on, gone after switching off. Screenshots leave the dot out.)
6. **Nothing is kept.** The only things the app writes are: the mode (Fractal or Dream), the three switches, the sliders, and the finished shaders for a quicker start. Android's backup is off.
7. **"Copy report" does not tell.** A report is made to be sent to somebody. For height, air pressure, steps and loudness it only says whether they are felt, never the numbers.
8. **Refused is fine.** Then the switch goes back to off, that sense stays quiet, and all else goes on.
9. **The build guards it.** `tools/build` stops if the finished app asks for any other permission than the five below, above all `INTERNET` or anything with `BACKGROUND`.

All permissions in the app: `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION` (Android wants both named), `ACTIVITY_RECOGNITION`, `RECORD_AUDIO`, and `ACCESS_NETWORK_STATE`. The last one asks nobody: it only says whether the phone is on Wi-Fi or mobile and how fast that is (channel 23). It cannot use the connection.

**No foreground service.** Android lets a visible live wallpaper use the microphone and the location, because the system itself holds it. So no service is needed that would keep running with a notification. If a phone does not allow it, the sense stays quiet while the wallpaper is shown, and "Copy report" says so ("Android keeps it silent").

## How it is made

- `Asked.kt` is the only file that touches these three. `Senses.kt` (part D) gets the app through a fence (`Asked.Fence`) that always answers "not allowed" when it asks for the location, so the height comes from one place only.
- **Height:** the last known place at once, then the exact one every ten minutes while the picture is seen; Android stops looking after 30 seconds by itself. The metres go to part D's `height`, so channel 7 works as `13-SENSES.md` says.
- **Steps:** one switch, off from the start, in both places where steps could come from: `Senses.steps(on)` takes the two step sensors of the phone on or off, and `senses_steps` in `native/senses` opens or shuts the counting from the movement. While it is shut, a reading of the step counter is refused even if one came. What is left of channel 11 is how lively the phone is moved, which is no step.
- **Loudness:** channel 17, `native/core/ear.blood`: x = how loud (0 a quiet room at -62 dB, 1 loud music at -12 dB), y = louder or quieter than usual, z = the usual, w = the microphone is on. The shape rocks with it (part B), and all colours turn a little (`engTouched`).
- Turning a sense on again right after turning it off may make Android ask once more later, because the permission was already given back.

## Touch

Fingers come from `WallpaperService.Engine.onTouchEvent` (the home screen hands its touches on) and from the window of the app. Both go through the same function (`Painter.touch`), so both answer in the same way. Home screens that only report a tap (`android.wallpaper.tap`) work too. In the app a short tap also shows or hides the buttons.

`native/core/touch.blood` turns fingers into calm numbers. Everything in it is a soft spring, so nothing starts or stops with a jerk, and a slow phone swings like a fast one.

| The finger | The shape | The colours |
|---|---|---|
| lies on the screen | swells towards you under it, up to 1.8 times as large, with its real detail | turn around it in soft rings |
| moves | is dragged along like rubber | the rings run outwards, faster with the finger |
| moves fast | stretches along the way | red and blue part along the way |
| speeds up, brakes, goes round a corner | whirls around the finger, waves go through all of it | the lamps lean, caustics shift (part C) |
| strokes past the side of the picture | the whole picture turns, like a wheel that gets a push | |
| lifts | swings back softly, within about a second and a half | turn back |

- **The rays are bent, not the picture** (`engBend` in `shaders/engine/preamble.glsl`). So under the finger there is new detail, not something enlarged and blurred. The memory of the picture before is moved in the same way (`engUnbend`), so nothing smears.
- **The whole fractal feels it too:** the finger is added to what the gyroscope (channel 0) and the movement (channel 3) say, inside their bounds. So B's shape twists and C's light leans, without a change in their files.
- **Neutral:** the colours are turned around the grey axis. What one place loses in red it gains in another colour, so none of the three gets more.
- Two fingers count, each for itself. Touches are not remembered; the report only says how many there were.
- The Dream answers too.

## Tests

- `native/core/touch_tests.blood` (9): nothing without a finger; holding and settling; the shortest tap; faster means more; turning left and right; no jump and no number out of bounds with wild fingers and nonsense; slow and fast phones agree; silence, talking, music and "off".
- `native/engine/contract_tests.blood`: a finger changes the shape and the light; loudness changes the shape.
- `tests/phone.py touch` and `tests/phone.py ask` on the virtual Android 16. What came out is in `10-ENGINE.md`.
- On a computer: `build/desk --out a.png --time 120 --finger 0.3,0.2,0.62 --finger 0,0.75,0.3` (seconds before the picture, then the place in parts of the width and height), `--loud 0.1`.
