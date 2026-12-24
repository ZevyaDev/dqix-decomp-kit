import os
import struct

import kitpaths

ZONE = 0x020FB3F0
RESOURCES = 0x022A6C28
EVAC_TARGET = 0x021D83B0
ENTRY = 0x020F33D8 + 0x3F8
TRACED = (12, 28, 61, 62)


class Run:
    def __init__(self, F, name):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "B", "run", name))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, "run.log"), "w", encoding="utf-8")
        self.last = None

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def zone(self):
        return struct.unpack("<H", bytes(self.con.read(ZONE, 2)))[0]

    def nodes(self):
        found, queue = [], self.u32(RESOURCES + 0x36FC)
        node = self.u32(queue) if 0x02000000 <= queue < 0x02400000 else 0
        while 0x02000000 <= node < 0x02400000 and len(found) < 12:
            found.append((self.con.read(node, 1)[0], node))
            node = self.u32(node + 4)
        return found

    def tasks(self):
        return [kind for kind, _ in self.nodes()]

    def note(self, text):
        self.log.write(f"f{self.con.frames} zone {self.zone()} tasks {self.tasks()} {text}\n")
        self.log.flush()

    def shot(self, name):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{self.con.frames:05d}_{name}.png"))
        self.note("shot " + name)

    def press(self, key, wait=90, name=None):
        self.F.hold(0, [key], 3)
        self.F.run(wait)
        self.shot(name or key)

    def keys(self, text, wait=90):
        for key in text.split():
            self.press(key, wait)

    def watch(self, frames, every=30, name="watch"):
        for _ in range(0, frames, every):
            self.F.run(every)
            self.shot(name)

    def state(self):
        def s16(a):
            return struct.unpack("<h", bytes(self.con.read(a, 2)))[0]

        def s32(a):
            return struct.unpack("<i", bytes(self.con.read(a, 4)))[0]

        parts = [f"zone {self.zone()} group {s16(ZONE + 4)} origin {s32(ZONE + 0x44)},{s32(ZONE + 0x48)} "
                 f"+27b4 {s16(ZONE + 0x27B4)} +27c8 {s32(ZONE + 0x27C8)},{s32(ZONE + 0x27CC)} tasks {self.tasks()}"]
        for kind, node in self.nodes():
            if kind in TRACED:
                parts.append(f"task{kind} {bytes(self.con.read(node, 0x18)).hex(' ', 4)} "
                             f"+20 {bytes(self.con.read(node + 0x20, 0x10)).hex(' ', 4)} +44 {s32(node + 0x44)}")
        parts.append(f"entry {bytes(self.con.read(ENTRY, 0x30)).hex(' ', 4)}")
        parts.append(f"target {bytes(self.con.read(EVAC_TARGET, 0x1C)).hex(' ', 4)}")
        return " | ".join(parts)

    def trace(self, frames, keys, name, every=30):
        self.F.hold(0, keys, 3)
        self.log.write(f"f{self.con.frames} press {'+'.join(keys)}\n")
        for i in range(frames):
            self.F.run(1)
            now = self.state()
            if now != self.last:
                self.log.write(f"f{self.con.frames} {now}\n")
                self.last = now
            if i % every == every - 1:
                self.shot(name)
        self.log.flush()
