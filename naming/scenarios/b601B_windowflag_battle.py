import importlib.util
import os

spec = importlib.util.spec_from_file_location("b601B_windowflag", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601B_windowflag.py"))
FLAG = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FLAG)
BASE = FLAG.load("battle")
START = BASE.START


def play(F):
    FLAG.watch(F, BASE, "windowflag_battle")
