import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


W = load("b465_wipe")
B = W.B
START = {"save": "saves/story/027 - Lleviathan.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b602", "F", "lleviathan"))
W.OUT = OUT
ZONE = 0x020FB3F0
CLIFF = 5500
IN_BATTLE = 0x40
LEGS = ["Up", "Left", "Up", "Right", "Up", "Right", "Down", "Left", "Down", "Left"]
STUCK = 0.05
WALK_FRAMES = 9000
BATTLE_PRESSES = 90


def in_battle(con):
    return con.read(B.BATTLE, 1)[0] & IN_BATTLE != 0


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        def note(what):
            fh.write(f"f{con.frames} {what} zone {W.u16(con, ZONE)} pos {F.pos3(0)} "
                     f"battle {bytes(con.read(B.BATTLE, 4)).hex()}\n")
            fh.flush()

        dqix_flows.boot_all(F)
        for _ in range(60):
            if W.u16(con, ZONE) == CLIFF and con.read(B.BATTLE, 1)[0] == 0:
                break
            F.hold(0, ["A"], 4)
            F.run(56)
        F.run(300)
        W.shot(F, "field")
        note("field")
        end = con.frames + WALK_FRAMES
        step = 0
        while con.frames < end and not in_battle(con):
            key = LEGS[step % len(LEGS)]
            for _ in range(8):
                before = F.pos3(0)
                F.hold(0, [key], 40)
                F.hold(0, ["A"], 4)
                F.run(30)
                after = F.pos3(0)
                if in_battle(con) or max(abs(a - b) for a, b in zip(before, after)) < STUCK:
                    break
            note(f"leg{step} {key}")
            W.shot(F, f"leg{step:02d}_{key}")
            step += 1
        if not in_battle(con):
            note("no battle")
            return
        for k in range(BATTLE_PRESSES):
            F.hold(0, ["A"], 4)
            F.run(56)
            if k % 6 == 0:
                note(f"a{k}")
                W.shot(F, f"a{k:03d}")
