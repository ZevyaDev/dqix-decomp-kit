import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WATCH = load("b13M5_watch")
BASE = load("GS2_mpbattle")
START = BASE.START
BLOCKS = {"partyOrders": (0x020F33D8 + 0x5718, 0xA, "bytes")}
FUNCS = {0x020DC548: ("func_020dc548", [("r1", 4), ("r2", 1)], 20)}


def play(F):
    WATCH.watch(F, BASE.play, "b13M5_partygroup_host", FUNCS, BLOCKS)
