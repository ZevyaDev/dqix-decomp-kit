import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b601B_lib", os.path.join(os.path.dirname(__file__), "b601B_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
FIELDS = [("doorTask", 0x3B10, 0, 4), ("doorStep", 0x3B10, 8, 4), ("doorPointer", 0x3B10, 0x10, 4),
          ("doorTarget", 0x3B10, 0x14, 12)]


def play(F):
    import dqix_flows
    watch = L.Watch(F, "door", FIELDS, ("doorTask", "doorStep"))
    try:
        dqix_flows.boot_all(F)
        dqix_flows.leave_church(F, 0)
        dqix_flows.church_to_inn(F, 0)
    finally:
        watch.close()
