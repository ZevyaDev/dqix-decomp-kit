import importlib.util
import math
import os
import struct

import dqix_flows
import kitpaths

_spec = importlib.util.spec_from_file_location("battle", os.path.join(os.path.dirname(__file__), "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = {"save": "saves/story/013 - Wight Knight Defeated.sav"}
TAG = "natural"
POINTS = None
OBJECTS = 0x020F33D8 + 8
PHASE_STATE = 0x021FFEFC
SCENE = 0x02391A50
WINDOW = 0x0210781C
LAURA = 0x020F384C + 3 * 0x964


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


def protagonist(con):
    data = u32(con, u32(con, OBJECTS) + 0x150)
    return f"leader +0x150 {data:#x} +0x49c {con.read(data + 0x49C, 1)[0]:#x}" if ptr(data) else "leader -"


def status(con):
    line = f"f{con.frames} battle {con.read(B.BATTLE, 1)[0]} {member(con)} {protagonist(con)}"
    p = u32(con, PHASE_STATE)
    if ptr(p):
        s = bytes(con.read(p, 0xE8))
        line += (f" | state@{p:#x} +0 {struct.unpack_from('<i', s, 0)[0]} +4 {struct.unpack_from('<i', s, 4)[0]} "
                 f"+11 {struct.unpack('<b', s[0x11:0x12])[0]} +12 {s[0x12:0x16].hex()} +18 {struct.unpack_from('<i', s, 0x18)[0]} +e2 {s[0xE2]} +e3 {s[0xE3]} "
                 f"+74 {list(struct.unpack_from('<4H', s, 0x74))}")
    sc = bytes(con.read(SCENE, 0x77D4))
    line += (f" | scene +eac {struct.unpack_from('<i', sc, 0xEAC)[0]} +557c {struct.unpack_from('<I', sc, 0x557C)[0]:#x} "
             f"+5580 {struct.unpack_from('<I', sc, 0x5580)[0]:#x} +55c4 {struct.unpack_from('<I', sc, 0x55C4)[0]:#x} "
             f"+55c8 {struct.unpack_from('<I', sc, 0x55C8)[0]:#x} +55cc {struct.unpack_from('<I', sc, 0x55CC)[0]:#x} "
             f"+55d0 {struct.unpack_from('<I', sc, 0x55D0)[0]:#x} +55d4 {sc[0x55D4]} +55d5 {sc[0x55D5]} +77d1 {sc[0x77D1]}")
    script = struct.unpack_from("<I", sc, 0x55C4)[0]
    if ptr(script):
        q = bytes(con.read(script + 0x60, 0x10))
        line += (f" | script +60 {struct.unpack_from('<i', q, 0)[0]} +64 {struct.unpack_from('<i', q, 4)[0]} "
                 f"+68 {struct.unpack_from('<h', q, 8)[0]} +6a {list(struct.unpack_from('<3h', q, 10))}")
    display = struct.unpack_from("<I", sc, 0x55CC)[0]
    if ptr(display):
        line += f" | display +438 {struct.unpack('<H', bytes(con.read(display + 0x438, 2)))[0]:#x}"
    entries = struct.unpack_from("<I", sc, 0x55D0)[0]
    if ptr(entries):
        e = bytes(con.read(entries, 0x50))
        line += (f" | entry0 +0 {struct.unpack_from('<I', e, 0)[0]:#x} +4 {struct.unpack_from('<I', e, 4)[0]:#x} "
                 f"+8 {struct.unpack_from('<I', e, 8)[0]:#x} +c '{e[0xC:0x44].split(bytes(1))[0].decode('latin-1')}'")
    w = u32(con, WINDOW)
    if ptr(w):
        line += (f" | window@{w:#x} +0 {u32(con, w):#x} +8 {u32(con, w + 8):#x} +998 {u32(con, w + 0x998)} "
                 f"+19b2 {con.read(w + 0x19B2, 1)[0]} +19ca {con.read(w + 0x19CA, 1)[0]}")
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
        if F.cons[0].read(B.BATTLE, 1)[0]:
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
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b502", TAG))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8") as log:
        walk_out(F, log)
        B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
        for _ in range(10):
            B.wait(F, "round", lambda: B.round_over(F), 4000)
            if B.finished(F):
                break
            B.attack_turn(F)
        log.write(f"won {status(con)}\n")
        added, presses = 0, 0
        while con.read(B.BATTLE, 1)[0] and presses < 120:
            for _ in range(40):
                F.run(1)
                log.write(status(con) + "\n")
            shot(con, out, f"a{presses}")
            phase = struct.unpack("<i", bytes(con.read(SCENE + 0xEAC, 4)))[0]
            p = u32(con, PHASE_STATE)
            state = struct.unpack("<i", bytes(con.read(p, 4)))[0] if ptr(p) else -1
            if POINTS is not None and phase == 8 and state == 5 and added < POINTS:
                F.hold(0, ["A"], 3)
                added += 1
                if added == POINTS:
                    F.run(40)
                    F.hold(0, ["Up"], 3)
            else:
                F.hold(0, ["A"], 3)
            presses += 1
        log.write(f"end {status(con)}\n")
