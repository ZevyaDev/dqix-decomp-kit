import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WATCH = load("b13M5_watch")
BASE = load("ladder")
START = BASE.START
BLOCKS = {"context": (0x020FDD30, 8)}
FUNCS = {
    0x02028048: ("func_02028048", [], 4),
    0x020286FC: ("func_020286fc", [], 4),
    0x02028754: ("func_02028754", [], 4),
    0x0202834C: ("func_0202834c", [], 4),
    0x02028170: ("func_02028170", [], 3),
    0x020281D8: ("func_020281d8", [], 3),
    0x02028378: ("func_02028378", [], 3),
}


def play(F):
    WATCH.watch(F, BASE.play, "b13M5_nodegraph", FUNCS, BLOCKS)
