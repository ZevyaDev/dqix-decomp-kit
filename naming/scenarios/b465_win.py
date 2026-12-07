import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("battle", os.path.join(HERE, "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
GAME_STATE = 0x020F33D8
RESOURCES = 0x022A6C28
MUSIC = 0x02109BF4
SCENE = 0x02391A50
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b465", "win"))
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


def snapshot(con):
    s = {}
    bm = u32(con, RESOURCES + 0x3718)
    s["bm"] = (f"{bm:#x} +0 {con.read(bm, 1)[0]} +1 {con.read(bm + 1, 1)[0]} +1c {bytes(con.read(bm + 0x1C, 8)).hex()} "
               f"+24 {u16(con, bm + 0x24)} +28 {struct.unpack('<i', bytes(con.read(bm + 0x28, 4)))[0]} "
               f"+3e {u16(con, bm + 0x3E)} +46 {con.read(bm + 0x46, 1)[0]} +48 {u32(con, bm + 0x48)}")
    s["bm6ac"] = (f"+6ac {u32(con, bm + 0x6AC):#x} +6b0 {u32(con, bm + 0x6B0):#x} +6b4 {u16(con, bm + 0x6B4)} "
                  f"+6b6 {u16(con, bm + 0x6B6):#x} +6b8 {u32(con, bm + 0x6B8)} +6c6 {con.read(bm + 0x6C6, 1)[0]} "
                  f"+6c7 {con.read(bm + 0x6C7, 1)[0]} +6c8 {u16(con, bm + 0x6C8)}")
    data = u32(con, bm + 0x6B0)
    if ram(data):
        s["result"] = f"*(+6b0)+8e14 {struct.unpack('<b', bytes(con.read(data + 0x8E14, 1)))[0]}"
    scene = u32(con, bm + 0x6AC)
    if ram(scene):
        s["scene"] = f"*(+6ac)+55f4 {u32(con, scene + 0x55F4):#x}"
    s["gs"] = f"wiped +5729 {con.read(GAME_STATE + 0x5729, 1)[0]}"
    s["res"] = (f"+44c2 {u16(con, RESOURCES + 0x44C2)} +42e2 {con.read(RESOURCES + 0x42E2, 1)[0]} "
                f"+42e8 {con.read(RESOURCES + 0x42E8, 1)[0]}")
    s["music"] = f"state +b0 {u32(con, MUSIC + 0xB0)}"
    s["battle"] = f"0x02114E04 {bytes(con.read(B.BATTLE, 4)).hex()}"
    return s


def log(F, fh):
    con = F.cons[0]
    snap = snapshot(con)
    changed = False
    for k, v in snap.items():
        if LAST.get(k) != v:
            fh.write(f"f{con.frames} {k}: {v}\n")
            LAST[k] = v
            changed = True
    return changed


def step(F, fh, n=1):
    for _ in range(n):
        F.run(1)
        if log(F, fh) and "bm6ac" in LAST:
            pass


def play(F):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        log(F, fh)
        shot(F, "start")
        for _ in range(120):
            if B.byte(F, B.BATTLE):
                break
            F.hold(0, ["Left"], 4)
            log(F, fh)
        for _ in range(300):
            if B.round_over(F):
                break
            step(F, fh)
        B.wait(F, "menu", lambda: B.round_over(F), 900)
        log(F, fh)
        shot(F, "menu")
        for _ in range(4):
            B.wait(F, "end of round", lambda: B.round_over(F), 3000)
            log(F, fh)
            if B.finished(F):
                break
            B.attack_turn(F)
            log(F, fh)
        shot(F, "won")
        for _ in range(40):
            if B.byte(F, B.BATTLE) == 0:
                break
            if B.byte(F, B.PHASE) == B.WON:
                B.press(F, "A")
                log(F, fh)
            step(F, fh, 30)
        for _ in range(600):
            if B.byte(F, B.BATTLE) == 0:
                break
            step(F, fh)
        shot(F, "field")
        step(F, fh, 300)
        shot(F, "end")
