import math
import os
import struct

import kitpaths

START = {"save": "saves/story/011 - Arrival in Stornway.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b820", "guard"))
GAME_STATE = 0x020F33D8
PATH = ((14.25, -6.75), (13.25, -6.75), (13.0, -6.75), (10.75, -4.75), (10.25, -4.75), (2.0, -19.5), (0.5, -19.75),
        (-0.25, -20.25))
KEYS = (("Up",), ("Up", "Right"), ("Right",), ("Down", "Right"), ("Down",), ("Down", "Left"), ("Left",), ("Up", "Left"))


def position(F):
    con = F.cons[0]
    player = struct.unpack("<I", con.read(GAME_STATE + 8, 4))[0]
    return [v / 4096 for v in struct.unpack("<3i", con.read(player + 0x44, 12))]


def walk_to(F, tx, tz):
    stuck = 0
    for _ in range(150):
        x, _, z = position(F)
        distance = math.hypot(tx - x, tz - z)
        if distance < 0.35:
            return
        angle = math.degrees(math.atan2(tx - x, z - tz)) % 360
        F.hold(0, list(KEYS[int((angle + 22.5) // 45) % 8]), max(2, min(12, int(distance * 8))))
        nx, _, nz = position(F)
        stuck = stuck + 1 if math.hypot(nx - x, nz - z) < 0.04 else 0
        if stuck > 4:
            return


def shot(F, tag):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def play(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(4):
        F.hold(0, ["A"], 3)
        F.run(60)
    F.close(0)
    F.move_to(0, tz=13.6, tol=0.2)
    F.move_to(0, tx=0.2, tol=0.2)
    for _ in range(40):
        F.hold(0, ["Down"], 12)
        if F.pos3(0)[0] > 10:
            break
    F.run(300)
    for x, z in PATH:
        walk_to(F, x, z)
    F.hold(0, ["Up"], 2)
    F.run(6)
    F.hold(0, ["A"], 3)
    F.run(100)
    shot(F, "talk")
    for page in range(4):
        F.hold(0, ["A"], 3)
        F.run(80)
        shot(F, f"page{page}")
