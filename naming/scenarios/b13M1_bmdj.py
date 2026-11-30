import os
import struct

import kitpaths

START = {"save": "saves/story/033 - Tyrantula.sav",
         "state": "states/event.mst"}
ZONE3D = 0x020FB3F0
HEAD = ZONE3D + 0x41C
NEXT = 0x54
OUT = os.path.join(kitpaths.SP, "names", "b13", "M1")


def log_path():
    path = os.path.join(OUT, "bmdj.log")
    n = 2
    while os.path.exists(path):
        path = os.path.join(OUT, f"bmdj.r{n}.log")
        n += 1
    return path


def u32(F, addr):
    return struct.unpack("<I", F.cons[0].read(addr, 4))[0]


def walk(F):
    nodes = []
    node = u32(F, HEAD)
    while node and len(nodes) < 32:
        nodes.append(f"{node:08x}(id {u32(F, node):d})")
        node = u32(F, node + NEXT)
    return nodes


def play(F):
    lines = []
    F.hold(0, ["A"], 4)
    for _ in range(20):
        F.run(4)
        lines.append(f"f{F.cons[0].frames} " + " ".join(walk(F)))
    for _ in range(20):
        F.run(56)
        F.hold(0, ["A"], 4)
    lines.append(f"f{F.cons[0].frames} " + " ".join(walk(F)))
    with open(log_path(), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
