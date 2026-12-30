#!/usr/bin/env python3
"""Tries the sliders and the auto-drag on the virtual phone of tests/phone.py. First `python3 tests/phone.py on`, then

  try.py [folder] [part ...]     all parts, or only these, in this order:

  fresh    installs the newest build/atelier-*.apk from nothing
  sheet    opens the sheet and goes to every group
  count    reads the names of all sliders from the screen: 100
  drag     holds the journey nearly still, drags some sliders and looks at the picture each time
  keep     ends the app hard, starts it again: the sliders must be where they were
  wall     the live wallpaper has them too, and follows while they change
  reset    everything goes home
  auto     the auto-drag for some minutes: sliders and picture change, and when it goes off they stay
  dream    the Dream mode has sliders of its own
  speed    at normal speed, once without and once with the auto-drag: how long a picture takes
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
ABOVE = (0.0, 0.04, 1.0, 0.42)        # the piece of the picture above the sheet
SLOW = 10                              # every picture counts for a tenth of a second, and is as sharp as on a fast phone


def fail(why):
    print(phone.log()[-4000:])
    sys.exit('FAILED: ' + why)


def screen():
    """What Android says is on the screen: [(text, what it is called, kind, left, top, right, bottom)]. Empty while too much moves."""
    phone.shell('rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml', check=False)
    tree = phone.shell('cat /sdcard/ui.xml', check=False)
    said = []
    for node in re.findall(r'<node [^>]*>', tree):
        one = dict(re.findall(r'([\w-]+)="([^"]*)"', node))
        said.append((one['text'], one['content-desc'], one['class'], *map(int, re.findall(r'-?\d+', one['bounds']))))
    return said


def middle(nodes, test):
    for n in nodes:
        if test(n):
            return (n[3] + n[5]) // 2, (n[4] + n[6]) // 2


def tap(place):
    phone.shell(f'input tap {place[0]} {place[1]}')


def is_open():
    return middle(screen(), lambda n: n[0] == 'Reset all') is not None


def window():
    phone.shell(f'am start -W -n {p.APP}/.AtelierActivity >/dev/null')
    time.sleep(2)
    if is_open():
        p.press(phone, 'Close', then='Mode: ')
    p.wait_for(phone, 'Mode: ')


def sheet():
    if not is_open():
        window()
        p.press(phone, 'Sliders and auto-drag', then='Reset all')


def shown():
    """The sliders that can be seen now: {name: (value, x, y)}."""
    nodes, out = screen(), {}
    for i, n in enumerate(nodes):
        if n[2].endswith('SeekBar') and n[1] in NAMES:
            words = [k for k in range(max(i - 4, 0), i) if nodes[k][0] == n[1]]
            out[n[1]] = (nodes[words[-1] + 1][0] if words else '?', (n[3] + n[5]) // 2, (n[4] + n[6]) // 2)
    return out


def group(name):
    """Goes to a group with the row of coloured words at the top."""
    for turn in range(8):
        nodes = screen()
        place = middle(nodes, lambda n: n[1] == f'Go to {name}' and n[5] - n[3] > 60)
        if place:
            tap(place)
            time.sleep(2)
            return
        row = middle(nodes, lambda n: n[1].startswith('Go to '))
        if row is None:
            fail('the row of groups is not there')
        there = [GROUPS.index(n[1][6:]) for n in nodes if n[1].startswith('Go to ')]
        a, b = (WIDE - 80, 200) if GROUPS.index(name) >= max(there) else (200, WIDE - 80)
        phone.shell(f'input swipe {a} {row[1]} {b} {row[1]} 600')
        time.sleep(1.5)
    fail(f'no group {name}')


def find(name):
    """Scrolls until this slider is on the screen."""
    line = next(l for l in TABLE.split('\n') if f'name: "{name}"' in l and 'Slider {' in l)
    group(GROUPS[int(re.search(r'group: (\d+)', line)[1])])
    for _ in range(14):
        now = shown()
        if name in now and now[name][2] < HIGH - 100:
            return now[name]
        phone.shell(f'input swipe {WIDE - 20} {HIGH - 180} {WIDE - 20} {HIGH - 480} 900')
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


def forget():
    """The app starts anew with all sliders at home and the auto-drag off."""
    phone.shell('input keyevent HOME; sleep 2')
    p.end_it(phone)
    phone.shell(f'su 0 rm -f /data/data/{p.APP}/files/sliders.txt')
    time.sleep(3)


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


def part_count():
    sheet()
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
    """The journey changes the picture by itself, so first two sliders make it stand nearly still. What changes then comes from the slider that was moved."""
    phone.shell('setprop debug.atelier.fast 60')
    forget()
    sheet()
    for name in ('Journey', 'Drifting light'):
        drag(name, 0.0)
    group('Shape')
    time.sleep(12)
    phone.picture(folder / 'sliders-3-still.png', 30)
    time.sleep(25)
    last = 'sliders-3-before.png'
    phone.picture(folder / last, 30)
    print(f'   nothing moved: {p.apart(folder / "sliders-3-still.png", folder / last, ABOVE)} % of the picture is clearly another', flush=True)
    for i, (name, to) in enumerate(MOVES):
        drag(name, to)
        time.sleep(12)
        file = f'sliders-{i + 4}-{name.split()[0].lower()}.png'
        phone.picture(folder / file, 20)
        print(f'   moved: {p.apart(folder / last, folder / file, ABOVE)} % is clearly another than before', flush=True)
        last = file
    phone.shell(f'setprop debug.atelier.fast {SLOW}; input keyevent HOME')
    p.end_it(phone)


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
    print(phone.shell(f'su 0 cat /data/data/{p.APP}/files/sliders.txt', check=False))
    p.end_it(phone)
    time.sleep(2)
    sheet()
    after = values(names)
    print('before', before, '\nafter ', after)
    if before != after:
        fail('the sliders were not kept')


def part_wall():
    window()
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
    nodes = screen()                        # while everything moves, Android's tool cannot read the screen: so remember where things are
    switch = middle(nodes, lambda n: n[0] == 'Auto-drag')
    others = {n: middle(nodes, lambda k: k[1] == f'Go to {n}') for n in ('View', 'Motion')}
    before = shown()
    phone.shot(folder / 'sliders-auto-0-before.png')
    tap(switch)
    begun, last = time.time(), 'sliders-auto-0-before.png'
    for i in range(6):
        time.sleep(30)
        file = f'sliders-auto-{i + 1}.png'
        phone.picture(folder / file, 20)
        print(f'   {time.time() - begun:.0f} s: of the picture {p.apart(folder / last, folder / file, ABOVE)} % is clearly another, of the sliders {p.apart(folder / last, folder / file, (0.0, 0.55, 1.0, 1.0))} %', flush=True)
        last = file
    for name, place in others.items():
        if place:
            tap(place)
            time.sleep(8)
            phone.shot(folder / f'sliders-auto-{name.lower()}.png')
    tap(switch)
    time.sleep(6)
    a = shown()
    time.sleep(12)
    b = shown()
    print('auto-drag off:', {k: v[0] for k, v in a.items()})
    if not a or {k: v[0] for k, v in a.items()} != {k: v[0] for k, v in b.items()}:
        fail('the sliders did not stay where they were')
    group('Shape')
    now = shown()
    if {k: v[0] for k, v in before.items()} == {k: v[0] for k, v in now.items()}:
        fail('the auto-drag moved nothing')


def part_dream():
    window()
    p.press(phone, 'Mode: Fractal', then='Mode: Dream')
    p.press(phone, 'Sliders and auto-drag', then='Reset all')
    time.sleep(15)
    phone.picture(folder / 'sliders-dream-1.png', 30)
    for name, to in (('Dream size', 0.95), ('Faces', 0.9)):
        drag(name, to)
    time.sleep(12)
    phone.picture(folder / 'sliders-dream-2.png', 30)
    print(f'   clearly another than before: {p.apart(folder / "sliders-dream-1.png", folder / "sliders-dream-2.png", ABOVE)} %')
    for name in ('Dream size', 'Faces'):
        find(name)
        tap(middle(screen(), lambda n: n[1] == f'Reset {name}'))
        time.sleep(1)
    p.press(phone, 'Close', then='Mode: Dream')
    p.press(phone, 'Mode: Dream', then='Mode: Fractal')


def report():
    global kept
    kept += p.well(phone)                   # nothing of the log gets lost
    phone.shell('logcat -c')
    for _ in range(4):                      # a busy virtual phone loses taps
        p.press(phone, 'Copy report')
        time.sleep(4)
        said = phone.shell('logcat -d -s atelier-report:I -v raw')
        if 'Processor' in said:
            return said
    fail('no report')


def part_speed():
    phone.shell('setprop debug.atelier.fast 0')
    for on in (False, True):
        forget()
        sheet()
        switch = middle(screen(), lambda n: n[0] == 'Auto-drag')
        if on:
            tap(switch)
        time.sleep(35)
        phone.picture(folder / f'sliders-speed-{"on" if on else "off"}.png', 20)
        if on:
            tap(switch)
            time.sleep(1)
        p.press(phone, 'Close', then='Mode: ')
        print(f'auto-drag {"on" if on else "off"}:\n  ' + '\n  '.join(l for l in report().split('\n') if re.match(r'Pictures a|Between|Graphics chip|Processor|Calculated|Sliders|The app', l)), flush=True)
    phone.shell(f'setprop debug.atelier.fast {SLOW}')


def part_log():
    window()
    print(report()[:2600])
    print(kept[-6000:])
    print('memory (all, native) MB', phone.memory())


folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'out/phone'
folder.mkdir(parents=True, exist_ok=True)
phone, kept = p.device(), ''
for name in sys.argv[2:] or ['fresh', 'sheet', 'count', 'drag', 'keep', 'wall', 'reset', 'auto', 'dream', 'speed', 'log']:
    print(f'── {name}', flush=True)
    begun = time.time()
    globals()['part_' + name]()
    p.well(phone)
    print(f'   ({time.time() - begun:.0f} s)', flush=True)
