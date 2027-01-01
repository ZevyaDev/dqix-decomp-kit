import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
CLAW_ROW = 227
WEAPON_ROW = 12
MOTION_ROW = 14
SKILLS_ROW = 1
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b619", "T", "pause"))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "run.log"), "a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{name}.png"))


def ram(address):
    return 0x02000000 <= address < 0x02400000


def viewer(F):
    return struct.unpack("<I", bytes(F.cons[0].read(GAME_STATE, 4)))[0]


def word(F, offset):
    return struct.unpack("<i", bytes(F.cons[0].read(viewer(F) + offset, 4)))[0]


def page(F):
    return word(F, 0x1A4)


def mode(F):
    return word(F, 0x194)


def row(F):
    first, _, cursor = struct.unpack("<hhh", bytes(F.cons[0].read(viewer(F) + 0x2C4 + 0x5C, 6)))
    return cursor - first


def log(F, tag):
    con = F.cons[0]
    v = bytes(con.read(viewer(F), 0x358))
    write(f"f{con.frames} {tag} mode {mode(F)} page {page(F)} row {row(F)} info {v[0x19c:0x1a1].hex()}")
    model, = struct.unpack_from("<I", v, 0x30)
    if not ram(model):
        return
    m = bytes(con.read(model, 0x5C))
    w = struct.unpack("<23I", m)
    ids = struct.unpack("<10i", bytes(con.read(w[8], 40))) if ram(w[8]) else ()
    triangles, quads, motion = struct.unpack_from("<HHh", m, 0x34)
    time, = struct.unpack("<i", bytes(con.read(w[9] + 0x1C, 4))) if ram(w[9]) else (0,)
    write(f"    type {m[0x1c]} reload {m[0x2c]} triangles {triangles} quads {quads} motion {motion} paused {m[0x3a]} "
          f"battle {w[18]} hands {w[21]} {w[22]} frame {time / 4096:.2f} ids {ids}")


def press(F, keys, frames, name=None):
    F.hold(0, keys, 3)
    F.run(frames)
    log(F, "+".join(keys))
    if name:
        shot(F, name)


def select(F, target):
    for _ in range(80):
        here = row(F)
        if here == target:
            break
        key = "Up" if here > target else "Right" if target - here >= 8 else "Down"
        F.hold(0, [key], 3)
        F.run(12)
    log(F, f"select {target}")


def back_to(F, target):
    for _ in range(12):
        if page(F) == target and mode(F) == 0:
            return
        press(F, ["B"], 40)


def pause(F, name):
    log(F, f"{name} motion list")
    press(F, ["A"], 20, f"{name}_playing")
    press(F, ["R", "A"], 10, f"{name}_paused")
    F.run(30)
    log(F, "waited 30")
    shot(F, f"{name}_pausedlater")
    press(F, ["R"], 10, f"{name}_step1")
    press(F, ["R"], 10, f"{name}_step2")
    press(F, ["R", "A"], 20, f"{name}_resumed")
    press(F, ["R", "A"], 10, f"{name}_pausedagain")
    press(F, ["B"], 40, f"{name}_left")


def skill_motion(F, name):
    select(F, MOTION_ROW)
    press(F, ["A"], 40)
    select(F, SKILLS_ROW)
    press(F, ["A"], 40)
    select(F, 3)
    press(F, ["A"], 120, f"{name}motion")


def play(F):
    con = F.cons[0]
    poked = False
    for _ in range(120):
        F.run(1)
        if not poked and con.read(GAME_STATE + 4, 1)[0] == 6:
            con.write(GAME_STATE + 4, bytes([0]))
            poked = True
            write(f"f{con.frames} game mode 6 -> wrote 0")
    F.hold(0, ["A"], 3)
    F.run(87)
    for _ in range(5):
        F.hold(0, ["Down"], 3)
        F.run(27)
    F.hold(0, ["A"], 3)
    for _ in range(9000):
        if viewer(F):
            break
        F.run(1)
    F.run(60)
    log(F, "top menu")
    press(F, ["A"], 40)
    press(F, ["A"], 40)
    press(F, ["A"], 120, "pc")
    select(F, WEAPON_ROW)
    press(F, ["A"], 40)
    select(F, CLAW_ROW)
    press(F, ["A"], 120, "claw")
    press(F, ["B"], 40)
    skill_motion(F, "pc")
    pause(F, "pc")
    back_to(F, 4)
    select(F, 1)
    press(F, ["R", "A"], 180, "doll")
    skill_motion(F, "doll")
    pause(F, "doll")
    back_to(F, 1)
    select(F, 2)
    press(F, ["A"], 60)
    select(F, 1)
    press(F, ["R", "A"], 120, "monster")
    pause(F, "monster")
