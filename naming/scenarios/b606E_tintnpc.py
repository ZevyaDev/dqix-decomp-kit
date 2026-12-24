import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b466_npclog", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b466_npclog.py"))
N = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(N)

START = {"save": "saves/story/066 - Lt. Hootingham-Gore.sav"}
TINTED_NPC_ID = 14


class Log(N.NPCLog):
    def __init__(self, F, tag):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b606", "E", tag))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, "npcs.log"), "w", encoding="utf-8")

    def tinted(self):
        for i in range(32):
            npc = self.u32(N.MANAGER + 0xC + 4 * i)
            if N.ptr(npc) and N.ptr(self.u32(npc + 0xC)) and self.u8(self.u32(npc + 0xC)) == TINTED_NPC_ID:
                return npc
        return 0


def play(F):
    import dqix_flows
    L = Log(F, "tint")
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(6):
        F.hold(0, ["A"], 4)
        F.run(200)
    F.run(300)
    L.dump("field")
    npc = L.tinted()
    L.note(f"tinted npc {npc:#x} hero {F.pos(0)}")
    if not npc:
        return
    place = L.u32(npc + 0xC)
    x, z = L.s32(place + 0x10) / 4096, L.s32(place + 0x18) / 4096
    for step in range(3):
        F.move_to(0, x, z + 2.0, max_steps=30)
        L.note(f"step {step} hero {F.pos(0)} npc {x} {z} zone {L.zone()}")
        L.shot(f"near{step}")
