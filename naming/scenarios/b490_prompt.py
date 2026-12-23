import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b490_lib", os.path.join(os.path.dirname(__file__), "b490_lib.py"))
b490_lib = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b490_lib)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    def sample(r, tag):
        raw = bytes(r.con.read(r.arg0 + 0x36B4, 0x14))
        r.write(f"f{r.con.frames} {tag} prompt +0x36b4: {raw.hex()}")
        if raw[:2] != bytes([0x0F, 0x12]):
            r.shot(f"prompt_kind{raw[0]}_sprite{raw[1]}_target{raw[2]}")

    def run(r):
        r.F.run(60)
        sample(r, "start")
        for key in ("Up", "Right", "Down", "Left"):
            for step in range(8):
                r.F.hold(0, [key], 10)
                sample(r, "after " + key + " 10")
        r.shot("end")

    b490_lib.Run(F, "prompt").watch(run)
