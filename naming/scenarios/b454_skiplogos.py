import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
SCENE = 0x022A3558
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b454", "skiplogos"))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "boot.log"), "a") as fh:
        fh.write(line + "\n")


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{name}.png"))


def log(F):
    con = F.cons[0]
    mode = con.read(GAME_STATE + 4, 1)[0]
    title, = struct.unpack("<i", bytes(con.read(GAME_STATE + 0x7F6C, 4)))
    idle = con.read(GAME_STATE + 0x7F70, 1)[0]
    state, counter = struct.unpack("<ii", bytes(con.read(SCENE, 8)))
    timer, = struct.unpack("<i", bytes(con.read(SCENE + 0x4E4, 4)))
    main = struct.unpack("<fii", bytes(con.read(SCENE + 0x4E8, 12)))
    sub = struct.unpack("<fii", bytes(con.read(SCENE + 0x4F4, 12)))
    write(f"f{con.frames} mode {mode} title {title} idle {idle} scene+0 {state} +4 {counter} "
          f"+4e4 {timer} +4e8 {main[0]:.2f} +4ec {main[1]} +4f0 {main[2]} "
          f"+4f4 {sub[0]:.2f} +4f8 {sub[1]} +4fc {sub[2]}")


def play(F):
    for i in range(130):
        if i % 3 == 0:
            F.hold(0, ["A"], 3)
            F.run(7)
        else:
            F.run(10)
        log(F)
        if i % 6 == 5:
            shot(F, "boot")
