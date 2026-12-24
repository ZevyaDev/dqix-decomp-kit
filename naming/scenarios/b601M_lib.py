import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
MENU = 0x02388BAC
WINDOW = 0x021152F4
YES_NO_UPDATE = 0x0216A300
STATS_REBUILD = 0x0215B648
LINKED_REDRAW = 0x0215BBA8
GRID_UPDATE = 0x021F8E1C
GRID_CURSOR = 0x021F98E0
MODEL_UPDATE = 0x021E5020


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


H = load("b601H_lib")


def menu_fields(con):
    if con.read(MENU, 4) == bytes(4):
        return
    yield "menu window", H.u32(con, MENU + 0x1BB8), "window"
    for off in (0x1C2E, 0x1C30, 0x1CC3, 0x2485, 0x2487):
        yield f"menu +{off:x}", H.u8(con, MENU + off), ""
    yield "menu +1c85 bit 0", H.u8(con, MENU + 0x1C85) & 1, ""
    yield "message window +998", H.u32(con, WINDOW + 0x998), ""
    yield "message window +9a0", H.u32(con, WINDOW + 0x9A0), ""


def yes_no(con, regs):
    if regs["r0"] != MENU:
        return
    layout = H.u32(con, H.u32(con, H.u32(con, MENU) + 0x10) + 4)
    yield "message layout +3f bit 0", H.u8(con, layout + 0x3F) & 1, ""


def stats(con, regs):
    if regs["r0"] == MENU:
        yield "menu +1cc4 at the rebuild", H.u8(con, MENU + 0x1CC4), "stats"


def redraw(con, regs):
    if regs["r0"] == MENU:
        yield "menu +1bcc at the redraw", H.u32(con, MENU + 0x1BCC), ""


def grid(con, regs):
    at = regs["r0"]
    name = f"grid {at:#x} id {H.u8(con, at + 6):#x}"
    yield f"{name} rows {H.u8(con, at + 0x24)} columns {H.u8(con, at + 0x26)} pages +5e", H.u8(con, at + 0x5E), "grid"
    yield f"{name} +38 at the update", H.u32(con, at + 0x38), ""
    for off in (0x60, 0x61, 0x62):
        yield f"{name} +{off:x}", H.u8(con, at + off), ""


def cursor(con, regs):
    yield f"grid {regs['r0']:#x} +38 at the cursor placing", H.u32(con, regs["r0"] + 0x38), ""


def model(con, regs):
    at = regs["r0"]
    for off in (0xC10, 0xC11, 0xC12, 0xC13, 0xC1E):
        yield f"model {at:#x} +{off:x}", H.u8(con, at + off), "model"


MENU_POINTS = {YES_NO_UPDATE: yes_no, STATS_REBUILD: stats, LINKED_REDRAW: redraw}
GRID_POINTS = {GRID_UPDATE: grid, GRID_CURSOR: cursor}


def watch(F, base, name, points, frame=None):
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "M", name))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n")
    probe = load("b13M5_watch").probe_of(F)
    forward, plain, seen = probe.hit, F.run, {}
    handles = [con.add_breakpoint(addr) for addr in points]

    def note(rows):
        for key, value, picture in rows:
            if seen.get(key) == value:
                continue
            seen[key] = value
            log.write(f"f{con.frames} {key} {value}\n")
            log.flush()
            if picture:
                H.save_png(con, os.path.join(out, f"f{con.frames:05d}_{picture}.png"))

    def hit(brk):
        reader = points.get(brk.pc & ~1)
        if reader:
            note(reader(con, con.regs()))
        forward(brk)

    def run(frames):
        result = None
        for _ in range(frames):
            result = plain(1)
            if frame:
                note(frame(con))
        return result

    probe.hit, F.run = hit, run
    try:
        base.play(F)
    finally:
        probe.hit, F.run = forward, plain
        for handle in handles:
            con.remove_point(handle)
        log.close()
