import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("b11M6_buffs", os.path.join(HERE, "b11M6_buffs.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
B = M.B

START = M.START
ROUNDS = [
    [("ability", 6, 2), ("defend",), ("spell", 3, 3), ("spell", 4, 1)],
    [("spell", 2, 1), ("defend",), ("ability", 8, 1), ("defend",)],
    [("defend",)] * 4,
]


def play(F):
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    for turn, orders in enumerate(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        B.choose(F)
        for plan in orders:
            M.command(F, plan)
    for _ in range(4000 // 4):
        if B.round_over(F):
            break
        F.run(4)
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
