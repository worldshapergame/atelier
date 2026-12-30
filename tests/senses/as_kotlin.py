#!/usr/bin/env python3
"""Calls the finished library the way Kotlin does, and times it.   as_kotlin.py libsenses.so

The names, the order of the arguments and their kinds are the ones Senses.kt declares. Senses.kt is read to
check that each function it declares is really there under the name Android looks for.
"""
import ctypes
import re
import sys
import time
from pathlib import Path

KOTLIN = Path(__file__).resolve().parents[2] / 'android/app/src/main/java/com/brainiac/atelier/Senses.kt'
KINDS = {'Long': ctypes.c_int64, 'Int': ctypes.c_int32, 'Float': ctypes.c_float, 'Double': ctypes.c_double, 'Boolean': ctypes.c_bool}


def natives(library):
    """The `external fun` lines of Senses.kt as callable functions."""
    found = {}
    for name, arguments, answer in re.findall(r'external fun (\w+)\(([^)]*)\)\s*(?::\s*(\w+))?', KOTLIN.read_text()):
        f = getattr(library, 'Java_com_brainiac_atelier_Senses_' + name.replace('_', '_1'))
        kinds = [KINDS[a.split(':')[1].strip()] for a in arguments.split(',') if a.strip()]
        f.argtypes = [ctypes.c_void_p, ctypes.c_void_p, *kinds]
        f.restype = KINDS[answer] if answer else None
        found[name] = lambda *a, f=f: f(None, None, *a)
    return found


def key(name):
    """The same packing as `key` in Senses.kt."""
    return int.from_bytes(name.encode(), 'little')


def main():
    n = natives(ctypes.CDLL(sys.argv[1]))
    assert set(n) == {'senses_open_native', 'senses_inbox_native', 'senses_push_native', 'senses_rate_native', 'senses_steps_native'}, sorted(n)
    push = n['senses_push_native']
    senses = n['senses_open_native']()
    inbox = n['senses_inbox_native'](senses)
    assert senses and inbox and senses != inbox
    assert push(inbox, key('light'), 1, 99.0, 0, 0, 0, 0, 1.0)
    assert not push(inbox, key('light'), 1, 5.0, 0, 0, 0, 0, 0.5), 'a late reading must be refused'
    assert not push(inbox, key('smell'), 1, 1.0, 0, 0, 0, 0, 2.0)
    assert not push(inbox, key('gyro'), 2, 1.0, 1.0, 0, 0, 0, 2.0), 'too few numbers'
    assert not push(inbox, key('light'), 1, float('nan'), 0, 0, 0, 0, 2.0)
    assert not push(senses, key('light'), 1, 1.0, 0, 0, 0, 0, 2.0), 'the wrong number'
    assert push(inbox, key('northacc'), 99, 3.0, 0, 0, 0, 0, 2.0)
    assert n['senses_rate_native'](inbox) == 50
    assert not push(inbox, key('steps'), 1, 5000.0, 0, 0, 0, 0, 2.0), 'steps are off until the owner switches them on'
    n['senses_steps_native'](inbox, True)
    assert push(inbox, key('steps'), 1, 5000.0, 0, 0, 0, 0, 2.1)
    n['senses_steps_native'](inbox, False)
    assert not push(inbox, key('steps'), 1, 5001.0, 0, 0, 0, 0, 2.2)
    assert not push(inbox, key('step'), 0, 0, 0, 0, 0, 0, 2.2)
    begun = time.perf_counter()
    for i in range(20000):
        push(inbox, key('gyro'), 3, 0.1, 0.2, 0.3, 0, 0, 3.0 + i * 0.02)
    print(f'as Kotlin calls it: ok, {(time.perf_counter() - begun) / 20000 * 1e6:.1f} us a reading (most of it Python)')


if __name__ == '__main__':
    main()
