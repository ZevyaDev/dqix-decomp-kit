import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WATCH = load("b13M5_watch")
BASE = load("b8M6_mpinn_stay")
START = BASE.START
BLOCKS = {"lockTable": (0x02153637, 0x28, "bytes")}
FUNCS = {0x020E3054: ("func_020e3054", [], 40)}


def play(F):
    WATCH.watch(F, BASE.play, "b13M5_lock", FUNCS, BLOCKS)
