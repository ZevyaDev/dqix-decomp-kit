import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location(
    "b459_recruit", os.path.join(os.path.dirname(__file__), "b459_recruit.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)
_hspec = importlib.util.spec_from_file_location(
    "b520_hero", os.path.join(os.path.dirname(__file__), "b520_hero.py"))
H = importlib.util.module_from_spec(_hspec)
_hspec.loader.exec_module(H)

START = R.START
MENU = 0x0230FBBC


def play(F):
    import dqix_flows
    H.MENU = MENU
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b520", "companion"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "companion.log"), "w", encoding="utf-8", newline="\n")
    F.run(30)
    for _ in range(3):
        if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
            break
        F.hold(0, ["Down"], 20)
        F.run(20)
    else:
        raise RuntimeError("b520_companion: Patty did not answer")
    for key, wait in R.PART:
        F.hold(0, [key], 3)
        F.run(wait)
    F.hold(0, ["A"], 3)
    F.run(400)
    keys = ["A"] * 15 + ["Start", "A", "A"]
    dumped = False
    for n, key in enumerate(keys):
        F.hold(0, [key], 4)
        last = None
        for _ in range(160):
            F.run(1)
            now = H.hub_fields(con)
            if now != last:
                log.write(f"f{con.frames} {now}\n")
                if "step 10 " in now and (last is None or last.split()[3] != now.split()[3]):
                    R.shot(con, out, f"t_{now.split()[1]}_{now.split()[3]}")
                last = now
        log.write(f"f{con.frames} after {key}: {H.hub_fields(con)}\n")
        if not dumped and n >= 2:
            H.dump_strings(con, log)
            dumped = True
    last = None
    for i in range(1800):
        F.run(1)
        now = H.hub_fields(con)
        if now != last:
            log.write(f"f{con.frames} {now}\n")
            last = now
        if i % 30 == 0 and ("step 10 " in now or "step 11 " in now):
            R.shot(con, out, f"s_{now.split()[1]}_{now.split()[3]}")
    R.shot(con, out, "end")
    log.write(f"f{con.frames} end: {H.hub_fields(con)}\n")
    log.close()
