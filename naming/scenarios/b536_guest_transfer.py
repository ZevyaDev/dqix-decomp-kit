import os
import shutil
import tempfile

import kitpaths

START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}
KEYS = "X A A A Down A Down A Down A A A"


def play(F):
    from melonds_mcp.native import Console

    work = tempfile.mkdtemp(prefix="dyn_host_")
    host = Console(nickname="NamingHost")
    try:
        save = os.path.join(work, "host.sav")
        shutil.copyfile(os.path.join(kitpaths.PLAY, "states", "host.sav"), save)
        host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        host.load_state(os.path.join(kitpaths.PLAY, "states", "mp_joined.0.mst"))
        F.cons.append(host)
        for _ in range(6):
            F.run(10)
        for key in KEYS.split():
            F.cons[0].set_keys([key])
            F.run(10)
            F.cons[0].set_keys([])
            for _ in range(9):
                F.run(10)
    finally:
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
