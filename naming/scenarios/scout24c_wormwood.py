import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scout24c_lib", os.path.join(os.path.dirname(__file__), "scout24c_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
P = L.load("scout24_prowllib")
a, s = L.abil, L.spell
START = L.B.START
ZOOM_ROW = 1
WHISTLE, SOOTHE, HALF_INCH, HALF_INCH_N = a(6, 3), a(13, 2), a(10, 0), a(6, 1)
MASHER, ATTACKER = a(6, 1), a(6, 2)
CATTLE, PRESSURE, THUNDER = a(0, 1), a(0, 2), a(0, 3)
ROUNDS = [
    [WHISTLE, None, HALF_INCH_N, None],
    [SOOTHE, None, HALF_INCH_N, None],
    [HALF_INCH, None, HALF_INCH_N, None],
    [WHISTLE, None, HALF_INCH_N, None],
    [HALF_INCH, ATTACKER, HALF_INCH_N, None],
    [WHISTLE, None, HALF_INCH_N, None],
    [HALF_INCH, MASHER, HALF_INCH_N, None],
    [HALF_INCH, ATTACKER, HALF_INCH_N, PRESSURE],
    [WHISTLE, ATTACKER, None, CATTLE],
    [SOOTHE, ATTACKER, None, PRESSURE],
    [None, ATTACKER, None, THUNDER],
    [None, MASHER, None, THUNDER],
]


def play(F):
    P.zoom(F, ZOOM_ROW)
    if not P.hunt(F):
        return
    cursor = {}
    for number, picks in enumerate(ROUNDS):
        if not L.round_of(F, picks, cursor):
            break
        print("round", number, F.cons[0].frames, L.species(F), flush=True)
    for number in range(8):
        if not L.round_of(F, ["attack"] * 4, cursor):
            break
    L.leave(F)
