import os

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = None  # set by the replay tool; screenshots go there


def play(F):
    from PIL import Image
    con = F.cons[0]

    def shot(name):
        if OUT:
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{con.frames:05d}_{name}.png"))

    def press(key, wait, name=None):
        F.hold(0, [key], 3)
        F.run(wait)
        if name:
            shot(name)

    def cast(tag):
        # the second cast makes the menu test whether the markers are already shown
        press("X", 60, f"{tag}_menu")
        press("Right", 20)
        press("A", 90, f"{tag}_magic")
        press("A", 120, f"{tag}_spells")
        press("Right", 40)
        press("Down", 25)
        press("Down", 25, f"{tag}_row")
        press("A", 120, f"{tag}_cast")
        for n in range(4):
            press("A", 90, f"{tag}_msg{n}")
        F.close(0)
        F.run(120)
        shot(f"{tag}_field")

    F.run(30)
    cast("first")
    cast("second")
