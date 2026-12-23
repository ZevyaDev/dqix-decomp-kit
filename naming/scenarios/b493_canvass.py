import importlib.util
import os
import struct

import kitpaths

_here = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(_here, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b493_lib = _load("b493_lib")

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b493", "canvass_shots")
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
WINDOW = 0x021152F4
RECEPTION = 0x02388BAC
RESOURCES = 0x022A6C28


def run_dir():
    path = OUT
    n = 2
    while os.path.exists(path):
        path = f"{OUT}.r{n}"
        n += 1
    os.makedirs(path)
    return path


def status(con):
    state, step = struct.unpack("<hh", bytes(con.read(RECEPTION + 4, 4)))
    entry, = struct.unpack("<h", bytes(con.read(RECEPTION + 0xA, 2)))
    shown, message = struct.unpack("<ii", bytes(con.read(WINDOW + 0x998, 8)))
    tail = bytes(con.read(RECEPTION + 0x13E8, 8)).hex()
    guests, = struct.unpack("<i", bytes(con.read(ZONE + 0x840 + 0x1B34, 4)))
    allowed = con.read(ZONE + 0x840 + 0x1B60, 1)[0]
    profile = bytes(con.read(GAME_STATE + 0x569C, 8)).hex()
    has_map = con.read(RECEPTION + 0x9AD, 1)[0]
    tag = con.read(RECEPTION + 0x1008, 1)[0]
    gift = con.read(RECEPTION + 0xF13, 1)[0]
    fades = struct.unpack("<ii", bytes(con.read(RESOURCES + 0x14, 4)) + bytes(con.read(RESOURCES + 0x20, 4)))
    return (f"reception state {state} step {step:#x} entryMode {entry} +0x9ad {has_map} +0xf13 {gift} "
            f"+0x1008 {tag} +0x13e8 {tail} | window +0x998 {shown} +0x9a0 {message} | zone +0x2374 {guests} "
            f"+0x23a0 {allowed} | GameState+0x569c {profile} | GameResources +0x14 {fades[0]} +0x20 {fades[1]}")


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    b493_lib.start(F, "canvass")
    out = run_dir()
    log = open(os.path.join(out, "canvass.log"), "w", encoding="utf-8")
    last = [None]

    def check():
        line = status(con)
        if line != last[0]:
            log.write(f"f{con.frames} {line}\n")
            log.flush()
            last[0] = line

    def wait(frames):
        for _ in range(0, frames, 10):
            F.run(10)
            check()

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        log.write(f"f{con.frames} shot {name}\n")
        log.flush()

    def press(key, frames, name):
        F.hold(0, [key], 3)
        wait(frames)
        shot(name)

    wait(30)
    zone_map = struct.unpack("<I", bytes(con.read(ZONE + 8, 4)))[0]
    log.write(f"zone +8 {zone_map:#x} +0xd {con.read(zone_map + 0xD, 1)[0]:#x}\n")
    F.go_npc(0, dqix_flows.NPC["Erinn"])
    wait(90)
    dqix_flows.advance(F, 0, 1)
    dqix_flows.menu_pick(F, 0, 1)
    press("Down", 20, "pick")
    press("A", 240, "pointers_question")
    press("Down", 30, "pointers_no")
    press("A", 240, "map_question")
    press("A", 300, "map_yes")
    press("A", 150, "map_pick")
    for n in range(4):
        press("A", 150, f"list_a{n}")
    for n in range(4):
        press("A", 150, f"a{n}")
    wait(600)
    shot("waiting")
    press("B", 120, "finish_question")
    press("A", 300, "finish_yes")
    for n in range(6):
        press("A", 150, f"exit_a{n}")
    wait(300)
    shot("end")
    log.close()
