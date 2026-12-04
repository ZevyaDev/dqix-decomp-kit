import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
GAME_STATE = 0x020F33D8
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b455", "selstart"))
EXIT_KEYS = ["Select", "Start"]


def write(line):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "selstart.log"), "a") as fh:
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
    scene, = struct.unpack("<I", bytes(con.read(GAME_STATE, 4)))
    if not 0x02000000 <= scene < 0x02400000:
        write(f"f{con.frames} {tag} mode {mode} scene {scene:#x}")
        return
    v = bytes(con.read(scene, 0x358))
    state, other = struct.unpack_from("<ii", v, 0x194)
    page, = struct.unpack_from("<i", v, 0x1a4)
    ms, start, now, avg = struct.unpack_from("<QQQQ", v, 0x22c)
    fps, = struct.unpack_from("<f", v, 0x24c)
    rows = struct.unpack_from("<41h", v, 0x268)
    camera, = struct.unpack("<I", bytes(con.read(GAME_STATE + 0x3B0, 4)))
    orbit = struct.unpack("<3i", bytes(con.read(camera + 0x70, 12))) if camera else ()
    write(f"f{con.frames} {tag} mode {mode} scene {scene:#x} +84 {struct.unpack_from('<I', v, 0x84)[0]:#x} "
          f"+194 {state} +198 {other} +1a4 {page} +22c {ms} +234 {start} +23c {now} +244 {avg} "
          f"+24c {fps:.3f} +268 {rows} camera {camera:#x} orbit {orbit}")


def step(F, keys, frames, name):
    F.hold(0, keys, 30 if "X" in keys else 3)
    log(F, "+".join(keys))
    for _ in range(frames):
        F.run(1)
        log(F)
    shot(F, name)


def play(F):
    con = F.cons[0]
    poked = False
    for _ in range(120):
        F.run(1)
        if not poked and con.read(GAME_STATE + 4, 1)[0] == 6:
            con.write(GAME_STATE + 4, bytes([0]))
            poked = True
            write(f"f{con.frames} game mode 6 -> wrote 0")
    shot(F, "buildtext")
    F.hold(0, ["A"], 3)
    F.run(87)
    for _ in range(5):
        F.hold(0, ["Down"], 3)
        F.run(27)
    shot(F, "debugmenu")
    F.hold(0, ["A"], 3)
    write(f"f{con.frames} A on the debug menu")
    while not struct.unpack("<I", bytes(con.read(GAME_STATE, 4)))[0]:
        F.run(1)
    for _ in range(60):
        log(F)
        F.run(1)
    shot(F, "topmenu")
    if EXIT_KEYS != ["B"]:
        step(F, EXIT_KEYS, 300, "exit")
        return
    step(F, ["A"], 40, "load")
    step(F, ["Down"], 20, "down")
    step(F, ["Down"], 20, "down")
    step(F, ["A"], 60, "monsters")
    step(F, ["A"], 120, "motion")
    step(F, ["Down"], 20, "down")
    step(F, ["A"], 60, "run")
    step(F, ["B"], 60, "back")
    step(F, ["X", "Left"], 30, "yaw")
    step(F, ["X", "Up"], 30, "height")
    step(F, ["Start"], 40, "start")
    step(F, ["B"], 40, "back")
    step(F, ["Select"], 40, "option")
    step(F, ["B"], 40, "back")
    step(F, ["B"], 40, "back")
    step(F, ["B"], 300, "exit")
