import os
import shutil
import struct
import tempfile

import kitpaths

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
PLAY = kitpaths.PLAY
OUT = os.path.join(kitpaths.SP, "names", "b451", "mpdepart_log")
BATTLE = 0x02114E04
BATTLE_UI = 0x023951B0
PANEL_ORDER = 0x6C
PANELS = 0x958
PANEL_SIZE = 0x448
MEMBER = 0x4C
PANEL_COUNT = 0x02183FF0
SCENE = 0x02391A50
GAME_STATE = 0x020F33D8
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


def u32(con, addr):
    return struct.unpack("<I", con.read(addr, 4))[0]


def enemies(con):
    out = []
    for i in range(0xC0, 0xC8):
        o = u32(con, GAME_STATE + 8 + 4 * i)
        if 0x02000000 <= o < 0x02400000:
            st = u32(con, o + 0x138)
            if 0x02000000 <= st < 0x02400000:
                cur, _, mx = struct.unpack("<HHH", con.read(st, 6))
                out.append(f"{i:#x}:{cur}/{mx}")
    return " ".join(out)


def state(con):
    if con.read(BATTLE, 1)[0] != 3:
        return "no battle"
    ea8, eac = struct.unpack("<ii", con.read(SCENE + 0xEA8, 8))
    flag = con.read(SCENE + 0x7748, 1)[0]
    return f"state {ea8} step {eac} +0x7748 {flag} enemies {enemies(con)}"


def play(F):
    from melonds_mcp.native import Console

    out = run_dir()
    log = open(os.path.join(out, "mpdepart_log.log"), "w", encoding="utf-8", newline="\n")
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
        for keys, frames in ROUTE:
            both(F, keys, frames)
        for _ in range(10):
            if F.cons[0].read(BATTLE, 1)[0] == 3 or F.cons[1].read(BATTLE, 1)[0] == 3:
                break
            both(F, ["Left"], 24)
        last = None
        for _ in range(60):
            F.run(10)
            line = state(F.cons[0])
            if line != last:
                log.write(f"f{F.cons[0].frames} {line}\n")
                log.flush()
                last = line
        guest.reset()
        log.write(f"f{F.cons[0].frames} guest reset\n")
        for _ in range(240):
            F.run(10)
            line = state(F.cons[0])
            if line != last:
                log.write(f"f{F.cons[0].frames} {line}\n")
                log.flush()
                last = line
    finally:
        log.close()
        if guest in F.cons:
            F.cons.remove(guest)
        guest.close()
        shutil.rmtree(work, ignore_errors=True)
