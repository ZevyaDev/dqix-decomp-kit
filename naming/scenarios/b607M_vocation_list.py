import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b607", "M", "vocation_list"))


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
    for page in range(1, 5):
        tap(F, "A", 120)
        shot(F, f"category{page}")
    for member in range(1, 4):
        tap(F, "Y", 120)
        shot(F, f"member{member}")
    tap(F, "A", 120)
    shot(F, "category5")
