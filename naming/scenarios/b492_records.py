import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b492", "records")


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(OUT)
    os.makedirs(out, exist_ok=True)

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))

    def press(key, frames, name):
        F.hold(0, [key], 3)
        F.run(frames)
        if name:
            shot(name)

    F.run(30)
    press("X", 60, "menu")
    press("Right", 20, None)
    press("Down", 20, "pick")
    press("A", 400, "records")
    for n in range(3):
        press("Down", 30, None)
    shot("cursor")
    press("A", 300, "recipes")
    press("B", 400, "back")
    press("B", 300, "closed")
