import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b490_lib", os.path.join(os.path.dirname(__file__), "b490_lib.py"))
b490_lib = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b490_lib)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}


def play(F):
    def run(r):
        r.F.run(60)
        x, y = r.u8(r.arg0 + 0x3634), r.u8(r.arg0 + 0x3646)
        r.write(f"f{r.con.frames} slot0 x {x} y {y} state {r.u8(r.arg0 + 0x3658)}")
        r.shot("before")
        r.con.touch(x + 8, y + 8)
        for step in range(3):
            r.F.run(5)
            r.write(f"f{r.con.frames} touch down ({x + 8}, {y + 8}) state {r.u8(r.arg0 + 0x3658)} x {r.u8(r.arg0 + 0x3634)} y {r.u8(r.arg0 + 0x3646)}")
        r.shot("pressed")
        r.con.touch(x + 70, y + 60)
        for step in range(4):
            r.F.run(5)
            r.write(f"f{r.con.frames} touch moved ({x + 70}, {y + 60}) state {r.u8(r.arg0 + 0x3658)} x {r.u8(r.arg0 + 0x3634)} y {r.u8(r.arg0 + 0x3646)}")
        r.shot("dragged")
        r.con.touch()
        for step in range(3):
            r.F.run(5)
            r.write(f"f{r.con.frames} released state {r.u8(r.arg0 + 0x3658)} x {r.u8(r.arg0 + 0x3634)} y {r.u8(r.arg0 + 0x3646)}")
        r.shot("released")

    b490_lib.Run(F, "touch").watch(run)
