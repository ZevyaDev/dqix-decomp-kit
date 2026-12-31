import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("b466_npclog", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b466_npclog.py"))
N = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(N)

START = {"save": "saves/story/014 - Arrival in Zere.sav"}
WATCH_FRAMES = 2400
WATCH_STEP = 4


class Log(N.NPCLog):
    def __init__(self, F, tag):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b617", "J", tag))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, "npcs.log"), "w", encoding="utf-8")

    def path_npcs(self):
        found = []
        for i in range(32):
            npc = self.u32(N.MANAGER + 0xC + 4 * i)
            if N.ptr(npc) and N.ptr(self.u32(npc + 0xC)) and self.u8(self.u32(npc + 0xC) + 0x1F) in (9, 10):
                found.append((i, npc))
        return found

    def nodes(self, npc):
        place = self.u32(npc + 0xC)
        node = first = self.u32(place + 0x34)
        out = []
        while N.ptr(node):
            out.append((node, self.s32(node), self.s32(node + 4), self.s32(node + 8), self.u32(node + 0xC)))
            node = self.u32(node + 0x10)
            if node == first or len(out) > 16:
                break
        return out

    def body(self, npc):
        sprite, model = self.u32(npc + 0x14), self.u32(npc + 0x18)
        if N.ptr(sprite):
            return "sprite", self.u32(sprite + 0x5C), [self.s32(sprite + 4 + 4 * k) for k in range(3)]
        if N.ptr(model):
            return "model", self.u16(model + 0xAC), [self.s32(model + 0x44 + 4 * k) for k in range(3)]
        return "none", 0, []


def play(F):
    import dqix_flows
    L = Log(F, "pathnpc")
    dqix_flows.boot_all(F)
    F.run(300)
    L.dump("start")
    dqix_flows.leave_church(F, 0)
    F.run(300)
    L.dump("outside")
    last = {}
    for _ in range(WATCH_FRAMES // WATCH_STEP):
        F.run(WATCH_STEP)
        for slot, npc in L.path_npcs():
            nodes = L.nodes(npc)
            kind, flags, position = L.body(npc)
            state = ([n[4] for n in nodes], flags & 1)
            if last.get(slot) != state:
                last[slot] = state
                L.note(f"slot {slot} npc {npc:#x} type {L.u8(L.u32(npc + 0xC) + 0x1F)} +22 {L.u8(L.u32(npc + 0xC) + 0x22)} {kind} flags {flags:#x} "
                       f"at {position} nodes {[(hex(n[0]),) + n[1:] for n in nodes]}")
    L.dump("end")
