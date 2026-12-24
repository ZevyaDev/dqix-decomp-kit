import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
CAMERA_BONES = 0x02193FE0
CLAW_ROW = 227
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "I", "viewer_eventcamera"))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "viewer_eventcamera.log"), "a", encoding="utf-8") as fh:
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


def text(F, address):
    if not ram(address):
        return ""
    return bytes(F.cons[0].read(address, 24)).split(b"\0")[0].decode("shift_jis", "replace")


def viewer(F):
    return struct.unpack("<I", bytes(F.cons[0].read(GAME_STATE, 4)))[0]


def page(F):
    return struct.unpack("<i", bytes(F.cons[0].read(viewer(F) + 0x1A4, 4)))[0]


def log(F, tag):
    con = F.cons[0]
    v = bytes(con.read(viewer(F), 0x358))
    write(f"f{con.frames} {tag} mode {struct.unpack_from('<i', v, 0x194)[0]} page {page(F)} redraw {v[0x350]} "
          f"bones {bytes(con.read(CAMERA_BONES, 3)).hex()}")
    model, = struct.unpack_from("<I", v, 0x30)
    if not ram(model):
        return
    m = bytes(con.read(model, 0x5C))
    w = struct.unpack("<23I", m)
    ids = struct.unpack("<10i", bytes(con.read(w[8], 40))) if ram(w[8]) else ()
    write(f"    model {model:#x} type {m[0x1c]} name '{text(F, w[3])}' reload {m[0x2c]} 44 {w[17]} 48 {w[18]} "
          f"50 {m[0x50]} 54 {w[21]} 58 {w[22]} ids {ids}")


def press(F, keys, frames, name=None):
    F.hold(0, keys, 3)
    log(F, "+".join(keys) + " held")
    F.run(frames)
    log(F, "+".join(keys))
    if name:
        shot(F, name)


def move(F, key, count):
    for _ in range(count):
        F.hold(0, [key], 3)
        F.run(12)
    log(F, f"{key} x{count}")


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
    press(F, ["A"], 60)
    move(F, "Down", 4)
    press(F, ["A"], 60, "motioncamera")
    press(F, ["A"], 60, "eventcamerapage")
    press(F, ["A"], 30, "eventcamera")
    for _ in range(4):
        F.run(60)
        log(F, "waited")
    shot(F, "eventcameralater")
    for _ in range(8):
        press(F, ["B"], 60)
        if page(F) == 1:
            break
    move(F, "Up", 4)
    press(F, ["A"], 60, "pc")
    move(F, "Down", 1)
    press(F, ["A"], 180, "doll")
    move(F, "Down", 12)
    press(F, ["A"], 60, "weaponpage")
    move(F, "Down", CLAW_ROW)
    press(F, ["A"], 120, "dollclaw")
