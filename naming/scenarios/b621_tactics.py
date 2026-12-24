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
PICKS = [(0, ["Up", "Up"]), (1, ["Up"]), (2, ["Left", "Up", "Up"])]
ROUNDS = 8


OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b621", "tactics"))


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    Image.frombuffer("RGBA", (256, 384), bytes(con.screen()), "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, f"{tag}.png"))
    print(tag, con.frames, flush=True)


def keys(F, names):
    for key in names:
        B.press(F, key)
        F.run(40)


def pick(F, *moves):
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    for key, rows in moves:
        B.move(F, key, rows)
    before = B.hand(F)
    B.press(F, "A")
    B.wait(F, "menu change", lambda: B.moved(before, B.hand(F)), 60, 2)
    for _ in range(40):
        found = B.hand(F)
        if found is not None:
            return found
        F.run(2)
    return None


def play(F):
    G.play(F)
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    F.run(30)
    keys(F, ["Down", "Down", "Down", "A", "A"])
    for member, moves in PICKS:
        keys(F, ["Down"] * member)
        keys(F, ["A"] + moves + ["A"])
        keys(F, ["Up"] * member)
    shot(F, "tactics")
    keys(F, ["B", "B", "Up", "Up", "Up"])
    shot(F, "menu")
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        if turn:
            B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
        B.choose(F)
        shot(F, f"turn{turn}")
        found = pick(F, ("Down", 2))
        if found is not None and found[0] > 150:
            pick(F)
    shot(F, "end")
    for _ in range(1000):
        if B.round_over(F):
            break
        F.run(4)
