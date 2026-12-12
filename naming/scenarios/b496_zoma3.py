import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


L = load("b496_lib")
G = load("grotto")
M = load("b11M6_buffs")
B = M.B
START = G.START
ROUNDS = 4
PLANS = [
    [("defend",), ("defend",), ("defend",), ("defend",)],
    [("defend",), ("defend",), ("defend",), ("defend",)],
    [("attack",), ("attack",), ("attack",), ("attack",)],
    [("attack",), ("attack",), ("attack",), ("attack",)],
]


def order(F, plan):
    if plan[0] == "defend":
        found = M.pick(F, ("Down", 2))
        if found is not None and found[0] > 150:
            M.pick(F)
    elif plan[0] == "attack":
        found = M.pick(F)
        if found is not None and found[0] > 150:
            M.pick(F)
    else:
        M.command(F, plan)


def play(F):
    def run(r):
        G.play(F)
        try:
            for turn in range(ROUNDS):
                B.wait(F, "round", lambda: B.round_over(F), 4000)
                if B.finished(F):
                    break
                B.choose(F)
                for plan in PLANS[turn]:
                    order(F, plan)
        except RuntimeError:
            pass
        for _ in range(4000 // 4):
            if B.round_over(F):
                break
            F.run(4)

    L.Run(F, "b496_zoma3").watch(run)
