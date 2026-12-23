import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("battle", os.path.join(HERE, "battle.py"))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
START = B.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b544", "acts"))
PLANS = [
    [("item", 1, 0), ("defend",), ("ability", 11, 1), ("spell", 1, 0)],
    [("item", 1, 1), ("defend",), ("item", 1, 0), ("item", 1, 0)],
    [("attack",)] * 4,
    [("attack",)] * 4,
]


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def pick(F, tag, *moves):
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    for key, rows in moves:
        if key == "page":
            B.press(F, "Right")
            F.run(15)
        else:
            B.move(F, key, rows)
    F.run(4)
    shot(F, tag)
    before = B.hand(F)
    B.press(F, "A")
    B.wait(F, "menu change", lambda: B.moved(before, B.hand(F)), 60, 2)
    for _ in range(40):
        found = B.hand(F)
        if found is not None:
            return found
        F.run(2)
    return None


def command(F, plan, tag):
    kind = plan[0]
    if kind == "attack":
        found = pick(F, tag)
    elif kind == "defend":
        found = pick(F, tag, ("Down", 2))
    else:
        page, row = plan[1], plan[2]
        entry = {"spell": [("Down", 1)], "ability": [("Right", 1)], "item": [("Right", 1), ("Down", 1)]}[kind]
        pick(F, tag, *entry)
        found = pick(F, tag + "_list", *([("page", 0)] * (page - 1)), ("Down", row))
    if found is not None and found[0] > 150:
        pick(F, tag + "_target")


def play(F):
    os.makedirs(OUT, exist_ok=True)
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for turn, plans in enumerate(PLANS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        B.choose(F)
        for member, plan in enumerate(plans):
            command(F, plan, f"r{turn}m{member}")
        for n in range(0, 4000, 4):
            if B.round_over(F):
                break
            if n % 48 == 0:
                shot(F, f"r{turn}")
            F.run(4)
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
    F.run(60)
