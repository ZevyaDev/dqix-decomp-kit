import importlib.util
import os

import kitpaths

spec = importlib.util.spec_from_file_location("b465_wipe", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b465_wipe.py"))
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
M.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b618", "O", "shipwipe"))
START = M.START
FLAGS = 0x02108844 + 0x8C
SHIP_FLAG = 0x2B


def play(F):
    con = F.cons[0]
    address = FLAGS + SHIP_FLAG // 8
    before = con.read(address, 1)[0]
    con.write(address, bytes([before | 1 << SHIP_FLAG % 8]))
    os.makedirs(M.OUT, exist_ok=True)
    with open(os.path.join(M.OUT, "forced.log"), "w", encoding="utf-8") as fh:
        fh.write(f"f{con.frames} flag byte {address:#x} {before:#04x} -> {con.read(address, 1)[0]:#04x}\n")
    M.play(F)
