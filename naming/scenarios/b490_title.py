import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b490_lib", os.path.join(os.path.dirname(__file__), "b490_lib.py"))
b490_lib = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b490_lib)

START = {"save": "saves/dq9ds_kheg_aug30.sav"}


def play(F):
    def run(r):
        import dqix_flows
        T = dqix_flows.T
        r.F.run(T["power_on_to_title"])
        r.shot("title")
        r.F.hold(0, ["Start"], 4)
        r.F.run(T["title_start_to_log_list"])
        r.shot("log_list")
        r.F.run(600)
        r.shot("log_list_idle")

    b490_lib.Run(F, "title").watch(run)
