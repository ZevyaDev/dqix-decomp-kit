import os
import shutil
import struct
import tempfile

import kitpaths

START = {"save": "states/guest.sav", "state": "states/inn.1.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b458", "tagpair")
PLAY = kitpaths.PLAY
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
    from melonds_mcp.native import Console
    con = F.cons[0]
    out = run_dir()
    log = open(os.path.join(out, "tagpair.log"), "w", encoding="utf-8", newline="\n")
    work = tempfile.mkdtemp(prefix="dyn_host_")
    host = Console(nickname="NamingHost")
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
        for i, c in enumerate(F.cons):
            px = bytes(c.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(out, f"f{c.frames:05d}_{i}_{name}.png"))
        log.write(f"f{con.frames} shot {name}\n")
        log.flush()

    def press(keys, frames, name, cons=None):
        for c in cons or F.cons:
            c.set_keys(keys)
        wait(10)
        for c in cons or F.cons:
            c.set_keys([])
        wait(frames)
        shot(name)

    try:
        save = os.path.join(work, "host.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "host.sav"), save)
        host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        host.load_state(os.path.join(PLAY, "states", "inn.0.mst"))
        F.cons.append(host)
        wait(30)
        for i in range(2):
            F.go_npc(i, dqix_flows.NPC["Erinn"])
        wait(90)
        for i in range(2):
            dqix_flows.advance(F, i, 1)
            dqix_flows.menu_pick(F, i, 1)
        press(["Down"], 20, "pick")
        for n in range(18):
            press(["A"], 140, f"a{n:02d}")
        for n in range(10):
            wait(300)
            shot(f"tag{n}")
        press(["B"], 120, "finish_question")
        press(["A"], 300, "finish_yes")
        for n in range(12):
            press(["A"], 140, f"exit{n}", [con])
            state, step = struct.unpack("<hh", bytes(con.read(RECEPTION + 4, 4)))
            if state == 2 and step == 2:
                break
        press(["Down"], 20, "pick_again", [con])
        press(["A"], 240, "canvass_again", [con])
        for n in range(4):
            press(["A"], 140, f"again{n}", [con])
        wait(300)
        shot("end")
    finally:
        log.close()
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
