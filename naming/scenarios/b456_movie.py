import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b456", "movie"))


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "movie.log"), "a") as fh:
        fh.write(line + "\n")


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{name}.png"))


def log(F, tag=""):
    con = F.cons[0]
    mode = con.read(GAME_STATE + 4, 1)[0]
    movie = con.read(GAME_STATE + 0x63D6, 1)[0]
    head = struct.unpack("<3i", bytes(con.read(0x0219D0C0, 12)))
    w = struct.unpack("<13i", bytes(con.read(0x0219D144, 0x34)))
    q = struct.unpack("<3Q", bytes(con.read(0x0219D178, 0x18)))
    entry = ""
    if 0x02000000 <= (w[4] & 0xFFFFFFFF) < 0x02400000:
        e = bytes(con.read(w[4] & 0xFFFFFFFF, 0x18))
        entry = f" entry +10 {e[0x10]} +12 {struct.unpack_from('<h', e, 0x12)[0]} +14 {struct.unpack_from('<I', e, 0x14)[0]}"
    names = ("d144", "d148", "d14c", "d150", "d154", "d158", "d15c", "d160", "d164", "d168", "d16c", "d170", "d174")
    body = " ".join(f"{n} {v & 0xFFFFFFFF:#x}" for n, v in zip(names, w))
    write(f"f{con.frames} {tag} mode {mode} movie {movie} d0c0 {head[0]} d0c8 {head[2] & 0xFFFFFFFF:#x} {body} "
          f"d178 {q[0]} d180 {q[1]} d188 {q[2]} keys {struct.unpack('<H', bytes(con.read(0x027FFFA8, 2)))[0]:#06x}"
          f"{entry}")


def step(F, keys, frames, name, every=10):
    F.hold(0, keys, 10)
    log(F, "+".join(keys))
    for k in range(frames):
        F.run(1)
        if k % every == 0:
            log(F)
    shot(F, name)


def lid(F, frames, name):
    con = F.cons[0]
    con.set_lid(True)
    log(F, "lid closed")
    for k in range(frames):
        F.run(1)
        if k % 10 == 0:
            log(F)
    shot(F, name)
    con.set_lid(False)
    log(F, "lid opened")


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
    for _ in range(6):
        F.hold(0, ["Down"], 3)
        F.run(27)
    shot(F, "debugmenu")
    F.hold(0, ["A"], 3)
    log(F, "A on Movie")
    for _ in range(204):
        F.run(30)
        log(F)
    shot(F, "movielist")
    step(F, ["Down"], 30, "down")
    step(F, ["Down"], 30, "down")
    step(F, ["Down"], 30, "down")
    step(F, ["A"], 1500, "tbc")
    step(F, ["Down"], 30, "down")
    step(F, ["A"], 4200, "op", 30)
    step(F, ["Start"], 120, "pause")
    step(F, ["Start"], 240, "resume")
    lid(F, 180, "lidclosed")
    step(F, [], 240, "lidopened")
    step(F, ["B"], 300, "skip")
