import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b466_npclog", os.path.join(os.path.dirname(__file__), "b466_npclog.py"))
N = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(N)

START = {"save": "saves/story/058 - Barbarus attacks.sav"}


def play(F):
    import dqix_flows
    L = N.NPCLog(F, "q058")
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(6):
        F.hold(0, ["A"], 4)
        F.run(200)
    F.run(300)
    L.dump("field")
