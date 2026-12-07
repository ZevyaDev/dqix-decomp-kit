import importlib.util
import os


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(__file__), f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


W = load("b472_watch")
E = load("event")
START = E.START
BATTLE = 0x02114E04
RESOURCES = 0x022A6C28


def steps(F):
    con = F.cons[0]
    F.hold(0, ["A"], 4)
    for _ in range(30):
        if E.slot0(F) == E.EVENT_OVERLAY:
            break
        F.run(4)
    for _ in range(80):
        F.run(56)
        if E.slot0(F) != E.EVENT_OVERLAY:
            break
        F.hold(0, ["A"], 4)
    F.run(120)
    F.hold(0, ["Down"], 10)
    F.hold(0, ["Left"], 14)
    for _ in range(20):
        if con.read(BATTLE, 1)[0]:
            break
        F.hold(0, ["Up"], 4)
        F.hold(0, ["A"], 4)
        F.run(30)
    for _ in range(80):
        bm = W.u32(con, RESOURCES + 0x3718)
        if W.ram(bm) and W.ram(W.u32(con, bm + 0x6AC)):
            break
        F.hold(0, ["A"], 4)
        F.run(56)
    F.run(300)


def play(F):
    W.watch(F, steps, "tyrantula")
