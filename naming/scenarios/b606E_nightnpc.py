import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b606E_tintnpc", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b606E_tintnpc.py"))
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

START = {"save": "saves/story/003 - Angel Falls Night.sav"}
T.TINTED_NPC_ID = 99


def play(F):
    import dqix_flows
    L = T.Log(F, "nightnpc")
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(3):
        F.hold(0, ["B"], 4)
        F.run(60)
    for key, frames in (("Left", 30), ("Down", 240), ("Right", 28), ("Down", 200)):
        F.hold(0, [key], frames)
        F.run(10)
    F.run(400)
    L.dump("outside")
    npc = L.tinted()
    L.note(f"tinted npc {npc:#x} hero {F.pos(0)}")
    if not npc:
        return
    place, model = L.u32(npc + 0xC), L.u32(npc + 0x18)
    L.note(f"placement +20 {L.u16(place + 0x20):#x} model {model:#x}")
    x, z = L.s32(place + 0x10) / 4096, L.s32(place + 0x18) / 4096
    for step in range(4):
        F.move_to(0, x, z + 1.5, max_steps=25)
        L.note(f"step {step} hero {F.pos(0)} npc {x} {z} zone {L.zone()}")
        L.shot(f"near{step}")
