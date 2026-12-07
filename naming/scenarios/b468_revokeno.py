import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b468_revoke", os.path.join(os.path.dirname(__file__), "b468_revoke.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

START = R.START


def play(F):
    L = R.Logger(F, "revokeno")
    R.to_abbot(F, L)
    L.members("before")
    R.revocate(F, L)
    R.tap(F, L, "B", 60)
    R.until_gone(F, L)
    R.revocate(F, L, downs=2)
    R.tap(F, L, "A", 60)
    R.until_gone(F, L)
    R.revocate(F, L)
    R.tap(F, L, "A", 60)
    R.confirm(F, L, False)
    L.members("after")
    F.run(120)
    L.shot("end")
