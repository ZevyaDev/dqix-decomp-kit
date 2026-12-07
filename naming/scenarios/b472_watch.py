import os
import struct

import kitpaths

HUB = 0x021539D8
CALLERS = ((0x02154DE4, 0x5C), (0x02155BB8, 0xF0))
GAME_STATE = 0x020F33D8
RESOURCES = 0x022A6C28
NPC_MANAGER = 0x021075F4
HEAD = bytes.fromhex("f04f2de96bdf4de2")
OFFSETS = (0x3c, 0x4c, 0x50, 0x5c, 0x60, 0x70, 0x74, 0x80, 0x84, 0x8c, 0x9c, 0xa0, 0xa4, 0xa8, 0xb0, 0xb4, 0xcc,
           0xd0, 0xd4, 0xd8, 0xdc, 0xe0, 0xe4, 0xe8, 0xf8, 0x100, 0x104, 0x108, 0x11c, 0x120, 0x12c, 0x130, 0x138,
           0x13c, 0x140, 0x144, 0x154, 0x164, 0x168, 0x16c, 0x170, 0x174, 0x178, 0x17c, 0x180, 0x184, 0x188, 0x18c,
           0x190, 0x194, 0x198, 0x19c, 0x1a0, 0x1a4, 0x1b4, 0x1b8, 0x1c8, 0x1cc, 0x1d8, 0x1dc, 0x1f0, 0x200, 0x204,
           0x21c, 0x22c, 0x230, 0x234, 0x244, 0x248, 0x250, 0x254, 0x260, 0x264, 0x278, 0x27c, 0x280, 0x284, 0x288,
           0x28c, 0x298, 0x2b4, 0x2c8, 0x2dc, 0x2ec, 0x2f0, 0x2f4, 0x2f8, 0x344, 0x358, 0x35c, 0x368, 0x37c, 0x380,
           0x390, 0x394, 0x3a4, 0x3a8, 0x3ac, 0x3d8, 0x3dc, 0x3ec, 0x41c, 0x420, 0x430, 0x434, 0x438, 0x448, 0x48c,
           0x490, 0x4a8, 0x4b0, 0x4b4, 0x4bc, 0x4c8, 0x4cc, 0x4d0, 0x4d4, 0x4e0, 0x4e4, 0x500, 0x504, 0x508, 0x50c,
           0x510, 0x514, 0x518, 0x520, 0x52c, 0x530, 0x548, 0x5a4, 0x5a8, 0x5b8, 0x5d4, 0x5d8, 0x5e8, 0x604, 0x608,
           0x618, 0x634, 0x638, 0x648, 0x654, 0x660, 0x664, 0x670, 0x680, 0x684, 0x6ac, 0x6bc, 0x6c0, 0x6c4, 0x6c8,
           0x6f4, 0x704, 0x708, 0x718, 0x778, 0x77c, 0x780, 0x784, 0x788, 0x78c, 0x79c, 0x7cc, 0x7d0, 0x7e8, 0x7ec,
           0x7f0, 0x7f8, 0x7fc, 0x814, 0x818, 0x81c, 0x824, 0x834, 0x860, 0x874, 0x878, 0x890, 0x898, 0x89c, 0x8a4,
           0x8d0, 0x8d4, 0x914, 0x924, 0x928, 0x938, 0x968, 0x96c, 0x978, 0x98c, 0x990, 0x9a0, 0x9a4, 0x9b4, 0x9b8,
           0x9bc, 0x9dc, 0x9e0, 0x9f8, 0x9fc, 0xa2c, 0xa30, 0xa40, 0xa44, 0xa48, 0xa58, 0xabc, 0xacc, 0xad0, 0xae0,
           0xb0c, 0xb10, 0xb20, 0xbcc, 0xbdc, 0xbe0, 0xbf0, 0xc1c, 0xc20, 0xc30, 0xce0, 0xce4, 0xce8, 0xcec, 0xcf4,
           0xcfc, 0xd00, 0xd08, 0xd0c, 0xd14, 0xd20, 0xd24, 0xd30, 0xd3c, 0xd40, 0xd50, 0xd54, 0xd58, 0xd68, 0xd6c,
           0xd94, 0xd9c, 0xda0, 0xdc8, 0xdcc, 0xddc, 0xde0, 0xde4, 0xdf4, 0xe08, 0xe10, 0xe14, 0xe18, 0xe28, 0xe2c,
           0xe30, 0xe3c, 0xe40, 0xe54, 0xe60, 0xe64, 0xe68, 0xe6c, 0xe78, 0xe88, 0xe8c, 0xe98, 0xea8, 0xeac, 0xec8,
           0xed4, 0xed8, 0xedc, 0xee0, 0xee8, 0xeec, 0xef0, 0xf00, 0xf08, 0xf0c, 0xf1c, 0xf20, 0xf28, 0xf2c, 0xf30,
           0xf34, 0xf44, 0xf48, 0xf54, 0xf64, 0xf68, 0xf78)
LIMIT = 3


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def text(raw):
    return raw.split(b"\0", 1)[0].decode("ascii", "replace")


def passes(cond, cpsr):
    n, z, c, v = (cpsr >> 31) & 1, (cpsr >> 30) & 1, (cpsr >> 29) & 1, (cpsr >> 28) & 1
    return [z, not z, c, not c, n, not n, v, not v, c and not z, not c or z, n == v, n != v, not z and n == v,
            z or n != v, True, True][cond]


def entries(con, arg0):
    out = []
    node = u32(con, arg0 + 0xD0)
    while ram(node) and len(out) < 40:
        raw = bytes(con.read(node, 0x38))
        nxt = struct.unpack_from("<I", raw, 0x34)[0]
        idx = struct.unpack_from("<h", raw, 2)[0]
        obj = u32(con, GAME_STATE + 8 + 4 * idx) if 0 <= idx < 0xE9 else 0
        objinfo = ""
        if ram(obj):
            o = bytes(con.read(obj, 0x134))
            objinfo = (f" obj[{idx}]={obj:#x}(+0 {struct.unpack_from('<H', o, 0)[0]:#x} +0xc {struct.unpack_from('<I', o, 0xC)[0]:#x}"
                       f" +0x44 {struct.unpack_from('<3i', o, 0x44)} +0xd4 {o[0xD4]:#x})")
        if raw[0] & 15 in (4, 5):
            for k in range(0x20):
                npc = u32(con, NPC_MANAGER + 0xC + 4 * k)
                if not ram(npc) or not ram(u32(con, npc + 8)):
                    continue
                if struct.unpack("<H", bytes(con.read(u32(con, npc + 8), 2)))[0] == struct.unpack_from("<i", raw, 8)[0]:
                    model = u32(con, npc + 0x18)
                    objinfo += (f" npc[{k}]={npc:#x}(flags {u32(con, npc):#x} sprite {u32(con, npc + 0x14):#x} model {model:#x}"
                                f"{f' model+0xd4 {con.read(model + 0xD4, 1)[0]:#x}' if ram(model) else ''})")
        out.append(f"  d0 {node:#x} type {raw[0] & 15} hi {raw[0] >> 4} actor {raw[1]} index {idx} +4 {raw[4]:#x} "
                   f"+8 {struct.unpack_from('<i', raw, 8)[0]:#x} '{text(raw[8:0x2C])}' task {struct.unpack_from('<i', raw, 0x2C)[0]} "
                   f"+0x30 {raw[0x30]} +0x31 {raw[0x31]}{objinfo}")
        node = nxt
    node = u32(con, arg0 + 0xD4)
    while ram(node) and len(out) < 80:
        raw = bytes(con.read(node, 0x30))
        out.append(f"  d4 {node:#x} actor {raw[0]} '{text(raw[1:0x24])}' task {struct.unpack_from('<i', raw, 0x24)[0]} "
                   f"+0x2c {raw[0x2C]}")
        node = struct.unpack_from("<I", raw, 0x28)[0]
    return out


def state(con, arg0):
    head = bytes(con.read(arg0, 0x118))
    member0 = u32(con, GAME_STATE + 8)
    status = ""
    if ram(member0):
        p = u32(con, member0 + 0x130)
        status = f" member0 {member0:#x} +0 {struct.unpack('<H', bytes(con.read(member0, 2)))[0]:#x} +0x130 {p:#x}"
        if ram(p):
            status += f" *+0x130 {u32(con, p):#x}"
    leader = con.read(GAME_STATE + 0x397C, 1)[0]
    status += f" res+0x3734 {u32(con, RESOURCES + 0x3734):#x}"
    return (f"+0x50 {struct.unpack_from('<H', head, 0x50)[0]:#x} +0xd8 '{text(head[0xD8:0xF4])}' "
            f"+0xf4 {struct.unpack_from('<i', head, 0xF4)[0]} +0xf8 {struct.unpack_from('<I', head, 0xF8)[0] & 0x7FFFFFF:#x} "
            f"+0x100 {head[0x100]} +0x116 {struct.unpack_from('<b', head, 0x116)[0]} gs+0x397c {leader}{status}")


def probe_of(F):
    for cell in type(F).run.__closure__ or ():
        if type(cell.cell_contents).__name__ == "Probe":
            return cell.cell_contents
    raise RuntimeError("run with dyn.py probe and at least one key")


def watch(F, play, tag):
    con = F.cons[0]
    probe = probe_of(F)
    forward = probe.hit
    out_dir = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b472", tag))
    os.makedirs(out_dir)
    fh = open(os.path.join(out_dir, "run.log"), "w", encoding="utf-8", newline="\n")
    entry = con.add_breakpoint(HUB + 4)
    points = {HUB + o: con.add_breakpoint(HUB + o) for o in OFFSETS}
    for p in points.values():
        con.enable_point(p, False)
    live = {"call": 0, "ret": None, "arg0": 0, "sp": 0, "seen": {}}
    totals = {}

    def write(line):
        fh.write(line + "\n")
        fh.flush()

    def hit(brk):
        pc = brk.pc & ~1
        if pc == HUB + 4:
            regs = con.regs()
            lr = regs["lr"] & ~1
            if bytes(con.read(HUB, 8)) == HEAD and any(a <= lr - 4 < a + n for a, n in CALLERS):
                live["call"] += 1
                live["arg0"], live["sp"], live["seen"] = regs["r0"], regs["sp"], {}
                write(f"f{con.frames} call {live['call']} enter arg0 {regs['r0']:#x} lr {lr:#x} {state(con, regs['r0'])}")
                for line in entries(con, regs["r0"]):
                    write(line)
                for p in points.values():
                    con.enable_point(p, True)
                live["ret"] = (lr, con.add_breakpoint(lr))
            return
        if live["ret"] and pc == live["ret"][0] and con.regs()["sp"] == live["sp"] + 0x24:
            con.remove_point(live["ret"][1])
            live["ret"] = None
            for p in points.values():
                con.enable_point(p, False)
            write(f"f{con.frames} call {live['call']} exit {state(con, live['arg0'])}")
            for line in entries(con, live["arg0"]):
                write(line)
            write(f"  taken {' '.join(f'+{o}x{n}' for o, n in sorted(live['seen'].items(), key=lambda x: int(x[0][2:].replace('pass', '').replace('fail', ''), 16)))}")
            return
        if pc in points and live["ret"]:
            off = pc - HUB
            cond = struct.unpack("<I", bytes(con.read(pc, 4)))[0] >> 28
            regs = con.regs()
            label = f"{off:#x}" if cond == 0xE else f"{off:#x}{'pass' if passes(cond, regs['cpsr']) else 'fail'}"
            live["seen"][label] = live["seen"].get(label, 0) + 1
            totals[label] = totals.get(label, 0) + 1
            if live["seen"][label] <= LIMIT:
                write(f"f{con.frames} call {live['call']} at +{label} r0 {regs['r0']:#x} r1 {regs['r1']:#x} "
                      f"r2 {regs['r2']:#x} r3 {regs['r3']:#x} r5 {regs['r5']:#x} r6 {regs['r6']:#x} r7 {regs['r7']:#x}")
            return
        forward(brk)

    probe.hit = hit
    try:
        play(F)
    finally:
        probe.hit = forward
        con.remove_point(entry)
        for p in points.values():
            con.remove_point(p)
        if live["ret"]:
            con.remove_point(live["ret"][1])
        write(f"f{con.frames} end calls {live['call']}")
        write("totals " + " ".join(f"+{k}x{n}" for k, n in sorted(totals.items(), key=lambda x: int(x[0][2:].replace('pass', '').replace('fail', ''), 16))))
        fh.close()
