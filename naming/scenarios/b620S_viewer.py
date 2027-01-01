import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b620", "S", "viewer"))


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


def read(F, form, address):
    return struct.unpack("<" + form, bytes(F.cons[0].read(address, struct.calcsize("<" + form))))


def viewer(F):
    return read(F, "I", GAME_STATE)[0]


def page(F):
    return read(F, "i", viewer(F) + 0x1A4)[0]


def mode(F):
    return read(F, "i", viewer(F) + 0x194)[0]


def row(F):
    first, _, cursor = read(F, "hhh", viewer(F) + 0x2C4 + 0x5C)
    return cursor - first


def log(F, tag):
    con = F.cons[0]
    write(f"f{con.frames} {tag} mode {mode(F)} page {page(F)} row {row(F)}")
    current, selected = read(F, "II", viewer(F) + 0x30)
    for name, model in (("current", current), ("selected", selected)):
        if not ram(model) or (name == "selected" and model == current):
            continue
        m = bytes(con.read(model, 0x5C))
        w = struct.unpack("<23I", m)
        ids = read(F, "10i", w[8]) if ram(w[8]) else ()
        triangles, quads, motion = struct.unpack_from("<HHh", m, 0x34)
        effect = [f"{x:#x}" for x in read(F, "4I", w[10])] if ram(w[10]) else ()
        write(f"    {name} {model:#x} type {m[0x1c]} reload {m[0x2c]} triangles {triangles} quads {quads} "
              f"motion {motion} paused {m[0x3a]} flags {w[17]:#x} ids {ids} effect {effect}")
        for i in (0, 1, 5, 6) if ids else (0,):
            part = w[9] + 0xAC * i
            packages, _, _, index, time, _, normal = read(F, "IIIb3xiii", part + 0xC)
            position, rotation = read(F, "3i", part + 0x44), read(F, "3i", part + 0x50)
            write(f"        part {i} item {read(F, 'h', part + 2)[0]} packages {packages:#x} animation {index} "
                  f"time {time / 4096:.2f} normal {normal / 4096:.3f} position {position} rotation {rotation}")


def camera(F, tag):
    address, = read(F, "I", GAME_STATE + 0x3B0)
    eye, target = read(F, "3i", address + 4), read(F, "3i", address + 0x10)
    write(f"    {tag} camera {address:#x} eye {eye} target {target}")


def press(F, keys, frames, name=None, held=3):
    F.hold(0, keys, held)
    F.run(frames)
    log(F, "+".join(keys))
    if name:
        shot(F, name)


def hold(F, keys, frames, name):
    F.hold(0, keys, frames)
    F.run(4)
    log(F, f"held {'+'.join(keys)} {frames}")
    shot(F, name)


def to_row(F, target):
    for _ in range(40):
        if row(F) == target:
            break
        F.hold(0, ["Down"] if row(F) < target else ["Up"], 3)
        F.run(12)
    log(F, f"to row {target}")


def choose(F, target, keys, frames, name=None):
    to_row(F, target)
    press(F, keys, frames, name)


def back_to(F, target):
    for _ in range(40):
        if page(F) == target and mode(F) == 0:
            return
        press(F, ["B"], 40)


def motion(F, target, name):
    choose(F, target, ["A"], 30, f"{name}_playing")
    press(F, ["R", "A"], 10, f"{name}_paused")
    F.run(30)
    log(F, "waited 30")
    press(F, ["R"], 10)
    press(F, ["R"], 10, f"{name}_stepped")
    press(F, ["R", "A"], 30, f"{name}_resumed")


def move(F, name):
    press(F, ["Select"], 40)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 40, f"{name}_movepage")
    hold(F, ["Right"], 8, f"{name}_right")
    hold(F, ["Up"], 8, f"{name}_up")
    hold(F, ["L"], 30, f"{name}_l")
    hold(F, ["R"], 15, f"{name}_r")
    hold(F, ["X"], 8, f"{name}_x")
    press(F, ["Select"], 40)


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
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 120, "pc")
    move(F, "pc")
    back_to(F, 4)
    choose(F, 1, ["R", "A"], 180, "doll")
    choose(F, 12, ["A"], 40)
    choose(F, 1, ["A"], 90, "doll_weapon")
    press(F, ["A"], 40)
    press(F, ["B"], 40)
    choose(F, 14, ["A"], 40)
    choose(F, 1, ["A"], 40)
    choose(F, 3, ["A"], 60, "doll_motions")
    motion(F, 1, "doll")
    back_to(F, 34)
    move(F, "doll")
    back_to(F, 1)
    choose(F, 1, ["A"], 40)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["R", "A"], 120, "npc")
    choose(F, 2, ["A"], 90, "npc_motions")
    motion(F, 1, "npc")
    back_to(F, 33)
    move(F, "npc")
    back_to(F, 1)
    choose(F, 2, ["A"], 60)
    choose(F, 1, ["R", "A"], 120, "monster")
    motion(F, 1, "monster")
    back_to(F, 1)
    choose(F, 4, ["A"], 40)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["R", "A"], 10, "eventcamera")
    camera(F, "after loading")
    F.run(60)
    log(F, "waited 60")
    camera(F, "60 later")
    press(F, ["R", "A"], 10, "eventcamera_paused")
    camera(F, "paused")
    F.run(30)
    camera(F, "30 later")
    press(F, ["R", "A"], 10)
    back_to(F, 1)
    choose(F, 3, ["A"], 60)
    to_row(F, 0)
    for _ in range(20):
        press(F, ["R", "A"], 10, held=20)
        if mode(F) == 1:
            break
    shot(F, "effect_model")
    F.run(20)
    log(F, "waited 20")
    shot(F, "effect_modellater")
    press(F, ["R", "A"], 10, "effect_modelpaused")
    F.run(20)
    log(F, "waited 20")
    for _ in range(20):
        if mode(F) == 0:
            break
        press(F, ["B"], 40, held=20)
    for _ in range(60):
        if row(F) == 12:
            break
        press(F, ["Down"] if row(F) < 12 else ["Up"], 20, held=10)
    for _ in range(20):
        press(F, ["R", "A"], 10, held=20)
        if mode(F) == 1:
            break
    shot(F, "effect_particles")
    F.run(20)
    log(F, "waited 20")
    shot(F, "effect_particleslater")
    press(F, ["R", "A"], 10, "effect_particlespaused")
    F.run(20)
    log(F, "waited 20")
    shot(F, "end")
