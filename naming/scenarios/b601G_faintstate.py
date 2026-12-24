import importlib.util
import os

spec = importlib.util.spec_from_file_location("b601G_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601G_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
BASE = L.load("faint")
START = BASE.START
READS = [(f"camera +{off:#x}", L.CAMERA + off, 1) for off in (0x260, 0x261, 0x262, 0x263)]
READS += [(f"battle +{off:#x}", L.BATTLE + off, 1) for off in (0x8E04, 0x8E06, 0x8E07, 0x8E96)]
READS += [(f"record 0 +{off:#x}", L.RECORDS + off, size) for off, size in
          ((0x10, 2), (0x12, 2), (0x14, 2), (0x16, 2), (0x1E, 1), (0x1F, 1), (0x24, 1), (0x25, 1), (0x26, 1))]


def play(F):
    L.play(F, BASE, "faintstate", READS, lambda con: con.read(BASE.B.BATTLE, 1)[0] != 0)
