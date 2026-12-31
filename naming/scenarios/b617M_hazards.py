import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b617", "M", "hazards"))
GAME_STATE = 0x020F33D8
ZONE_ENTRY = GAME_STATE + 0x3F8
ZONE = 0x020FB3F0
TICKS_PER_SECOND = 33513982 // 64
PI = 0x3244
VISITS = (
    ("palace", 407, (0.0, 0.2, -8.8)),
    ("hexagon", 7100, (-11.4, 0.2, -2.3)),
    ("magmaroo", 8604, (-13.4, 0.45, -14.9)),
    ("gortress", 5707, (12.1, 2.0, -11.0)),
)


class Log:
    def __init__(self, F):
        self.F, self.con = F, F.cons[0]
        os.makedirs(OUT, exist_ok=True)
        self.out = open(os.path.join(OUT, "run.log"), "w", encoding="utf-8")

    def note(self, text):
        self.out.write(f"f{self.con.frames} {text}\n")
        self.out.flush()

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        name = f"f{self.con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, name))
        self.note(f"shot {name}")

    def number(self, form, addr):
        return struct.unpack(form, bytes(self.con.read(addr, struct.calcsize(form))))[0]

    def u16(self, addr):
        return self.number("<H", addr)

    def u32(self, addr):
        return self.number("<I", addr)


def valid(addr):
    return 0x02000000 <= addr < 0x02400000


def members(L):
    return [m for m in (L.u32(GAME_STATE + 8 + 4 * i) for i in range(4)) if valid(m)]


def leader(L):
    return L.u32(GAME_STATE + 8 + 4 * L.u32(GAME_STATE + 0x3AC))


def hidden(L):
    return " ".join(f"+56c {L.con.read(d + 0x56C, 1)[0]} +56d {L.con.read(d + 0x56D, 1)[0]} +480 {L.number('<Q', d + 0x480):#x}"
                    for d in (L.u32(m + 0x150) for m in members(L)))


def press(L, key, wait):
    L.F.hold(0, [key], 3)
    L.F.run(wait)


def vanish(L):
    L.F.run(2)
    L.note(f"start {hidden(L)}")
    for key, wait in (("X", 60), ("Right", 20), ("A", 90), ("A", 120), ("Right", 40), ("Down", 25), ("Down", 25), ("Down", 25)):
        press(L, key, wait)
    L.F.hold(0, ["A"], 3)
    for _ in range(60):
        L.F.run(3)
        if L.con.read(L.u32(leader(L) + 0x150) + 0x56C, 1)[0]:
            break
    L.F.run(6)
    L.note(f"cast {hidden(L)}")
    for m in members(L):
        data = L.u32(m + 0x150)
        start = L.number("<Q", data + 0x480) - 301 * TICKS_PER_SECOND
        L.con.write(data + 0x480, struct.pack("<Q", start & (1 << 64) - 1))
    L.note(f"FORCED +480 moved 301 seconds back {hidden(L)}")
    for turn in range(40):
        press(L, "B", 7)
        if not L.con.read(L.u32(leader(L) + 0x150) + 0x56C, 1)[0]:
            break
    for step in range(4):
        L.note(f"ended {step} {hidden(L)}")
        L.shot(f"ended{step}")
        L.F.run(15)


def holywater(L):
    for m in members(L):
        L.con.write(L.u32(m + 0x150) + 0x56C, bytes([1, 1]))
    L.note(f"FORCED +56c = 1 and +56d = 1 in zone {L.u16(ZONE)} {hidden(L)}")
    for step in range(4):
        L.F.run(15)
        L.note(f"holywater {step} {hidden(L)}")
        L.shot(f"holywater{step}")


def visit(L, tag, zone, place):
    entry = bytearray(0x70)
    struct.pack_into("<H", entry, 0, zone)
    entry[2] = entry[4] = entry[7] = entry[8] = entry[9] = 1
    entry[0xB] = 0xFF
    struct.pack_into("<iiih", entry, 0x10, *(int(v * 4096) for v in place), PI)
    struct.pack_into("<h", entry, 0x1E, -1)
    struct.pack_into("<iiii", entry, 0x20, -1, -1, -1, -1)
    struct.pack_into("<h", entry, 0x6C, -1)
    L.con.write(ZONE_ENTRY, bytes(entry))
    L.note(f"{tag} FORCED zone entry {zone} at {place}")
    for _ in range(120):
        L.F.run(5)
        if L.u16(ZONE) == zone and L.u16(ZONE_ENTRY + 2) & 1 == 0:
            break
    L.F.run(60)


def walk(L, tag):
    last = None
    for turn in range(4):
        for step in range(8):
            L.F.hold(0, [("Up", "Down")[turn % 2]], 4)
            obj = leader(L)
            hp = [L.u16(L.u32(m + 0x130) + 4) for m in members(L)]
            L.note(f"{tag} zone {L.u16(ZONE)} ground {bytes(L.con.read(obj + 0x114, 8)).hex()} speed {L.u16(obj + 0xB2)} "
                   f"hp {hp} pos {L.F.pos3(0)}")
            if last is not None and hp != last:
                L.shot(f"{tag}_hp")
            last = hp


def play(F):
    L = Log(F)
    vanish(L)
    for tag, zone, place in VISITS:
        visit(L, tag, zone, place)
        L.shot(tag)
        walk(L, tag)
        L.shot(f"{tag}_end")
        if tag == "palace":
            holywater(L)
    L.note("end")
