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
ROUNDS = 5


def next_row(F):
    M.pick(F, ("Right", 1))
    found = M.pick(F, ("Down", 1))
    if found is not None and found[0] > 150:
        M.pick(F)


def play(F):
    G.play(F)
    for turn in range(ROUNDS):
        B.wait(F, "round", lambda: B.round_over(F), 4000)
        if B.finished(F):
            break
        B.choose(F)
        if turn == 0:
            M.command(F, ("ability", 7, 0))
        else:
            next_row(F)
        for _ in range(3):
            M.command(F, ("defend",))
    for _ in range(4000 // 4):
        if B.round_over(F):
            break
        F.run(4)
