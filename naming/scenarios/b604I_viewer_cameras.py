import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
CAMERA_BONES = 0x02193FE0
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b604", "I", "viewer_cameras"))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "viewer_cameras.log"), "a", encoding="utf-8") as fh:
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
    mode, other = struct.unpack_from("<ii", v, 0x194)
    write(f"f{con.frames} {tag} mode {mode} other {other} page {page(F)} info {v[0x19c:0x1a1].hex()} "
          f"field {v[0x1a1]} selected {struct.unpack_from('<I', v, 0x34)[0]:#x} "
          f"bones {bytes(con.read(CAMERA_BONES, 3)).hex()}")
    model, = struct.unpack_from("<I", v, 0x30)
    if not ram(model):
        return
    m = bytes(con.read(model, 0x5C))
    w = struct.unpack("<23I", m)
    ids = struct.unpack("<10i", bytes(con.read(w[8], 40))) if ram(w[8]) else ()
    effect = bytes(con.read(w[10], 16)).hex() if ram(w[10]) else ""
    write(f"    model {model:#x} type {m[0x1c]} name '{text(F, w[3])}' reload {m[0x2c]} gender {m[0x3b]} "
          f"hair {m[0x3c]} eye {m[0x3d]} skin {m[0x3e]} height {struct.unpack_from('<h', m, 0x40)[0]} "
          f"width {struct.unpack_from('<h', m, 0x42)[0]} 44 {w[17]} 48 {w[18]} 50 {m[0x50]} 54 {w[21]} 58 {w[22]} "
          f"effect {effect} ids {ids}")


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


def back_to(F, target):
    for _ in range(8):
        press(F, ["B"], 40)
        if page(F) == target:
            return


def claw_row(F):
    con = F.cons[0]
    scene = viewer(F)
    entries, _, count = struct.unpack("<IIi", bytes(con.read(scene + 0x3C, 12)))
    items, = struct.unpack("<I", bytes(con.read(scene + 0x4C + 0xC, 4)))
    item_count, = struct.unpack("<H", bytes(con.read(scene + 0x4C, 2)))
    kinds = {}
    for i in range(item_count):
        raw = bytes(con.read(items + 0x20 * i, 0x20))
        kinds[struct.unpack_from("<h", raw, 0x18)[0]] = (struct.unpack_from("<I", raw, 8)[0] >> 4) & 0x1F
    row = 0
    for i in range(count):
        raw = bytes(con.read(entries + 12 * i, 12))
        if raw[10] != 27:
            continue
        item, = struct.unpack_from("<h", raw, 8)
        if kinds.get(item) == 6:
            write(f"first weapon of type 6: item {item}, row {row}")
            return row
        row += 1
    write(f"no weapon of type 6 in {row} rows of {item_count} items")
    return 1


def choose(F, count, name):
    press(F, ["A"], 40)
    down(F, count)
    press(F, ["A"], 90, name)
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
    F.hold(0, ["A"], 3)
    for _ in range(9000):
        if viewer(F):
            break
        F.run(1)
    F.run(60)
    log(F, "top menu")
    press(F, ["A"], 40)
    press(F, ["A"], 40)
    press(F, ["A"], 120, "player")
    choose(F, 1, "gender")
    down(F, 3)
    choose(F, 2, "eyecolor")
    down(F, 1)
    choose(F, 5, "skincolor")
    down(F, 2)
    choose(F, 2, "haircolor")
    down(F, 6)
    choose(F, claw_row(F), "claw")
    back_to(F, 4)
    down(F, 1)
    press(F, ["R", "A"], 180, "doll")
    down(F, 12)
    choose(F, claw_row(F), "dollclaw")
    back_to(F, 1)
    down(F, 3)
    press(F, ["A"], 60, "effectpage")
    press(F, ["R", "A"], 30, "effect")
    F.run(30)
    shot(F, "effectlater")
    back_to(F, 1)
    down(F, 1)
    press(F, ["A"], 40, "motioncamera")
    press(F, ["A"], 40, "eventcamerapage")
    press(F, ["R", "A"], 60, "eventcamera")
    back_to(F, 1)
    back_to(F, 0)
    down(F, 1)
    press(F, ["A"], 40, "deletepage")
    back_to(F, 0)
    press(F, ["Select"], 40, "option")
    press(F, ["A"], 40, "modellist")
    press(F, ["A"], 40, "modeltitle")
    back_to(F, 35)
    down(F, 1)
    press(F, ["A"], 40, "info")
    press(F, ["A"], 40, "infotoggled")
    shot(F, "end")
