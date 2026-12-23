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
    press("Y", 200, "y0")
    press("Y", 200, "y1")
    press("A", 120, "anim0")
    press("A", 120, "anim1")
    press("A", 120, "anim2")
    F.hold(0, ["L"], 30)
    F.run(30)
    F.hold(0, ["R"], 30)
    F.run(30)
    for n in range(14):
        press("Down", 200, f"d{n}")
        press("Y", 150, f"d{n}y")
    press("Right", 200, "right")
    press("Y", 150, "righty")
    press("Right", 200, "right2")
    for n in range(10):
        press("Down", 3)
    F.run(200)
    shot("fast")
    press("Down", 8)
    press("B", 200, "cancel")
    press("A", 300, "list2")
    press("Down", 2)
    press("Y", 2)
    press("Y", 200, "quicky")
    press("B", 300, "back")
    press("Down", 30)
    press("A", 300, "family")
    press("A", 300, "familylist")
    press("Y", 200, "familyy")
    press("B", 300, "back2")
    press("B", 300, "back3")
