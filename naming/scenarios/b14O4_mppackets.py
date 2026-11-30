import importlib.util
import json
import os
import shutil
import tempfile

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
PLAY = kitpaths.PLAY
BATTLE = 0x02114E04


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def play(F):
    from melonds_mcp.native import Console

    route = load("GS2_mpbattle").ROUTE
    work = tempfile.mkdtemp(prefix="dyn_guest_")
    guest = Console(nickname="NamingGuest")
    rows = []

    def collect():
        for name, con in (("host", F.cons[0]), ("guest", guest)):
            for p in con.take_packets():
                rows.append({"frame": con.frames, "console": name, "sent": p["sent"], "type": p["type"],
                             "data": p["data"].hex()})

    try:
        save = os.path.join(work, "guest.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "guest.sav"), save)
        guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        guest.load_state(os.path.join(PLAY, "states", "mp_joined.1.mst"))
        F.cons.append(guest)
        F.cons[0].packet_log(True, 16384)
        guest.packet_log(True, 16384)
        F.run(30)
        collect()
        for keys, frames in route:
            if keys:
                F.hold(0, keys, frames)
            else:
                F.run(frames)
            collect()
        for _ in range(8):
            if F.cons[0].read(BATTLE, 1)[0] == 3:
                break
            F.hold(0, ["Left"], 24)
            collect()
        for _ in range(9):
            F.run(100)
            collect()
    finally:
        path = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "O4", "mppackets")) + ".jsonl"
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")
        if guest in F.cons:
            F.cons.remove(guest)
        guest.close()
        shutil.rmtree(work, ignore_errors=True)
