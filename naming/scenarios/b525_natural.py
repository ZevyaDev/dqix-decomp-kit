import math
import os
import re
import struct

import dqix_flows
import kitpaths

START = {"save": "saves/story/013 - Wight Knight Defeated.sav"}
TAG = "natural"
POINTS = None
BATTLE = 0x02114E04
PHASE = 0x02114E06
WON = 6
OBJECTS = 0x020F33D8 + 8
PHASE_STATE = 0x021FFEFC
SCENE = 0x02391A50
WINDOW = 0x0210781C
LAURA = 0x020F384C + 3 * 0x964
HAND = [re.compile(re.escape(bgr)) for bgr in (b"\x49\xf3\xfb", b"\x28\xcb\xfb", b"\x08\xba\xfb")]
BOTTOM = 256 * 192 * 4


def byte(F, addr):
    return F.cons[0].read(addr, 1)[0]


def hand(F):
    raw = bytes(F.cons[0].screen())[BOTTOM:]
    pts = [m.start() // 4 for p in HAND for m in p.finditer(raw) if m.start() % 4 == 0]
    if len(pts) < 5:
        return None
    return sum(i % 256 for i in pts) / len(pts), 192 + sum(i // 256 for i in pts) / len(pts)


def moved(a, b):
    return a is None or b is None or abs(a[0] - b[0]) >= 10 or abs(a[1] - b[1]) >= 2


def wait(F, what, cond, limit, step=4):
    for _ in range(0, limit, step):
        if cond():
            return
        F.run(step)
    if not cond():
        raise RuntimeError(f"battle: no {what} after {limit} frames")


def press(F, key):
    F.hold(0, [key], 3)


def choose(F):
    wait(F, "menu", lambda: hand(F) is not None, 900)
    before = hand(F)
    press(F, "A")
    wait(F, "menu change", lambda: moved(before, hand(F)), 60, 2)


def finished(F):
    return byte(F, BATTLE) == 0 or byte(F, PHASE) == WON


def round_over(F):
    return finished(F) or hand(F) is not None


def attack_turn(F):
    while True:
        choose(F)
        for _ in range(20):
            if hand(F) is not None:
                break
            F.run(4)
        else:
            return


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def ptr(v):
    return 0x02000000 <= v < 0x02400000


def shot(con, out, tag):
    from PIL import Image
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(out, f"f{con.frames:05d}_{tag}.png"))


def member(con):
    raw = bytes(con.read(LAURA, 0x964))
    voc = struct.unpack_from("<I", raw, 0x950)[0] % 13
    return (f"vocation {voc} level {struct.unpack_from('<H', raw, 0x16C + 2 * voc)[0]} "
            f"exp {struct.unpack_from('<I', raw, 0x138 + 4 * voc)[0]} points {struct.unpack_from('<H', raw, 0x564)[0]}")


def status(con):
    line = f"f{con.frames} battle {con.read(BATTLE, 1)[0]} {member(con)}"
    p = u32(con, PHASE_STATE)
    if ptr(p):
        s = bytes(con.read(p, 0xE8))
        line += (f" | state@{p:#x} +0 {struct.unpack_from('<i', s, 0)[0]} +18 {struct.unpack_from('<i', s, 0x18)[0]} "
                 f"+e2 {s[0xE2]} +e3 {s[0xE3]} +74 {list(struct.unpack_from('<4H', s, 0x74))}")
    sc = bytes(con.read(SCENE, 0x77D4))
    line += f" | scene +eac {struct.unpack_from('<i', sc, 0xEAC)[0]} +5574 {struct.unpack_from('<I', sc, 0x5574)[0]:#x} +5578 {struct.unpack_from('<I', sc, 0x5578)[0]:#x} +5588 {struct.unpack_from('<I', sc, 0x5588)[0]:#x}"
    w = u32(con, WINDOW)
    if ptr(w):
        line += f" | window@{w:#x} +998 {u32(con, w + 0x998)} +9a0 {u32(con, w + 0x9A0)} +19af {con.read(w + 0x19AF, 1)[0]} +19b2 {con.read(w + 0x19B2, 1)[0]}"
    flags = con.read(0x02108B03, 1)[0]
    line += f" | flag119c {(flags >> 4) & 1}"
    return line


def monsters(con):
    out = []
    for idx in range(0x70, 0x7C):
        obj = u32(con, OBJECTS + idx * 4)
        if not ptr(obj):
            continue
        raw = bytes(con.read(obj, 0x50))
        if struct.unpack_from("<H", raw, 2)[0] == 0xFFFF:
            continue
        x, _, z = struct.unpack_from("<iii", raw, 0x44)
        out.append((x / 4096, z / 4096))
    return out


def walk_out(F, log):
    dqix_flows.boot_all(F)
    F.run(300)
    F.close(0)
    log.write(f"f{F.cons[0].frames} church {member(F.cons[0])} pos {F.pos(0)}\n")
    F.hold(0, ["Down"], 160)
    F.run(90)
    F.close(0)
    F.walk(0, ["Left"], lambda p: p[0] < 11.7)
    F.walk(0, ["Down"], lambda p: p[1] > 12.0)
    F.walk(0, ["Left"], lambda p: p[0] < 2.2)
    F.walk(0, ["Down"], lambda p: p[1] > 35.0)
    F.move_to(0, tx=0.25)
    F.hold(0, ["Down"], 100)
    F.run(200)
    F.hold(0, ["Down"], 180)
    F.hold(0, ["Left"], 180)
    F.hold(0, ["Down", "Left"], 30)
    for _ in range(600):
        if F.cons[0].read(BATTLE, 1)[0]:
            break
        ms = monsters(F.cons[0])
        if not ms:
            F.hold(0, ["Left"], 4)
            continue
        x, z = F.pos(0)
        mx, mz = min(ms, key=lambda m: math.hypot(m[0] - x, m[1] - z))
        keys = []
        if abs(mx - x) > 0.3:
            keys.append("Right" if mx > x else "Left")
        if abs(mz - z) > 0.3:
            keys.append("Down" if mz > z else "Up")
        F.hold(0, keys or ["Down"], 4)
    log.write(f"f{F.cons[0].frames} battle starts {member(F.cons[0])}\n")


def play(F):
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b525", TAG))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8") as log:
        walk_out(F, log)
        wait(F, "battle", lambda: byte(F, BATTLE) != 0, 300)
        for _ in range(10):
            wait(F, "round", lambda: round_over(F), 4000)
            if finished(F):
                break
            attack_turn(F)
        log.write(f"won {status(con)}\n")
        added, presses = 0, 0
        last = None
        while con.read(BATTLE, 1)[0] and presses < 160:
            for _ in range(40):
                F.run(1)
                line = status(con)
                key = re.sub(r"^f\d+ ", "", re.sub(r"window@\S+ \+998 \d+ \+9a0 \d+", "", line))
                if key != last:
                    log.write(line + "\n")
                    last = key
            shot(con, out, f"a{presses}")
            phase = struct.unpack("<i", bytes(con.read(SCENE + 0xEAC, 4)))[0]
            p = u32(con, PHASE_STATE)
            state = struct.unpack("<i", bytes(con.read(p, 4)))[0] if ptr(p) else -1
            if POINTS is not None and phase == 8 and state == 5 and added < POINTS:
                F.hold(0, ["A"], 3)
                added += 1
                log.write(f"f{con.frames} A point {added}\n")
                if added == POINTS:
                    F.run(40)
                    F.hold(0, ["Up"], 3)
                    log.write(f"f{con.frames} Up\n")
            else:
                F.hold(0, ["A"], 3)
                log.write(f"f{con.frames} A\n")
            presses += 1
        log.write(f"end {status(con)}\n")
