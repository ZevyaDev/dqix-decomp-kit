import importlib.util
import os
import struct

import kitpaths

RESOURCES = 0x021D82E4
GAME_STATE = 0x020F33D8


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def in_ram(addr):
    return 0x02000000 <= addr < 0x02400000


def resource(offset):
    return lambda con: u32(con, u32(con, RESOURCES) + offset) if in_ram(u32(con, RESOURCES)) else 0


def fixed(addr):
    return lambda con: addr


class Watch:
    def __init__(self, F, name, fields, shots=()):
        self.F, self.con, self.fields, self.shots = F, F.cons[0], fields, shots
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "C", name))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, name + ".log"), "w", encoding="utf-8", newline="\n")
        self.last = {}
        self.plain = F.run
        F.run = self.run

    def shot(self, tag):
        from PIL import Image
        for n, con in enumerate(self.F.cons):
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(self.out, f"f{self.con.frames:05d}_c{n}_{tag}.png"))

    def poll(self):
        for tag, base, offset, size in self.fields:
            addr = base(self.con)
            now = bytes(self.con.read(addr + offset, size)).hex() if in_ram(addr) else "-"
            if now != self.last.get(tag):
                self.log.write(f"f{self.con.frames} {tag} {self.last.get(tag)} -> {now}\n")
                self.log.flush()
                if tag in self.shots:
                    self.shot(f"{tag}_{now}")
                self.last[tag] = now

    def run(self, frames):
        result = None
        for _ in range(frames):
            result = self.plain(1)
            self.poll()
        return result

    def close(self):
        self.F.run = self.plain
        self.log.close()
