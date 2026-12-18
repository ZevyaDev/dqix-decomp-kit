import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = os.path.join(kitpaths.SP, "names", "b511")
GAME = 0x020F33D8
RESOURCES = 0x022A6C28
TASK = RESOURCES + 0x3B94
ZONE = 0x020FB3F0
WINDOW = 0x0210781C
QUESTS = 0x02109418


def u8(con, a):
    return con.read(a, 1)[0]


def u16(con, a):
    return struct.unpack("<H", bytes(con.read(a, 2)))[0]


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def s32(con, a):
    return struct.unpack("<i", bytes(con.read(a, 4)))[0]


def ptr(v):
    return 0x02000000 <= v < 0x02400000


def quest(con, quest_id):
    count = u8(con, QUESTS)
    for i in range(count):
        word = u32(con, QUESTS + 4 + 0x10 * i)
        if word & 0x1FF == quest_id:
            return f"q{quest_id} +4 {u16(con, QUESTS + 4 + 0x10 * i + 4)}"
    return f"q{quest_id} none"


def status(con):
    parts = [f"zone {u16(con, ZONE)} stop {u16(con, ZONE + 0x27B4)} count {u8(con, ZONE + 0x27D0)} "
             f"ret {s32(con, ZONE + 0x27B8)},{s32(con, ZONE + 0x27BC)},{s32(con, ZONE + 0x27C0)}"]
    parts.append(f"queue {u32(con, RESOURCES + 0x36FC):#x}")
    t = u32(con, TASK)
    if ptr(t) and u8(con, t) == 0x3F:
        b = bytes(con.read(t, 0x30))
        parts.append(f"task +0 {b[0]} +1 {b[1]} +8 {struct.unpack_from('<i', b, 8)[0]} "
                     f"+c {struct.unpack_from('<i', b, 0xC)[0]} +10 {struct.unpack_from('<i', b, 0x10)[0]} "
                     f"+18 {struct.unpack_from('<i', b, 0x18)[0]} +1c {struct.unpack_from('<I', b, 0x1C)[0]:#x} "
                     f"+20 {struct.unpack_from('<i', b, 0x20)[0]}")
    p = u32(con, GAME + 0x330)
    if ptr(p):
        parts.append(f"ship +13c {s32(con, p + 0x13C)} +19c {u8(con, p + 0x19C)} "
                     f"pos {s32(con, p + 0x44)},{s32(con, p + 0x48)},{s32(con, p + 0x4C)} "
                     f"+114 {u16(con, p + 0x114):#06x} {u16(con, p + 0x116):#06x}")
    z = GAME + 0x3F8
    parts.append(f"entry +0 {u16(con, z)} +2 {u8(con, z + 2)} +5 {u8(con, z + 5)} +7 {u8(con, z + 7)} "
                 f"+10 {s32(con, z + 0x10)},{s32(con, z + 0x14)},{s32(con, z + 0x18)} +1c {u16(con, z + 0x1C):#x} "
                 f"+61 {u8(con, z + 0x61)}")
    w = u32(con, WINDOW)
    if ptr(w):
        parts.append(f"window +998 {u32(con, w + 0x998)} +9a0 {u32(con, w + 0x9A0)} +19ae {u8(con, w + 0x19AE)} "
                     f"+19b2 {u8(con, w + 0x19B2)}")
    parts.append(quest(con, 188))
    return " | ".join(parts)


class Run:
    def __init__(self, F, name):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(OUT, name))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, "run.log"), "w", encoding="utf-8")
        self.last = None

    def wait(self, frames):
        for _ in range(frames):
            self.F.run(1)
            line = status(self.con)
            if line != self.last:
                self.log.write(f"f{self.con.frames} {line}\n")
                self.log.flush()
                self.last = line

    def shot(self, name):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{self.con.frames:05d}_{name}.png"))
        self.log.write(f"f{self.con.frames} shot {name}\n")

    def press(self, key, frames, name=None):
        self.F.hold(0, [key], 3)
        self.log.write(f"f{self.con.frames} press {key}\n")
        self.wait(frames)
        if name:
            self.shot(name)

    def hold(self, keys, frames, wait):
        self.F.hold(0, keys, frames)
        self.log.write(f"f{self.con.frames} hold {'+'.join(keys)} {frames}\n")
        self.wait(wait)


def to_flight(R, early=0):
    import dqix_flows
    F = R.F
    dqix_flows.boot_all(F)
    R.wait(300)
    dqix_flows.leave_church(F, 0)
    R.wait(120)
    R.press("X", 60)
    for _ in range(4):
        R.press("A", 90)
    R.press("A", 120)
    for n in range(6):
        R.press("A", 90 - early if n == 4 else 90)
    R.shot("disembark")


def tail(R, count=6):
    for n in range(count):
        R.wait(120)
        R.shot(f"end{n}")
