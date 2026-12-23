import os
import struct

import kitpaths

RESOURCES = 0x022A6C28
GAME_STATE = 0x020F33D8
SLOTS = (0x370C, 0x3710, 0x3718, 0x3734, 0x3B58)
OUT = os.path.join(kitpaths.SP, "names", "b497")


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


class Log:
    def __init__(self, F, tag):
        self.F = F
        self.con = F.cons[0]
        path = os.path.join(OUT, tag)
        n = 2
        while os.path.exists(path):
            path = os.path.join(OUT, f"{tag}.r{n}")
            n += 1
        os.makedirs(path)
        self.dir = path
        self.fh = open(os.path.join(path, "run.log"), "w", encoding="utf-8")
        self.last = {}

    def write(self, key, value):
        if self.last.get(key) != value:
            self.fh.write(f"f{self.con.frames} {key}: {value}\n")
            self.fh.flush()
            self.last[key] = value

    def check(self):
        con = self.con
        nodes = []
        for off in SLOTS:
            node = u32(con, RESOURCES + off)
            nodes.append(f"+{off:#x} {node:#x}[2]={con.read(node + 2, 1)[0] if ram(node) else '-'}")
        self.write("nodes", " ".join(nodes))
        self.write("res", f"+0x42e2 {con.read(RESOURCES + 0x42E2, 1)[0]} +0x44ac {struct.unpack('<H', bytes(con.read(RESOURCES + 0x44AC, 2)))[0]:#x} "
                          f"+0x3630 {u32(con, RESOURCES + 0x3630):#x} flags00 {u32(con, RESOURCES):#x} flags04 {u32(con, RESOURCES + 4):#x}")
        self.write("gs", f"+0x71f4 {u32(con, GAME_STATE + 0x71F4):#x} +0x71f0 {u32(con, GAME_STATE + 0x71F0):#x}")
        task = u32(con, RESOURCES + 0x3734)
        if not ram(task):
            return
        state = struct.unpack("<h", bytes(con.read(task + 0xA, 2)))[0]
        self.write("task", f"{task:#x} +0 {con.read(task, 1)[0]} +1 {con.read(task + 1, 1)[0]} +2 {con.read(task + 2, 1)[0]} "
                           f"id {struct.unpack('<H', bytes(con.read(task + 8, 2)))[0]:#x} state {state}")
        if state in (13, 2, 3):
            raw = bytes(con.read(task, 0x1C8))
            self.write(f"state{state}", " ".join(f"{i:03x}:{raw[i:i + 16].hex()}" for i in range(0, 0x1C8, 16)))
            lead = u32(con, GAME_STATE + 8)
            status = u32(con, lead + 0x130) if ram(lead) else 0
            self.write(f"leader{state}", f"{lead:#x} +0x130 {status:#x} word {u32(con, status) if ram(status) else '-'}")
            bm = u32(con, 0x020FB3F0 + 0x41C)
            if ram(bm):
                count = u32(con, bm + 0x14)
                ents = u32(con, bm + 0x44)
                flags = [struct.unpack("<H", bytes(con.read(ents + 0x70 * i + 2, 2)))[0] for i in range(min(count, 32))] if ram(ents) else []
                self.write(f"bmdj{state}", f"{bm:#x} count {count} entries {ents:#x} flags_2 {[hex(f) for f in flags]}")
            self.write(f"bitmap{state}", bytes(con.read(0x02108844 + 0x45B, 0x20)).hex())
            self.write(f"vm{state}", f"+0x34 {u32(con, 0x02165828 + 0x34):#x} +0x44 {u32(con, 0x02165828 + 0x44):#x} +0x48 {u32(con, 0x02165828 + 0x48):#x} "
                                     f"entry {u32(con, 0x0216580C)} allocators {bytes(con.read(0x021658B8, 0x20)).hex()}")

    def step(self, n=1):
        for _ in range(n):
            self.F.run(1)
            self.check()

    def hold(self, keys, frames):
        self.con.set_keys(keys)
        self.step(frames)
        self.con.set_keys([])

    def shot(self, name):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.dir, f"f{self.con.frames:05d}_{name}.png"))
