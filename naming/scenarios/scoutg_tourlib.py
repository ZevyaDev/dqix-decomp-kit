import importlib.util
import os

_spec = importlib.util.spec_from_file_location("scout24b_lib", os.path.join(os.path.dirname(__file__), "scout24b_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
START = L.B.START


def ready(F):
    for number in range(900):
        if not L.P.in_battle(F):
            return False
        if L.B.hand(F) is not None:
            F.run(30)
            if L.B.hand(F) is not None:
                return True
        if number % 30 == 29:
            F.hold(0, ["A"], 3)
        F.run(4)
    return False


def fight(F, rounds):
    for _ in range(rounds):
        if not ready(F):
            return
        L.P.defend_round(F)
    for _ in range(300):
        if not L.P.in_battle(F):
            return
        F.hold(0, ["A"], 3)
        F.run(30)


def tour(F, page, rows, rounds=6, battles=2):
    fought = []
    for row in rows:
        if L.P.in_battle(F):
            return
        L.zoom(F, page, row)
        print("spot", page, row, F.cons[0].frames, L.zone(F), flush=True)
        if not L.monsters(F):
            L.leave(F)
        print("outside", page, row, F.cons[0].frames, L.zone(F), [m[0] for m in L.monsters(F)], flush=True)
        start = F.cons[0].frames
        for number in range(battles):
            if F.cons[0].frames - start > 12000 or not L.P.in_battle(F) and not L.hunt(F, fought, 200):
                break
            x, z = L.spot(F)
            seen = L.monsters(F)
            if seen:
                fought.append(min(seen, key=lambda m: abs(m[1] - x) + abs(m[2] - z))[0])
            F.run(300)
            fight(F, rounds)
            print("battle", page, row, number, fought[-1:], F.cons[0].frames, "still" if L.P.in_battle(F) else "out",
                  flush=True)
            if L.P.in_battle(F):
                return
            for _ in range(4):
                F.hold(0, ["B"], 3)
                F.run(60)
            F.run(200)
