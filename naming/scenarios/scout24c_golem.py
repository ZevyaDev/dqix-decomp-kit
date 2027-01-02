import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("scout24c_lib", os.path.join(os.path.dirname(__file__), "scout24c_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
T = L.load("scout24b_lib")
a = L.abil
START = L.B.START
PAGE, ROW, WANTED = 2, 2, 188
SOOTHE, MASHER, ATTACKER, WHISTLE = a(13, 2), a(6, 1), a(6, 2), a(6, 3)
DEFEND = [None, None, None, None]
THUNDER, PRESSURE, CATTLE, SLAP, DRAGON = a(0, 3), a(0, 2), a(0, 1), a(7, 0), a(0, 0)
ROUNDS = [
    [WHISTLE, None, None, None],
    [SOOTHE, ATTACKER, None, None],
    [WHISTLE, None, None, THUNDER],
    [SOOTHE, ATTACKER, None, None],
    [WHISTLE, None, None, None],
    [SOOTHE, ATTACKER, None, THUNDER],
    [WHISTLE, None, None, None],
    [SOOTHE, ATTACKER, None, None],
    [WHISTLE, ATTACKER, None, THUNDER],
    [SOOTHE, ATTACKER, None, THUNDER],
    [None, ATTACKER, None, PRESSURE],
    [None, ATTACKER, "attack", THUNDER],
]


def seek(F):
    for number in range(2500):
        if L.B.byte(F, L.B.BATTLE):
            return True
        found = [(x, z) for kind, x, z in T.monsters(F) if kind == WANTED]
        x, z = T.spot(F)
        if found:
            tx, tz = min(found, key=lambda m: abs(m[0] - x) + abs(m[1] - z))
            keys = T.keys_toward(F, tx - x, tz - z)
        else:
            keys = [["Down", "Left", "Up", "Right"][(number // 40) % 4]]
        F.hold(0, keys, 4)
        if number % 200 == 199:
            F.hold(0, ["B"], 3)
            print("seek", number, T.zone(F), T.spot(F), T.monsters(F), flush=True)
    return False


def tensions(F):
    found = []
    for index in range(0xC0, 0xC8):
        obj = struct.unpack("<I", bytes(F.cons[0].read(L.OBJECTS + index * 4, 4)))[0]
        if not 0x02000000 <= obj < 0x02400000:
            continue
        stats = struct.unpack("<I", bytes(F.cons[0].read(obj + 0x138, 4)))[0]
        if 0x02000000 <= stats < 0x02400000:
            found.append(bytes(F.cons[0].read(stats + 0x24, 1))[0])
    return found


def play(F):
    T.zoom(F, PAGE, ROW)
    if not seek(F):
        return
    cursor = {}
    F.run(600)
    for number, picks in enumerate(ROUNDS):
        print("round", number, F.cons[0].frames, L.species(F), flush=True)
        if not L.round_of(F, picks, cursor):
            break
    L.leave(F)
