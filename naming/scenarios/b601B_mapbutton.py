import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b601B_lib", os.path.join(os.path.dirname(__file__), "b601B_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/grotto.mst"}
FIELDS = [("buttonActive", None, 0x41C0, 4), ("buttonStep", None, 0x41B8, 4), ("buttonTextBuffer", None, 0x41B4, 4),
          ("menuRequested", None, 0x42E4, 1), ("layerNibbles0", None, 0x40B0, 1), ("layerNibbles1", None, 0x40D0, 1),
          ("fieldMenuTask", 0x371C, 0, 4), ("fieldMenuStep", 0x371C, 8, 4), ("savedCursors", 0x371C, 0x24, 12),
          ("stopFollowingTask", 0x3B70, 0, 4)]


def play(F):
    watch = L.Watch(F, "mapbutton", FIELDS)
    try:
        F.run(60)
        watch.shot("start")
        watch.tap(207, 172, 150, "button_touched")
        watch.press("Down", 30, "no_chosen")
        watch.press("A", 90, "no")
        watch.press("A", 150, "button_back")
        watch.tap(232, 23, 60, "icon_tapped")
        for key, wait, tag in (("Right", 20, "right"), ("Down", 20, "records"), ("Down", 20, "misc"), ("A", 90, "misc_open"),
                               ("Down", 20, "misc_1"), ("Down", 20, "misc_2"), ("A", 120, "whose"),
                               ("Down", 30, "whose_down"), ("A", 150, "allocate"), ("B", 60, "cancel"),
                               ("Up", 30, "cancel_up"), ("A", 90, "cancel_yes")):
            watch.press(key, wait, tag)
        for n in range(5):
            watch.press("B", 90, f"back{n}")
        watch.press("X", 60, "menu_again")
    finally:
        watch.close()
