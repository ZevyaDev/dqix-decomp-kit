import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b466_npclog", os.path.join(os.path.dirname(__file__), "b466_npclog.py"))
N = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(N)

START = {"save": "saves/story/001 - Observatory.sav"}


def play(F):
    import dqix_flows
    L = N.NPCLog(F, "obsv")
    dqix_flows.boot_all(F)
    F.run(300)
    L.dump("observatory")
