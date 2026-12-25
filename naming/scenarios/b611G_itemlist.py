import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b611", "G", "itemlist"))
    os.makedirs(out, exist_ok=True)

    def press(key, wait, tag=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if not tag:
            return
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{tag}.png"))

    F.run(30)
    press("X", 60)
    press("Right", 20)
    press("Down", 20)
    press("A", 200)
    press("Down", 30)
    press("Down", 30)
    press("A", 200, "all")
    press("Down", 60, "items")
    press("Down", 60, "important_items")
    press("Down", 60, "wrapped")
