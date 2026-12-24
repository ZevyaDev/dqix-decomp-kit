import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600C_lib", os.path.join(os.path.dirname(__file__), "b600C_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
B = L.load("battle")
START = B.START
MANAGER = L.resource(0x3718)
FADE = L.resource(0x3B5C)
RES = L.fixed(L.RESOURCES)
FIELDS = [("managerSetup", MANAGER, 0x1C, 0x36), ("managerPointers", MANAGER, 0x6AC, 12),
          ("fadeHead", FADE, 0, 9), ("fadeStep", FADE, 0xFC, 1), ("fadeDelay", FADE, 0xFD, 1),
          ("fadeBattleId", FADE, 0xFE, 2), ("fadeLoadTask", FADE, 0x100, 2),
          ("zone105", L.fixed(0x020FB3F0), 0x105, 1), ("music", L.fixed(0x02109BF4), 0xB0, 12)]


def play(F):
    watch = L.Watch(F, "battle", FIELDS, ("fadeStep",))
    try:
        for _ in range(120):
            if B.byte(F, B.BATTLE):
                break
            F.hold(0, ["Left"], 4)
        F.run(400)
        watch.shot("end")
    finally:
        watch.close()
