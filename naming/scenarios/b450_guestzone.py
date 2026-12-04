import importlib.util
import os
import shutil
import tempfile

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("b450_zoneload", os.path.join(HERE, "b450_zoneload.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}
PLAY = kitpaths.PLAY
OUT = A.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b450", "guestzone"))


def walk(F, L, key, tag):
    start = A.zone(F.cons[0])
    for _ in range(60):
        F.hold(0, [key], 6)
        if A.zone(F.cons[0]) != start:
            break
    for _ in range(40):
        F.run(6)
    L.note(f"{tag}: guest zone {A.zone(F.cons[0])} pos {F.pos(0)}; host zone {A.zone(F.cons[1])}")
    L.shot(tag)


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
        L = A.Logger(F, "guestzone", step=4)
        F.run(30)
        L.note(f"start: guest zone {A.zone(F.cons[0])} pos {F.pos(0)}; host zone {A.zone(F.cons[1])}")
        L.shot("start")
        F.move_to(0, tz=12.0)
        F.move_to(0, tx=0.0)
        walk(F, L, "Down", "left_questers_rest")
    finally:
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
