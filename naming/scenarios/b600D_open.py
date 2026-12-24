import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b600D_chests", os.path.join(os.path.dirname(__file__), "b600D_chests.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

START = C.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "D", "open"))
RECORD = 0x24
HERO = 0x022BBBDC


def play(F):
    con = F.cons[0]
    C.play(F)
    os.makedirs(OUT, exist_ok=True)
    C.OUT = OUT
    out = open(os.path.join(OUT, "open.log"), "w", encoding="utf-8")
    chest = struct.unpack("<I", con.read(C.CHESTS, 4))[0]
    last = {}

    def run(frames):
        for _ in range(frames):
            F.run(1)
            raw = con.read(chest, RECORD)
            now = {"+0x10": struct.unpack_from("<H", raw, 0x10)[0], "+0x16": raw[0x16], "+0x18": raw[0x18],
                   "+0xe": hex(struct.unpack_from("<H", raw, 0xE)[0])}
            for key, value in now.items():
                if last.get(key) != value:
                    out.write(f"f{con.frames} chest {key} {last.get(key)} -> {value}\n")
                    out.flush()
                    last[key] = value

    run(60)
    x, y, z = struct.unpack("<3i", con.read(chest, 12))
    hero = [v / 4096 for v in struct.unpack("<3i", con.read(HERO + 0x44, 12))]
    out.write(f"f{con.frames} chest at {x / 4096} {y / 4096} {z / 4096}, hero at {hero}\n")
    for n, (dx, dz, key) in enumerate(((0, 1.5, "Up"), (1.5, 0, "Left"), (-1.5, 0, "Right"), (0, -1.5, "Down"))):
        con.write(HERO + 0x44, struct.pack("<3i", x + int(dx * 4096), y, z + int(dz * 4096)))
        out.write(f"f{con.frames} poked the hero's position beside the chest, facing {key}\n")
        run(4)
        F.hold(0, [key], 12)
        run(20)
        C.shot(F, f"try{n}")
        F.hold(0, ["A"], 1)
        run(180)
        C.shot(F, f"after{n}")
        if last["+0x16"] != 1:
            break
    for _ in range(4):
        F.hold(0, ["A"], 1)
        run(90)
    C.shot(F, "end")
    out.close()
