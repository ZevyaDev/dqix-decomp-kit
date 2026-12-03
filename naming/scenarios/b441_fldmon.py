"""Field monster state log: the C8_battle_defend play (field_battle.mst, walk Left into the slime,
defend three rounds, then 600 more frames) with every wandering-monster object (GameState objects 0x70-0x7b) logged after
each step: state +0x130, previous state +0x134, stateTime +0x14c, +0x150, +0x154, target node +0x164,
target object +0x166, +0x17a-+0x17d, motion +0xbe and move speeds +0xb0/+0xb2/+0xb4.
Screens are kept whenever a monster's state changes."""
import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


C8 = load("C8_battle_defend")
START = C8.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b441", "fldmon"))
OBJECTS = 0x020F33D8 + 8
FIRST, LAST = 0x70, 0x7B
STEP = 10


class Logged:
    def __init__(self, F, log):
        self.F, self.log, self.seen = F, log, {}
        self.cons = F.cons

    def dump(self):
        con = self.F.cons[0]
        changed = False
        for idx in range(FIRST, LAST + 1):
            obj = struct.unpack("<I", con.read(OBJECTS + idx * 4, 4))[0]
            if not 0x02000000 <= obj < 0x02400000:
                self.seen.pop(idx, None)
                continue
            raw = con.read(obj, 0x180)
            state, prev = struct.unpack_from("<ii", raw, 0x130)
            t14c, c150, t154 = struct.unpack_from("<iii", raw, 0x14C)
            node, target = struct.unpack_from("<HH", raw, 0x164)
            b0, b2, b4 = struct.unpack_from("<HHH", raw, 0xB0)
            self.log.write(
                f"f{con.frames} obj {idx:#x} @{obj:#x} id {struct.unpack_from('<H', raw, 2)[0]:#x} "
                f"state {state} prev {prev} +14c {t14c} +150 {c150} +154 {t154} +164 {node} +166 {target} "
                f"+17a {raw[0x17a]} +17b {raw[0x17b]} +17c {raw[0x17c]} +17d {raw[0x17d]:#x} "
                f"+138 {raw[0x138]} +139 {raw[0x139]} +13a {raw[0x13a]} motion {raw[0xbe]} "
                f"+b0 {b0:#x} +b2 {b2:#x} +b4 {b4:#x} +c1 {raw[0xc1]:#x}\n")
            if self.seen.get(idx) != state:
                changed = True
            self.seen[idx] = state
        if changed:
            from PIL import Image
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames}.png"))
        self.log.flush()

    def run(self, frames):
        while frames > 0:
            n = min(STEP, frames)
            self.F.run(n)
            frames -= n
            self.dump()

    def hold(self, i, keys, frames):
        self.cons[i].set_keys(keys)
        self.run(frames)
        self.cons[i].set_keys([])


def play(F):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "fldmon.log"), "w", encoding="utf-8") as log:
        G = Logged(F, log)
        G.dump()
        C8.play(G)
        G.run(600)
