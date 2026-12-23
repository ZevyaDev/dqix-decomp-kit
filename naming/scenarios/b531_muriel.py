import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b531_woodus", os.path.join(os.path.dirname(__file__), "b531_woodus.py"))
W = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(W)

START = W.START


def play(F):
    L = W.Logger(F, "muriel")
    W.T.to_abbot(F, L)
    L.members("before")
    W.C.menu_to_grid(F, L, 1)
    W.browse(F, L)
    W.T.tap(F, L, "B", 60)
    W.T.until_gone(F, L, key="B")
    F.run(120)
    L.shot("end")
    L.finish()
