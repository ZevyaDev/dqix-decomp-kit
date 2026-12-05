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
OUT = Z.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b467", "guestlost"))


def play(F):
    from melonds_mcp.native import Console, mp_timeout

    work = tempfile.mkdtemp(prefix="dyn_host_")
    host = Console(nickname="NamingHost")
    try:
        save = os.path.join(work, "host.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "host.sav"), save)
        host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        host.load_state(os.path.join(PLAY, "states", "mp_joined.0.mst"))
        F.cons.append(host)
        guest = F.cons[0]
        L = Z.Logger(F, "guestlost")
        for _ in range(6):
            L.step(10)
            L.dump()
        L.shot("start")
        L.note(f"task node {L.task():#x}; host held from here, guest f{guest.frames} host f{host.frames}")
        F.cons.remove(host)
        mp_timeout(0)
        state = 0
        for _ in range(900):
            F.run(1)
            head = bytes(guest.read(L.task(), 0x20))
            state = head[0x1C] if head[2] else -1
            if state == 0xE:
                break
        F.run(60)
        L.shot("error_window")
        L.note(f"task state {state}; pressing A")
        F.hold(0, ["A"], 3)
        for _ in range(600):
            F.run(1)
            head = bytes(guest.read(L.task(), 0x20))
            if not head[2]:
                break
        F.run(120)
        L.shot("after_task")
        for i in range(8):
            F.run(120)
            L.shot(f"after{i}")
        L.note(f"end: zone {L.u16(Z.ZONE):d}")
    finally:
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
