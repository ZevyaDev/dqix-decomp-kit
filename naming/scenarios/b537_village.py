import importlib.util
import os

spec = importlib.util.spec_from_file_location("b537_common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b537_common.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
START = {"save": "saves/story/007 - Back in Town.sav"}


def play(F):
    C.to_village_shop(F)
    C.open_buy(F)
    C.press(F, "B", 100)
    C.press(F, "B", 100)
    C.run_until_closed(F)
