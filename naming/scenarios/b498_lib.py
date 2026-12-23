import math
import struct

import dqix_flows

PLAYER_SLOT = 0x020F33D8 + 8
ZONE = 0x020FB3F0


def wpos(F):
    con = F.cons[0]
    p = struct.unpack("<I", bytes(con.read(PLAYER_SLOT, 4)))[0]
    x, _, z = struct.unpack("<3i", bytes(con.read(p + 0x44, 12)))
    return x / 4096, z / 4096


def zone(F):
    return struct.unpack("<H", bytes(F.cons[0].read(ZONE, 2)))[0]


def step_to(F, wx, wz, tol=0.25, max_steps=600):
    stuck = 0
    for _ in range(max_steps):
        x, z = wpos(F)
        dx, dz = wx - x, wz - z
        d = math.hypot(dx, dz)
        if d < tol:
            return True
        keys = []
        if abs(dx) > 0.38 * d:
            keys.append("Right" if dx > 0 else "Left")
        if abs(dz) > 0.38 * d:
            keys.append("Down" if dz > 0 else "Up")
        F.hold(0, keys, 2)
        nx, nz = wpos(F)
        stuck = stuck + 1 if abs(nx - x) + abs(nz - z) < 0.01 else 0
        if stuck >= 8:
            return False
    return False


def walk(F, points):
    for x, z in points:
        step_to(F, x, z)


def push(F, key, until_zone_change, frames=6, limit=12):
    before = zone(F)
    for _ in range(limit):
        if zone(F) != before:
            break
        F.hold(0, [key], frames)
    F.run(150)


def to_free(F):
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(8):
        F.hold(0, ["A"], 4)
        F.run(70)
    F.run(250)
    for _ in range(3):
        F.hold(0, ["Down"], 6)
        F.run(40)
    F.hold(0, ["A"], 4)
    F.run(120)
    F.hold(0, ["A"], 4)
    F.run(120)


def to_shelf_room(F):
    to_free(F)
    walk(F, [(-2.75, -13.75), (-2.75, -13.5), (-2.75, -12.0)])
    push(F, "Up", True)
    walk(F, [(-6.75, 12.75), (-8.5, 15.5), (-9.25, 16.25), (-12.5, 16.25), (-12.5, 16.0), (-12.5, 14.0)])
    F.run(150)


def face_shelf(F, x):
    for z in (11.5, 10.5, 9.5, 8.5, 8.0, 7.7):
        step_to(F, x, z)
    F.hold(0, ["Up"], 4)
    F.run(10)


QUEUE = 0x022A4314
WINDOW_SLOT = 0x0210781C


def u32(F, a):
    return struct.unpack("<I", bytes(F.cons[0].read(a, 4)))[0]


class Log:
    def __init__(self, F, name):
        import os
        import kitpaths
        self.F = F
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b498", name))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, "run.log"), "w", encoding="utf-8", newline="\n")
        self.last = None
        self.orig = F.run

        def run(frames):
            result = None
            while frames > 0:
                n = min(10, frames)
                result = self.orig(n)
                frames -= n
                self.watch()
            return result

        F.run = run

    def cstr(self, addr, n=70):
        raw = bytes(self.F.cons[0].read(addr, n))
        return raw.split(b"\0")[0].decode("latin-1")

    def watch(self):
        con = self.F.cons[0]
        head = u32(self.F, QUEUE)
        row = None
        extra = None
        if 0x02000000 <= head < 0x02400000:
            t = bytes(con.read(head, 0x30))
            row = ("task", head, t[0], t[1], t[0x28], t[0x29], struct.unpack("<i", t[0x24:0x28])[0])
            entry = struct.unpack("<I", t[0xC:0x10])[0]
            shelf = struct.unpack("<I", t[8:12])[0]
            if t[0] == 30 and t[0x28] in (0, 4, 5) and 0x02000000 <= shelf < 0x02400000:
                sb = bytes(con.read(shelf, 0x24))
                zone = u32(self.F, ZONE + 8)
                zid = struct.unpack("<H", bytes(con.read(ZONE, 2)))[0]
                extra = f"shelf@{shelf:x} id={struct.unpack('<H', sb[:2])[0]} angle={struct.unpack('<h', sb[0x20:0x22])[0]} zoneId={zid} zone+8@{zone:x}={bytes(con.read(zone, 16)).hex()}"
            if t[0] == 30 and t[0x28] >= 4 and 0x02000000 <= entry < 0x02400000:
                row = row + (bytes(con.read(entry, 0x18)).hex(),)
                if t[0x28] == 5:
                    win0 = u32(self.F, WINDOW_SLOT)
                    p5c, p60 = u32(self.F, win0 + 0x5C), u32(self.F, win0 + 0x60)
                    extra = (extra or "") + f" buf5c@{p5c:x}={self.cstr(p5c)!r} buf60@{p60:x}={self.cstr(p60)!r}"
        win = u32(self.F, WINDOW_SLOT)
        wrow = None
        sound = None
        if 0x02000000 <= win < 0x02400000:
            wrow = struct.unpack("<i", bytes(con.read(win + 0x998, 4)))[0]
            sound = bytes(con.read(win + 0x19B2, 1))[0]
        cur = (row, wrow, sound)
        if cur != self.last:
            self.log.write(f"f{con.frames} task={row} windowOpen={wrow} hasTextSound={sound}" + (f" {extra}" if extra else "") + "\n")
            self.log.flush()
            self.last = cur

    def shot(self, tag):
        import os
        from PIL import Image
        con = self.F.cons[0]
        px = bytes(con.screen())
        name = f"f{con.frames:05d}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(self.out, name))
        self.log.write(f"shot {name}\n")

    def close(self):
        self.F.run = self.orig
        self.log.close()


def cross(F, points, target):
    z0 = zone(F)
    for x, z in points:
        step_to(F, x, z, 0.2)
        if zone(F) != z0:
            break
    for _ in range(3):
        if zone(F) != z0:
            break
        step_to(F, target[0], target[1], 0.1)
    F.run(300)


def enter_library(F):
    cross(F, [(7.25, -0.25), (7.25, -7.5), (4.75, -7.75)], (4.749, -7.824))
    cross(F, [(3.25, -7.5), (4.75, -7.75)], (4.964, -7.943))
    cross(F, [(6.75, -0.75)], (7.141, -0.814))


def face_library_shelf13(F):
    walk(F, [(-4.25, -0.25), (-3.5, 0.5), (-2.75, 1.25), (-2.0, 2.0), (-1.25, 2.5), (-0.5, 3.0), (0.25, 3.25), (1.0, 3.25), (1.75, 3.25), (2.5, 3.25), (3.25, 4.0), (3.5, 4.75)])
    step_to(F, 3.4, 4.8, 0.1)
    F.hold(0, ["Right"], 4)
    F.run(10)


def face_library_shelf0(F):
    walk(F, [(3.0, 4.0), (2.25, 3.25), (1.5, 2.5), (0.75, 1.75), (0.0, 1.75), (-0.75, 1.75), (-1.5, 1.5), (-2.0, 1.0), (-2.25, 0.25), (-2.25, -0.5), (-2.25, -1.25), (-2.25, -2.0), (-2.5, -2.75), (-3.0, -3.5), (-3.25, -4.25), (-3.5, -5.0), (-3.75, -5.25)])
    step_to(F, -3.79, -5.2, 0.1)
    F.hold(0, ["Up"], 4)
    F.run(10)


def to_library(F):
    enter_library(F)
    walk(F, [(-3.75, -5.25)])
    step_to(F, -3.79, -5.2, 0.1)
    F.hold(0, ["Up"], 4)
    F.run(10)


def finish(F, log=None, tag="fin", limit=30):
    n = 0
    for _ in range(limit):
        head = u32(F, QUEUE)
        if head == 0 or bytes(F.cons[0].read(head, 1))[0] != 30:
            break
        F.hold(0, ["A"], 4)
        F.run(80)
        if log:
            log.shot("%s%d" % (tag, n))
        n += 1
    F.run(60)


FLAGS = 0x021088D0


def flag(F, i):
    return (bytes(F.cons[0].read(FLAGS + i // 8, 1))[0] >> (i % 8)) & 1


def clear_flag(F, i):
    con = F.cons[0]
    b = bytes(con.read(FLAGS + i // 8, 1))[0]
    con.write(FLAGS + i // 8, bytes([b & ~(1 << (i % 8)) & 0xFF]))


RECIPE_ENTRIES = 0x020F33D8 + 0x7AC4


def log_recipes(F, log, tag):
    con = F.cons[0]
    raw = bytes(con.read(RECIPE_ENTRIES, 0x1D7 * 2))
    want = {39, 348, 354}
    for i in range(0x1D7):
        v = struct.unpack("<H", raw[i * 2:i * 2 + 2])[0]
        if (v & 0xFFFC) >> 2 in want:
            log.log.write(f"recipe table {tag}: slot {i} recipe {(v & 0xFFFC) >> 2} isMade {(v & 2) >> 1} isKnown {v & 1}\n")


def leave_church(F):
    dqix_flows.boot_all(F)
    F.run(300)
    dqix_flows.leave_church(F, 0)
    F.run(60)
