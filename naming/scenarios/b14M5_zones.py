import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T = load("town")
START = T.START
ZONES = 0x020FDD44
SIZE = 0x318
LOG = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M5", "zones.log"))


def record(con, n):
    raw = con.read(ZONES + n * SIZE, SIZE)
    zone, flags = struct.unpack("<HH", raw[0:4])
    mons_count = struct.unpack("<H", raw[0x5C:0x5E])[0]
    mons = struct.unpack("<12H", raw[0x44:0x5C])[:min(mons_count, 12)]
    fld_count = struct.unpack("<i", raw[0x120:0x124])[0]
    fld = [struct.unpack("<HH", raw[0x60 + 0x20 * k:0x64 + 0x20 * k]) for k in range(6)]
    btl_last, btl_a, btl_b = struct.unpack("<iii", raw[0x124 + 0x1C8:0x124 + 0x1D4])
    btl = [struct.unpack("<H", raw[0x124 + 0x4C * k:0x126 + 0x4C * k])[0] for k in range(6)]
    tail = raw[0x30C:0x318].hex()
    return (f"zone={zone} inuse={(flags >> 2) & 1} +44ids={list(mons)} +5c={mons_count} "
            f"+60ids={[e[0] for e in fld]} +120={fld_count} +124ids={btl} +2ec={btl_last} +2f0={btl_a} +2f4={btl_b} "
            f"+30c={tail}")


def play(F):
    con = F.cons[0]
    out = []
    last = {}
    step_run = F.run

    def note():
        for n in range(4):
            now = record(con, n)
            if last.get(n) != now:
                out.append(f"f{con.frames} rec{n} {now}")
                last[n] = now

    def watched(frames):
        left = frames
        while left > 0:
            k = min(2, left)
            step_run(k)
            left -= k
            note()

    F.run = watched
    try:
        note()
        T.play(F)
    finally:
        F.run = step_run
        with open(LOG, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(out) + "\n")
