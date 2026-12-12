import os
import struct

import kitpaths

HUB = 0x020A9EB8
HUB_END = HUB + 0xE64
WRITE = 0x02075ACC


def probe_of(F):
    for cell in type(F).run.__closure__ or ():
        if type(cell.cell_contents).__name__ == "Probe":
            return cell.cell_contents
    raise RuntimeError("run with dyn.py probe and at least one key")


def start(F, name):
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b493", name))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "writes.log"), "w", encoding="utf-8", newline="\n")
    probe = probe_of(F)
    forward = probe.hit
    count = [0]
    write = con.add_breakpoint(WRITE)
    entry = con.add_breakpoint(HUB)

    def hit(brk):
        pc = brk.pc & ~1
        if pc == HUB:
            regs = con.regs()
            log.write(f"f{con.frames} hub r0 {regs['r0']:#x} r1 {regs['r1']:#x} r2 {regs['r2']:#x} r3 {regs['r3']:#x} "
                      f"hero {F.pos3(0)}\n")
            log.flush()
            for name, base, size in (("gamestate", 0x020F33D8, 0x7FF4), ("zone", 0x020FB3F0, 0x2824),
                                     ("quest", 0x02109418, 0x4C8), ("flags", 0x02108844, 0x340)):
                dump(con, out, f"{name}.bin", base, size)
        elif pc == WRITE:
            regs = con.regs()
            lr = regs["lr"] & ~1
            if HUB <= lr < HUB_END:
                size = regs["r2"]
                try:
                    data = bytes(con.read(regs["r1"], size))
                except Exception:
                    data = b""
                count[0] += 1
                with open(os.path.join(out, f"w{count[0]:02d}_{regs['r0']:05x}.bin"), "wb") as fh:
                    fh.write(data)
                log.write(f"f{con.frames} write {count[0]:02d} lr {lr - HUB:#x} offset {regs['r0']:#x} src {regs['r1']:#x} "
                          f"length {size:#x} isAsync {regs['r3']}\n")
                log.flush()
        forward(brk)

    probe.hit = hit
    return out, log


def dump(con, out, name, base, size):
    with open(os.path.join(out, name), "wb") as fh:
        fh.write(bytes(con.read(base, size)))
