"""b661: a solo battle of story save 013 (walk_out of b461_learn), no memory writes. In the member command menu the
stylus is dragged across entries (cursor frame), then the two-entry spell list, the item list and, through Misc and
Equipment, the one-page weapon type list are opened."""
import importlib.util
import io
import os

_spec = importlib.util.spec_from_file_location("b461_learn", os.path.join(os.path.dirname(__file__), "b461_learn.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
B = L.B
START = L.START

# key names, or a stylus drag (x0, y0, x1, y1) on the bottom screen
STEPS = ["A", (97, 23, 97, 37), (97, 37, 155, 37), (155, 37, 97, 37),
         "A", "B",                                        # spell list
         "Right", "A", "B",                               # item list
         "B", "Down", "Down", "Down", "A", "Down", "A",   # Misc, Equipment: weapon type list
         "B", "B", "B"]


def play(F):
    con = F.cons[0]
    L.walk_out(F, io.StringIO())
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)
    B.wait(F, "menu", lambda: B.hand(F) is not None, 1500)
    F.run(30)
    for step in STEPS:
        if isinstance(step, str):
            F.hold(0, [step], 3)
        else:
            x0, y0, x1, y1 = step
            for k in range(13):
                con.touch(x0 + (x1 - x0) * k // 12, y0 + (y1 - y0) * k // 12)
                F.run(3)
            F.run(10)
            con.touch()
            F.run(2)
        F.run(40)
