import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b601H_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601H_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

FLOW = L.load("b9D_dqvcspill")
START = FLOW.START
STATE = 0x021707E0
BYTES = (0x11, 0x12, 0x13, 0x14, 0x15, 0x2C, 0x30, 0x31, 0x46, 0x47, 0x9C, 0x9D)
READERS = (0x02158BD4, 0x0215DB14)


def reader(con, regs):
    state = L.u32(con, STATE)
    pc = regs["pc"] if "pc" in regs else 0
    if L.in_ram(state):
        yield f"entry {pc & ~7:#x}", f"at {con.frames} +9c {L.u8(con, state + 0x9C)} +9d {L.u8(con, state + 0x9D)}", ""


def frame(con):
    state = L.u32(con, STATE)
    if L.in_ram(state) and L.u32(con, state + 0x7C) == 0x02040100:
        for offset in BYTES:
            yield f"+{offset:x}", L.u8(con, state + offset), f"{offset:x}_{L.u8(con, state + offset)}"


def actions(F):
    import dqix_flows
    F.run(30)
    if "Sellma" not in F.go_npc(0, dqix_flows.NPC["Sellma"]):
        raise RuntimeError("b601H_dqvc: Sellma did not answer")
    F.run(60)
    for key, wait in FLOW.STEPS:
        F.hold(0, [key], 3)
        F.run(wait)


def play(F):
    L.watch(F, actions, "dqvc", dict.fromkeys(READERS, reader), frame)
