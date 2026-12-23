import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b515", "cursor"))
MENU_POINTER = 0x021D83AC


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{name}.png"))


def log(F, name):
    con = F.cons[0]
    menu = u32(F, MENU_POINTER)
    line = f"f{con.frames} {name}: menu 0x{menu:x}"
    if menu:
        state, next_state, step = struct.unpack("<3i", con.read(menu + 0x1BB8, 12))
        flag, = struct.unpack("<B", con.read(menu + 0x1C2F, 1))
        scripted, = struct.unpack("<B", con.read(menu + 0x2485, 1))
        tasks = struct.unpack("<5i", con.read(menu + 0x1BA4, 20))
        task, = struct.unpack("<i", con.read(menu + 0x1BC4, 4))
        line += f" state {state} next {next_state} step {step} flag1c2f {flag} flag2485 {scripted} tasks {tasks} task1bc4 {task}"
    with open(os.path.join(OUT, "cursor.log"), "a") as fh:
        fh.write(line + "\n")


def tap(F, key, wait, name=None):
    F.hold(0, [key], 3)
    F.run(wait)
    if name:
        shot(F, name)
        log(F, name)


def play(F):
    F.run(30)
    shot(F, "start")
    log(F, "start")
    F.hold(0, ["X"], 1)
    F.run(11)
    F.hold(0, ["Down"], 1)
    for i in range(16):
        F.run(1)
        log(F, f"k{i}")
    F.run(60)
    shot(F, "menu")
    log(F, "menu")
    F.hold(0, ["B"], 3)
    F.run(90)
    shot(F, "end")
    log(F, "end")
