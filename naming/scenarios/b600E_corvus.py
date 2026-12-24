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
START = {"save": "saves/story/071 - Freeing Corvus.sav"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "E", "corvus"))
W.OUT = OUT
ROUTE = [("Up", 60)] * 24


def battle_of(con):
    manager = W.u32(con, W.RESOURCES + 0x3718)
    battle = W.u32(con, manager + 0x6B0) if W.ram(manager) else 0
    return battle if W.ram(battle) else 0


def line(F, fh, what):
    con = F.cons[0]
    battle = battle_of(con)
    text = f"f{con.frames} {what} pos {F.pos3(0)} bytes {bytes(con.read(B.BATTLE, 4)).hex()}"
    if battle:
        text += (f" battle {battle:#x} +81fe {W.u16(con, battle + 0x81FE):#x} +8e20 {W.u32(con, battle + 0x8E20)}"
                 f" hero hp {W.u16(con, W.stats(con, 0))} flags {W.u32(con, W.stats(con, 0) + 0x14):#x}")
    fh.write(text + "\n")
    fh.flush()


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    con = F.cons[0]
    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8") as fh:
        dqix_flows.boot_all(F)
        F.run(300)
        W.shot(F, "field")
        line(F, fh, "field")
        for k, (key, frames) in enumerate(ROUTE):
            if battle_of(con):
                break
            F.hold(0, [key], frames)
            F.hold(0, ["A"], 4)
            F.run(40)
            line(F, fh, f"walk{k} {key}")
            W.shot(F, f"walk{k:02d}")
        for k in range(170):
            F.hold(0, ["A"], 4)
            F.run(56)
            line(F, fh, f"a{k}")
            if k % 4 == 0:
                W.shot(F, f"a{k:03d}")
