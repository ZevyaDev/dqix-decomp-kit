import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G = load("grotto")
M = load("b11M6_buffs")
B = M.B

START = G.START
ROUNDS = 8
ORDERS = [("ability", 6, 3), ("defend",), ("defend",), ("defend",)]


def play(F):
    G.play(F)
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        B.choose(F)
        for plan in ORDERS:
            M.command(F, plan)
    for _ in range(4000 // 4):
        if B.round_over(F):
            break
        F.run(4)
