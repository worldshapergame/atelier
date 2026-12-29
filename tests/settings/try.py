#!/usr/bin/env python3
"""Tries the sliders and the auto-drag on the virtual phone of tests/phone.py. First `python3 tests/phone.py on`, then

  try.py [folder] [part ...]     all parts, or only these, in this order:

  fresh    installs the newest build/atelier-*.apk from nothing
  sheet    opens the sheet, goes to every group, reads all names: 100 sliders
  drag     drags some sliders and looks at the picture each time
  keep     ends the app hard, starts it again: the sliders must be where they were
  wall     the live wallpaper has them too, and follows while they change
  reset    everything goes home
  auto     the auto-drag for some minutes: sliders and picture change, and when it goes off they stay
  log      what the app wrote, and the report
"""
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import phone as p

ROOT = Path(__file__).resolve().parent.parent.parent
TABLE = (ROOT / 'native/settings/table.blood').read_text()
GROUPS = re.findall(r'Group \{ name: "([^"]+)"', TABLE)
NAMES = re.findall(r'Slider \{ id: "[^"]+", name: "([^"]+)"', TABLE)
WIDE, HIGH = 720, 1560
SLOW = 10                              # every picture counts for a tenth of a second, and is as sharp as on a fast phone


def fail(why):
    print(phone.log()[-4000:])
    sys.exit('FAILED: ' + why)


def window():
    phone.shell(f'am start -W -n {p.APP}/.AtelierActivity >/dev/null')
    p.wait_for(phone, 'Mode: ')


def sheet():
    if not any(t == 'Reset all' for t, _, _ in phone.words()):
        window()
        p.press(phone, 'Sliders and auto-drag', then='Reset all')


def shown():
    """What the sheet shows now: {name: (value, x, y of the slider)}."""
    phone.shell('uiautomator dump /sdcard/ui.xml', check=False)
    tree = phone.shell('cat /sdcard/ui.xml', check=False)
    nodes = [(a, b, int(l), int(t), int(r), int(d)) for a, b, l, t, r, d in re.findall(r'<node[^>]*? text="([^"]*)"[^>]*?content-desc="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', tree)]
    out = {}
    for i, (text, about, l, t, r, d) in enumerate(nodes):
        if about in NAMES and not text:
            value = next((nodes[k][0] for k in range(i - 1, max(i - 4, -1), -1) if nodes[k][0] and nodes[k][0] not in ('↺', about)), '')
            out[about] = (value, (l + r) // 2, (t + d) // 2)
    return out


def group(name):
    """Goes to a group with the row of words at the top."""
    for turn in range(6):
        place = next(((x, y) for t, x, y in phone.words() if t == f'Go to {name}' or t == name and False), None)
        if place and 40 < place[0] < WIDE - 40:
            phone.shell(f'input tap {place[0]} {place[1]}')
            time.sleep(2)
            return
        y = next((y for t, x, y in phone.words() if t.startswith('Go to ')), None)
        if y is None:
            fail('the row of groups is not there')
        phone.shell(f'input swipe {WIDE - 60 if turn < 5 else 60} {y} {60 if turn < 5 else WIDE - 60} {y} 500')
        time.sleep(1.5)
    fail(f'no group {name}')


def find(name):
    """Scrolls until this slider is on the screen."""
    g = next(i for i, line in enumerate(l for l in TABLE.split('\n') if l.startswith('    Slider')) if f'name: "{name}"' in line)
    row = [l for l in TABLE.split('\n') if l.startswith('    Slider')][g]
    group(GROUPS[int(re.search(r'group: (\d+)', row)[1])])
    for _ in range(14):
        now = shown()
        if name in now and now[name][2] < HIGH - 120:
            return now[name]
        phone.shell(f'input swipe {WIDE // 2 + 250} {HIGH - 180} {WIDE // 2 + 250} {HIGH - 480} 700')
        time.sleep(1)
    fail(f'no slider {name}')


def drag(name, to):
    """A finger drags a slider to a place between 0 and 1."""
    _, x, y = find(name)
    left, right = 35, WIDE - 35            # 20 dp at each side
    at = int(left + (right - left) * to)
    phone.shell(f'input swipe {WIDE // 2} {y} {at} {y} 700')
    time.sleep(1.5)
    value = shown().get(name, ('?',))[0]
    print(f'   {name}: {value}', flush=True)
    return value


def part_fresh():
    p.calm()
    phone.shell(f'setprop debug.atelier.fast {SLOW}')
    p.install(phone)
    p.calm()
    window()
    time.sleep(25)
    phone.picture(folder / 'sliders-0-window.png', 60)


def part_sheet():
    sheet()
    time.sleep(3)
    phone.shot(folder / 'sliders-1-sheet.png')
    seen = set()
    for i, name in enumerate(GROUPS):
        group(name)
        phone.shot(folder / f'sliders-group-{i}-{name.split()[0].lower()}.png')
    group(GROUPS[0])
    p.press(phone, 'Taller', then='Smaller')
    still = 0
    while still < 3:
        now = set(shown())
        still = still + 1 if now <= seen else 0
        seen |= now
        phone.shell(f'input swipe {WIDE // 2 + 250} {HIGH - 220} {WIDE // 2 + 250} {HIGH - 1000} 900')
        time.sleep(1)
    phone.shot(folder / 'sliders-2-tall-end.png')
    print(f'{len(seen)} sliders on the screen, one after the other')
    if seen != set(NAMES):
        fail(f'missing: {set(NAMES) - seen}')
    p.press(phone, 'Smaller', then='Taller')


MOVES = [('Growth', 0.95), ('Zoom', 0.12), ('Mirror from the side', 1.0), ('Turn the colours', 0.85), ('Swirl', 0.95), ('Negative', 1.0)]


def part_drag():
    sheet()
    phone.picture(folder / 'sliders-3-before.png', 30)
    last = 'sliders-3-before.png'
    for i, (name, to) in enumerate(MOVES):
        drag(name, to)
        time.sleep(14)
        file = f'sliders-{i + 4}-{name.split()[0].lower()}.png'
        phone.picture(folder / file, 20)
        print(f'   clearly another than before: {p.apart(folder / last, folder / file, (0.0, 0.04, 1.0, 0.40))} %', flush=True)
        last = file


def values(names):
    out = {}
    for n in names:
        out[n] = find(n)[0]
    return out


def part_keep():
    sheet()
    names = [n for n, _ in MOVES]
    before = values(names)
    time.sleep(3)
    print(phone.shell(f'run-as {p.APP} cat files/sliders.txt', check=False)[:400] or '(the file can only be read by the app)')
    phone.shell(f'am force-stop {p.APP}')
    time.sleep(2)
    sheet()
    after = values(names)
    print('before', before, '\nafter ', after)
    if before != after:
        fail('the sliders were not kept')


def part_wall():
    phone.shell(f'am start -W -n {p.APP}/.AtelierActivity >/dev/null')
    if any(t == 'Reset all' for t, _, _ in phone.words()):
        p.press(phone, 'Close', then='Mode: ')
    if not p.is_set(phone):
        p.press(phone, 'Set as wallpaper', then='Set wallpaper')
        time.sleep(20)
        p.press(phone, 'Set wallpaper', then='Home screen and lock screen')
        p.press(phone, 'Home screen and lock screen')
        time.sleep(6)
    phone.shell('input keyevent HOME')
    time.sleep(25)
    phone.picture(folder / 'sliders-wall-1-moved.png', 40)
    if not p.is_set(phone):
        fail('it is not the wallpaper')


def part_reset():
    sheet()
    p.press(phone, 'Reset all', then='Keep them')
    phone.shot(folder / 'sliders-reset-asks.png')
    place = [(x, y) for t, x, y in phone.words() if t.lower() == 'reset all'][-1]
    phone.shell(f'input tap {place[0]} {place[1]}')
    time.sleep(6)
    now = values([n for n, _ in MOVES])
    print(now)
    phone.shell('input keyevent HOME')
    if p.is_set(phone):
        time.sleep(20)
        phone.picture(folder / 'sliders-wall-2-reset.png', 40)


def part_auto():
    sheet()
    group('Shape')
    p.press(phone, 'Auto-drag')
    begun = time.time()
    last = None
    for i in range(6):
        time.sleep(25 if i else 20)
        file = f'sliders-auto-{i + 1}.png'
        phone.picture(folder / file, 20)
        if last:
            print(f'   {time.time() - begun:.0f} s: picture clearly another: {p.apart(folder / last, folder / file, (0.0, 0.04, 1.0, 0.40))} %, sliders: {p.apart(folder / last, folder / file, (0.0, 0.55, 1.0, 1.0))} %', flush=True)
        last = file
    x, y = 150, None
    for name in ('Colour', 'Light'):
        place = next(((x, y) for t, x, y in phone.words() if t == f'Go to {name}'), None)
        if place:
            phone.shell(f'input tap {place[0]} {place[1]}')
            time.sleep(6)
            phone.shot(folder / f'sliders-auto-{name.lower()}.png')
    off = next(((x, y) for t, x, y in phone.words() if t == 'Auto-drag'), None)
    if not off:
        fail('the switch is not there')
    phone.shell(f'input tap {off[0]} {off[1]}')
    time.sleep(6)
    a = shown()
    time.sleep(12)
    b = shown()
    print('auto-drag off:', {k: v[0] for k, v in a.items()})
    if not a or {k: v[0] for k, v in a.items()} != {k: v[0] for k, v in b.items()}:
        fail('the sliders did not stay where they were')


def part_log():
    window() if not any(t == 'Reset all' for t, _, _ in phone.words()) else p.press(phone, 'Close', then='Mode: ')
    phone.shell('logcat -c') if False else None
    p.press(phone, 'Copy report')
    time.sleep(2)
    print(phone.shell('logcat -d -s atelier-report:I -v raw')[-2600:])
    print(p.well(phone)[-3000:])
    print('memory (all, native) MB', phone.memory())


folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'out/phone'
folder.mkdir(parents=True, exist_ok=True)
phone = p.device()
for name in sys.argv[2:] or ['fresh', 'sheet', 'drag', 'keep', 'wall', 'reset', 'auto', 'log']:
    print(f'── {name}', flush=True)
    begun = time.time()
    globals()['part_' + name]()
    p.well(phone)
    print(f'   ({time.time() - begun:.0f} s)', flush=True)
