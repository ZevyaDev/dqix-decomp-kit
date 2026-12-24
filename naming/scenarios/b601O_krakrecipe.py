import importlib.util
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = load("C7_krak")
PROBE = load("b13M5_watch")
START = BASE.START
RECIPE_STATE = 0x0215E69C
RAM = range(0x02000000, 0x02400000)


def play(F):
    con = F.cons[0]
    probe = PROBE.probe_of(F)
    forward = probe.hit
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "O", "krakrecipe"))
    os.makedirs(out, exist_ok=True)
    point = con.add_breakpoint(RECIPE_STATE)
    last = [None]

    def number(addr, size):
        return int.from_bytes(bytes(con.read(addr, size)), "little", signed=True)

    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def hit(brk):
            if brk.pc & ~1 == RECIPE_STATE:
                menu = con.regs()["r0"]
                screen = number(menu + 0x10, 4) if menu in RAM else 0
                recipe = number(menu + 0x34, 4) if menu in RAM else 0
                if screen in RAM and recipe in RAM:
                    line = (f"menu {menu:#x} state {number(menu + 0x38F, 1)} step {number(menu + 0x390, 1) & 0xFF} "
                            f"recipe+0 {number(recipe, 2)} recipe+14 {number(recipe + 0x14, 2)} "
                            f"+387 {number(menu + 0x387, 1)} +396 {number(menu + 0x396, 1)} "
                            f"+3b4 {number(menu + 0x3B4, 4)} +42d {number(menu + 0x42D, 1)} "
                            f"+42e {number(menu + 0x42E, 1)} +42f {number(menu + 0x42F, 1)} "
                            f"screen {screen:#x} screen+12b4 {number(screen + 0x12B4, 1)}")
                    if line != last[0]:
                        log.write(f"f{con.frames} {line}\n")
                        log.flush()
                        last[0] = line
            forward(brk)

        probe.hit = hit
        try:
            BASE.play(F)
        finally:
            probe.hit = forward
            con.remove_point(point)
