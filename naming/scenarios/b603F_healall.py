import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
START = H.START
GARREK = 3
POISONED = 2
MENU = 0x02388BAC
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b603", "F", "healall"))


def play(F):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    lines = []
    last = [None]

    def look(tag=None):
        raw = con.read(MENU + 0x1CAA, 0x18)
        record = H.record(F, GARREK)
        flags = H.u32(F, record)
        now = (raw, flags, H.u16(F, record + 4))
        if now == last[0] and tag is None:
            return
        last[0] = now
        lines.append(f"f{con.frames} {tag or 'change'}: +0x1caa {struct.unpack('<h', raw[:2])[0]:#x} +0x1cac {raw[2]} "
                     f"+0x1cad {raw[3]} +0x1cae {raw[4]} +0x1caf {raw[5]} +0x1cb0 {raw[6]} +0x1cb1 {raw[7]} "
                     f"+0x1cb2 {raw[8:16].hex()} +0x1cba {raw[16:20].hex()} +0x1cbe {raw[20:24].hex()} "
                     f"Garrek flags {flags:#x} hp {now[2]}")

    def run(frames):
        for _ in range(frames):
            F.run(1)
            look()

    def tap(key, wait, name=None):
        F.hold(0, [key], 3)
        run(wait)
        if name:
            look(name)
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames}_{name}.png"))

    try:
        F.run(30)
        record = H.record(F, GARREK)
        con.write(record, struct.pack("<I", H.u32(F, record) | POISONED))
        con.write(record + 4, struct.pack("<H", 300))
        F.run(10)
        tap("X", 60, "menu")
        tap("Right", 20)
        tap("Down", 20)
        tap("Down", 20)
        tap("A", 90, "misc_open")
        tap("A", 40, "healall0")
        for n in range(1, 5):
            run(40)
            tap("A", 40, f"healall{n}")
        for n in range(4):
            tap("A", 60, f"advance{n}")
    finally:
        with open(os.path.join(OUT, "healall.log"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
