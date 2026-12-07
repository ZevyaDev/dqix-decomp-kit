import importlib.util
import os

_spec = importlib.util.spec_from_file_location("battle", os.path.join(os.path.dirname(__file__), "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)
START = B.START


def play(F):
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for _ in range(4):
        B.wait(F, "menu or end", lambda: B.round_over(F) or B.byte(F, B.BATTLE) == 0, 4000)
        if B.byte(F, B.BATTLE) == 0:
            break
        B.choose(F, ("Down", 2), last=True)
        for _ in range(0, 1200, 4):
            if B.byte(F, B.BATTLE) == 0 or B.hand(F) is not None:
                break
            F.run(4)
    F.run(240)
