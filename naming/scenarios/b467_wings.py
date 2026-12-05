import importlib.util
import os
import shutil
import tempfile

import kitpaths

_spec = importlib.util.spec_from_file_location("b467_zoombonk", os.path.join(os.path.dirname(__file__), "b467_zoombonk.py"))
Z = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(Z)

START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}
PLAY = kitpaths.PLAY
KEYS = os.environ.get("B467_KEYS", "X A A Down A Left Down Down A A A A A")
OUT = Z.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b467", "wings"))


def press(F, L, key, i):
    F.cons[0].set_keys([key])
    L.step(10)
    F.cons[0].set_keys([])
    for _ in range(9):
        L.step(10)
        L.dump()
    L.shot(f"k{i:02d}_{key}")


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
        L = Z.Logger(F, "wings")
        for _ in range(6):
            L.step(10)
            L.dump()
        L.shot("start")
        for i, key in enumerate(KEYS.split()):
            press(F, L, key, i)
        for i in range(60):
            L.step(10)
            L.dump()
            if i % 12 == 0:
                L.shot(f"after{i:02d}")
        L.note(f"end: zone {L.u16(Z.ZONE):d}")
    finally:
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
