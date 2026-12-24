import importlib.util
import os

spec = importlib.util.spec_from_file_location("b601E_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601E_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
BASE = L.load("b458_tagpair")
START = BASE.START
TAG = 0x02388BAC + 0x7E0
SCREEN = 0x02389AC8
WINDOW = 0x021152F4
READS = [(f"tag +{off:#x}", TAG + off, size) for off, size in
         ((0, 1), (0x1CD, 1), (0x718, 1), (0x71C, 4), (0x720, 4), (0x724, 4), (0x730, 1), (0x738, 4))]
READS += [(f"screen +{off:#x}", SCREEN + off, 1) for off in
          (0, 1, 0xC4, 0xCA, 0xCB, 0xCC, 0xD4, 0xD5, 0xEC, 0xED, 0xEE, 0x344)]
READS += [("GameResources +0x4494", 0x022A6C28 + 0x4494, 4), ("window +0x998", WINDOW + 0x998, 4),
          ("window +0x9a0", WINDOW + 0x9A0, 4), ("window +0x19be", WINDOW + 0x19BE, 1)]


def play(F):
    L.play(F, BASE, "tagstate", READS, step=10)
