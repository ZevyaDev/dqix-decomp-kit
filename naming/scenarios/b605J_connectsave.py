import importlib.util
import os
import types

import kitpaths

_spec = importlib.util.spec_from_file_location("b601H_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601H_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b605", "J", "connectsave"))
L.kitpaths = types.SimpleNamespace(SP=kitpaths.SP, fresh=lambda path: OUT)
STATE = 0x021707E0
FLAGS = 0x020F33D8 + 0x5F78
SALE = 0x020F33D8 + 0x5F64
BYTES = (0x13, 0x14, 0x15, 0x30, 0x9C, 0x9D)
POINTS = (0x0215C974, 0x0215B934, 0x0215BC9C, 0x021583A8)


def reader(con, regs):
    pc = regs["pc"] if "pc" in regs else 0
    yield f"entry {pc & ~7:#x}", "seen", ""


def frame(con):
    state = L.u32(con, STATE)
    if L.in_ram(state) and L.u32(con, state + 0x7C) == 0x02040100:
        for offset in BYTES:
            yield f"+{offset:x}", L.u8(con, state + offset), f"{offset:x}_{L.u8(con, state + offset)}"
        yield "dqvc flags", hex(L.u32(con, FLAGS) & 0x1FFF), ""
        yield "sale", hex(L.u32(con, SALE)), ""


def actions(F):
    import dqix_flows
    con = F.cons[0]
    F.run(30)
    if "Sellma" not in F.go_npc(0, dqix_flows.NPC["Sellma"]):
        raise RuntimeError("b605J_connectsave: Sellma did not answer")
    F.run(60)
    for _ in range(4):
        F.hold(0, ["A"], 3)
        F.run(90)
    F.hold(0, ["A"], 3)
    F.run(1400)
    for _ in range(24):
        F.hold(0, ["A"], 3)
        F.run(150)


def play(F):
    L.watch(F, actions, "connectsave", dict.fromkeys(POINTS, reader), frame)
