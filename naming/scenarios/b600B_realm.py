import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600B_lib", os.path.join(os.path.dirname(__file__), "b600B_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav"}


def play(F):
    import dqix_flows
    R = L.Run(F, "realm")
    dqix_flows.boot_all(F)
    F.run(300)
    dqix_flows.leave_church(F, 0)
    F.run(120)
    R.trace(60, ["X"], "menu")
    R.trace(20, ["Down"], "equip")
    R.trace(180, ["A"], "equip")
    R.trace(180, ["A"], "equip")
    R.trace(120, ["B"], "back")
    R.trace(120, ["B"], "back")
    R.trace(120, ["B"], "back")
    R.trace(120, ["B"], "back")
    R.press("X", 60, "menu")
    for i in range(4):
        R.press("A", 90, f"item{i}")
    R.trace(120, ["A"], "use")
    for i in range(6):
        R.trace(90, ["A"], f"page{i}")
    R.press("Down", 20, "down")
    R.trace(120, ["A"], "no")
    R.trace(700, ["A"], "realm")
    for key in ("Up", "Up", "Left", "Right"):
        F.hold(0, [key], 60)
        R.trace(90, ["A"], "walk" + key)
