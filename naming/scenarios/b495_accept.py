import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b495_lib", os.path.join(os.path.dirname(__file__), "b495_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}


def play(F):
    with L.Run(F, "accept") as R:
        F.run(60)
        R.shot(1, "start")
        R.keys(1, L.GIVE_MENU)
        R.shot(1, "menu")
        R.keys(1, L.GIVE_SEND)
        R.wait_question()
        R.shot(0, "offer")
        R.answer(False)
        R.shot(0, "yes")
        R.shot(1, "yes")
        R.wait_state(5)
        R.shot(0, "delivering")
        R.wait_state(7)
        R.F.run(40)
        R.shot(0, "received")
        R.finish()
        R.F.run(60)
        R.shot(0, "end")
        R.shot(1, "end")
