import os
import shutil
import struct
import tempfile

import kitpaths

START = {"save": "states/guest.sav", "state": "states/found_world.1.mst"}
PLAY = kitpaths.PLAY
WIRELESS = 0x020FEFEC
LINK = 0x021015A0
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M7", "guestjoin"))


def step(F, frames):
    from melonds_mcp.native import MelonError, wait_group

    try:
        F.run(frames)
    except MelonError as e:
        if not any(f"console {c.id} is running" in str(e) for c in F.cons[1:]):
            raise
        wait_group(F.cons[1:], 120000)


def note(F, log, tag):
    for n, c in enumerate(F.cons):
        state = struct.unpack("<i", c.read(WIRELESS, 4))[0]
        link = struct.unpack("<i", c.read(LINK + 0x10, 4))[0]
        found = c.read(WIRELESS + 0xC, 1)[0]
        log.write(f"f{c.frames} {tag} con{n}: wireless {state} link {link} found {found} "
                  f"info {c.read(WIRELESS + 0x1014, 0x24).hex(' ')}\n")
    record = F.cons[0].read(WIRELESS + 0x10, 0xC0)
    log.write(f"  guest record +0x40 {record[0x40:0x50].hex(' ')} +0x50 {record[0x50:0x74].hex(' ')}\n")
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
    log = open(os.path.join(OUT, "guestjoin.log"), "w", encoding="utf-8", newline="\n")
    work = tempfile.mkdtemp(prefix="dyn_host_")
    host = Console(nickname="NamingHost")
    try:
        save = os.path.join(work, "host.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "host.sav"), save)
        host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        host.load_state(os.path.join(PLAY, "states", "found_world.0.mst"))
        F.cons.append(host)
        step(F, 60)
        shot(F, log, "start")
        for press in range(6):
            F.cons[0].set_keys(["A"])
            step(F, 4)
            F.cons[0].set_keys([])
            for k in range(6):
                step(F, 20)
                note(F, log, f"a{press}.{k}")
            shot(F, log, f"a{press}")
            if struct.unpack("<i", F.cons[0].read(LINK + 0x10, 4))[0] == 5:
                break
        for i in range(6):
            step(F, 30)
            note(F, log, f"w{i}")
        shot(F, log, "end")
    finally:
        log.close()
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
