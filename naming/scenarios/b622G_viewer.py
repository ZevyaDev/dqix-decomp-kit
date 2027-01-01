import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b622", "G", "viewer"))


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


def models(F):
    node, = read(F, "I", viewer(F) + 0x2C)
    found = []
    while ram(node) and len(found) < 12:
        model, node = read(F, "II", node)
        found.append(model)
    return found


def log(F, tag):
    con = F.cons[0]
    scene = viewer(F)
    v = bytes(con.read(scene, 0x358))
    current, selected = struct.unpack_from("<II", v, 0x30)
    rows = struct.unpack_from("<41h", v, 0x268)
    count, first, last, cursor = struct.unpack_from("<4h", v, 0x2C4 + 0x5A)
    write(f"f{con.frames} {tag} mode {mode(F)} other {struct.unpack_from('<i', v, 0x198)[0]} page {page(F)} "
          f"entries {count} first {first} last {last} cursor {cursor} rows2 {rows[2]} rows3 {rows[3]} "
          f"rows36 {rows[36]} rows37 {rows[37]} info {v[0x19c:0x1a1].hex()} field {v[0x1a1]} redraw {v[0x350]}")
    loaded = [f"{m:#x}:{con.read(m + 0x1C, 1)[0]}" for m in models(F)]
    slots = " ".join("".join(str(v[base + 8 * i]) for i in range(4)) for base in (0xC8, 0xE8, 0x108))
    line = (f"    models {loaded} current {current:#x} selected {selected:#x} "
            f"removed {struct.unpack_from('<b', v, 0x38)[0]} slots {slots}")
    if current in models(F):
        m = bytes(con.read(current, 0x5C))
        w = struct.unpack("<23I", m)
        line += f" paused {m[0x3a]} flags {w[17]} battle {w[18]}"
    write(line)


def press(F, keys, frames, name=None, held=3):
    F.hold(0, keys, held)
    F.run(frames)
    log(F, "+".join(keys))
    if name:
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
    for _ in range(12):
        if page(F) == target and mode(F) == 0:
            return
        press(F, ["B"], 40)


def load_all(F):
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 120, "pc")
    press(F, ["R"], 120, "pc_battle")
    press(F, ["R"], 120, "pc_nobattle")
    back_to(F, 4)
    choose(F, 1, ["A"], 180, "doll")
    back_to(F, 1)
    choose(F, 1, ["A"], 40)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 120, "npc")
    back_to(F, 1)
    choose(F, 2, ["A"], 60, "monsterpage")
    press(F, ["L"], 40, "monsterpage_l")
    press(F, ["L"], 40, "monsterpage_l2")
    choose(F, 1, ["A"], 120, "monster")
    press(F, ["L", "A"], 20, "monster_loop")
    press(F, ["R", "A"], 20, "monster_paused")
    press(F, ["R", "A"], 20, "monster_resumed")
    press(F, ["L", "A"], 20, "monster_noloop")
    back_to(F, 0)


def operation(F):
    choose(F, 2, ["A"], 40, "operationpage")
    for i in range(4):
        choose(F, i, ["A"], 40, f"operation{i}")
        back_to(F, 3)
    back_to(F, 0)


def delete_page(F):
    choose(F, 1, ["A"], 40, "deletepage")
    choose(F, 3, ["A"], 40, "delete_last")
    choose(F, 1, ["A"], 40, "delete_middle")
    choose(F, 0, ["A"], 40, "delete_first")
    choose(F, 0, ["A"], 40, "delete_only")
    press(F, ["A"], 40, "delete_none")
    back_to(F, 0)


def option_delete(F, rows, name):
    press(F, ["Select"], 40, f"{name}_option")
    choose(F, 0, ["A"], 40, f"{name}_list")
    for i, target in enumerate(rows):
        choose(F, target, ["A"], 40, f"{name}_model{i}")
        choose(F, 0, ["A"], 40, f"{name}_move{i}")
        press(F, ["B"], 40)
        choose(F, 1, ["A"], 40, f"{name}_deleted{i}")
    press(F, ["Select"], 40, f"{name}_closed")


def info(F):
    press(F, ["Select"], 40)
    choose(F, 1, ["A"], 40, "info")
    for i in range(4):
        choose(F, i, ["A"], 40, f"info{i}_off")
        press(F, ["A"], 40, f"info{i}_on")
    choose(F, 4, ["A"], 40, "info4_on")
    press(F, ["A"], 40, "info4_off", held=10)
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
    load_all(F)
    operation(F)
    delete_page(F)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 120, "pc2")
    back_to(F, 4)
    choose(F, 1, ["A"], 180, "doll2")
    option_delete(F, (0, 0), "pages")
    back_to(F, 1)
    choose(F, 1, ["A"], 40)
    choose(F, 0, ["A"], 40)
    choose(F, 0, ["A"], 120, "npc2")
    option_delete(F, (0,), "npc")
    back_to(F, 1)
    choose(F, 2, ["A"], 60)
    choose(F, 1, ["A"], 120, "monster2")
    option_delete(F, (0,), "motion")
    choose(F, 1, ["A"], 120, "monster3")
    info(F)
    shot(F, "end")
