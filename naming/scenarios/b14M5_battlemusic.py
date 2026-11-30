import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
START = B.START
MUSIC = 0x02109BF4
LOG = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M5", "battlemusic.log"))


def state(con):
    raw = con.read(MUSIC + 0xB0, 0x20)
    music_state, heap = struct.unpack("<ii", raw[0:8])
    field, battle = struct.unpack("<hh", raw[8:12])
    h_field, h_battle, h_jingle = struct.unpack("<III", raw[12:24])
    return (f"state={music_state} +b4={heap} +b8={field} +ba={battle} "
            f"+bc={h_field:#x} +c0={h_battle:#x} +c4={h_jingle:#x} +ce={struct.unpack('<h', raw[0x1E:0x20])[0]}")


def play(F):
    out = []
    con = F.cons[0]
    last = [None]
    step_run = F.run

    def watched(frames):
        left = frames
        while left > 0:
            n = min(2, left)
            step_run(n)
            left -= n
            now = state(con)
            if now != last[0]:
                out.append(f"f{con.frames} {now}")
                last[0] = now

    F.run = watched
    try:
        out.append(f"f{con.frames} {state(con)}")
        B.play(F)
    finally:
        F.run = step_run
        with open(LOG, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(out) + "\n")
