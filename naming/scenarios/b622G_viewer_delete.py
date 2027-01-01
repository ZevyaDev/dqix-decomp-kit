import os
import sys

import kitpaths

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b622G_viewer as LIB

START = LIB.START
LIB.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b622", "G", "viewer_delete"))


def open_viewer(F):
    con = F.cons[0]
    poked = False
    for _ in range(120):
        F.run(1)
        if not poked and con.read(LIB.GAME_STATE + 4, 1)[0] == 6:
            con.write(LIB.GAME_STATE + 4, bytes([0]))
            poked = True
            LIB.write(f"f{con.frames} game mode 6 -> wrote 0")
    F.hold(0, ["A"], 3)
    F.run(87)
    for _ in range(5):
        F.hold(0, ["Down"], 3)
        F.run(27)
    F.hold(0, ["A"], 3)
    for _ in range(9000):
        if LIB.viewer(F):
            break
        F.run(1)
    F.run(60)
    LIB.log(F, "top menu")


def play(F):
    open_viewer(F)
    LIB.choose(F, 0, ["A"], 40)
    LIB.choose(F, 0, ["A"], 40)
    LIB.choose(F, 0, ["A"], 120, "pc")
    LIB.back_to(F, 1)
    LIB.choose(F, 1, ["A"], 40)
    LIB.choose(F, 0, ["A"], 40)
    LIB.choose(F, 0, ["A"], 120, "npc")
    LIB.back_to(F, 1)
    LIB.choose(F, 2, ["A"], 60)
    LIB.choose(F, 1, ["A"], 120, "monster")
    LIB.back_to(F, 0)
    LIB.choose(F, 2, ["A"], 40, "operationpage")
    for i in range(3):
        LIB.choose(F, i, ["A"], 40, f"operation{i}")
        LIB.back_to(F, 3)
    LIB.back_to(F, 0)
    LIB.choose(F, 1, ["A"], 40, "deletepage")
    LIB.choose(F, 1, ["A"], 40, "delete_middle")
    LIB.choose(F, 1, ["A"], 40, "delete_last")
    LIB.choose(F, 0, ["A"], 40, "delete_only")
    LIB.press(F, ["A"], 40, "delete_none")
    LIB.back_to(F, 0)
    LIB.choose(F, 2, ["A"], 40, "operation_empty")
    LIB.press(F, ["A"], 40, "operation_none")
    LIB.back_to(F, 0)
    LIB.press(F, ["Select"], 40)
    LIB.choose(F, 0, ["A"], 40, "option_empty")
    LIB.press(F, ["A"], 40, "option_none")
    LIB.press(F, ["Select"], 40, "end")
