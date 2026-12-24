import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "I", "viewer_models"))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "viewer_models.log"), "a") as fh:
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


def log(F, tag):
    con = F.cons[0]
    scene, = struct.unpack("<I", bytes(con.read(GAME_STATE, 4)))
    if not ram(scene):
        write(f"f{con.frames} {tag} scene {scene:#x}")
        return
    v = bytes(con.read(scene, 0x358))
    mode, other = struct.unpack_from("<ii", v, 0x194)
    page, = struct.unpack_from("<i", v, 0x1a4)
    entries, height, step = struct.unpack_from("<Iif", v, 0x344)
    rows, = struct.unpack_from("<H", v, 0x326)
    write(f"f{con.frames} {tag} mode {mode} other {other} page {page} info {v[0x19c:0x1a1].hex()} "
          f"field {v[0x1a1]} entries {entries:#x} rows {rows} thumb {height} step {step:.3f}")
    model, = struct.unpack_from("<I", v, 0x30)
    if not ram(model):
        return
    m = bytes(con.read(model, 0x5c))
    w = struct.unpack("<23I", m)
    ids = struct.unpack("<10i", bytes(con.read(w[8], 40))) if ram(w[8]) else ()
    objects = [struct.unpack("<h", bytes(con.read(w[9] + 0xac * i + 2, 2)))[0] for i in range(10)] if ids else ()
    write(f"    model {model:#x} type {m[0x1c]} name {w[3]:#x} data {w[4]:#x} buffer {w[5]:#x} size {w[6]:#x} "
          f"reload {m[0x2c]} 3b {m[0x3b]} 3c {m[0x3c]} 3d {m[0x3d]} 3e {m[0x3e]} "
          f"40 {struct.unpack_from('<2h', m, 0x40)} 44 {w[17]} 48 {w[18]} 50 {m[0x50]} 54 {w[21]} 58 {w[22]} "
          f"ids {ids} objects {objects}")


def press(F, keys, frames, name=None):
    F.hold(0, keys, 3)
    F.run(frames)
    log(F, "+".join(keys))
    if name:
        shot(F, name)


def down(F, count):
    for _ in range(count):
        F.hold(0, ["Down"], 3)
        F.run(12)
    log(F, f"Down x{count}")


def back(F, count):
    for _ in range(count):
        press(F, ["B"], 40)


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
    shot(F, "debugmenu")
    F.hold(0, ["A"], 3)
    for _ in range(9000):
        if struct.unpack("<I", bytes(con.read(GAME_STATE, 4)))[0]:
            break
        F.run(1)
    F.run(60)
    log(F, "top menu")
    press(F, ["A"], 40, "load")
    press(F, ["A"], 40, "pc")
    press(F, ["A"], 120, "player")
    down(F, 12)
    press(F, ["A"], 40, "weaponpage")
    down(F, 1)
    press(F, ["A"], 120, "weapon")
    press(F, ["B"], 40)
    press(F, ["R"], 120, "battle")
    down(F, 2)
    press(F, ["A"], 40, "extendedmotion")
    down(F, 1)
    press(F, ["A"], 40, "skillpage")
    down(F, 3)
    press(F, ["A"], 120, "skillmotion")
    back(F, 2)
    down(F, 1)
    press(F, ["A"], 40, "trickspage")
    down(F, 1)
    press(F, ["A"], 120, "gesturemotion")
    back(F, 4)
    down(F, 1)
    press(F, ["R", "A"], 180, "doll")
    press(F, ["R"], 120, "dollreload")
    back(F, 2)
    down(F, 1)
    press(F, ["A"], 40, "npc")
    press(F, ["A"], 40, "eventpage")
    press(F, ["R", "A"], 120, "npcmodel")
    down(F, 2)
    press(F, ["A"], 120, "npcmotion")
    back(F, 4)
    down(F, 1)
    press(F, ["A"], 60, "monsterpage")
    press(F, ["L"], 40, "fieldmonster")
    down(F, 1)
    press(F, ["R", "A"], 120, "slime")
    back(F, 2)
    down(F, 1)
    press(F, ["A"], 60, "effectpage")
    press(F, ["R", "A"], 60, "effect")
    back(F, 2)
    down(F, 1)
    press(F, ["A"], 40, "motioncamera")
    press(F, ["A"], 40, "eventcamerapage")
    press(F, ["R", "A"], 60, "eventcamera")
    back(F, 4)
    down(F, 1)
    press(F, ["A"], 40, "deletepage")
    press(F, ["B"], 40)
    press(F, ["Select"], 40, "option")
    shot(F, "end")
