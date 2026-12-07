import os
import struct

import kitpaths

START = {"save": "saves/story/013 - Wight Knight Defeated.sav"}
TAG = "stornway"
MANAGER = 0x021075F4
ZONE = 0x020FB3F0


def ptr(v):
    return 0x02000000 <= v < 0x02400000


class NPCLog:
    def __init__(self, F, tag):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b466", tag))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, "npcs.log"), "w", encoding="utf-8")

    def u8(self, a):
        return self.con.read(a, 1)[0]

    def u16(self, a):
        return struct.unpack("<H", bytes(self.con.read(a, 2)))[0]

    def u32(self, a):
        return struct.unpack("<I", bytes(self.con.read(a, 4)))[0]

    def s32(self, a):
        return struct.unpack("<i", bytes(self.con.read(a, 4)))[0]

    def text(self, a, n=32):
        if not ptr(a):
            return None
        return bytes(self.con.read(a, n)).split(b"\0")[0].decode("latin-1")

    def note(self, line):
        self.log.write(f"f{self.con.frames} {line}\n")
        self.log.flush()

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        name = f"f{self.con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(self.out, name))
        self.note(f"shot {name}")

    def zone(self):
        current = self.u32(ZONE + 8)
        name = self.text(current + 5, 8) if ptr(current) else None
        return self.u16(ZONE), name

    def dump(self, tag):
        zid, name = self.zone()
        m = MANAGER
        self.note(f"{tag}: zone {zid} map {name} | manager +0 {self.u32(m):#x} +4 {self.u8(m + 4)} +5 {self.u8(m + 5)} "
                  f"+8 {self.u32(m + 8):#x} +8c {self.u32(m + 0x8C)} +90 {self.u32(m + 0x90):#x} "
                  f"+94 {self.u32(m + 0x94):#x} +9c {self.u8(m + 0x9C)}")
        for i in range(32):
            npc = self.u32(m + 0xC + 4 * i)
            if not ptr(npc):
                continue
            data, place = self.u32(npc + 8), self.u32(npc + 0xC)
            line = (f"  slot {i} npc {npc:#x} +0 {self.u32(npc):#x} +4 {self.u32(npc + 4)} +10 {self.u32(npc + 0x10):#x} "
                    f"+14 {self.u32(npc + 0x14):#x} +18 {self.u32(npc + 0x18):#x} +1c {self.u32(npc + 0x1C):#x}")
            if ptr(data):
                line += (f" | data {data:#x} id {self.u16(data)} type {self.u8(data + 2)} +3 {self.u8(data + 3)} "
                         f"name {self.text(data + 4, 12)!r} next {self.u32(data + 0x10):#x}")
            if ptr(place):
                line += (f" | place {place:#x} id {self.u8(place)} +a {self.u8(place + 0xA):#x} +c {self.u32(place + 0xC):#x} "
                         f"pos {self.s32(place + 0x10)} {self.s32(place + 0x14)} {self.s32(place + 0x18)} "
                         f"+1c {self.u16(place + 0x1C):#x} +1e {self.u8(place + 0x1E)} +1f {self.u8(place + 0x1F)} "
                         f"+20 {self.u16(place + 0x20):#x} +38 {self.s32(place + 0x38)} +3c {self.s32(place + 0x3C)} "
                         f"+54 {self.text(self.u32(place + 0x54))!r} +58 {self.text(self.u32(place + 0x58))!r}")
            sprite = self.u32(npc + 0x14)
            if ptr(sprite):
                line += (f" | sprite +0 {self.u32(sprite):#x} +28 {self.u16(sprite + 0x28)} +2e {self.u16(sprite + 0x2E):#x} +8c {self.s32(sprite + 0x8C)} "
                         f"+90 {self.s32(sprite + 0x90)} +95 {self.u8(sprite + 0x95)}")
            model = self.u32(npc + 0x18)
            if ptr(model):
                line += (f" | model +c4 {self.u8(model + 0xC4)} +c8 {self.s32(model + 0xC8)} +cc {self.text(self.u32(model + 0xCC))!r} "
                         f"+d4 {self.u8(model + 0xD4):#x}")
            self.note(line)
        self.shot(tag)

    def until_zone_change(self, step, keys, limit):
        start = self.zone()[0]
        for _ in range(limit):
            if keys:
                self.F.hold(0, keys, step)
            else:
                self.F.run(step)
            if self.zone()[0] != start:
                return True
        return False


def leave(F, tag):
    import dqix_flows
    L = NPCLog(F, tag)
    dqix_flows.boot_all(F)
    F.run(300)
    L.dump("start")
    start = L.zone()[0]
    dqix_flows.leave_church(F, 0)
    for _ in range(90):
        if L.zone()[0] != start:
            break
        F.run(10)
    F.run(300)
    L.dump("outside")
    return L


def play(F):
    leave(F, TAG)
