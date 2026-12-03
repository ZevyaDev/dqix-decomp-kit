import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b443", "hpcolor"))
H.OUT = OUT
START = H.START
STATS_CACHE = 0x020FDCB0
MENU = 0x02388BAC
PERCENT = {0: 5, 1: 20}
GARREK = 3


def log(F, name):
    con = F.cons[0]
    rows = []
    for i in range(4):
        cur, _, mx = struct.unpack("<iii", con.read(STATS_CACHE + 32 * i, 12))
        e = MENU + 0x1AB0 + 0x3C * i
        rows.append(f"m{i} cache {cur}/{mx} entry +34 {H.u16(F, e + 0x34)} +36 {H.u16(F, e + 0x36)}")
    flags = H.u32(F, MENU + 0x247C)
    window = H.u32(F, MENU + 0x1BB8)
    action = H.u16(F, MENU + 0x1C26)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "hpcolor.log"), "a") as fh:
        fh.write(f"f{con.frames} {name}: +247c 0x{flags:x} +1bb8 {window} +1c26 0x{action:x} | " + " | ".join(rows) + "\n")


def tap(F, key, wait, name=None):
    H.tap(F, key, wait, name)
    if name:
        log(F, name)


def play(F):
    F.run(30)
    con = F.cons[0]
    for index, pct in PERCENT.items():
        mx = struct.unpack("<i", con.read(STATS_CACHE + 32 * index + 8, 4))[0]
        con.write(H.record(F, index) + 4, struct.pack("<H", max(1, mx * pct // 100)))
    rec = H.record(F, GARREK)
    word = H.u32(F, rec)
    con.write(rec, struct.pack("<I", word | 1))
    con.write(rec + 4, struct.pack("<H", 0))
    F.run(10)
    H.shot(F, "start")
    log(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "Right", 20)
    tap(F, "A", 90, "spells_open")
    tap(F, "A", 120, "spells_member")
    tap(F, "Down", 20, "heal_cursor")
    tap(F, "A", 90, "heal_target")
    tap(F, "B", 40, "back_spells")
    for i in range(4):
        tap(F, "Down", 20)
    tap(F, "A", 90, "benediction_target")
    for i in range(4):
        tap(F, "B", 60, f"back{i}")
        if H.u32(F, MENU + 0x1BB8) == 1:
            break
    tap(F, "Left", 20)
    tap(F, "A", 90, "items_open")
    tap(F, "A", 90, "items_member")
    for i in range(4):
        tap(F, "B", 40, f"itemsback{i}")
