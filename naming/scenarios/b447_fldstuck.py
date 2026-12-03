"""Field monster byte +0x17C set to 1. b444_fldalert's chase run (saves/story/018 quick save, Quarantomb L1,
Laura alone: the same boot, monster log every 2 frames, leader approach and screenshots), with one change:
the first time a monster whose detection mode +0x13A is 1-4 is seen in state 1, its byte +0x17C is poked to 1
(the value the state-2 update writes when the monster walks into a wall), and the leader then stands still for
B447_WAIT (default 400) frames before the approach. Output in names/b447/fldstuck/ (fldstuck.log, f<frame>.png).
Memory written: that one byte, once."""
import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["B444_SET"] = "chase"
_spec = importlib.util.spec_from_file_location("b444_fldalert", os.path.join(HERE, "b444_fldalert.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

START = A.START
OUT = A.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b447", "fldstuck"))
WAIT = int(os.environ.get("B447_WAIT", "400"))


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    with open(os.path.join(OUT, "fldstuck.log"), "w", encoding="utf-8") as log:
        G = A.Logged(F, log)
        dqix_flows.boot_all(F)
        F.run(300)
        for _ in range(6):
            F.hold(0, ["A"], 4)
            F.run(200)
        G.dump()
        poked = None
        for _ in range(1500):
            for idx, (obj, state, *_, mode, _caught) in G.monsters.items():
                if state == 1 and mode in (1, 2, 3, 4):
                    con.write(obj + 0x17C, bytes([1]))
                    poked = idx
                    break
            if poked is not None:
                break
            G.run(2)
        log.write(f"f{con.frames} poke obj {poked if poked is None else hex(poked)} +17c = 1\n")
        A.shot(con, f"f{con.frames}_poke.png")
        G.run(WAIT)
        for _ in range(1500):
            if G.alerted() or G.battle():
                break
            best = G.goal()
            if best is None:
                G.run(2)
                continue
            G.step_to(*best[2])
        log.write(f"f{con.frames} approach ended: alert {G.alerted()} battle {G.battle()}\n")
        G.run(A.AFTER)
