import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("N4a_hostlost_notice", os.path.join(HERE, "N4a_hostlost_notice.py"))
BASE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BASE)
START = BASE.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "J", "noticesound"))


def state(con):
    raw = bytes(con.read(BASE.NOTICES, 0x3D0))
    return (f"id {int.from_bytes(raw[0x30:0x32], 'little', signed=True)} +33 {raw[0x33]} +3c8 {raw[0x3C8]:#x} "
            f"+3c9 {raw[0x3C9]:#x} +3ca {raw[0x3CA]} +3cb {raw[0x3CB]} +3cd {raw[0x3CD]:#x}")


def play(F):
    os.makedirs(OUT, exist_ok=True)
    BASE.OUT = os.path.join(OUT, "guest")
    BASE.state = state
    BASE.play(F)
