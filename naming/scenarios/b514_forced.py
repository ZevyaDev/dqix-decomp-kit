import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("b514_lib", os.path.join(os.path.dirname(__file__), "b514_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "saves/dq9ds_kheg_aug30.sav", "state": "states/field_battle.mst"}


def play(F):
    R = L.Run(F, "forced")
    con = F.cons[0]
    F.run(10)
    disp = R.display()
    R.log.write(f"f{con.frames} poke display+0x779 0 -> 1 at {disp + 0x779:#x}\n")
    con.write(disp + 0x779, bytes([1]))
    saved = []

    def to_seven(display):
        record = struct.unpack("<I", bytes(con.read(L.ZONE + 8, 4)))[0]
        kind = con.read(record + 12, 1)[0]
        saved.append((record, kind))
        R.log.write(f"f{con.frames} poke zone record {record:#x} +0xc {kind:#x} -> {(kind & 0xF0) | 7:#x}\n")
        con.write(record + 12, bytes([(kind & 0xF0) | 7]))

    def restore(display):
        record, kind = saved.pop()
        R.log.write(f"f{con.frames} restore zone record {record:#x} +0xc -> {kind:#x}\n")
        con.write(record + 12, bytes([kind]))

    R.hooks[2] = to_seven
    R.hooks[3] = restore
    R.zoom(2, 2, "z1")
    R.F.run(120)
    start = R.zone()
    for i in range(30):
        R.F.hold(0, ["Up"], 30)
        if R.zone() != start:
            break
    R.F.run(400)
    R.shot("inside")

    def poke(display):
        R.log.write(f"f{con.frames} poke display+0x9d0 -> -1 at {display + 0x9D0:#x}\n")
        con.write(display + 0x9D0, struct.pack("<i", -1))

    R.hooks[3] = poke
    start = R.zone()
    for i in range(60):
        R.F.hold(0, ["Down"], 30)
        if R.zone() != start:
            break
    R.F.run(400)
    R.shot("end")
