import importlib.util
import os

import kitpaths

_here = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(_here, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b493_lib = _load("b493_lib")

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b493", "church_shots"))


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames}_{name}.png"))


def tap(F, key, wait, name=None):
    F.hold(0, [key], 3)
    F.run(wait)
    if name:
        shot(F, name)


def play(F):
    import dqix_flows
    dqix_flows.boot_all(F)
    b493_lib.start(F, "church")
    F.run(300)
    shot(F, "boot")
    for i in range(3):
        tap(F, "A", 90, f"talk{i}")
    F.run(90)
    shot(F, "menu")
    tap(F, "A", 120, "confession")
    for i in range(14):
        tap(F, "A", 90, f"a{i}")
    F.run(300)
    shot(F, "end")
