import importlib.util
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
G = load("grotto")
START = G.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "scout24", "zomatactics"))
CELLS = {"mercy": (0, 0), "wisely": (0, 1), "mix": (0, 2), "healing": (1, 0), "nomp": (1, 1), "orders": (1, 2)}
PLAN = [("mix", "mix", "mix"), None, ("mercy", "wisely", "healing"), None, ("healing", "mix", "nomp"), None,
        ("wisely", "healing", "mix"), None]


def shot(F, tag):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    Image.frombuffer("RGBA", (256, 384), bytes(F.cons[0].screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"{tag}.png"))


def keys(F, names):
    for name in names:
        B.press(F, name)
        F.run(40)


def set_tactics(F, picks, current):
    keys(F, ["Down", "Down", "Down", "A", "A"])
    for member, pick in enumerate(picks):
        keys(F, ["Down"] * member + ["A"])
        (x, y), (tx, ty) = CELLS[current[member]], CELLS[pick]
        keys(F, ["Right" if tx > x else "Left"] * abs(tx - x) + ["Down" if ty > y else "Up"] * abs(ty - y))
        keys(F, ["A"] + ["Up"] * member)
        current[member] = pick
    keys(F, ["B", "B", "Up", "Up", "Up"])


def play(F):
    G.play(F)
    current = ["orders"] * 3
    for number, picks in enumerate(PLAN):
        B.wait(F, "menu", lambda: B.round_over(F), 6000)
        if B.finished(F):
            break
        F.run(30)
        if picks:
            set_tactics(F, picks, current)
        shot(F, f"r{number}")
        B.press(F, "A")
        F.run(40)
        for key in ("Down", "Down", "A"):
            B.press(F, key)
            F.run(24)
        F.run(60)
        print("round", number, F.cons[0].frames, flush=True)
    B.wait(F, "menu", lambda: B.round_over(F), 6000)
    shot(F, "end")
