import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G = load("grotto")
Z = load("b14M5_zones")
START = G.START
LOG = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "M5", "zonechange.log"))


def play(F):
    con = F.cons[0]
    out = []
    last = {}
    step_run = F.run

    def note():
        for n in range(4):
            now = Z.record(con, n)
            if last.get(n) != now:
                out.append(f"f{con.frames} rec{n} {now}")
                last[n] = now

    def watched(frames):
        left = frames
        while left > 0:
            k = min(2, left)
            step_run(k)
            left -= k
            note()

    F.run = watched
    try:
        note()
        if G.zone(F) != G.FIELD:
            raise RuntimeError(f"b14M5_zonechange: start zone {G.zone(F)}, not Western Stornway")
        F.run(60)
        F.hold(0, ["Up"], 40)
        F.hold(0, ["A"], 4)
        G.until(F, "Zoma's grotto", lambda: G.LEGACY[0] <= G.zone(F) <= G.LEGACY[1], 400)
        F.run(300)
    finally:
        F.run = step_run
        with open(LOG, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(out) + "\n")
