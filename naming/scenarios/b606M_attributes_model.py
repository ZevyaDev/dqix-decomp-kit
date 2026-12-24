import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b606", "M", "attributes_model"))


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    F.run(30)
    for key in ("X", "Down", "Down"):
        tap(F, key, 30)
    tap(F, "A", 90)
    tap(F, "A", 150)
    shot(F, "attributes")
    for keys in (["L"], ["L", "R"], ["R"], ["L", "R"], ["Up"], ["Down"]):
        F.hold(0, keys, 30)
        F.run(4)
        shot(F, "held_" + "_".join(keys))
        F.run(60)
        shot(F, "after_" + "_".join(keys))
    tap(F, "Right", 90)
    shot(F, "right")
