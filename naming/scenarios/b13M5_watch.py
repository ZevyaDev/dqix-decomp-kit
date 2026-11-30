import importlib.util
import os

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(kitpaths.SP, "names", "b13", "M5")


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TOWN = load("town")
START = TOWN.START
BLOCKS = {"msg": (0x02107800, 0x2C), "sound": (0x02112780, 0x24), "overlays": (0x02109DA4, 0x12, "bytes"),
          "clock": (0x02111818, 0x30), "partyOrders": (0x020F33D8 + 0x5718, 0xA, "bytes")}
FUNCS = {
    0x020421C4: ("func_020421c4", [], 2),
    0x020421A0: ("GetMessageWindow_020421a0", [], 3),
    0x020D2220: ("func_020d2220", [], 2),
    0x020D24C4: ("SendSoundCommands_020d24c4", [], 4),
    0x020CF020: ("func_020cf020", [], 2),
    0x020A1DF8: ("func_020a1df8", [], 8),
    0x020A1E54: ("func_020a1e54", [], 8),
    0x020A1EF0: ("PushSubOverlay_020a1ef0", [], 8),
    0x020A1F4C: ("PopSubOverlay_020a1f4c", [], 8),
    0x020DC548: ("func_020dc548", [("r1", 4), ("r2", 1)], 20),
}


def probe_of(F):
    for cell in type(F).run.__closure__ or ():
        if type(cell.cell_contents).__name__ == "Probe":
            return cell.cell_contents
    raise RuntimeError("run with dyn.py probe and at least one key")


def fresh(name):
    path = os.path.join(OUT, f"{name}.log")
    run = 2
    while os.path.exists(path):
        path = os.path.join(OUT, f"{name}.r{run}.log")
        run += 1
    return path


def words(con, addr, size):
    raw = con.read(addr, size)
    return " ".join(f"{int.from_bytes(raw[i:i + 4], 'little'):08x}" for i in range(0, size, 4))


def watch(F, play, name, funcs, blocks):
    con = F.cons[0]
    probe = probe_of(F)
    forward = probe.hit
    points = {addr: con.add_breakpoint(addr) for addr in funcs}
    seen = dict.fromkeys(funcs, 0)
    returns = {}
    out = []

    def dump(args, entry):
        parts = [f"{label}={con.read(spec[0], spec[1]).hex() if len(spec) > 2 else words(con, *spec)}"
                 for label, spec in blocks.items()]
        parts += [f"[{reg}]={con.read(entry[reg], size).hex()}" for reg, size in args if entry[reg]]
        return " ".join(parts)

    def hit(brk):
        pc = brk.pc & ~1
        regs = con.regs()
        if pc in funcs and seen[pc] < funcs[pc][2]:
            seen[pc] += 1
            label, args, limit = funcs[pc]
            entry = {r: regs[r] for r in ("r0", "r1", "r2", "r3", "sp", "lr")}
            out.append(f"f{con.frames} enter {label} lr={entry['lr']:#x} r0={entry['r0']:#x} "
                       f"r1={entry['r1']:#x} r2={entry['r2']:#x} {dump(args, entry)}")
            if seen[pc] >= limit:
                con.enable_point(points[pc], False)
            lr = entry["lr"] & ~1
            if lr not in returns:
                returns[lr] = [con.add_breakpoint(lr), []]
            returns[lr][1].append((entry, label, args))
        if pc in returns:
            pending = returns[pc][1]
            for i, (entry, label, args) in enumerate(pending):
                if entry["sp"] == regs["sp"]:
                    out.append(f"f{con.frames} return {label} r0={regs['r0']:#x} {dump(args, entry)}")
                    del pending[i]
                    break
            if not pending:
                con.remove_point(returns.pop(pc)[0])
        forward(brk)

    probe.hit = hit
    try:
        play(F)
    finally:
        probe.hit = forward
        for point in points.values():
            con.remove_point(point)
        for point, _ in returns.values():
            con.remove_point(point)
        out.append(f"f{con.frames} end {dump([], {})}")
        os.makedirs(OUT, exist_ok=True)
        with open(fresh(name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(out) + "\n")


def play(F):
    watch(F, TOWN.play, "b13M5_watch", FUNCS, BLOCKS)
