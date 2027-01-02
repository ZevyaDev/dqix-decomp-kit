import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scout24c_lib", os.path.join(os.path.dirname(__file__), "scout24c_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
T = L.load("scout24b_lib")
a = L.abil
START = L.B.START
POPLAR, DRAGON, CATTLE = a(1, 1), a(0, 0), a(0, 1)
SPOTS = [(2, 1)]


def seek(F):
    for number in range(500):
        if L.B.byte(F, L.B.BATTLE):
            return True
        found = [(x, z) for _, x, z in T.monsters(F)]
        x, z = T.spot(F)
        if found:
            tx, tz = min(found, key=lambda m: abs(m[0] - x) + abs(m[1] - z))
            keys = T.keys_toward(F, tx - x, tz - z)
        else:
            keys = [["Down", "Left", "Up", "Right"][(number // 40) % 4]]
        F.hold(0, keys, 4)
    return False


def play(F):
    for page, row in SPOTS:
        T.zoom(F, page, row)
        if not seek(F):
            continue
        F.run(600)
        print("spot", page, row, F.cons[0].frames, T.zone(F), L.species(F), flush=True)
        cursor = {}
        L.round_of(F, [None, POPLAR, DRAGON, CATTLE], cursor)
        for _ in range(4):
            if not L.round_of(F, ["attack"] * 4, cursor):
                break
        L.leave(F)
        if L.B.byte(F, L.B.BATTLE):
            break
