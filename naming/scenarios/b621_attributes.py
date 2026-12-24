import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b621", "attributes"))


def shot(F, tag):
    tag += "_" + "".join("%s%02x" % (n, F.cons[0].read(a, 1)[0]) for n, a in (("view", 0x021707EF), ("count", 0x021707EE), ("page", 0x021707F3)))
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def tap(F, key, wait):
    F.hold(0, [key], 3)
    F.run(wait)


def play(F):
    F.run(30)
    tap(F, "X", 60)
    for _ in range(2):
        tap(F, "Down", 20)
    tap(F, "A", 90)
    tap(F, "A", 120)
    F.run(120)
    shot(F, "start")
    for i, key in enumerate(["A", "A", "Right", "A", "A", "A", "A", "A"]):
        tap(F, key, 100)
        shot(F, f"{i}_{key}")
