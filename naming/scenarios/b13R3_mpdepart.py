import os
import shutil
import struct
import tempfile

import kitpaths

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
PLAY = kitpaths.PLAY
OUT = os.path.join(kitpaths.SP, "names", "b13", "R3", "mpdepart")
BATTLE = 0x02114E04
BATTLE_UI = 0x023951B0
PANEL_ORDER = 0x6C
PANELS = 0x958
PANEL_SIZE = 0x448
MEMBER = 0x4C
PANEL_COUNT = 0x02183FF0
ROUTE = [
    (["Down"], 30), (["Left"], 45), (["Down"], 80), (["Left"], 40), (["Down"], 60), (None, 150),
    (["Down"], 16), (["Right"], 94), (["Down"], 150), (None, 150),
    (["Down"], 180), (["Left"], 180), (["Down", "Left"], 30),
]


def run_dir():
    path = OUT
    n = 2
    while os.path.exists(path):
        path = f"{OUT}.r{n}"
        n += 1
    os.makedirs(path)
    return path


def both(F, keys, frames):
    for c in F.cons:
        c.set_keys(keys or [])
    F.run(frames)
    for c in F.cons:
        c.set_keys([])


def panels(con):
    order = struct.unpack("<4b", con.read(BATTLE_UI + PANEL_ORDER, 4))
    members = [struct.unpack("<i", con.read(BATTLE_UI + PANELS + i * PANEL_SIZE + MEMBER, 4))[0] for i in range(4)]
    count = struct.unpack("<i", con.read(PANEL_COUNT, 4))[0]
    return f"order {list(order)} members {members} count {count}"


def note(F, log, out, tag, shots=False):
    from PIL import Image
    host = F.cons[0]
    states = " ".join(f"battle[{i}] {c.read(BATTLE, 1)[0]}" for i, c in enumerate(F.cons))
    line = f"f{host.frames} {tag}: {states}"
    if host.read(BATTLE, 1)[0] == 3:
        line += f"; host {panels(host)}"
    log.write(line + "\n")
    log.flush()
    if shots:
        px = bytes(host.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{host.frames:05d}_{tag}.png"))


def play(F):
    from melonds_mcp.native import Console

    out = run_dir()
    log = open(os.path.join(out, "mpdepart.log"), "w", encoding="utf-8", newline="\n")
    work = tempfile.mkdtemp(prefix="dyn_guest_")
    guest = Console(nickname="NamingGuest")
    try:
        save = os.path.join(work, "guest.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "guest.sav"), save)
        guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        guest.load_state(os.path.join(PLAY, "states", "mp_joined.1.mst"))
        F.cons.append(guest)
        F.run(30)
        hx, hz = F.pos(0)
        F.move_to(1, tx=hx, tz=hz, max_steps=200)
        note(F, log, out, "gathered")
        for keys, frames in ROUTE:
            both(F, keys, frames)
        note(F, log, out, "route")
        for _ in range(10):
            if F.cons[0].read(BATTLE, 1)[0] == 3 or F.cons[1].read(BATTLE, 1)[0] == 3:
                break
            both(F, ["Left"], 24)
        note(F, log, out, "contact")
        for n in range(4):
            F.run(150)
            note(F, log, out, f"battle{n}", shots=True)
        guest.reset()
        note(F, log, out, "reset", shots=True)
        for n in range(12):
            F.run(150)
            note(F, log, out, f"after{n:02d}", shots=True)
    finally:
        log.close()
        if guest in F.cons:
            F.cons.remove(guest)
        guest.close()
        shutil.rmtree(work, ignore_errors=True)
