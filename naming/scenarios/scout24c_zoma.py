import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scout24c_lib", os.path.join(os.path.dirname(__file__), "scout24c_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
G = L.load("grotto")
a, s = L.abil, L.spell
START = G.START
ATTACKER, MENS_SANA, HALF_INCH = a(6, 2), a(9, 1), a(10, 0)
STATS = [0x020F550C, 0x020F4BA8, 0x020F4244, 0x020F38E0]
ROUNDS = 12


def fallen(F):
    return [i for i, stats in enumerate(STATS) if F.cons[0].read(stats + 0x14, 1)[0] & 1]


def play(F):
    G.play(F)
    cursor = {}
    for number in range(ROUNDS):
        down = fallen(F)
        print("round", number, F.cons[0].frames, down, flush=True)
        picks = [MENS_SANA if number % 2 else HALF_INCH, ATTACKER, "attack", None]
        if down and 3 not in down:
            picks[3] = s(1, 3, down[0])
        if not L.round_of(F, picks, cursor):
            break
