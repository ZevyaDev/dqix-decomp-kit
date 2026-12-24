import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b606", "M", "label_touch"))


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


def touch(F, x, y, name):
    F.cons[0].touch(x, y)
    F.run(4)
    F.cons[0].touch()
    F.run(12)
    shot(F, name)
    F.run(60)


def play(F):
    F.run(30)
    tap(F, "X", 60)
    tap(F, "Right", 20)
    tap(F, "Down", 20)
    tap(F, "A", 200)
    tap(F, "Down", 30)
    tap(F, "A", 200)
    shot(F, "choices")
    touch(F, 106, 108, "touch_armour")
    touch(F, 106, 92, "touch_weapons")
    tap(F, "Down", 40)
    shot(F, "down")
    touch(F, 106, 92, "touch_weapons_again")
    touch(F, 106, 92, "touch_weapons_confirm")
    F.run(120)
    shot(F, "end")
