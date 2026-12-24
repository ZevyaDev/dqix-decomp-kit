import importlib.util
import os

spec = importlib.util.spec_from_file_location(
    "b606A_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b606A_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}


def play(F):
    with L.open_log("vanish") as log:
        G = L.Seeker(F, log, (35,))
        G.dump()
        L.load("C8_battle_defend").play(G)
        G.note("won")
        G.hold(0, ["Right"], 30)
        G.seek(7, 6000, 240)
