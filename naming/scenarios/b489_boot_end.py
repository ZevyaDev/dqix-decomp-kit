import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b489_lib", os.path.join(os.path.dirname(__file__), "b489_lib.py"))
b489_lib = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b489_lib)

START = {"save": "saves/dq9ds_kheg_aug30.sav"}


def play(F):
    def run(r):
        r.F.run(1200)
        r.shot("movie")
        r.F.run(3000)
        r.shot("playing")
        r.F.run(3000)
        r.shot("after_end")
        r.F.run(600)
        r.shot("later")

    b489_lib.Run(F, "boot_end").watch(run)
