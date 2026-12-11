import importlib.util
import os

spec = importlib.util.spec_from_file_location("b482_common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b482_common.py"))
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
START = C.START


def play(F):
    C.item_shop_buy_list(F)
    C.open_quantity(F, 1)
    C.keys(F, "Up", "Up", "Down", "Left", "Right", "Left")
    C.press(F, "B", 60)
    C.wait(F, step=2)
    C.open_quantity(F)
    C.confirm_quantity(F)
    C.keys(F, "Down")
    C.press(F, "A", 60)
    C.dismiss(F)
    for downs in (1, 2):
        if downs == 1:
            C.keys(F, "Up")
        C.open_quantity(F)
        C.confirm_quantity(F)
        C.press(F, "A", 60)
        C.wait(F, step=12)
        C.keys(F, *["Down"] * downs)
        C.press(F, "A", 60)
        C.dismiss(F)
        if downs == 1:
            C.keys(F, "Down")
    C.open_quantity(F)
    C.keys(F, "Left")
    C.confirm_quantity(F)
    C.press(F, "A", 60)
    C.wait(F, step=12)
    C.keys(F, "Up")
    C.press(F, "A", 60)
    C.dismiss(F)
    C.wait(F, step=2)
    C.press(F, "A", 60)
    C.wait(F, message=27)
    C.dismiss(F)
    C.keys(F, "Up")
    C.open_quantity(F)
    C.confirm_quantity(F)
    C.press(F, "A", 60)
    C.wait(F, step=12)
    C.press(F, "B", 60)
    C.dismiss(F)
    C.press(F, "B", 100)
    C.press(F, "B", 100)
    C.run_until_closed(F)
