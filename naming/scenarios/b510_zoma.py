import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L = load("b510_lib2")
G = load("grotto")
M = load("b11M6_buffs")
B = M.B
START = G.START
RUN = L.Run("zoma")
PICKS = [(0, ["Left", "Up", "Up"]), (1, ["Left", "Up"]), (2, ["Left"])]
ROUNDS = 8


def play(F):
    G.play(F)
    B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
    F.run(30)
    RUN.log(F, "menu0")
    RUN.keys(F, ["Down", "Down", "Down", "A", "A"])
    for member, moves in PICKS:
        for _ in range(member):
            RUN.keys(F, ["Down"])
        RUN.keys(F, ["A"] + moves + ["A"])
        for _ in range(member):
            RUN.keys(F, ["Up"])
    RUN.keys(F, ["B", "B", "Up", "Up", "Up"])
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        if turn:
            B.wait(F, "menu", lambda: B.hand(F) is not None, 900)
        B.choose(F)
        M.command(F, ("defend",))
        RUN.log(F, f"round{turn}")
    for _ in range(4000 // 4):
        if B.round_over(F):
            break
        F.run(4)
