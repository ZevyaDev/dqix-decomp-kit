import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L = load("b510_lib2")
M = load("b11M6_buffs")
B = M.B
START = L.START
RUN = L.Run("slime")
PICKS = [(0, ["Up", "Up"]), (1, ["Up"]), (2, ["Left", "Up", "Up"])]
ROUNDS = 3


def play(F):
    L.set_tactics(RUN, F, PICKS)
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        if turn:
            B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
        B.choose(F)
        M.command(F, ("defend",))
        RUN.log(F, f"round{turn}")
    for _ in range(40):
        if B.byte(F, B.BATTLE) == 0:
            break
        if B.byte(F, B.PHASE) == B.WON:
            B.press(F, "A")
        F.run(30)
    F.run(60)
