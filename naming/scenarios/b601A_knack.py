import importlib.util
import os
import struct

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = load("b474_nuun")
START = BASE.START
ABBEY_TASK_POINTER = 0x022A6C28 + 0x3B50
ABBEY_TASK_TYPE = 0x2E


def play(F):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "A", "knack"))
    os.makedirs(out, exist_ok=True)
    con, plain, last = F.cons[0], F.run, {}

    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def run(frames):
            result = None
            for _ in range(frames):
                result = plain(1)
                node = struct.unpack("<I", bytes(con.read(ABBEY_TASK_POINTER, 4)))[0]
                if not 0x02000000 <= node < 0x02400000:
                    continue
                raw = bytes(con.read(node, 0x20))
                state = (raw[0], raw[1], raw[2], raw[0x1C], raw[0x1E], raw[0x1F])
                if state != last.get("state"):
                    last["state"] = state
                    log.write(f"f{con.frames} task {node:#x} +0 {raw[0]:#x} +1 {raw[1]} +2 {raw[2]} "
                              f"+1c {raw[0x1C]} +1e {raw[0x1E]} +1f {raw[0x1F]}\n")
                    log.flush()
                if raw[0] == ABBEY_TASK_TYPE and raw[2] and not raw[1] and raw[0x1C] == 0 and raw[0x1E] == 0:
                    con.write(node + 0x1E, struct.pack("<B", 1))
                    log.write(f"f{con.frames} wrote 1 to {node + 0x1E:#x}\n")
                    log.flush()
            return result

        F.run = run
        try:
            BASE.play(F)
        finally:
            F.run = plain
