import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b458_tagpair", os.path.join(HERE, "b458_tagpair.py"))
BASE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BASE)
START = BASE.START
OUT = os.path.join(kitpaths.SP, "names", "b617", "R", "tagguest")
TAG = 0x02388BAC + 0x7E0
GUEST = TAG + 0x460
EXCHANGE_STATES = (2, 3, 6, 7)
TAG_FIELDS = [("tag +0x0", 0x0, 1), ("tag +0x198", 0x198, 1), ("tag +0x718", 0x718, 1), ("tag +0x71c", 0x71C, 4),
              ("tag +0x720", 0x720, 4), ("tag +0x724", 0x724, 4), ("tag +0x72c", 0x72C, 4), ("tag +0x730", 0x730, 1),
              ("tag +0x731", 0x731, 1), ("tag +0x732", 0x732, 1), ("tag +0x733", 0x733, 1), ("tag +0x734", 0x734, 1)]
GUEST_BITS = [("b_0", 0xB, 0, 7), ("b_7", 0xB, 7, 1), ("c_0", 0xC, 0, 4), ("c_4", 0xC, 4, 4), ("d_0", 0xD, 0, 7),
              ("d_7", 0xD, 7, 4), ("e_3", 0xE, 3, 5), ("f_0", 0xF, 0, 6), ("f_6", 0xF, 6, 1), ("f_7", 0xF, 7, 1),
              ("10_0", 0x10, 0, 2), ("10_2", 0x10, 2, 30), ("6c_0", 0x6C, 0, 12), ("6d_4", 0x6D, 4, 4),
              ("6e_0", 0x6E, 0, 5), ("6e_5", 0x6E, 5, 4), ("6f_1", 0x6F, 1, 1), ("6f_2", 0x6F, 2, 1),
              ("6f_3", 0x6F, 3, 1), ("6f_4", 0x6F, 4, 1), ("6f_5", 0x6F, 5, 1), ("6f_6", 0x6F, 6, 1),
              ("6f_7", 0x6F, 7, 1), ("70_0", 0x70, 0, 9), ("71_1", 0x71, 1, 10), ("72_3", 0x72, 3, 11),
              ("73_6", 0x73, 6, 1), ("73_7", 0x73, 7, 1), ("74", 0x74, 0, 8)]


def values(con):
    tag = bytes(con.read(TAG, 0x738))
    guest = bytes(con.read(GUEST, 0x7C))
    found = {name: int.from_bytes(tag[off:off + size], "little") for name, off, size in TAG_FIELDS}
    found["guest name"] = guest[:0xB].hex()
    found["guest +0x14"] = guest[0x14:0x1A].hex()
    for name, off, bit, width in GUEST_BITS:
        found["guest " + name] = int.from_bytes(guest[off:off + 5], "little") >> bit & (1 << width) - 1
    return found


def play(F):
    out = kitpaths.fresh(OUT)
    os.makedirs(out)
    con, plain, last = F.cons[0], F.run, {}
    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def run(frames):
            result = None
            while frames > 0:
                stride = 1 if last.get("tag +0x0") in EXCHANGE_STATES else 10
                result = plain(min(frames, stride))
                frames -= stride
                now = values(con)
                changed = [f"{name} {last.get(name)} -> {value}" for name, value in now.items() if last.get(name) != value]
                if changed:
                    log.write(f"f{con.frames} " + " | ".join(changed) + "\n")
                    log.flush()
                    last.update(now)
            return result

        F.run = run
        try:
            BASE.play(F)
        finally:
            F.run = plain
