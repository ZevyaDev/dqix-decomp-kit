"""Party raises its own stat buffs, each twice; writes no game memory."""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("b693_buffstages", os.path.join(HERE, "b693_buffstages.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
B = M.B
START = M.START
ROUNDS = [
    [("spell", 2, 1), ("defend",), ("spell", 3, 3), ("spell", 4, 1)],
    [("spell", 2, 1), ("defend",), ("spell", 3, 3), ("spell", 4, 1)],
    [("ability", 9, 1), ("defend",), ("spell", 2, 0), ("spell", 1, 3)],
    [("ability", 1, 0), ("defend",), ("spell", 2, 0), ("spell", 1, 3)],
]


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
            M.command(F, plan)
    B.wait(F, "last round", lambda: B.round_over(F), 4000)
