import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M7", "useitem"))


def shot(F, name):
    from PIL import Image
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{F.cons[0].frames:05d}_{name}.png"))


def tap(F, key, wait, name=None):
    F.hold(0, [key], 3)
    F.run(wait)
    if name:
        shot(F, name)


def play(F):
    os.makedirs(OUT, exist_ok=True)
    F.run(30)
    tap(F, "X", 60, "menu")
    tap(F, "A", 90, "items")
    tap(F, "A", 90, "member")
    tap(F, "A", 90, "item")
    tap(F, "A", 90, "use")
    tap(F, "A", 120, "target")
    for i in range(4):
        tap(F, "A", 90, f"advance{i}")
    for i in range(5):
        tap(F, "B", 40)
    shot(F, "closed")
