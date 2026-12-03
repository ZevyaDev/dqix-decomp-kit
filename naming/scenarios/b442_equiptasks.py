"""Equip menu task / party member model load task log: the C4_equip play (inn.0.mst: X, Equip, Kheg,
change one item, close with B) and 900 more frames, with GameResources' equip menu task node
(*(resources + 0x3708)), the word at Zone3D (0x020fb3f0) + 0x424 and the twelve party member model load task nodes (resources + 0x373c + i * 0x48)
read after every frame. A line is written whenever one of them changes; screens are kept whenever a
node's step byte changes.

B442_POKE (environment) pokes the first queued model load (party member 0) once, the frame it is seen
queued at step 0, before its update runs: "hide" ORs 0x8 into the task's +0xb byte; "npc" writes 1 into
the low nibble of byte +0x56b of the member's data (*(member object + 0x150)). Each poke is logged."""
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


C4 = load("C4_equip")
START = C4.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b442",
                                  "equiptasks" + (f"_{os.environ['B442_POKE']}" if os.environ.get("B442_POKE") else "")))
GAME_STATE = 0x020F33D8
ZONE3D = 0x020FB3F0
EQUIP_TASK = 0x3708
LOAD_TASKS, LOAD_TASK_SIZE, LOAD_TASK_COUNT = 0x373C, 0x48, 12
EXTRA = 900
POKE = os.environ.get("B442_POKE", "")


def u32(raw, off):
    return struct.unpack_from("<I", raw, off)[0]


class Logged:
    def __init__(self, F, log):
        self.F, self.log, self.seen = F, log, {}
        self.cons = F.cons
        self.poked = False

    def poke(self, con, addr, raw):
        self.poked = True
        if POKE == "hide":
            con.write(addr + 0xB, bytes([raw[0xB] | 0x8]))
            self.log.write(f"f{con.frames} POKE hide: load task @{addr:#x} +b {raw[0xB]:#x} -> {raw[0xB] | 0x8:#x}\n")
        elif POKE == "npc":
            obj = u32(con.read(GAME_STATE + 8, 4), 0)
            data = u32(con.read(obj + 0x150, 4), 0)
            old = con.read(data + 0x56B, 1)[0]
            con.write(data + 0x56B, bytes([(old & 0xF0) | 1]))
            self.log.write(f"f{con.frames} POKE npc: member 0 object @{obj:#x} data @{data:#x} +56b {old:#x} -> "
                           f"{(old & 0xF0) | 1:#x}\n")

    def shot(self, tag):
        from PIL import Image
        con = self.F.cons[0]
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames}_{tag}.png"))

    def dump(self):
        con = self.F.cons[0]
        res = u32(con.read(GAME_STATE, 4), 0)
        if not 0x02000000 <= res < 0x02400000:
            return
        lines, steps = [], []
        task = u32(con.read(res + EQUIP_TASK, 4), 0)
        if 0x02000000 <= task < 0x02400000:
            raw = con.read(task, 0x24)
            menu = u32(raw, 0x1C)
            extra = ""
            if 0x02000000 <= menu < 0x02400000:
                m = con.read(menu, 0x640)
                extra = (f" menu @{menu:#x} +4e5 {struct.unpack_from('<b', m, 0x4E5)[0]} "
                         f"+4e6 {struct.unpack_from('<b', m, 0x4E6)[0]} +4fc {u32(m, 0x4FC)} "
                         f"+634 {struct.unpack_from('<H', m, 0x634)[0]:#x}")
            zone424 = u32(con.read(ZONE3D + 0x424, 4), 0)
            extra += f" zone +424 {zone424}"
            key = ("equip", raw[:4] + raw[0x1C:0x24], extra)
            if self.seen.get("equip") != key:
                lines.append(f"equip task @{task:#x}: type {raw[0]} +1 {raw[1]} +2 {raw[2]} +3 {raw[3]} "
                             f"+1c {menu:#x} +20 {raw[0x20]} +21 {raw[0x21]} step +22 {raw[0x22]}{extra}")
                if self.seen.get("equip", (None, b"\0" * 12))[1][10:11] != raw[0x22:0x23]:
                    steps.append("equip")
                self.seen["equip"] = key
        for i in range(LOAD_TASK_COUNT):
            addr = res + LOAD_TASKS + i * LOAD_TASK_SIZE
            raw = con.read(addr, LOAD_TASK_SIZE)
            if (POKE and not self.poked and raw[0] == 19 and raw[1] == 0 and raw[2] == 1 and raw[0xA] == 0
                    and struct.unpack_from("<h", raw, 8)[0] == 0):
                self.poke(con, addr, raw)
                raw = con.read(addr, LOAD_TASK_SIZE)
            if self.seen.get(i) != raw:
                ids = " ".join(str(v) for v in struct.unpack_from("<14i", raw, 0x10))
                lines.append(f"load task {i} @{addr:#x}: type {raw[0]} +1 {raw[1]} +2 {raw[2]} +3 {raw[3]} "
                             f"member +8 {struct.unpack_from('<h', raw, 8)[0]} step +a {struct.unpack_from('<b', raw, 0xA)[0]} "
                             f"flags +b {raw[0xB]:#x} +c {u32(raw, 0xC)} +10.. {ids}")
                old = self.seen.get(i)
                if old is None or old[0xA] != raw[0xA]:
                    steps.append(f"load{i}")
                self.seen[i] = raw
        for line in lines:
            self.log.write(f"f{con.frames} {line}\n")
        if steps:
            self.shot("_".join(steps))
        self.log.flush()

    def run(self, frames):
        for _ in range(frames):
            self.F.run(1)
            self.dump()

    def hold(self, i, keys, frames):
        self.cons[i].set_keys(keys)
        self.run(frames)
        self.cons[i].set_keys([])


def play(F):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "equiptasks.log"), "w", encoding="utf-8") as log:
        G = Logged(F, log)
        G.dump()
        C4.play(G)
        G.run(EXTRA)
