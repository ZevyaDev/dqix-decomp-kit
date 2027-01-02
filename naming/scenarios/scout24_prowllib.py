import importlib.util
import math
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
START = B.START
T = load("b461_learn")
SWEEP = ["Down", "Left", "Up", "Right"]
LIMIT = 17000


def shot(F, tag):
    from PIL import Image
    out = os.path.join(kitpaths.SP, "names", "scout24", "prowl")
    os.makedirs(out, exist_ok=True)
    Image.frombuffer("RGBA", (256, 384), bytes(F.cons[0].screen()), "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(out, f"{tag}.png"))


def in_battle(F):
    return B.byte(F, B.BATTLE) != 0


def zoom(F, row):
    for name in ["X", "Right", "A", "A", "A", "Right", "Right"] + ["Down"] * row + ["A"]:
        F.hold(0, [name], 3)
        F.run(60)
    for _ in range(3):
        F.hold(0, ["A"], 3)
        F.run(60)
    F.run(600)


def hunt(F, limit=1200):
    last, stuck, detour = F.pos(0), 0, 0
    for i in range(limit):
        if in_battle(F):
            return True
        monsters = T.monsters(F.cons[0])
        x, z = F.pos(0)
        keys = [SWEEP[(i // 40) % 4]]
        if monsters and not detour:
            mx, mz = min(monsters, key=lambda m: math.hypot(m[0] - x, m[1] - z))
            keys = []
            if abs(mx - x) > 0.3:
                keys.append("Right" if mx > x else "Left")
            if abs(mz - z) > 0.3:
                keys.append("Down" if mz > z else "Up")
        elif detour:
            detour -= 1
            keys = [SWEEP[(i // 30) % 4]]
        F.hold(0, keys or ["Down"], 4)
        here = F.pos(0)
        stuck = stuck + 1 if math.hypot(here[0] - last[0], here[1] - last[1]) < 0.05 else 0
        last = here
        if stuck >= 4:
            stuck, detour = 0, 15
        if i % 200 == 199:
            F.hold(0, ["B"], 3)
            print("hunt", i, F.cons[0].frames, here, monsters, flush=True)
    return False


def menu(F):
    for _ in range(1200):
        if B.finished(F):
            return False
        if B.hand(F) is not None:
            return True
        if _ % 30 == 29:
            F.hold(0, ["A"], 3)
        F.run(4)
    return False


def defend_round(F):
    B.press(F, "A")
    F.run(40)
    for _ in range(4):
        if B.hand(F) is None:
            break
        for key in ("Down", "Down", "A"):
            B.press(F, key)
            F.run(24)
        F.run(16)
    F.run(30)


def flee(F):
    for key in ("Down", "Down", "A"):
        B.press(F, key)
        F.run(24)
    F.run(300)


def prowl(F, name, row, rounds=5, battles=4):
    zoom(F, row)
    shot(F, f"{name}_field")
    start = F.cons[0].frames
    for number in range(battles):
        if F.cons[0].frames - start > LIMIT or not hunt(F):
            break
        for turn in range(rounds):
            if not menu(F):
                break
            if turn == 0:
                shot(F, f"{name}_b{number}")
            defend_round(F)
        for _ in range(3):
            if not in_battle(F) or not menu(F):
                break
            flee(F)
        for _ in range(40):
            if not in_battle(F):
                break
            F.hold(0, ["A"], 4)
            F.run(60)
        print(name, "battle", number, F.cons[0].frames, "still" if in_battle(F) else "out", flush=True)
        if in_battle(F):
            break
        F.run(200)
    shot(F, f"{name}_end")

