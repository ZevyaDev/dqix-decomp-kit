import importlib.util
import os
import types

import kitpaths

_spec = importlib.util.spec_from_file_location("b601H_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601H_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b605", "J", "equipnow"))
L.kitpaths = types.SimpleNamespace(SP=kitpaths.SP, fresh=lambda path: OUT)
STATE = 0x021707E0
TRY_EQUIP = 0x02159FCC
BYTES = (0x11, 0x47, 0x9C, 0x9D)
TO_LIST = [
    ("A", 90), ("A", 90), ("A", 90), ("A", 90), ("Down", 30), ("A", 150), ("A", 120),
    ("A", 120), ("A", 120), ("A", 120), ("A", 120), ("A", 120), ("A", 120),
]
tries = []


def try_equip(con, regs):
    state = L.u32(con, STATE)
    tries.append(con.frames)
    yield f"try {len(tries)}", f"at {con.frames} item {L.u32(con, state + 0xC) >> 16:#x} +9c {L.u8(con, state + 0x9C)}", ""


def frame(con):
    state = L.u32(con, STATE)
    if L.in_ram(state) and L.u32(con, state + 0x7C) == 0x02040100:
        for offset in BYTES:
            yield f"+{offset:x}", L.u8(con, state + offset), f"{offset:x}_{L.u8(con, state + offset)}"
        yield "+3c", L.u8(con, state + 0x3C), ""


def press(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def press_until(F, count, limit):
    for _ in range(limit):
        if len(tries) >= count:
            return True
        press(F, "A", 120)
    return len(tries) >= count


def actions(F):
    import dqix_flows
    F.run(30)
    if "Sellma" not in F.go_npc(0, dqix_flows.NPC["Sellma"]):
        raise RuntimeError("b605J_equipnow: Sellma did not answer")
    F.run(60)
    for key, wait in TO_LIST:
        press(F, key, wait)
    if not press_until(F, 1, 12):
        return
    press(F, "A", 120)
    press(F, "A", 120)
    press(F, "Down", 40)
    press(F, "Down", 40)
    press_until(F, 2, 4)
    for _ in range(4):
        press(F, "A", 120)


def play(F):
    tries.clear()
    L.watch(F, actions, "equipnow", {TRY_EQUIP: try_equip}, frame)
