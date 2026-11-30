import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WATCH = load("b13M5_watch")
BASE = load("N5b_dqvc")
START = BASE.START
BLOCKS = {"clock": (0x02111818, 0x30)}
FUNCS = {
    0x020CF0FC: ("GetCurrentDate_020cf0fc", [("r0", 16)], 4),
    0x020CF1A8: ("GetCurrentTime_020cf1a8", [("r0", 12)], 4),
    0x020CF294: ("func_020cf294", [], 8),
    0x020CF854: ("func_020cf854", [], 8),
}


def play(F):
    WATCH.watch(F, BASE.play, "b13M5_clock", FUNCS, BLOCKS)
