import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
RAM, SIZE = 0x02000000, 0x400000
EVERY = 8


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SNOOZE = load("b533_snooze")
START = SNOOZE.START


def resources(words):
    import numpy as np
    inside = (words >= RAM) & (words < RAM + SIZE - 0x40) & (words % 4 == 0)
    at = np.nonzero(inside[1:] & inside[:-1])[0] + 1
    files = (words[at] - RAM) // 4
    good = np.ones(len(at), dtype=bool)
    for k in range(9):
        entry = words[files + k].astype(np.int64) - words[at].astype(np.int64)
        good &= (entry >= 36) & (entry < 0x4000)
    return [(int(a - 1) * 4 + RAM, int(words[a])) for a in at[good]]


def watch(F, inner, tag):
    import numpy as np
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "K", tag))
    os.makedirs(out, exist_ok=True)
    fh = open(os.path.join(out, "beff.log"), "w", encoding="utf-8")
    con, advance, seen, last = F.cons[0], F.run, set(), [0]

    def scan():
        raw = bytes(con.read(RAM, SIZE))
        words = np.frombuffer(raw, dtype="<u4")
        for resource, file in resources(words):
            settings = raw[(u := struct.unpack_from("<I", raw, file - RAM + 0x14)[0]) - RAM:u - RAM + 7]
            for index in np.nonzero(words == resource)[0]:
                p = int(index) * 4 - 0x28
                if p < 0 or p + 0x14C > SIZE or raw[p + 0x2C] != 1:
                    continue
                lifetime = struct.unpack_from("<i", raw, p + 8)[0]
                step = struct.unpack_from("<f", raw, p + 0x4C)[0]
                key = (settings, raw[p + 0xC], raw[p + 0x7C + 0x19], step)
                if key in seen or not 0 < settings[0] or abs(step) > 360 or not 0 <= lifetime < 0x400:
                    continue
                seen.add(key)
                fh.write(f"f{con.frames} particle {p + RAM:#x} resource {resource:#x} settings {settings.hex(' ')} "
                         f"+4 {struct.unpack_from('<i', raw, p + 4)[0]} +8 {lifetime} +c {raw[p + 0xC]} "
                         f"animationFlags {raw[p + 0x7C + 0x19]} angleStep {step:.3f}\n")
                fh.flush()

    def run(frames):
        result = advance(frames)
        if con.frames - last[0] >= EVERY:
            last[0] = con.frames
            scan()
        return result

    F.run = run
    inner(F)
    fh.write(f"f{con.frames} end\n")
    fh.close()


def play(F):
    watch(F, SNOOZE.play, "beff")
