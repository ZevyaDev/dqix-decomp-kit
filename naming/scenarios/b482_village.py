import importlib.util
import os

spec = importlib.util.spec_from_file_location("b482_common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b482_common.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
START = C.START

START = {"save": "saves/story/007 - Back in Town.sav"}


def play(F):
    C.village_shop_buy_list(F)
    C.open_quantity(F)
    C.confirm_quantity(F)
    C.press(F, "A", 60)
    C.wait(F, step=12)
    C.press(F, "A", 60)
    C.dismiss(F)
    C.keys(F, "Down")
    C.open_quantity(F)
    C.confirm_quantity(F)
    C.press(F, "A", 60)
    C.wait(F, step=12)
    C.press(F, "A", 60)
    C.dismiss(F)
    C.keys(F, "Down", "Down")
    C.open_quantity(F)
    C.confirm_quantity(F)
    C.press(F, "A", 60)
    C.wait(F, step=8)
    C.press(F, "A", 60)
    C.dismiss(F)
    C.open_quantity(F)
    C.confirm_quantity(F)
    C.press(F, "A", 60)
    C.wait(F, step=8)
    C.keys(F, "Down")
    C.press(F, "A", 60)
    C.dismiss(F)
    C.press(F, "B", 100)
    C.press(F, "B", 100)
    C.run_until_closed(F)
