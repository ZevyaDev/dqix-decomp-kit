import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location(
    "b459_recruit", os.path.join(os.path.dirname(__file__), "b459_recruit.py"))
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)

BLANK = os.path.join(kitpaths.SP, "names", "b488", "blank.sav")
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b488", "finish"))
MENU = 0x022A4590

if not os.path.exists(BLANK):
    os.makedirs(os.path.dirname(BLANK), exist_ok=True)
    with open(BLANK, "wb") as f:
        f.write(b"\xff" * 0x80000)

START = {"save": BLANK}


def play(F):
    import dqix_flows
    T = dqix_flows.T
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "finish.log"), "w", encoding="utf-8", newline="\n")
    F.run(T["power_on_to_title"])
    F.hold(0, ["Start"], 4)
    F.run(T["title_start_to_log_list"] + 200)
    for n in range(4):
        F.hold(0, ["A"], 4)
        F.run(150)
    R.shot(con, OUT, "list")
    F.hold(0, ["A"], 4)
    last = None
    for _ in range(300):
        F.run(1)
        now = R.fields(con, MENU)
        if now != last:
            log.write(f"f{con.frames} {now}\n")
            last = now
    R.shot(con, OUT, "loaded")
    for n, key in enumerate(["A"] * 15 + ["Start", "A", "A"] + ["A"] * 40):
        F.hold(0, [key], 4)
        for m in range(4):
            F.run(40)
        R.shot(con, OUT, f"{n:02d}{key}")
        line = R.fields(con, MENU)
        log.write(f"f{con.frames} after {key}: {line}\n")
        if "step 12" in line or line.startswith("step -1"):
            break
    for m in range(8):
        F.run(120)
        R.shot(con, OUT, f"end{m}")
        log.write(f"f{con.frames} end: {R.fields(con, MENU)}\n")
    log.close()
