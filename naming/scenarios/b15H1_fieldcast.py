"""Kheg casts a spell from the field Spells menu on Garrek (party index 3), with Garrek set up by B15H1_CASE just
before the cast is confirmed:

  hurt    Heal (row 1) on Garrek at 300 HP
  dead    Heal on Garrek with the record's dead bit (0x1) set and 0 HP
  zone    Heal on Garrek at 300 HP with his object's zone id (+0x6 short) changed to 1
  battle  Heal on Garrek at 300 HP with his object's +0x1b2 short set to 1
  poison  Mens Sana (row 6) on Garrek with the record's poison bit (0x2) set
  clean   Mens Sana on Garrek without the poison bit

The log (b15/H1/<case>/fieldcast.log) records Garrek's record word, HP, +0x6 and +0x1b2 at every shot."""
import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b11R1_healfull", os.path.join(os.path.dirname(__file__), "b11R1_healfull.py"))
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)

CASE = os.environ.get("B15H1_CASE", "hurt")
START = H.START
GAME_STATE = 0x020F33D8
GARREK = 3
SPELL_ROW = {"poison": 6, "clean": 6}.get(CASE, 1)
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b15", "H1", CASE))


def obj(F):
    return H.u32(F, GAME_STATE + 8 + 4 * GARREK)


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{name}.png"))
    rec, o = H.record(F, GARREK), obj(F)
    with open(os.path.join(OUT, "fieldcast.log"), "a") as log:
        log.write(f"f{con.frames} {name}: Garrek object 0x{o:x} +6 {H.u16(F, o + 6)} +1b2 {H.u16(F, o + 0x1b2)} "
                  f"record 0x{rec:x} word 0x{H.u32(F, rec):x} hp {H.u16(F, rec + 4)}\n")


def tap(F, key, wait, name=None):
    F.hold(0, [key], 3)
    F.run(wait)
    if name:
        shot(F, name)


def setup(F):
    con, rec, o = F.cons[0], H.record(F, GARREK), obj(F)
    word = H.u32(F, rec)
    if CASE == "dead":
        con.write(rec, struct.pack("<I", word | 1))
        con.write(rec + 4, struct.pack("<H", 0))
    elif CASE == "poison":
        con.write(rec, struct.pack("<I", word | 2))
    elif CASE != "clean":
        con.write(rec + 4, struct.pack("<H", 300))
    if CASE == "zone":
        con.write(o + 6, struct.pack("<H", 1))
    elif CASE == "battle":
        con.write(o + 0x1b2, struct.pack("<H", 1))


def play(F):
    F.run(30)
    shot(F, "start")
    tap(F, "X", 60, "menu")
    tap(F, "Right", 20)
    tap(F, "A", 90, "spells_open")
    tap(F, "A", 120, "spells_member")
    for _ in range(SPELL_ROW):
        tap(F, "Down", 20)
    shot(F, "spell_cursor")
    tap(F, "A", 90, "target_list")
    tap(F, "Down", 20)
    setup(F)
    F.run(2)
    shot(F, "before_cast")
    tap(F, "A", 150, "cast")
    for i in range(5):
        tap(F, "A", 60, f"advance{i}")
    for i in range(4):
        tap(F, "B", 40, f"back{i}")
