import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = os.path.join(kitpaths.SP, "names", "b480")
RESOURCES = 0x022A6C28
TASK = RESOURCES + 0x3B7C
ZONE = 0x020FB3F0
STORY = 0x020F33D8 + 0x5CB0
WINDOW = 0x0210781C
HUB = 0x021A86D0
HUB_SIZE = 0xB78
FLAGS = 0x02108844


def u8(con, a):
    return con.read(a, 1)[0]


def u16(con, a):
    return struct.unpack("<H", bytes(con.read(a, 2)))[0]


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def ptr(v):
    return 0x02000000 <= v < 0x02400000


def status(con):
    t = u32(con, TASK)
    parts = [f"zone {u16(con, ZONE)} stop {u16(con, ZONE + 0x27B4)}"]
    if ptr(t):
        b = bytes(con.read(t, 0x30))
        parts.append(f"task {t:#x} +0 {b[0]} +1 {b[1]} +8 {struct.unpack_from('<i', b, 8)[0]} "
                     f"+c {struct.unpack_from('<i', b, 0xC)[0]} +10 {struct.unpack_from('<i', b, 0x10)[0]} "
                     f"+14 {struct.unpack_from('<i', b, 0x14)[0]} +18 {b[0x18]},{b[0x19]},{b[0x1A]},{b[0x1B]},{b[0x1C]} "
                     f"+20 {struct.unpack_from('<i', b, 0x20)[0]} +24 {struct.unpack_from('<i', b, 0x24)[0]:#x} +28 {struct.unpack_from('<i', b, 0x28)[0]}")
        c = bytes(con.read(t + 0x2C, 0x250))
        parts.append(f"list +b0 {c[0xB0]} +b1 {c[0xB1]} +b4 {struct.unpack_from('<4h', c, 0xB4)} "
                     f"+233 {c[0x233]} +234 {c[0x234]}")
    w = u32(con, WINDOW)
    if ptr(w):
        parts.append(f"window +998 {u32(con, w + 0x998)} +9a0 {u32(con, w + 0x9A0)} "
                     f"+914 {struct.unpack('<3h', bytes(con.read(w + 0x914, 6)))}")
    return " | ".join(parts)


class Run:
    def __init__(self, F, name):
        self.F, self.con = F, F.cons[0]
        self.out = kitpaths.fresh(os.path.join(OUT, name))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, "run.log"), "w", encoding="utf-8")
        self.last = None
        self.seen = set()
        self.cov = open(os.path.join(self.out, "cov.log"), "w", encoding="utf-8")
        self.tracking = False

    def wait(self, frames):
        for _ in range(frames):
            self.F.run(1)
            line = status(self.con)
            if line != self.last:
                self.log.write(f"f{self.con.frames} {line}\n")
                self.log.flush()
                self.last = line
            if self.tracking:
                fresh = sorted(a - HUB for a in self.con.take_coverage(9) if HUB <= a < HUB + HUB_SIZE and a not in self.seen)
                self.seen.update(a + HUB for a in fresh)
                if fresh:
                    self.cov.write(f"f{self.con.frames} " + " ".join(f"{a:x}" for a in fresh) + "\n")
                    self.cov.flush()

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

    def walk(self, key, steps):
        for _ in range(steps):
            self.F.hold(0, [key], 6)
        self.log.write(f"f{self.con.frames} walk {key} x{steps} pos {self.F.pos(0)}\n")

    def poke(self, addr, data):
        self.con.write(addr, data)
        self.log.write(f"f{self.con.frames} write {addr:#x} {bytes(data).hex()}\n")


def to_carriage(R, story=None):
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
    for _ in range(6):
        R.press("A", 90)
    R.shot("disembark")
    for n in range(2):
        R.press("Down", 20)
        R.press("A", 120, f"no{n}")
    R.press("B", 90, "switch")
    if story:
        set_story(R, *story)
    R.press("A", 300, "carriage")
    R.con.coverage(True)
    R.con.take_coverage(9)
    R.tracking = True


def set_story(R, chapter, step, sub):
    R.poke(STORY, struct.pack("<3i", chapter, step, sub))
    record = FLAGS + u8(R.con, FLAGS + 0x332) * 0x1C
    R.poke(record, bytes([chapter, step, sub]))


def set_stop(R, stop):
    R.poke(ZONE + 0x27B4, struct.pack("<H", stop))


def step(R):
    t = u32(R.con, TASK)
    return struct.unpack("<i", bytes(R.con.read(t + 8, 4)))[0] if ptr(t) else -1


def until_step(R, want, limit=900):
    for _ in range(limit):
        if step(R) == want:
            return True
        R.wait(1)
    return False


def talk(R):
    R.F.hold(0, ["Right"], 2)
    R.wait(10)
    R.press("A", 90, "talk")
    for n in range(12):
        if step(R) == 3:
            break
        R.press("A", 45)
    R.wait(30)
    R.shot("menu")


def run_case(F, name, story, stop, keys):
    R = Run(F, name)
    to_carriage(R, story)
    if stop:
        set_stop(R, stop)
    talk(R)
    for key, wait, shot in keys:
        R.press(key, wait, shot)
    for n in range(6):
        R.wait(120)
        R.shot(f"end{n}")
    return R
