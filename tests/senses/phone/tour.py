#!/usr/bin/env python3
"""Leads the test wallpaper through everything on a virtual phone and checks the table each time.

  tour.py [part ...]     parts: motion phone sound sleep turn rest (default: all, about 4 minutes)

First install the package of build.sh on an emulator and choose "Senses test" as live wallpaper of the home screen.
ADB is the command to reach it, for example ADB="adb -s emulator-5554". Do not use a real phone: it changes settings.
"""
import math
import os
import re
import shlex
import subprocess
import sys
import time

ADB = shlex.split(os.environ.get('ADB', 'adb'))
PACKAGE = 'com.brainiac.atelier.sensestest'
failed = []


def adb(*a):
    r = subprocess.run([*ADB, *a], capture_output=True, text=True, timeout=60)
    return r.stdout + r.stderr


def shell(command):
    return adb('shell', command)


def emulator(*commands):
    for c in commands:
        adb('emu', *c.split())


def pictures():
    """Every line the wallpaper wrote: time, the 96 numbers, the largest step since the line before and where."""
    found = []
    for line in adb('logcat', '-d', '-v', 'epoch', '-s', 'probe:I').splitlines():
        m = re.match(r'\s*([\d.]+)\s.*probe\s*: (.*) \| (\S+) (\d+)$', line)
        if m and len(m[2].split()) == 96:
            found.append((float(m[1]), [float(x) for x in m[2].split()], float(m[3]), int(m[4])))
    return found


def channel(i):
    return pictures()[-1][1][4 * i:4 * i + 4]


def clock():
    """The phone's own clock: it may differ from ours."""
    return float(shell('date +%s.%N'))


def largest_step(since):
    """What moved most between two pictures."""
    step, where = max(((p[2], p[3]) for p in pictures() if p[0] > since), default=(0, 0))
    print(f'     largest step between two pictures: {step:.3f} (channel {where // 4}, {"xyzw"[where % 4]})')


def state():
    return adb('logcat', '-d', '-s', 'atelier:I').splitlines()[-1].split('senses: ')[-1]


def listeners():
    t = shell('dumpsys sensorservice')
    a = t.index('open event connections')
    return t[a:t.index('open direct', a)].count('com.brainiac.atelier.Senses')


def check(name, good, got=''):
    print('ok  ' if good else 'FAIL', name, '' if good else got, flush=True)
    if not good:
        failed.append(name)


def near(values, wanted, by=0.03):
    return all(w is None or abs(v - w) < by for v, w in zip(values, wanted))


def motion():
    begun = clock()
    emulator('sensor set acceleration 0:0:9.80665', 'sensor set magnetic-field 0:22:-42')
    time.sleep(8)
    check('flat, the top edge north', near(channel(2), [0, 0, 1, 1]) and near(channel(6), [0, None, 1, 1], 0.06) and channel(14)[1] < 0.05, (channel(2), channel(6)))
    emulator('sensor set magnetic-field -22:0:-42')
    time.sleep(8)
    check('the top edge east', near(channel(6), [-1, 0.25, 0, 1], 0.12), channel(6))
    emulator('sensor set magnetic-field 300:0:0')
    time.sleep(4)
    check('a magnet: north is not reliable', channel(6)[3] < 0.05, channel(6))
    emulator('sensor set magnetic-field 0:22:-42', 'sensor set light 800', 'sensor set proximity 0', 'sensor set pressure 900')
    time.sleep(8)
    check('north again', near(channel(6), [0, None, 1, 1], 0.1), channel(6))
    check('light', abs(channel(9)[0] - math.log10(801) / 5) < 0.01, channel(9))
    check('covered', channel(10)[0] > 0.95, channel(10))
    check('air pressure and height', near(channel(8), [0.75], 0.02) and near(channel(7), [0.12], 0.02), (channel(7), channel(8)))
    emulator('sensor set proximity 10', 'sensor set gyroscope 1:0:0', 'sensor set pressure 1013.25')
    time.sleep(3)
    check('uncovered, turning', channel(10)[0] < 0.05 and near(channel(0), [0.316, 0, 0, 0.316]), (channel(10), channel(0)))
    emulator('sensor set gyroscope 0:0:0')
    largest_step(begun)


def phone():
    begun = clock()
    emulator('power capacity 35', 'power ac off', 'power status discharging')
    shell('cmd uimode night yes; settings put system screen_brightness 255; cmd power set-mode 1')
    time.sleep(9)
    check('battery at 35 %, no charger', near(channel(12), [0.35, None, 0, 0]), channel(12))
    check('current flows out, power saver', channel(19)[1] < 0 and channel(19)[2] > 0.9, channel(19))
    check('dark theme, bright screen', near(channel(21), [1, 1, None, 1]), channel(21))
    shell('cmd power set-mode 0; cmd uimode night no; settings put system screen_brightness 102; cmd thermalservice override-status 3')
    emulator('power ac on', 'power status charging', 'power capacity 100')
    time.sleep(9)
    check('charging', near(channel(12), [1, None, 1, 0.67]), channel(12))
    check('hot', channel(16)[1] > 0.95, channel(16))
    shell('cmd thermalservice reset')
    largest_step(begun)


def sound():
    for key, ringer, mode in (('VOLUME_UP', 0.5, 'VIBRATE'), ('VOLUME_DOWN', 0, 'SILENT'), ('VOLUME_UP', 1, 'NORMAL')):
        shell(f'cmd audio set-ringer-mode {mode}; input keyevent ' + ' '.join([key] * 6))
        time.sleep(4)
        volume = int(re.search(r'volume is (\d+)', shell('cmd media_session volume --stream 3 --get'))[1])
        check(f'volume {volume} of 15, ringer {mode.lower()}', near(channel(15), [volume / 15, ringer, 0, 1]), channel(15))


def sleep():
    shell('input keyevent SLEEP')
    time.sleep(4)
    check('screen off: nothing listens', state() == 'asleep' and listeners() == 0, (state(), listeners()))
    last = pictures()[-1]
    emulator('sensor set acceleration 0:9.80665:0')         # turned while it sleeps
    time.sleep(3)
    check('no pictures meanwhile', pictures()[-1][0] == last[0])
    shell('input keyevent WAKEUP; wm dismiss-keyguard')
    time.sleep(6)
    first = next(p for p in pictures() if p[0] > last[0])
    apart = max(abs(a - b) for i, (a, b) in enumerate(zip(first[1], last[1])) if i // 4 not in (13, 18))
    check('the first picture after it is where the last one was', apart < 0.06, apart)
    check('then it glides to the new position', state().startswith('listening') and near(channel(2), [0, 1, 0, 1]), (state(), channel(2)))
    largest_step(last[0])
    emulator('sensor set acceleration 0:0:9.80665')
    shell('am start -a android.settings.SETTINGS')
    time.sleep(4)
    check('another app on top: nothing listens', state() == 'asleep' and listeners() == 0, (state(), listeners()))
    shell('input keyevent HOME')
    time.sleep(3)
    check('back home: one listener', state().startswith('listening') and listeners() == 1, (state(), listeners()))
    shell('for i in 1 2 3 4 5 6 7 8 9 10; do input keyevent SLEEP; input keyevent WAKEUP; done; wm dismiss-keyguard')
    time.sleep(4)
    names = shell(f'cat /proc/$(pidof {PACKAGE})/task/*/comm').split()
    check('ten quick changes: still one listener and one thread', listeners() == 1 and names.count('senses') == 1 and names.count('picture') == 1, listeners())


def turn():
    shell('wm fixed-to-user-rotation enabled; wm user-rotation lock 1')
    time.sleep(5)
    check('the screen a quarter round', near(channel(14), [0.25, None, 1, 1]), channel(14))
    shell('wm user-rotation lock 0; wm fixed-to-user-rotation default')
    time.sleep(4)
    x = channel(14)[0]
    check('and back', min(x, 1 - x) < 0.02, x)


def rest():
    """Android calls an app idle after a minute. The wallpaper must go on feeling."""
    time.sleep(70)
    every = re.search(r'\+ 0x00000000 .*?samplingPeriod= *(\d+)us.*Senses', shell('dumpsys sensorservice'))[1]
    check('fewer readings while it lies still', every == '80000', every)
    emulator('sensor set light 20000', 'sensor set acceleration 0:0:-9.80665')
    time.sleep(6)
    check('after a minute of rest it still feels', near(channel(9), [0.86], 0.02) and near(channel(2), [0, 0, -1, 1]), (channel(9), channel(2)))
    emulator('sensor set light 0', 'sensor set acceleration 0:0:9.80665')


def main():
    parts = {f.__name__: f for f in (motion, phone, sound, sleep, turn, rest)}
    shell('logcat -G 16M; input keyevent WAKEUP; wm dismiss-keyguard; input keyevent HOME')
    time.sleep(3)
    for name in sys.argv[1:] or parts:
        print(f'── {name}', flush=True)
        parts[name]()
    pid = shell(f'pidof {PACKAGE}').strip()
    crashes = [line for line in adb('logcat', '-d', '--pid', pid, '*:E').splitlines() if 'AndroidRuntime' in line or 'JNI' in line or 'atelier' in line]
    check('no errors in the log', not crashes, crashes[:5])
    sys.exit('FAILED: ' + ', '.join(failed) if failed else 0)


if __name__ == '__main__':
    main()
