import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FAINT = load("faint")
START = FAINT.START
NEIGHBOURS = 0x0216F82C
OV000_BASE = 0x021536E0
LOG = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "O3", "hexcells.log"))


def ov000_bytes():
    with open(os.path.join(kitpaths.REPO, "extract", "usa", "arm9_overlays", "ov000.bin"), "rb") as fh:
        fh.seek(NEIGHBOURS - OV000_BASE)
        return fh.read(8)


def play(F):
    con = F.cons[0]
    expect = ov000_bytes()
    entry = con.add_breakpoint(NEIGHBOURS)
    returns, pending = {}, []
    take = con.take_break
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    out = open(LOG, "w", encoding="utf-8", newline="\n")

    def watched():
        brk = take()
        if brk is None:
            return None
        pc = brk.pc & ~1
        if pc == NEIGHBOURS and con.read(NEIGHBOURS, 8) == expect:
            regs = con.regs()
            cell = struct.unpack("<i", con.read(regs["r1"], 4))[0]
            lr = regs["lr"] & ~1
            pending.append((regs["sp"], regs["r0"], cell, lr))
            if lr not in returns:
                returns[lr] = con.add_breakpoint(lr)
        elif pc in returns:
            sp = con.regs()["sp"]
            for i, (entry_sp, dest, cell, lr) in enumerate(pending):
                if lr == pc and entry_sp == sp:
                    near = list(con.read(dest, 6))
                    out.write(f"f{con.frames} lr {lr:#010x} cell {cell:#04x} (row {cell // 9}, column {cell % 9}) "
                              f"-> {' '.join(f'{b:#04x}' for b in near)}\n")
                    del pending[i]
                    break
        return brk

    con.take_break = watched
    try:
        FAINT.play(F)
    finally:
        con.take_break = take
        con.remove_point(entry)
        for point in returns.values():
            con.remove_point(point)
        out.close()
