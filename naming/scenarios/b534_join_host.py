import os
import shutil
import struct
import tempfile
import time

import kitpaths

START = {"save": "states/host.sav", "state": "states/found_world.0.mst"}
PLAY = kitpaths.PLAY
WIRELESS = 0x020FEFEC
LINK = 0x021015A0
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b534", "join_host"))


def step(F, frames):
    from melonds_mcp.native import MelonError, wait_group

    try:
        F.run(frames)
    except MelonError as e:
        if "is running" not in str(e):
            raise
        wait_group(F.cons, 120000)


def note(F, log, tag):
    for n, c in enumerate(F.cons):
        state = struct.unpack("<i", c.read(WIRELESS, 4))[0]
        masks = c.read(WIRELESS + 0x100C, 2)
        log.write(f"t{time.time() % 10000:.0f} f{c.frames} {tag} con{n}: wireless {state} joined {masks[0]:#04x} count {masks[1]}\n")
    log.flush()


def shot(F, log, tag):
    from PIL import Image
    for n, c in enumerate(F.cons):
        px = bytes(c.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{c.frames:05d}_con{n}_{tag}.png"))
    note(F, log, tag)


def play(F):
    from melonds_mcp.native import Console

    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "join_host.log"), "w", encoding="utf-8", newline="\n")
    work = tempfile.mkdtemp(prefix="b534_guest_")
    guest = Console(nickname="NamingGuest")
    try:
        save = os.path.join(work, "guest.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "guest.sav"), save)
        guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        guest.load_state(os.path.join(PLAY, "states", "found_world.1.mst"))
        F.cons.append(guest)
        step(F, 60)
        shot(F, log, "start")
        for press in range(8):
            guest.set_keys(["A"])
            step(F, 4)
            guest.set_keys([])
            for _ in range(10):
                step(F, 10)
                note(F, log, f"a{press}")
            shot(F, log, f"a{press}")
            if F.cons[0].read(WIRELESS + 0x100C, 1)[0] & 2:
                break
        for i in range(130):
            step(F, 10)
            note(F, log, f"w{i}")
            if i % 20 == 19:
                shot(F, log, f"w{i}")
        shot(F, log, "end")
    finally:
        log.close()
        if guest in F.cons:
            F.cons.remove(guest)
        guest.close()
        shutil.rmtree(work, ignore_errors=True)
