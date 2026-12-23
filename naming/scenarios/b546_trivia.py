import os

import kitpaths

START = {"save": "saves/dq9ds_ayla.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b546", "shots"))


def play(F):
    from PIL import Image
    import dqix_flows
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))

    def press(key, wait, name=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if name:
            shot(name)

    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(3):
        press("B", 60)
    F.run(600)
    press("X", 60)
    press("Right", 20)
    press("Down", 20, "pick")
    press("A", 400, "records")
    for n in range(4):
        press("A", 120, f"a{n}")
    press("B", 200, "b0")
    press("A", 300, "view")
    press("A", 300, "list")
    press("Right", 200, "r1")
    press("Right", 200, "r2")
    press("Y", 300, "m18y")
    press("Y", 300, "m18yy")
    press("Y", 300, "m18yyy")
    press("A", 120, "m18a")
    press("Y", 4)
    press("Down", 300, "m20")
    press("Up", 300, "m18back")
    press("Y", 300, "m18backy")
    press("B", 300, "back")
