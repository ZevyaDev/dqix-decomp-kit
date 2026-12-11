import os
import struct

import kitpaths

START = {"save": "saves/story/woodus_393hrs.sav"}
CASE = "talk"
ZONE = 0x020FB3F0
ABBEY_SLOT = 0x021D8478
WINDOW_SLOT = 0x0210781C
HUB = 0x021560E4
HUB_SIZE = 0x9F0
NEWID = 20007


class Logger:
    def __init__(self, F, case):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b474", case))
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

    def coverage(self):
        pcs = sorted({p - HUB for p in self.con.take_coverage() if HUB <= p < HUB + HUB_SIZE})
        self.note("hub coverage " + " ".join(f"{p:x}" for p in pcs))

    def window(self):
        w = self.u32(WINDOW_SLOT)
        if not 0x02000000 <= w < 0x02400000:
            return "-"
        return " ".join(str(struct.unpack("<i", bytes(self.con.read(w + o, 4)))[0]) for o in (0x998, 0x99C, 0x9A0))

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
        head = bytes(self.con.read(o, 0x30))
        sprite = bytes(self.con.read(o + 0x68, 0x18))
        tail = bytes(self.con.read(o + 0x1D0, 0x34))
        block = head + sprite + tail
        window = self.window()
        if (block, window) != self.last.get("block"):
            self.last["block"] = (block, window)
            self.note(f"+0 {head.hex()} +68 {sprite.hex()} +1d0 {tail.hex()} window +998/+99c/+9a0 {window}")
            s, t = tail[0x28], tail[0x29]
            m0, m1 = struct.unpack("<hh", tail[0x1C:0x20])
            key = (s, t, m0, m1)
            if key != self.last.get("key"):
                self.last["key"] = key
                self.shot(f"s{s}_{t:x}_m{m0}_{m1}")
                self.later.append((self.con.frames + 40, f"s{s}_{t:x}_m{m0}_{m1}_later"))
                if s == 0 and t == 1:
                    lst = self.u32(o + 0x20)
                    if 0x02000000 <= lst < 0x02400000:
                        ids = struct.unpack("<12i", bytes(self.con.read(lst, 0x30)))
                        self.note(f"+20 {lst:#x} {list(ids)}")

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


def until_state(F, L, want, key="A", limit=60, wait=30):
    for _ in range(limit):
        if L.state() == want:
            return True
        tap(F, L, key, wait)
    return False


def until_gone(F, L, key="A", limit=120):
    for _ in range(limit):
        if L.state() is None:
            break
        tap(F, L, key, 45)
    F.run(120)


def until_zone(F, L, keys, limit=150):
    start = L.u16(ZONE)
    for _ in range(limit):
        F.hold(0, keys, 6)
        if L.u16(ZONE) != start:
            break
    F.run(200)
    L.note(f"zone {L.u16(ZONE)} at {F.pos3(0)}")


def up_to_abbot(F, L):
    for _ in range(80):
        F.align(0, tx=0.0)
        F.hold(0, ["Up"], 6)
        if F.pos3(0)[2] < -16.9:
            break
    F.run(10)
    L.note(f"zone {L.u16(ZONE)} at {F.pos3(0)}")
    L.shot("at_abbot")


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
    up_to_abbot(F, L)


def play(F):
    L = Logger(F, CASE)
    to_abbot(F, L)
    until_state(F, L, (1, 1))
    F.run(20)
    L.shot("menu")
    tap(F, L, "A", 60)
    until_state(F, L, (2, 3))
    F.run(20)
    L.shot("member_list")
    tap(F, L, "B", 60)
    until_gone(F, L)
    F.run(120)
    L.shot("end")
