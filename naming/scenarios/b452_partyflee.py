import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


E = load("b452_battleend")
B = E.B
START = E.START


def flee(F):
    E.touch(F)
    for _ in range(6):
        B.wait(F, "round", lambda: B.round_over(F), 3000)
        if B.finished(F):
            return
        E.shot(F, "partyflee_menu")
        B.choose(F, ("Down", 2), last=True)
        F.run(60)
        E.shot(F, "partyflee_after")


def play(F):
    E.logged(F, flee, "partyflee")
