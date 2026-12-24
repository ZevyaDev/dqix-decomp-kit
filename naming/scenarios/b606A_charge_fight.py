import importlib.util
import os

import dqix_flows

spec = importlib.util.spec_from_file_location(
    "b606A_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b606A_lib.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)

START = {"save": "saves/story/013 - Wight Knight Defeated.sav"}


def fight(G):
    for _ in range(150):
        if not G.battle():
            break
        G.F.hold(0, ["A"], 3)
        G.F.run(27)
    G.F.run(120)
    G.note("fought")


def play(F):
    with L.open_log("charge_id2") as log:
        dqix_flows.boot_all(F)
        F.run(300)
        F.close(0)
        F.hold(0, ["Down"], 160)
        F.run(90)
        F.close(0)
        F.walk(0, ["Left"], lambda p: p[0] < 11.7)
        F.walk(0, ["Down"], lambda p: p[1] > 12.0)
        F.walk(0, ["Left"], lambda p: p[0] < 2.2)
        F.walk(0, ["Down"], lambda p: p[1] > 35.0)
        F.move_to(0, tx=0.25)
        F.hold(0, ["Down"], 100)
        F.run(200)
        G = L.Seeker(F, log, (2, 9, 28))
        G.note("gate")
        G.hold(0, ["Down"], 180)
        G.hold(0, ["Left"], 180)
        G.note("field")
        for _ in range(6):
            if G.battle():
                fight(G)
            if G.battle():
                return
            G.seek(5, 3000, 240)
            if 5 in G.states() or not G.battle():
                return
