import importlib.util
import os
import shutil
import struct
import tempfile

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("b450_zoneload", os.path.join(HERE, "b450_zoneload.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

START = {"save": "states/guest.sav", "state": "states/mp_joined.1.mst"}
PLAY = kitpaths.PLAY
HOLD = int(os.environ.get("B450_HOLD", "300"))
OUT = A.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b450", f"guestwait{HOLD}"))
RESOURCES_SLOT = 0x021D82E4


def task_state(con):
    resources = struct.unpack("<I", con.read(RESOURCES_SLOT, 4))[0]
    task = struct.unpack("<I", con.read(resources + 0x370C, 4))[0]
    head = bytes(con.read(task, 0xC))
    return head[3], head[8]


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
        L = A.Logger(F, f"guestwait{HOLD}", step=4)
        F.run(30)
        L.shot("start")
        F.move_to(0, tz=12.0)
        F.move_to(0, tx=0.0)
        held = False
        for _ in range(240):
            guest.set_keys(["Down"])
            F.run(2)
            guest.set_keys([])
            running, state = task_state(guest)
            if running and state <= 1:
                held = True
                break
        L.note(f"host held from guest f{guest.frames} for {HOLD} guest frames (held={held}); host f{host.frames}")
        recv = mp_timeout()
        mp_timeout(0)
        L.note(f"receive timeout {recv} ms -> 0 ms from here on")
        for i in range(HOLD):
            guest.run(1, 120000)
            L.dump()
            if i % 120 == 0:
                L.shot(f"hold{i:04d}")
        L.note(f"host resumed: guest f{guest.frames}, host f{host.frames}")
        L.shot("resumed")
        for _ in range(120):
            F.run(2)
            running, state = task_state(guest)
            if not running:
                break
        L.note(f"end: guest zone {A.zone(guest)} pos {F.pos(0)}; host zone {A.zone(host)}")
        L.shot("end")
    finally:
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
