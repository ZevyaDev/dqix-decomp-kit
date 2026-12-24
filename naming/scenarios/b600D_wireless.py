import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b600A_lib", os.path.join(os.path.dirname(__file__), "b600A_lib.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "D", "wireless"))
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
ZONE_ENTRY = GAME_STATE + 0x3F8
CHESTS = ZONE + 0x47C
WEAPON_SHOP = 104
RECORD = 0x24
ROUTE = [(["Down"], 30), (["Left"], 45), (["Down"], 80), (["Left"], 40), (["Down"], 60), ([], 150),
         (["Down"], 16), (["Right"], 94), (["Down"], 150), ([], 150)]


class Watch:
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        self.cons = [self.con]
        self.last, self.start, self.poke = {}, None, False
        self.out = open(os.path.join(OUT, "wireless.log"), "w", encoding="utf-8")

    def u16(self, addr):
        return struct.unpack("<H", self.con.read(addr, 2))[0]

    def write(self, text):
        self.out.write(f"f{self.con.frames} {text}\n")
        self.out.flush()

    def note(self, key, value):
        if self.last.get(key) != value:
            self.write(f"{key} {self.last.get(key)} -> {value}")
            self.last[key] = value

    def records(self):
        base = A.u32(self.con, CHESTS)
        if self.u16(ZONE) != WEAPON_SHOP or not A.ram(base):
            return []
        return [(base + i * RECORD, self.con.read(base + i * RECORD, RECORD)) for i in range(2)]

    def step(self, keys, frames):
        for con in self.cons:
            con.set_keys(keys)
        for _ in range(frames):
            self.F.run(1)
            entry = self.u16(ZONE_ENTRY)
            self.note("zone entry", entry)
            self.note("zone", self.u16(ZONE))
            if self.start is None:
                self.start = entry
            if not self.poke and entry != self.start:
                self.con.write(ZONE_ENTRY, struct.pack("<H", WEAPON_SHOP))
                self.write(f"poked the zone entry {entry} -> {WEAPON_SHOP}")
                self.poke = True
            for i, (_, raw) in enumerate(self.records()):
                for off in (0x16, 0x17, 0x18):
                    self.note(f"chest {i} +{off:#x}", raw[off])
                self.note(f"chest {i} +0xe", hex(struct.unpack_from("<H", raw, 0xE)[0]))
        for con in self.cons:
            con.set_keys([])

    def shot(self, name):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{self.con.frames}_{name}.png"))
        self.write(f"shot {name}")


def play(F):
    os.makedirs(OUT, exist_ok=True)
    W = Watch(F)
    other = A.Partner(W, "guest.sav", "mp_joined.1.mst")
    try:
        W.step([], 30)
        for keys, frames in ROUTE:
            W.step(keys, frames)
            if W.poke:
                break
        W.step([], 600)
        W.shot("loaded")
        blue = [addr for addr, raw in W.records() if raw[0x17] == 1]
        index = W.u16(GAME_STATE + 0x3978)
        hero = A.u32(W.con, GAME_STATE + 8)
        W.write(f"blue chests {len(blue)}, first game object {hero:#x}, halfword +0x3978 {index}")
        if blue and A.ram(hero):
            chest = blue[0]
            x, y, z = struct.unpack("<3i", W.con.read(chest, 12))
            for n, (dx, dz, key) in enumerate(((0, 1.5, "Up"), (1.5, 0, "Left"), (-1.5, 0, "Right"))):
                W.con.write(hero + 0x44, struct.pack("<3i", x + int(dx * 4096), y, z + int(dz * 4096)))
                W.write(f"poked the hero's position beside the chest, facing {key}")
                W.step([key], 12)
                W.step([], 20)
                W.shot(f"try{n}")
                W.step(["A"], 2)
                W.step([], 240)
                W.shot(f"after{n}")
                if any(k.endswith("+0xe") and v != "0x647a" for k, v in W.last.items()):
                    break
    finally:
        other.close()
        W.out.close()
