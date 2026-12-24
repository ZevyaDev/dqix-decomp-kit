import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("b601I_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601I_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
INDICES = (0, 1, 2, 3)
PIT_RECORD = L.GAME_STATE + 0x74DE


def sample(con):
    pit = bytes(con.read(PIT_RECORD, 8))
    yield "pit", pit, f"zone {pit[:2].hex()} position {pit[2:].hex()}", None
    for index in INDICES:
        obj = L.game_object(con, index)
        if not obj:
            continue
        time = struct.unpack("<H", bytes(con.read(obj + 0xC4, 2)))[0] & 0x7FFF
        x, y, z = struct.unpack("<iii", bytes(con.read(obj + 0x44, 12)))
        yield f"pitfall {index}", (time + 499) // 500, f"time {time} x {x} y {y} z {z}", f"pitfall{index}_{time}"


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def open_spells(F):
    tap(F, "X", 60)
    tap(F, "Right", 20)
    tap(F, "A", 90)
    tap(F, "A", 120)


def actions(F):
    F.run(10)
    open_spells(F)
    tap(F, "A", 150)
    for _ in range(2):
        tap(F, "Down", 30)
    tap(F, "A", 90)
    for _ in range(2):
        tap(F, "A", 60)
    F.run(720)
    for _ in range(5):
        F.hold(0, ["Up"], 60)
    F.run(120)
    open_spells(F)
    tap(F, "Right", 40)
    tap(F, "A", 90)
    for _ in range(6):
        tap(F, "A", 60)
    F.run(120)
    for key in ("Up", "Down"):
        F.hold(0, [key], 40)
        F.run(20)
    F.run(420)


def play(F):
    L.watch(F, actions, sample, "pit")
