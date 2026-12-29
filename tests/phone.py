#!/usr/bin/env python3
"""Tries the app on a virtual phone with Android 16. Taken from Kontinuum, by the same author, and changed.

  phone.py on                 starts the phone (needs Linux with /dev/kvm, 3 GB of memory, 3 GB in the temporary folder). It ends by itself 20 minutes after its last use
  phone.py try [folder]       installs the newest build/atelier-*.apk, opens it, changes the mode, copies the report, sets it as wallpaper, and takes pictures of all that
  phone.py show [folder]      the same, but every picture is drawn as a phone draws it that manages 120 a second (slow motion): so sharp is it on a fast phone
  phone.py morph [folder]     after `try`: four pictures of the home screen, 50 seconds apart
  phone.py feel [folder]      after `try`: tilts, lights, covers and shakes the virtual phone, and takes a picture of the home screen each time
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
hw.audioInput=no
hw.battery=yes
hw.camera.back=none
hw.camera.front=none
hw.cpu.arch=x86_64
hw.cpu.ncore=CORES
hw.gps=no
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
    elif args[:1] == ['live']:
        live(int(args[1]) if len(args) > 1 else 5)
    else:
        sys.exit(__doc__)
