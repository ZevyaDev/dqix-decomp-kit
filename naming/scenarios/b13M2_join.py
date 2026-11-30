import os
import shutil
import struct
import tempfile

import kitpaths

START = {"save": "states/host.sav", "state": "states/found_world.0.mst"}
PLAY = kitpaths.PLAY
OUT = os.path.join(kitpaths.SP, "names", "b13", "M2", "join")
WIRELESS = 0x020FEFEC


def log_path():
    base = os.path.join(OUT, "join.log")
    n = 2
    path = base
    while os.path.exists(path):
        path = f"{base}.r{n}"
        n += 1
    return path


def step(F, frames):
    from melonds_mcp.native import MelonError, wait_group

    try:
        F.run(frames)
    except MelonError as e:
        if not any(f"console {c.id} is running" in str(e) for c in F.cons[1:]):
            raise
        wait_group(F.cons[1:], 120000)


def note(F, log, name):
    for n, c in enumerate(F.cons):
        state = struct.unpack("<i", c.read(WIRELESS, 4))[0]
        masks = c.read(WIRELESS + 0x100C, 6)
        slots = list(c.read(WIRELESS + 0x1038, 4))
        log.write(f"f{c.frames} {name} con{n} state {state} joined {masks[0]:#04x} count {masks[1]} "
                  f"disconnected {masks[2]:#04x} +100f {masks[3]:#04x} +1010 {masks[4]:#04x} slots {slots}\n")
    log.flush()


def shot(F, log, tag, name):
    from PIL import Image
    for n, c in enumerate(F.cons):
        px = bytes(c.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"{tag}_f{c.frames}_con{n}_{name}.png"))
    note(F, log, name)


def play(F):
    from melonds_mcp.native import Console

    os.makedirs(OUT, exist_ok=True)
    path = log_path()
    tag = os.path.basename(path).replace("join.log", "join").replace(".", "_")
    work = tempfile.mkdtemp(prefix="dyn_guest_")
    guest = Console(nickname="NamingGuest")
    log = open(path, "w", encoding="utf-8")
    try:
        save = os.path.join(work, "guest.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "guest.sav"), save)
        guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        guest.load_state(os.path.join(PLAY, "states", "found_world.1.mst"))
        F.cons.append(guest)
        step(F, 60)
        shot(F, log, tag, "start")
        for press in range(8):
            guest.set_keys(["A"])
            step(F, 4)
            guest.set_keys([])
            for _ in range(10):
                step(F, 15)
                note(F, log, f"a{press}")
            shot(F, log, tag, f"a{press}")
            if F.cons[0].read(WIRELESS + 0x100C, 1)[0] & 2:
                break
        for i in range(40):
            step(F, 15)
            note(F, log, f"w{i}")
            if i % 10 == 9:
                shot(F, log, tag, f"w{i}")
    finally:
        log.close()
        if guest in F.cons:
            F.cons.remove(guest)
        guest.close()
        shutil.rmtree(work, ignore_errors=True)
