import importlib.util
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = load("b601B_mapbutton")
PROBE = load("b13M5_watch")
START = BASE.START
OPEN_TEXT_WINDOW = 0x0205D304
WINDOW_SIZE = 0xE0


def watch(F, base, name):
    con = F.cons[0]
    probe = PROBE.probe_of(F)
    forward = probe.hit
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "B", name))
    os.makedirs(out, exist_ok=True)
    entry = con.add_breakpoint(OPEN_TEXT_WINDOW)
    waiting = {}

    def number(addr, size):
        return int.from_bytes(bytes(con.read(addr, size)), "little")

    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def hit(brk):
            pc, regs = brk.pc & ~1, con.regs()
            if pc == OPEN_TEXT_WINDOW:
                caller = regs["lr"] & ~1
                if caller not in waiting:
                    waiting[caller] = (con.add_breakpoint(caller), [])
                waiting[caller][1].append((regs["sp"], regs["r0"], number(regs["r0"] + 0xB4, 1)))
            elif pc in waiting:
                point, calls = waiting[pc]
                for call in [c for c in calls if c[0] == regs["sp"]]:
                    calls.remove(call)
                    _, manager, count = call
                    opened = number(manager + 0xB4, 1) == count + 1
                    window = number(manager + 0x9C, 4) + count * WINDOW_SIZE
                    flags = f"{number(window + 0xC5, 1):#x}" if opened else "none opened"
                    log.write(f"f{con.frames} from {pc:#x} manager {manager:#x} +0xb5 {number(manager + 0xB5, 1)} "
                              f"window +0xc5 {flags}\n")
                    log.flush()
                if not calls:
                    con.remove_point(point)
                    del waiting[pc]
            forward(brk)

        probe.hit = hit
        try:
            base.play(F)
        finally:
            probe.hit = forward
            con.remove_point(entry)
            for point, _ in waiting.values():
                con.remove_point(point)


def play(F):
    watch(F, BASE, "windowflag")
