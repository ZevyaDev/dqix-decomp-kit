import importlib.util
import os

spec = importlib.util.spec_from_file_location("b537_common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b537_common.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
START = C.START


def play(F):
    C.to_town(F)
    C.to_armour_shop(F)
    C.talk_armour_keeper(F)
    C.open_buy(F)
    C.press(F, "B", 100)
    C.press(F, "B", 100)
    C.run_until_closed(F)
