import os
import struct

import kitpaths

START = {"save": "saves/story/woodus_393hrs.sav"}
CASE = "revoke"
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
ABBEY_SLOT = 0x021D8478
HUB = 0x021575DC
HUB_SIZE = 0xAC4
ABBEY, OUTSIDE, NEWID = 4201, 4200, 20007


class Logger:
    def __init__(self, F, case):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b468", case))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, f"{case}.log"), "w", encoding="utf-8")
        self.last = {}
        self.live = False
        self.later = []
        self.step = F.run
        F.run = self.run
        self.con.coverage(True)

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def u16(self, addr):
        return struct.unpack("<H", bytes(self.con.read(addr, 2)))[0]

    def note(self, text):
        self.log.write(f"f{self.con.frames} {text}\n")
        self.log.flush()

    def shot(self, tag):
        from PIL import Image
        name = f"f{self.con.frames:05d}_{tag}.png"
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(self.out, name))
        self.note(f"shot {name}")

    def abbey(self):
        p = self.u32(ABBEY_SLOT)
        return p if 0x02000000 <= p < 0x02400000 else 0

    def state(self):
        o = self.abbey()
        if not o:
            return None
        b = bytes(self.con.read(o + 0x1F8, 2))
        return b[0], b[1]

    def members(self, tag):
        for i in range(4):
            obj = self.u32(GAME_STATE + 8 + 4 * i)
            if not 0x02000000 <= obj < 0x02400000:
                continue
            data = self.u32(obj + 0x150)
            if not 0x02000000 <= data < 0x02400000:
                continue
            vocation = self.u32(data + 0x950)
            levels = [self.u16(data + 0x16C + 2 * v) for v in range(13)]
            counts = list(bytes(self.con.read(data + 0x186, 13)))
            self.note(f"{tag} member {i} object {obj:#x} data {data:#x} +950 {vocation} +16c {levels} +186 {counts} "
                      f"+49c {self.con.read(data + 0x49C, 1)[0]:#x}")

    def coverage(self):
        pcs = sorted({p - HUB for p in self.con.take_coverage() if HUB <= p < HUB + HUB_SIZE})
        self.note("hub coverage " + " ".join(f"{p:x}" for p in pcs))

    def dump(self):
        o = self.abbey()
        if not o:
            if self.live:
                self.live = False
                self.note("abbey object gone")
                self.coverage()
            return
        if not self.live:
            self.live = True
            self.con.take_coverage()
            self.note(f"abbey object {o:#x}")
        block = bytes(self.con.read(o, 0x20)) + bytes(self.con.read(o + 0x1D0, 0x38)) + bytes(self.con.read(o + 0x32C, 0x10))
        if block != self.last.get("block"):
            self.last["block"] = block
            b = block[0x20:0x58]
            self.note(f"+0 {block[:0x20].hex()} +1d0 {b.hex()} +32c {block[0x58:].hex()}")
            key = (b[0x28], b[0x29], b[0x1C:0x20])
            if key != self.last.get("key"):
                self.last["key"] = key
                m0, m1 = struct.unpack("<hh", b[0x1C:0x20])
                self.shot(f"s{b[0x28]}_{b[0x29]:x}_m{m0}_{m1}")
                self.later.append((self.con.frames + 40, f"s{b[0x28]}_{b[0x29]:x}_m{m0}_{m1}_later"))
        w = self.u32(o + 0x204)
        if 0x02000000 <= w < 0x02400000:
            flags = self.u16(w + 0x438)
            if flags != self.last.get("display"):
                self.last["display"] = flags
                self.note(f"+204 {w:#x} +438 {flags:#06x}")
                self.shot(f"display_{flags:04x}")

    def run(self, n):
        for _ in range(n):
            self.step(1)
            self.dump()
            while self.later and self.later[0][0] <= self.con.frames:
                self.shot(self.later.pop(0)[1])


def tap(F, L, key, wait=45):
    L.note(f"press {key}")
    F.hold(0, [key], 3)
    F.run(wait)


def until_state(F, L, want, key="A", limit=60):
    for _ in range(limit):
        if L.state() == want:
            return True
        tap(F, L, key, 30)
    return False


def until_step(F, L, step, limit=60):
    for _ in range(limit):
        s = L.state()
        if s and s[1] == step:
            return True
        tap(F, L, "A", 45)
    return False


def until_gone(F, L, limit=120):
    for _ in range(limit):
        if L.state() is None:
            break
        tap(F, L, "A", 45)
    F.run(120)


def until_zone(F, L, keys, limit=150):
    start = L.u16(ZONE)
    for _ in range(limit):
        F.hold(0, keys, 6)
        if L.u16(ZONE) != start:
            break
    F.run(200)
    L.note(f"zone {L.u16(ZONE)} at {F.pos3(0)}")


def to_abbot(F, L):
    import dqix_flows
    dqix_flows.boot_all(F)
    F.run(300)
    L.shot("boot")
    for _ in range(4):
        tap(F, L, "A", 60)
    dqix_flows.leave_church(F, 0)
    F.run(300)
    L.note(f"zone {L.u16(ZONE)} at {F.pos3(0)}")
    for key, wait in (("X", 60), ("Right", 20), ("A", 90), ("A", 120), ("A", 120)):
        tap(F, L, key, wait)
    for _ in range(4):
        tap(F, L, "Down", 20)
    L.shot("zoom_pick")
    tap(F, L, "A", 60)
    for _ in range(4):
        tap(F, L, "A", 60)
    for _ in range(30):
        if L.u16(ZONE) == NEWID:
            break
        F.run(60)
    F.run(300)
    L.note(f"zone {L.u16(ZONE)} at {F.pos3(0)}")
    until_zone(F, L, ["Up"])
    F.move_to(0, tx=0)
    until_zone(F, L, ["Up"])
    for _ in range(80):
        F.align(0, tx=0.0)
        F.hold(0, ["Up"], 6)
        if F.pos3(0)[2] < -16.9:
            break
    F.run(10)
    L.note(f"zone {L.u16(ZONE)} at {F.pos3(0)}")
    L.shot("at_abbot")


def talk(F, L):
    until_state(F, L, (1, 1))
    F.run(20)
    L.shot("menu")


def revocate(F, L, downs=0):
    talk(F, L)
    tap(F, L, "Down", 20)
    tap(F, L, "A", 60)
    until_state(F, L, (4, 1))
    F.run(20)
    for _ in range(downs):
        tap(F, L, "Down", 20)
    L.shot("member_pick")


def confirm(F, L, yes):
    until_step(F, L, 4)
    F.run(30)
    if yes:
        tap(F, L, "Up", 20)
    L.shot("answer")
    tap(F, L, "A", 60)
    until_gone(F, L)


def change_vocation(F, L, keys):
    talk(F, L)
    tap(F, L, "A", 60)
    until_state(F, L, (2, 3))
    F.run(10)
    tap(F, L, "A", 60)
    until_state(F, L, (3, 1))
    F.run(20)
    for key in keys:
        tap(F, L, key, 20)
    L.shot("vocation_pick")
    tap(F, L, "A", 60)
    until_state(F, L, (3, 3))
    F.run(20)
    L.shot("vocation_confirm")
    tap(F, L, "A", 60)
    until_gone(F, L)


def play(F):
    L = Logger(F, CASE)
    to_abbot(F, L)
    L.members("before")
    revocate(F, L)
    tap(F, L, "A", 60)
    confirm(F, L, True)
    L.members("after_first")
    change_vocation(F, L, ("Right", "Down", "Down"))
    L.members("after_change")
    revocate(F, L)
    tap(F, L, "A", 60)
    confirm(F, L, True)
    L.members("after_second")
    F.run(120)
    L.shot("end")
