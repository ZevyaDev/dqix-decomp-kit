import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b500_lib", os.path.join(os.path.dirname(__file__), "b500_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
N = "talk"


def play(F):
    from dqix_flows import NPC
    L.watch(F, N, 30)
    F.go_npc(0, NPC["Erinn"])
    L.watch(F, N, 90)
    L.shot(F, N, "00_talk")
    for i in range(12):
        L.press(F, N, "A", 90, f"a{i:02d}")
    L.press(F, N, "B", 90, "b_end")
