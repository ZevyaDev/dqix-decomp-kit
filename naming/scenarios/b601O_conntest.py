import importlib.util
import os

import kitpaths


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = load("b11O1_wfc_watch")
PROBE = load("b13M5_watch")
START = BASE.START
TEST = 0x0224E60C
SETTINGS = 0x0224E624
RAM = range(0x02000000, 0x02400000)
POINTS = {0x02217C00: "prepare", 0x02218098: "request", 0x02218B8C: "parse", 0x0221A1D4: "result"}


def play(F):
    con = F.cons[0]
    probe = PROBE.probe_of(F)
    forward = probe.hit
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "O", "conntest"))
    os.makedirs(out, exist_ok=True)
    points = [con.add_breakpoint(addr) for addr in POINTS]

    def word(addr):
        return int.from_bytes(bytes(con.read(addr, 4)), "little")

    def text(addr):
        return bytes(con.read(addr, 120)).split(b"\0")[0].decode("latin-1") if addr in RAM else ""

    with open(os.path.join(out, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def hit(brk):
            pc = brk.pc & ~1
            if pc in POINTS and word(TEST) in RAM and word(TEST + 0x14) in RAM:
                regs = con.regs()
                state, request = word(TEST), word(TEST + 0x14)
                settings = regs["r1"] if pc == 0x02217C00 and regs["r1"] in RAM else SETTINGS
                log.write(f"f{con.frames} {POINTS[pc]} r0 {regs['r0']:#x} r1 {regs['r1']:#x} "
                          f"test+4 {word(TEST + 4)} +8 {word(TEST + 8):#x} +c {word(TEST + 0xC)} "
                          f"state+1004 {word(state + 0x1004):#x} settings {settings:#x} '{text(word(settings))}' "
                          f"+4 {word(settings + 4)} +8 {word(settings + 8):#x} +14 {word(settings + 0x14)} +18 {word(settings + 0x18)} "
                          f"request {request:#x} +101c {word(request + 0x101C)} +1020 {word(request + 0x1020):#x} "
                          f"+1124 '{text(word(request + 0x1124))}' +112c {word(request + 0x112C):#x} +1130 {word(request + 0x1130)} "
                          f"+1134 {word(request + 0x1134) & 0xFFFF} +1a14 {word(request + 0x1A14):#x} "
                          f"+1a30 {word(request + 0x1A30)} +1a34 {word(request + 0x1A34)}\n")
                log.flush()
            forward(brk)

        probe.hit = hit
        try:
            BASE.play(F)
        finally:
            probe.hit = forward
            for point in points:
                con.remove_point(point)
