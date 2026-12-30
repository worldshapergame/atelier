#!/usr/bin/env python3
"""Tries the app on a virtual phone with Android 16. Taken from Kontinuum, by the same author, and changed.

  phone.py on                 starts the phone (needs Linux with /dev/kvm, 3 GB of memory, 3 GB in the temporary folder). It ends by itself 20 minutes after its last use
  phone.py try [folder]       installs the newest build/atelier-*.apk, opens it, changes the mode, copies the report, sets it as wallpaper, and takes pictures of all that
  phone.py show [folder]      the same, but every picture is drawn as a phone draws it that manages 120 a second (slow motion): so sharp is it on a fast phone
  phone.py morph [folder]     after `try`: four pictures of the home screen, 50 seconds apart
  phone.py feel [folder]      after `try`: tilts, lights, covers and shakes the virtual phone, and takes a picture of the home screen each time
  phone.py touch [folder]     after `try`: fingers on the window and on the home screen, at different places and speeds, and a picture of each
  phone.py ask [folder]       after `try`: turns on the senses that need a permission, once refused and once allowed, and looks what Android says about it
  phone.py live [rounds]      after `try`: screen off and on, app in front and away, again and again, and watches the memory
  phone.py off                ends the phone and deletes everything about it

It is the same APK as for the real phone: this Android translates its ARM code. The graphics chip is made of software, so the speeds say nothing about a real phone.
"""
import json
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import fetch_toolchain

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / 'build'

HOME = Path(tempfile.gettempdir()) / f'atelier-phone-{os.getuid()}'
STATE, USED, LOG = HOME / 'state.json', HOME / 'used', HOME.with_name(HOME.name + '.log')
APP = 'com.brainiac.atelier'
NOT_NEEDED = ' '.join('com.google.android.' + n for n in 'gms gsf googlequicksearchbox inputmethod.latin as as.oss apps.photos youtube apps.messaging apps.maps gm calendar contacts dialer apps.docs apps.youtube.music apps.restore configupdater tts apps.wellbeing deskclock projection.gearhead adservices.api odad healthconnect.controller partnersetup onetimeinitializer apps.safetyhub'.split())
ALONE = 20 * 60                        # seconds without use, then it ends
MEMORY = 1792                          # MB for the virtual phone. With the graphics chip made of software beside it, it takes about 3 GB of this computer
CONFIG = """AvdId=atelier
PlayStore.enabled=false
abi.type=x86_64
avd.ini.encoding=UTF-8
fastboot.forceColdBoot=yes
hw.accelerometer=yes
hw.gyroscope=yes
hw.audioInput=yes
hw.battery=yes
hw.camera.back=none
hw.camera.front=none
hw.cpu.arch=x86_64
hw.cpu.ncore=CORES
hw.gps=yes
hw.gpu.enabled=yes
hw.gpu.mode=lavapipe
hw.keyboard=yes
hw.lcd.density=280
hw.lcd.height=1560
hw.lcd.width=720
hw.mainKeys=no
hw.ramSize=2048
hw.sdCard=no
hw.sensors.orientation=yes
image.sysdir.1=system-images/image/google_apis/x86_64/
tag.id=google_apis
"""


def state():
    try:
        now = json.loads(STATE.read_text())
        os.kill(now['pid'], 0)
        return now
    except (OSError, ValueError):
        return None


def environment(port=None):
    env = dict(os.environ, HOME=str(HOME / 'home'), ANDROID_SDK_ROOT=str(HOME / 'sdk'), ANDROID_HOME=str(HOME / 'sdk'), ANDROID_AVD_HOME=str(HOME / 'avd'),
               ANDROID_USER_HOME=str(HOME / 'home/.android'), LD_LIBRARY_PATH=str(HOME / 'lib'))
    if port:
        env['ANDROID_ADB_SERVER_PORT'] = str(port)
    return env


# ── The virtual phone ───────────────────────────────────────────────────────────────────

def free_ports():
    """The number of the phone (even) and the port of our own adb."""
    def free(port):
        with socket.socket() as s:
            return s.connect_ex(('127.0.0.1', port)) != 0
    phone = next(p for p in range(5554, 5680, 2) if free(p) and free(p + 1))
    return phone, next(p for p in range(5137, 5400) if free(p))


def switch_on():
    if state():
        return print('the virtual phone is on already')
    if sys.platform != 'linux' or not os.access('/dev/kvm', os.W_OK):
        sys.exit('The virtual phone needs Linux with /dev/kvm that you may use. Put a real phone on the cable instead.')
    shutil.rmtree(HOME, ignore_errors=True)
    emulator, image = fetch_toolchain.path('emulator'), fetch_toolchain.path('android-16')
    avd = HOME / 'avd/atelier.avd'
    for folder in (avd, HOME / 'home/.android', HOME / 'lib', HOME / 'sdk/platforms', HOME / 'sdk/system-images/image/google_apis'):
        folder.mkdir(parents=True)
    (HOME / 'sdk/system-images/image/google_apis/x86_64').symlink_to(image)
    (HOME / 'sdk/emulator').symlink_to(emulator)
    (HOME / 'sdk/platform-tools').symlink_to(fetch_toolchain.path('adb'))
    x11 = fetch_toolchain.path('lavapipe') / 'usr/lib/x86_64-linux-gnu'
    for name in ('libX11.so.6', 'libX11-xcb.so.1', 'libxcb.so.1', 'libXau.so.6', 'libXdmcp.so.6', 'libbsd.so.0', 'libmd.so.0', 'libXext.so.6'):
        (HOME / 'lib' / name).symlink_to(x11 / name)
    (HOME / 'avd/atelier.ini').write_text(f'avd.ini.encoding=UTF-8\npath={avd}\ntarget=android-36\n')
    (avd / 'config.ini').write_text(CONFIG.replace('CORES', '2') + f'target=android-36\n')
    with open(avd / 'userdata-qemu.img', 'wb') as f:      # by itself the emulator insists on 7 GB of free space
        f.truncate(2500 << 20)
    subprocess.run(['mke2fs', '-q', '-t', 'ext4', '-F', '-L', 'data', avd / 'userdata-qemu.img'], check=True, env=dict(os.environ, PATH=os.environ['PATH'] + ':/usr/sbin:/sbin'))
    USED.touch()
    number, port = free_ports()
    command = [emulator / 'emulator', '-avd', 'atelier', '-no-window', '-no-audio', '-no-boot-anim', '-no-snapshot', '-no-metrics', '-gpu', 'lavapipe', '-accel', 'on',
               '-port', str(number), '-camera-back', 'none', '-camera-front', 'none',
               '-qemu', '-m', str(MEMORY)]                 # the emulator itself never gives less than 2560
    guard = subprocess.Popen([sys.executable, __file__, '--guard', json.dumps([str(c) for c in command]), str(port)], start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=open(LOG, 'w'), stderr=subprocess.STDOUT, env=environment(port))
    STATE.write_text(json.dumps({'pid': guard.pid, 'serial': f'emulator-{number}', 'port': port}))
    phone = Device(f'emulator-{number}', port)
    print('starting Android 16 …', flush=True)
    begun = time.time()
    while time.time() - begun < 1200:                     # 40 s on a quick computer; where each step out of a virtual machine is dear, many minutes
        time.sleep(0.5)
        if guard.poll() is not None:
            sys.exit('the virtual phone does not start:\n' + LOG.read_text()[-3000:])
        if phone.shell('getprop sys.boot_completed', check=False).strip() == '1':
            print(f'started in {time.time() - begun:.0f} s', flush=True)
            break
    else:
        switch_off()
        sys.exit('the virtual phone did not start within 20 minutes')
    # Nothing that covers the picture or slows it down. Bluetooth does not work in here, and Android would complain about it again and again.
    phone.shell('settings put global hide_error_dialogs 1; settings put secure immersive_mode_confirmations confirmed; settings put system accelerometer_rotation 0; '
                'settings put global window_animation_scale 0; settings put global transition_animation_scale 0; settings put global animator_duration_scale 0; '
                'cmd bluetooth_manager disable; cmd bluetooth_manager wait-for-state:STATE_OFF || true')
    phone.shell(f'for p in {NOT_NEEDED} com.android.vending; do pm disable-user --user 0 $p; done', check=False)       # they eat half of the memory         # a slow computer may take longer than Android waits


def guard(command, port):
    """Runs beside the virtual phone and ends it when nobody uses it any more."""
    Path('/proc/self/oom_score_adj').write_text('1000')   # when memory runs out, this one goes and nothing else on this computer
    phone = subprocess.Popen(json.loads(command))
    signal.signal(signal.SIGTERM, lambda *_: phone.terminate())
    while phone.poll() is None:
        time.sleep(1)
        if time.time() - (USED.stat().st_mtime if USED.exists() else 0) > ALONE:
            phone.terminate()
    print('the virtual phone ended with', phone.returncode, flush=True)
    subprocess.run([fetch_toolchain.path('adb') / 'adb', 'kill-server'], env=environment(port))
    shutil.rmtree(HOME, ignore_errors=True)


def switch_off():
    now = state()
    if now:
        os.kill(now['pid'], signal.SIGTERM)
        for _ in range(150):
            if not HOME.exists():
                break
            time.sleep(0.1)


class Device:
    """The virtual phone, as adb sees it."""

    def __init__(self, serial, port=None):
        self.serial, self.env = serial, environment(port) if port else dict(os.environ)
        self.command = [str(fetch_toolchain.path('adb') / 'adb'), '-s', serial]

    def adb(self, *args, check=True, raw=False):
        if HOME.exists():
            USED.touch()
        run = subprocess.run([*self.command, *map(str, args)], capture_output=True, env=self.env, stdin=subprocess.DEVNULL)
        if check and run.returncode:
            raise RuntimeError(f'adb {" ".join(map(str, args))[:200]}: {(run.stdout + run.stderr).decode(errors="replace")[:2000]}')
        return run.stdout if raw else run.stdout.decode(errors='replace').replace('\r\n', '\n')

    def shell(self, line, **options):
        return self.adb('shell', line, **options)

    def shot(self, file):
        file.write_bytes(self.adb('exec-out', 'screencap', '-p', raw=True))

    def picture(self, file, seconds=0):
        """A picture in which the fractal must be seen. Waits up to so many seconds for it; black or all the same is a failure."""
        end = time.time() + seconds
        while True:
            raw = self.adb('exec-out', 'screencap', raw=True)
            width, height = struct.unpack('<II', raw[:8])
            points = raw[-width * height * 4:][width * 4 * (height // 8):width * 4 * (height * 5 // 8)][1::4 * 37]     # the green of some points above the buttons
            middle = sum(points) / len(points)
            spread = (sum((p - middle) ** 2 for p in points) / len(points)) ** 0.5
            if (middle > 8 and spread > 8) or time.time() > end:
                break
            time.sleep(1)
        self.shot(file)
        print(f'{file.name}: brightness {middle:.0f}, contrast {spread:.0f} of 255', flush=True)
        if middle <= 8 or spread <= 8:
            print(self.log()[-6000:])
            sys.exit(f'FAILED: no picture in {file.name}')

    def log(self):
        return self.adb('logcat', '-d', '-v', 'tag', '-s', 'atelier:V', 'AndroidRuntime:E', 'libc:F', 'DEBUG:F', check=False)

    def words(self):
        """What is on the screen: [(text, x, y)]."""
        for _ in range(5):
            self.shell('uiautomator dump /sdcard/ui.xml', check=False)
            tree = self.shell('cat /sdcard/ui.xml', check=False)
            if '<node' in tree:
                break
            time.sleep(1)
        return [(t or d, (int(a) + int(c)) // 2, (int(b) + int(e)) // 2) for t, d, a, b, c, e in re.findall(r'<node[^>]*? text="([^"]*)"[^>]*?content-desc="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', tree)]


    def memory(self):
        """MB of the app: (all, of the program itself)."""
        said = self.shell(f'dumpsys meminfo {APP}', check=False)
        a, b = re.search(r'TOTAL PSS:\s+(\d+)', said), re.search(r'Native Heap\s+(\d+)', said)
        return (int(a.group(1)) // 1024 if a else 0, int(b.group(1)) // 1024 if b else 0)


def device():
    now = state()
    if not now:
        sys.exit('start the phone first: phone.py on')
    return Device(now['serial'], now['port'])


def newest():
    return max(BUILD.glob('atelier-*.apk'), key=lambda f: f.stat().st_mtime)


def well(phone):
    said = phone.log()
    # only the app itself counts: the tool that reads the screen for these tests sometimes ends badly too
    if re.search(rf'FATAL EXCEPTION[^\n]*\n[^\n]*Process: {re.escape(APP)}\b|Fatal signal[^\n]*(atelier|picture)|>>> {re.escape(APP)}|the engine stopped|stopped:|no picture:|could not be kept', said):
        print(said[-6000:])
        sys.exit('FAILED: the app broke')
    return said


def calm(seconds=150):
    """Right after its start the virtual phone is so busy that parts of Android itself stop answering. Waits until this computer has time again."""
    def times():
        numbers = [int(x) for x in Path('/proc/stat').read_text().split('\n', 1)[0].split()[1:9]]
        return sum(numbers), numbers[3] + numbers[4]
    end = time.time() + seconds
    while time.time() < end:
        all_, free = times()
        time.sleep(4)
        all2, free2 = times()
        if free2 - free > 0.5 * (all2 - all_):
            return
    print('the virtual phone is still busy')


def install(phone):
    phone.adb('install', '-r', newest())
    phone.shell(f'pm clear {APP}; logcat -c')


def wait_for(phone, words, seconds=30, must=True):
    """The place of these words, as soon as they are there. The virtual phone is slow."""
    end = time.time() + seconds
    while time.time() < end:
        for text, x, y in phone.words():
            if words.lower() in text.lower():
                return x, y
        time.sleep(1)
    if must:
        sys.exit(f'FAILED: {words!r} never came')


def press(phone, words, then=None):
    """Taps on these words. With `then` again and again until those words come: a busy virtual phone loses taps."""
    for _ in range(4):
        place = wait_for(phone, words, must=not then)
        if place:
            phone.shell(f'input tap {place[0]} {place[1]}')
        if not then or wait_for(phone, then, 12, must=False):
            return
    sys.exit(f'FAILED: {then!r} did not come after {words!r}')


def is_set(phone):
    return f'mWallpaperComponent=ComponentInfo{{{APP}/' in phone.shell('dumpsys wallpaper')


def attempt(folder, fast=0):
    """`fast`: pictures a second of the phone it plays, 0: as fast as it really is."""
    phone = device()
    folder.mkdir(parents=True, exist_ok=True)
    wait = 50 if fast else 8            # in slow motion a sharp picture needs about 30 small ones
    calm()
    phone.shell(f'setprop debug.atelier.fast {fast}')
    install(phone)
    calm()
    print(phone.shell(f'am start -W -n {APP}/.AtelierActivity | grep TotalTime').strip(), 'ms until the window is there')
    wait_for(phone, 'Mode: Fractal')
    time.sleep(wait)
    phone.picture(folder / 'window.png', 20)
    press(phone, 'Mode: Fractal', then='Mode: Dream')
    time.sleep(wait)
    phone.picture(folder / 'window-dream.png', 20)
    press(phone, 'Mode: Dream', then='Mode: Fractal')
    press(phone, 'Copy report')
    time.sleep(1)
    print(phone.shell('logcat -d -s atelier-report:I -v raw'))
    press(phone, 'Set as wallpaper', then='Set wallpaper')
    time.sleep(wait + 4)
    phone.picture(folder / 'preview.png', 20)
    press(phone, 'Set wallpaper', then='Home screen and lock screen')
    press(phone, 'Home screen and lock screen')
    time.sleep(5)
    phone.shell('input keyevent HOME')
    time.sleep(wait)
    phone.picture(folder / 'home.png', 20)
    well(phone)
    if not is_set(phone):
        sys.exit('FAILED: it is not the wallpaper')
    print('it is the wallpaper of the home screen and the lock screen; memory (all, native) MB', phone.memory())


# what the virtual phone feels: (name, what its console is told)
FEELINGS = [
    ('lies still in a dim room', ['acceleration 0:0:9.80665', 'gyroscope 0:0:0', 'magnetic-field 0:22:-42', 'light 80', 'proximity 10', 'pressure 1013.25']),
    ('tilted', ['acceleration 5.5:7.5:3', 'magnetic-field -22:10:-35']),
    ('in the sun', ['acceleration 0:0:9.80665', 'magnetic-field 0:22:-42', 'light 40000']),
    ('covered', ['light 0', 'proximity 0']),
]


def morph(folder):
    phone = device()
    if not is_set(phone):
        sys.exit('first: phone.py try')
    folder.mkdir(parents=True, exist_ok=True)
    phone.shell('input keyevent HOME')
    for i in range(4):
        time.sleep(50 if i else 5)
        phone.picture(folder / f'morph-{i + 1}.png')
        print(f'picture {i + 1}', flush=True)
    well(phone)


def feel(folder):
    phone = device()
    if not is_set(phone):
        sys.exit('first: phone.py try')
    folder.mkdir(parents=True, exist_ok=True)
    phone.shell('input keyevent HOME')
    for i, (name, orders) in enumerate(FEELINGS):
        for o in orders:
            phone.adb('emu', 'sensor', 'set', *o.split())
        time.sleep(12)
        phone.picture(folder / f'feel-{i + 1}.png')
        print(name, flush=True)
    for o in FEELINGS[0][1]:
        phone.adb('emu', 'sensor', 'set', *o.split())
    well(phone)
    phone.shell(f'am start -W -n {APP}/.AtelierActivity >/dev/null; logcat -c')
    press(phone, 'Copy report')
    time.sleep(1)
    print(phone.shell('logcat -d -s atelier-report:I -v raw'))
    phone.shell('input keyevent HOME')


def end_it(phone):
    """The process of the app ends, as when Android needs its memory. (Not `am force-stop`: that takes the wallpaper away, on every Android.)"""
    phone.shell(f'su 0 kill -9 $(pidof {APP})', check=False)


def apart(a, b, box=(0.0, 0.05, 1.0, 0.62)):
    """Which part of this piece of the screen (left, top, right, bottom) is clearly another in two pictures, in percent."""
    import subprocess as sp
    def points(file):
        return sp.run(['ffmpeg', '-v', 'error', '-i', file, '-vf', f'crop=iw*{box[2] - box[0]}:ih*{box[3] - box[1]}:iw*{box[0]}:ih*{box[1]},scale=72:-1:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, stdin=sp.DEVNULL).stdout
    x, y = points(a), points(b)
    n = len(x) // 3
    return round(100 * sum(sum(abs(x[i * 3 + k] - y[i * 3 + k]) for k in range(3)) > 45 for i in range(n)) / max(n, 1))


STROKES = [                            # name, from x y, to x y (parts of the screen), ms, seconds until the picture is taken
    ('swipe-slow', 0.25, 0.42, 0.75, 0.30, 2500, 1.6),
    ('swipe-fast', 0.20, 0.45, 0.80, 0.25, 350, 0.5),
    ('swipe-right-side', 0.85, 0.15, 0.80, 0.55, 700, 0.7),
    ('swipe-left-side', 0.15, 0.15, 0.20, 0.55, 700, 0.7),
]


def touch(folder):
    """Sharp pictures in slow motion: each small picture counts for a tenth of a second."""
    phone = device()
    if not is_set(phone):
        sys.exit('first: phone.py try')
    folder.mkdir(parents=True, exist_ok=True)
    wide, high = 720, 1560
    phone.shell('setprop debug.atelier.fast 10; input keyevent HOME')
    end_it(phone)
    time.sleep(12)
    phone.shell(f'logcat -c; am start -W -n {APP}/.AtelierActivity >/dev/null')
    wait_for(phone, 'Mode: ')
    phone.shell(f'input tap {wide // 2} {high // 4}')                  # hides the buttons
    time.sleep(14)

    def shot(name, before=None):
        phone.picture(folder / f'touch-{name}.png')
        if before:
            print(f'   clearly another than before: {apart(folder / f"touch-{before}.png", folder / f"touch-{name}.png")} %', flush=True)
    shot('window-0-still')
    time.sleep(3)
    shot('window-0-before', 'window-0-still')                        # nobody touches: so much changes by itself in this time
    phone.shell(f'input motionevent DOWN {wide // 2} {int(high * 0.35)}')
    time.sleep(3)
    shot('window-1-held', 'window-0-before')
    phone.shell(f'input motionevent UP {wide // 2} {int(high * 0.35)}')
    time.sleep(12)
    last = 'window-2-after'
    shot(last, 'window-0-before')
    for i, (name, x, y, x2, y2, ms, wait) in enumerate(STROKES):
        run = subprocess.Popen([*phone.command, 'shell', f'input swipe {int(x * wide)} {int(y * high)} {int(x2 * wide)} {int(y2 * high)} {ms}'], env=phone.env, stdin=subprocess.DEVNULL)
        time.sleep(wait)
        shot(f'window-{i + 3}-{name}', last)
        run.wait()
        time.sleep(9)
        last = f'window-{i + 3}-settled'
        shot(last)
    well(phone)
    phone.shell('input keyevent HOME')
    time.sleep(8)
    shot('home-0-still')
    time.sleep(1)
    shot('home-0-before', 'home-0-still')
    phone.shell(f'input tap {wide // 2} {int(high * 0.45)}')
    shot('home-1-tap', 'home-0-before')
    time.sleep(8)
    shot('home-2-after')
    for name, order in (('home-3-swipe', f'input swipe {int(wide * 0.8)} {int(high * 0.5)} {int(wide * 0.2)} {int(high * 0.35)} 600'), ):
        run = subprocess.Popen([*phone.command, 'shell', order], env=phone.env, stdin=subprocess.DEVNULL)
        time.sleep(0.7)
        shot(name, 'home-2-after')
        run.wait()
    time.sleep(6)
    phone.shell(f'input keyevent HOME; logcat -c; am start -W -n {APP}/.AtelierActivity >/dev/null; sleep 2; input tap {wide // 2} {high // 4}')      # shows the buttons again
    press(phone, 'Copy report')
    time.sleep(1)
    said = phone.shell('logcat -d -s atelier-report:I -v raw')
    print('\n'.join(l for l in said.split('\n') if re.match(r'Touches|Pictures a|Calculated|Between|The app|Problem', l)))
    felt = re.search(r'Touches felt: (\d+)', said)
    if not felt or int(felt.group(1)) < 8:
        sys.exit('FAILED: the picture did not feel all touches')
    well(phone)
    phone.shell('input keyevent HOME; setprop debug.atelier.fast 0')
    end_it(phone)
    time.sleep(8)
    if not is_set(phone):
        sys.exit('FAILED: it is not the wallpaper any more')


def ask(folder):
    """The senses that need a yes: first refused, then allowed. What counts is what Android itself says."""
    phone = device()
    if not is_set(phone):
        sys.exit('first: phone.py try')
    folder.mkdir(parents=True, exist_ok=True)

    def granted():
        said = phone.shell(f'dumpsys package {APP}')
        return sorted({n for n, yes in re.findall(r'android\.permission\.(\w+): granted=(true|false)', said) if yes == 'true'} - {'ACCESS_NETWORK_STATE'})

    def recording():
        """What Android says about who listens to the microphone: '' nobody."""
        said = phone.shell('dumpsys audio', check=False)
        part = said[said.find('RecordActivityMonitor'):][:6000]
        now = [l.strip() for l in part.split('\n') if APP in l and l.strip().startswith('session:')]           # the other lines tell what was, not what is
        return ' | '.join(now)

    def report():
        phone.shell(f'logcat -c; am start -W -n {APP}/.AtelierActivity >/dev/null')
        for _ in range(3):
            if wait_for(phone, 'Copy report', 6, must=False):
                break
            press(phone, 'Back')
        press(phone, 'Copy report')
        time.sleep(1)
        said = phone.shell('logcat -d -s atelier-report:I -v raw')
        return '\n'.join(l for l in said.split('\n') if re.match(r' (7|8|11|17) |Asked|The app|Problem', l))

    def walk(seconds):
        """Somebody walks with the phone: up and down, twice a second. The virtual phone has no step counter, so this is what Atelier counts itself."""
        end = time.time() + seconds
        while time.time() < end:
            for g in (13.5, 6.0):
                phone.adb('emu', 'sensor', 'set', 'acceleration', f'0:{g}:0', check=False)
                time.sleep(0.22)
        phone.adb('emu', 'sensor', 'set', 'acceleration', '0:9.81:0', check=False)
    walk(12)
    said = report()
    print(said)
    if ' 11 steps: no steps' not in said:
        sys.exit('FAILED: it counts steps, and nobody switched them on')
    phone.shell('input keyevent HOME; sleep 1')
    asked = sorted(set(re.findall(r'android\.permission\.(\w+)', phone.shell(f'dumpsys package {APP}').split('requested permissions:')[1].split('install permissions')[0])))
    print('Android knows these wishes of the app:', ', '.join(asked))
    if 'INTERNET' in asked or any('BACKGROUND' in a or 'FOREGROUND' in a for a in asked):
        sys.exit('FAILED: too many permissions')
    if granted():
        sys.exit(f'FAILED: it already may do {granted()}')
    phone.shell(f'logcat -c; am start -W -n {APP}/.AtelierActivity >/dev/null')
    press(phone, 'More senses', then='Loudness')
    phone.shot(folder / 'ask-1-page.png')
    press(phone, 'Loudness', then='allow')
    phone.shot(folder / 'ask-2-android-asks.png')
    place = next((x, y) for t, x, y in phone.words() if re.fullmatch(r"Don.{1,6}t allow", t))
    phone.shell(f'input tap {place[0]} {place[1]}')
    time.sleep(4)
    print('refused: may', granted() or 'nothing', '| microphone:', recording() or 'nobody listens')
    phone.picture(folder / 'ask-3-refused.png')
    well(phone)
    for sense, yes in (('Loudness', 'While using the app'), ('Height', 'While using the app'), ('Steps', 'Allow')):
        press(phone, sense, then=yes)
        x, y = next((x, y) for t, x, y in phone.words() if t.lower() == yes.lower())
        phone.shell(f'input tap {x} {y}')
        time.sleep(4)
        print(f'{sense} allowed: may {granted()}', flush=True)
    phone.adb('emu', 'geo', 'fix', '8.0', '46.5', '1850', check=False)
    time.sleep(6)
    phone.shot(folder / 'ask-4-allowed.png')
    print('in the window, microphone:', recording() or 'NOBODY')
    phone.shell('input keyevent HOME')
    time.sleep(8)
    phone.adb('emu', 'geo', 'fix', '8.0', '46.5', '1850', check=False)
    phone.shot(folder / 'ask-5-home.png')
    home = recording()
    print('as wallpaper, microphone:', home or 'NOBODY')
    print(phone.shell(f'dumpsys activity processes {APP} | grep -iE "capabil|curProcState" | head -4', check=False).strip())
    print(phone.shell(f'dumpsys location | grep -iE "{APP}" | head -8', check=False).strip())
    phone.shell('input keyevent SLEEP')
    time.sleep(4)
    off = recording()
    print('screen off, microphone:', off or 'nobody listens')
    phone.shell('input keyevent WAKEUP; sleep 1; wm dismiss-keyguard; sleep 3')
    said = report()
    print(said)
    walk(15)
    said = report()
    print('walked with the steps on:', said)
    if ' 11 steps: felt' not in said:
        sys.exit('FAILED: the steps are on, and none was counted')
    if ' 17 microphone: felt' not in said:
        sys.exit('FAILED: the loudness does not reach the picture')
    well(phone)
    if off:
        sys.exit('FAILED: it listens while nobody sees the picture')
    press(phone, 'More senses', then='Loudness')
    # how soon is the microphone closed? By Android's own clock: this script looks too seldom, and a busy virtual phone is late with the tap itself
    x, y = wait_for(phone, 'Loudness')
    tapped = phone.shell(f'logcat -c; date +%T.%3N; input tap {x} {y}').split()[0]
    time.sleep(3)
    ears = recording()
    if ears:
        sys.exit(f'FAILED: the microphone is still open 3 seconds later: {ears}')
    stops = re.findall(rf'(\d+):(\d+):(\d+):(\d+) rec stop .*{APP}', phone.shell('dumpsys audio', check=False))
    seconds = lambda h, m, s, ms: int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
    late = seconds(*stops[-1]) - seconds(*re.split('[:.]', tapped))
    print(f'loudness off: the microphone is closed {late:.2f} seconds after the tap was sent, nobody listens')
    if not 0 <= late < 1:
        sys.exit('FAILED: that is not at once')
    for sense in ('Height', 'Steps'):
        press(phone, sense)
        time.sleep(2)
    if 'steps off, the count is forgotten' not in phone.shell('logcat -d -s atelier:I'):
        sys.exit('FAILED: the count of the steps was not forgotten')
    print('all off again, microphone:', recording() or 'nobody listens')
    walk(12)
    phone.shot(folder / 'ask-6-off.png')
    said = report()
    print(said)
    if ' 17 microphone: nothing' not in said:
        sys.exit('FAILED: the loudness is still felt')
    if ' 11 steps: no steps' not in said:
        sys.exit('FAILED: steps are still counted')
    well(phone)
    phone.shell('input keyevent HOME; sleep 2')
    end_it(phone)
    time.sleep(8)
    print('the app ended once: may', granted() or 'nothing', '| still the wallpaper:', is_set(phone))
    if granted():
        sys.exit('FAILED: the permissions were not given back')
    phone.picture(folder / 'ask-7-later.png', 20)
    well(phone)
    if not is_set(phone):
        sys.exit('FAILED: it is not the wallpaper any more')


def live(rounds):
    """Screen off and on, app in front and away, again and again. The memory must stay where it is, and the chip must get every picture back."""
    phone = device()
    if not is_set(phone):
        sys.exit('first: phone.py try')
    phone.shell('logcat -c')
    first = None
    for i in range(rounds):
        phone.shell('input keyevent SLEEP; sleep 1; input keyevent WAKEUP; sleep 1; wm dismiss-keyguard; sleep 2')
        phone.shell(f'am start -n {APP}/.AtelierActivity >/dev/null; sleep 2; input keyevent HOME; sleep 2')
        well(phone)
        now = phone.memory()
        first = first or now
        print(f'round {i + 1}: memory (all, native) MB {now}', flush=True)
    pid = phone.shell(f'pidof {APP}').strip()
    print('the same process all the time:', pid)
    if now[1] > first[1] + 6:
        sys.exit('FAILED: the memory grows')


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:1] == ['--guard']:
        guard(*args[1:])
    elif args == ['on']:
        switch_on()
    elif args == ['off']:
        switch_off()
    elif args[:1] == ['try']:
        attempt(Path(args[1] if len(args) > 1 else BUILD / 'phone'))
    elif args[:1] == ['show']:
        attempt(Path(args[1] if len(args) > 1 else BUILD / 'phone-fast'), 120)
    elif args[:1] == ['morph']:
        morph(Path(args[1] if len(args) > 1 else BUILD / 'phone'))
    elif args[:1] == ['feel']:
        feel(Path(args[1] if len(args) > 1 else BUILD / 'phone'))
    elif args[:1] == ['touch']:
        touch(Path(args[1] if len(args) > 1 else BUILD / 'phone-touch'))
    elif args[:1] == ['ask']:
        ask(Path(args[1] if len(args) > 1 else BUILD / 'phone-ask'))
    elif args[:1] == ['live']:
        live(int(args[1]) if len(args) > 1 else 5)
    else:
        sys.exit(__doc__)
