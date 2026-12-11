import os
import struct

import kitpaths

HUB = 0x020E3F1C
OFFSETS = (0x64, 0x70, 0x80, 0x90, 0x98, 0x9c, 0xa4, 0xa8, 0xac, 0xb0, 0xc4, 0xd0, 0xe8, 0xfc, 0x144, 0x150, 0x158,
           0x160, 0x164, 0x16c, 0x178, 0x180, 0x194, 0x19c, 0x1b0, 0x1b4, 0x1b8, 0x1c0, 0x1e8, 0x1ec, 0x1f4, 0x1fc,
           0x200, 0x204, 0x210, 0x218, 0x228, 0x24c, 0x264, 0x270, 0x27c, 0x2ac, 0x2b0, 0x2bc, 0x2fc, 0x360, 0x368,
           0x38c, 0x3c8, 0x3d0, 0x3ec, 0x3f4, 0x404, 0x414, 0x448, 0x450, 0x464, 0x478, 0x484, 0x4a4, 0x4b0, 0x4c4,
           0x4d0, 0x534, 0x554, 0x5b0, 0x5b4, 0x5b8, 0x5bc, 0x5c0, 0x5c8, 0x5e0)
LIMIT = 3
TASK = 0x022A5D40
WRITES = ((TASK, 4), (TASK + 8, 2))
FROM = 600


def passes(cond, cpsr):
    n, z, c, v = (cpsr >> 31) & 1, (cpsr >> 30) & 1, (cpsr >> 29) & 1, (cpsr >> 28) & 1
    return [z, not z, c, not c, n, not n, v, not v, c and not z, not c or z, n == v, n != v, not z and n == v,
            z or n != v, True, True][cond]


def task(con, arg0):
    raw = bytes(con.read(arg0, 0x10))
    return (f"task {raw.hex()} +8 {struct.unpack_from('<H', raw, 8)[0]} +0xa {raw[10]} "
            f"+0xc {struct.unpack_from('<h', raw, 12)[0]} +0xe {raw[14]} +0xf {raw[15]}")


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def text(con, addr, n=64):
    return bytes(con.read(addr, n)).split(b"\0", 1)[0].decode("latin-1") if ram(addr) else ""


def extra(con, off, regs):
    if off == 0x1c0:
        monster = regs["r7"]
        data = u32(con, monster + 0x180)
        return (f"monster {monster:#x} +0x17d {con.read(monster + 0x17d, 1)[0]:#x} +0x180 {data:#x} "
                f"*+0x180 {bytes(con.read(data, 0x20)).hex() if ram(data) else ''} "
                f"+0x44 {struct.unpack('<3i', bytes(con.read(monster + 0x44, 12)))}")
    if off == 0x2bc:
        return (f"leader {regs['r6']:#x} +0x44 {struct.unpack('<3i', bytes(con.read(regs['r6'] + 0x44, 12)))} "
                f"monster +0x44 {struct.unpack('<3i', bytes(con.read(regs['r7'] + 0x44, 12)))}")
    if off in (0x2bc + 0xc, 0x38c):
        cam = regs["r5"]
        return (f"camera {cam:#x} +4 {struct.unpack('<3i', bytes(con.read(cam + 4, 12)))} "
                f"+0x10 {struct.unpack('<3i', bytes(con.read(cam + 0x10, 12)))} "
                f"+0x70 {struct.unpack('<3i', bytes(con.read(cam + 0x70, 12)))}")
    if off == 0x554:
        stats = u32(con, regs["r6"] + 0x134)
        return f"leader +0x134 {stats:#x} '{text(con, stats, 16)}' text {regs['r7']:#x} '{text(con, regs['r7'], 200)}'"
    return ""


def probe_of(F):
    for cell in type(F).run.__closure__ or ():
        if type(cell.cell_contents).__name__ == "Probe":
            return cell.cell_contents
    raise RuntimeError("run with dyn.py probe and at least one key")


def watch(F, play, tag):
    con = F.cons[0]
    probe = probe_of(F)
    forward = probe.hit
    out_dir = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b476", tag))
    os.makedirs(out_dir)
    fh = open(os.path.join(out_dir, "run.log"), "w", encoding="utf-8", newline="\n")
    entry = con.add_breakpoint(HUB + 4)
    points = {HUB + o: con.add_breakpoint(HUB + o) for o in OFFSETS + (0x2c8,)}
    watches = [con.add_watchpoint(a, n) for a, n in WRITES]
    for p in points.values():
        con.enable_point(p, False)
    live = {"call": 0, "ret": None, "arg0": 0, "sp": 0, "seen": {}, "prev": None}
    totals, edges = {}, {}

    def write(line):
        fh.write(line + "\n")
        fh.flush()

    def order(item):
        return int(item[0][2:].replace("pass", "").replace("fail", ""), 16)

    def hit(brk):
        pc = brk.pc & ~1
        if brk.kind == "write":
            if con.frames >= FROM:
                chain = [probe.rec.table.describe(f["site"], con) for f in (con.callstack(9) or [])[:5]]
                write(f"f{con.frames} write {brk.addr:#x} size {brk.size} value {brk.value:#x} pc "
                      f"{probe.rec.table.describe(pc, con)} callers {chain}")
            return
        if pc == HUB + 4:
            regs = con.regs()
            lr = regs["lr"] & ~1
            live["call"] += 1
            live["arg0"], live["sp"], live["seen"], live["prev"] = regs["r0"], regs["sp"], {}, "entry"
            write(f"f{con.frames} call {live['call']} enter arg0 {regs['r0']:#x} lr {lr:#x} {task(con, regs['r0'])}")
            for p in points.values():
                con.enable_point(p, True)
            live["ret"] = (lr, con.add_breakpoint(lr))
        elif live["ret"] and pc == live["ret"][0] and con.regs()["sp"] == live["sp"] + 0x28:
            con.remove_point(live["ret"][1])
            live["ret"] = None
            for p in points.values():
                con.enable_point(p, False)
            write(f"f{con.frames} call {live['call']} exit {task(con, live['arg0'])}")
            write(f"  taken {' '.join(f'+{o}x{n}' for o, n in sorted(live['seen'].items(), key=order))}")
        elif pc in points and live["ret"]:
            off = pc - HUB
            cond = struct.unpack("<I", bytes(con.read(pc, 4)))[0] >> 28
            regs = con.regs()
            label = f"{off:#x}" if cond == 0xE else f"{off:#x}{'pass' if passes(cond, regs['cpsr']) else 'fail'}"
            edge = f"{live['prev']}>{off:#x}"
            edges[edge] = edges.get(edge, 0) + 1
            live["prev"] = f"{off:#x}"
            live["seen"][label] = live["seen"].get(label, 0) + 1
            totals[label] = totals.get(label, 0) + 1
            if live["seen"][label] <= LIMIT:
                write(f"f{con.frames} call {live['call']} at +{label} r0 {regs['r0']:#x} r1 {regs['r1']:#x} "
                      f"r2 {regs['r2']:#x} r3 {regs['r3']:#x} r5 {regs['r5']:#x} r6 {regs['r6']:#x} r7 {regs['r7']:#x} "
                      f"r9 {regs['r9']:#x} {extra(con, off, regs)}")
        forward(brk)

    probe.hit = hit
    try:
        play(F)
    finally:
        probe.hit = forward
        con.remove_point(entry)
        for w in watches:
            con.remove_point(w)
        for p in points.values():
            con.remove_point(p)
        if live["ret"]:
            con.remove_point(live["ret"][1])
        write(f"f{con.frames} end calls {live['call']}")
        write("totals " + " ".join(f"+{k}x{n}" for k, n in sorted(totals.items(), key=order)))
        write("edges " + " ".join(f"{k}x{n}" for k, n in sorted(edges.items())))
        fh.close()
