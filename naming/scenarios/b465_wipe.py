import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
E = load("event")
START = E.START
GAME_STATE = 0x020F33D8
RESOURCES = 0x022A6C28
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b465", "wipe"))
LAST = {}


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def u16(con, addr):
    return struct.unpack("<H", bytes(con.read(addr, 2)))[0]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def shot(F, name):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))


def stats(con, index):
    return u32(con, u32(con, GAME_STATE + 8 + 4 * index) + 0x138)


def dead(F):
    return u32(F.cons[0], stats(F.cons[0], 0) + 0x14) & 1


def snapshot(con):
    s = {}
    bm = u32(con, RESOURCES + 0x3718)
    if not ram(bm):
        return s
    s["bm"] = (f"{bm:#x} +0 {con.read(bm, 1)[0]} +1 {con.read(bm + 1, 1)[0]} +1c {bytes(con.read(bm + 0x1C, 8)).hex()} "
               f"+24 {u16(con, bm + 0x24)} +28 {struct.unpack('<i', bytes(con.read(bm + 0x28, 4)))[0]} "
               f"+3e {u16(con, bm + 0x3E)} +46 {con.read(bm + 0x46, 1)[0]} +48 {u32(con, bm + 0x48)}")
    s["bm6ac"] = (f"+6ac {u32(con, bm + 0x6AC):#x} +6b0 {u32(con, bm + 0x6B0):#x} +6b4 {u16(con, bm + 0x6B4)} "
                  f"+6b6 {u16(con, bm + 0x6B6):#x} +6b8 {u32(con, bm + 0x6B8)} +6c6 {con.read(bm + 0x6C6, 1)[0]} "
                  f"+6c7 {con.read(bm + 0x6C7, 1)[0]} +6c8 {u16(con, bm + 0x6C8)}")
    data = u32(con, bm + 0x6B0)
    if ram(data):
        s["result"] = f"*(+6b0)+8e14 {struct.unpack('<b', bytes(con.read(data + 0x8E14, 1)))[0]}"
    s["gs"] = f"wiped +5729 {con.read(GAME_STATE + 0x5729, 1)[0]} laura +14 {u32(con, stats(con, 0) + 0x14):#x} hp {u16(con, stats(con, 0))}"
    s["battle"] = f"0x02114E04 {bytes(con.read(B.BATTLE, 4)).hex()}"
    return s


def log(F, fh):
    con = F.cons[0]
    for k, v in snapshot(con).items():
        if LAST.get(k) != v:
            fh.write(f"f{con.frames} {k}: {v}\n")
            LAST[k] = v


def step(F, fh, n=1):
    for _ in range(n):
        F.run(1)
        log(F, fh)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        E.play(F)
        log(F, fh)
        shot(F, "event_end")
        F.hold(0, ["Down"], 10)
        F.hold(0, ["Left"], 14)
        for _ in range(20):
            if B.byte(F, B.BATTLE):
                break
            F.hold(0, ["Up"], 4)
            F.hold(0, ["A"], 4)
            step(F, fh, 30)
        shot(F, "talk")
        for _ in range(80):
            if ram(u32(F.cons[0], u32(F.cons[0], RESOURCES + 0x3718) + 0x6AC)):
                break
            F.hold(0, ["A"], 4)
            step(F, fh, 56)
        shot(F, "battle")
        for r in range(12):
            B.wait(F, "menu", lambda: B.round_over(F) or dead(F), 4000)
            log(F, fh)
            if B.finished(F) or dead(F):
                break
            shot(F, f"round{r}")
            B.choose(F)
            B.choose(F, last=True)
            for _ in range(0, 4000, 2):
                if B.round_over(F) or dead(F):
                    break
                step(F, fh, 2)
        shot(F, "down")
        for k in range(60):
            F.hold(0, ["A"], 4)
            step(F, fh, 56)
            if k % 3 == 0:
                shot(F, f"after{k:02d}")
        step(F, fh, 300)
        shot(F, "end")
