import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
SPRITES = 0x021DC520
PLACES = 0x021DB634
GLOBAL = 0x021FF9E0


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


H = load("b601H_lib")


def sprites(con, regs):
    panel = regs["r0"]
    name = f"panel {panel:#x}"
    yield f"{name} isEmbedded +77b", H.u8(con, panel + 0x77B), ""
    yield f"{name} isSubScreen +77c", H.u8(con, panel + 0x77C), ""
    yield f"{name} +79b bit 1", H.u8(con, panel + 0x79B) >> 1 & 1, "shown"
    item = H.u32(con, panel + 0x4C)
    if not H.in_ram(item):
        return
    equip = H.u32(con, item)
    genders = H.u32(con, equip + 4) >> 27 & 3 if H.in_ram(equip) else None
    category = H.u8(con, item + 8) & 15
    stars = H.u32(con, item + 8) >> 9 & 7
    state = (f"item {H.u32(con, item + 0x18) & 0xFFFF} category {category} stars {stars} "
             f"male bit {genders if genders is None else genders & 1} "
             f"female bit {genders if genders is None else genders >> 1} "
             f"ff9e0+50 {H.u8(con, GLOBAL + 0x50)}")
    picture = "item" if stars == 5 or genders in (1, 2) else ""
    yield f"{name} shows", state, picture


def text(con, addr):
    return bytes(con.read(addr, 16)).split(b"\0")[0].decode("ascii", "replace")


def places(con, regs):
    group = H.u32(con, H.u32(con, GLOBAL + 0x24) + 8)
    if not H.in_ram(group):
        yield "places", "no group", ""
        return
    count = H.u32(con, group) >> 16
    entries = H.u32(con, group + 4)
    rows = [f"{text(con, H.u32(con, entries + 8 * i + 4))}={H.u8(con, entries + 8 * i + 1)}" for i in range(count)]
    yield "places", f"group {H.u32(con, group) & 0xFFFF} entries {count}: {' '.join(rows)}", "places"


POINTS = {SPRITES: sprites, PLACES: places}


def watch(F, play, name):
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b602", "L", name))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n")
    probe = load("b13M5_watch").probe_of(F)
    forward, seen, due = probe.hit, {}, []
    handles = [con.add_breakpoint(addr) for addr in POINTS]
    plain = F.run

    def hit(brk):
        reader = POINTS.get(brk.pc & ~1)
        if reader:
            for key, value, picture in reader(con, con.regs()):
                if seen.get(key) != value:
                    seen[key] = value
                    log.write(f"f{con.frames} {key} {value}\n")
                    log.flush()
                    if picture:
                        due.append((con.frames + 12, picture))
        forward(brk)

    def run(frames):
        result = None
        for _ in range(frames):
            result = plain(1)
            while due and due[0][0] <= con.frames:
                H.save_png(con, os.path.join(out, f"f{con.frames:05d}_{due.pop(0)[1]}.png"))
        return result

    probe.hit, F.run = hit, run
    try:
        play(F)
        H.save_png(con, os.path.join(out, f"f{con.frames:05d}_end.png"))
    finally:
        probe.hit, F.run = forward, plain
        for handle in handles:
            con.remove_point(handle)
        log.close()
