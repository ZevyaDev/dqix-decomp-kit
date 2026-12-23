import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b505", "ex1"))
KEYS = [("A", 120), ("A", 180), ("Down", 30), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("Right", 40), ("Right", 40), ("Right", 40)]


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def play(F):
    import dqix_flows
    F.run(30)
    for _ in range(3):
        if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
            break
        F.hold(0, ["Down"], 20)
        F.run(20)
    shot(F, "patty")
    for n, (key, wait) in enumerate(KEYS):
        F.hold(0, [key], 3)
        F.run(wait)
        shot(F, f"p{n:02d}{key}")
