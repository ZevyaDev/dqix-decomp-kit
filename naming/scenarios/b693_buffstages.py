import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("battle", os.path.join(HERE, "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
ROUNDS = [
    [("ability", 6, 2), ("defend",), ("ability", 8, 1), ("spell", 4, 1)],
    [("ability", 1, 0), ("defend",), ("ability", 1, 0), ("spell", 4, 1)],
]  # the ability list opens at the ability used last


def pick(F, *moves):
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    for key, rows in moves:
        if key == "page":
            B.press(F, "Right")
            F.run(15)
        else:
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


def command(F, plan):
    if plan[0] == "defend":
        found = pick(F, ("Down", 2))
    else:
        pick(F, ("Down", 1) if plan[0] == "spell" else ("Right", 1))
        found = pick(F, *([("page", 0)] * (plan[1] - 1)), ("Down", plan[2]))
    if found is not None and found[0] > 150:
        pick(F)


def play(F):
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for orders in ROUNDS:
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            return
        B.choose(F)
        for plan in orders:
            command(F, plan)
    B.wait(F, "last round", lambda: B.round_over(F), 4000)
