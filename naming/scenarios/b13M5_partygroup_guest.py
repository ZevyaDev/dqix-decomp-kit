import importlib.util
import os
import shutil
import struct
import tempfile

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
PLAY = kitpaths.PLAY
ZONE = 0x020FB3F0
START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}
BLOCKS = {"partyOrders": (0x020F33D8 + 0x5718, 0xA, "bytes")}
FUNCS = {0x020DC548: ("func_020dc548", [("r1", 4), ("r2", 1)], 20)}


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WATCH = load("b13M5_watch")


def zone(F):
    return struct.unpack("<H", F.cons[0].read(ZONE, 2))[0]


def walk_out(F):
    F.run(30)
    F.move_to(0, tz=12.0)
    F.move_to(0, tx=0.0)
    start = zone(F)
    for _ in range(40):
        F.hold(0, ["Down"], 6)
        if zone(F) != start:
            break
    F.run(240)


def play(F):
    from melonds_mcp.native import Console

    work = tempfile.mkdtemp(prefix="dyn_host_")
    host = Console(nickname="NamingHost")
    try:
        save = os.path.join(work, "host.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "host.sav"), save)
        host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        host.load_state(os.path.join(PLAY, "states", "mp_joined.0.mst"))
        F.cons.append(host)
        WATCH.watch(F, walk_out, "b13M5_partygroup_guest", FUNCS, BLOCKS)
    finally:
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
