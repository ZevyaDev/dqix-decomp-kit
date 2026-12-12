import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b489_lib", os.path.join(os.path.dirname(__file__), "b489_lib.py"))
b489_lib = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b489_lib)

START = {"save": "saves/dq9ds_kheg_aug30.sav"}


def play(F):
    def run(r):
        import dqix_flows
        T = dqix_flows.T
        r.F.run(T["power_on_to_title"])
        r.shot("title")
        r.press(["Start"], 4, T["title_start_to_log_list"], "log_list")
        for _ in range(9):
            r.F.run(600)
            r.shot("idle")

    b489_lib.Run(F, "idle").watch(run)
