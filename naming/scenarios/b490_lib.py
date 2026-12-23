import os
import struct

import kitpaths

HUB = 0x0218CBD4
GAME_STATE = 0x020F33D8
TITLE_STATE = GAME_STATE + 0x7F6C
POINTS = (0x0, 0x8c, 0x90, 0x9c, 0xa0, 0xa4, 0xbc, 0xd0, 0xd4, 0xec, 0x108, 0x10c, 0x118, 0x11c, 0x124, 0x128, 0x12c,
          0x134, 0x138, 0x13c, 0x160, 0x164, 0x16c, 0x174, 0x178, 0x188, 0x18c, 0x198, 0x1d4, 0x1d8, 0x1e4, 0x1e8,
          0x1f0, 0x1fc, 0x200, 0x208, 0x210, 0x214, 0x21c, 0x234, 0x238, 0x244, 0x248, 0x254, 0x258, 0x260, 0x278,
          0x27c, 0x280, 0x284, 0x28c, 0x290, 0x2a8, 0x2ac, 0x2bc, 0x2c0, 0x2cc, 0x2d0, 0x2fc, 0x30c, 0x310, 0x324,
          0x334, 0x338, 0x340, 0x34c, 0x350, 0x358, 0x364, 0x368, 0x370, 0x37c, 0x380, 0x384, 0x398, 0x39c, 0x3a4,
          0x3b4, 0x3b8, 0x3c4, 0x3d4, 0x3d8, 0x3e4, 0x3fc, 0x400, 0x404, 0x408, 0x40c, 0x414, 0x42c, 0x430, 0x440,
          0x470, 0x474, 0x47c)
LIMIT = 3
SHOT = ('0x8cpass', '0x9cfail', '0x108pass', '0x134fail', '0x160pass', '0x174fail', '0x188pass', '0x1d4pass', '0x1e4pass', '0x234pass', '0x244fail', '0x254pass', '0x27cpass', '0x2bcpass', '0x2ccpass', '0x334pass', '0x398pass', '0x3b4pass', '0x3d4pass', '0x3fcfail', '0xbcpass')
HIST = 24


def passes(cond, cpsr):
    n, z, c, v = (cpsr >> 31) & 1, (cpsr >> 30) & 1, (cpsr >> 29) & 1, (cpsr >> 28) & 1
    return [z, not z, c, not c, n, not n, v, not v, c and not z, not c or z, n == v, n != v, not z and n == v,
            z or n != v, True, True][cond]


def probe_of(F):
    for cell in type(F).run.__closure__ or ():
        if type(cell.cell_contents).__name__ == "Probe":
            return cell.cell_contents
    raise RuntimeError("run with dyn.py probe and at least one key")


class Run:
    def __init__(self, F, name):
        self.F, self.con = F, F.cons[0]
        self.name = name
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b490", name))
        os.makedirs(self.out, exist_ok=True)
        self.fh = open(os.path.join(self.out, f"{name}.log"), "w", encoding="utf-8", newline="\n")
        self.last = None
        self.arg0 = 0

    def write(self, line):
        self.fh.write(line + "\n")
        self.fh.flush()

    def u8(self, addr):
        return self.con.read(addr, 1)[0]

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def state(self, tag):
        c = self.con
        self.write(f"f{c.frames} {tag}: mode {self.u8(GAME_STATE + 4)} titlestate {self.u8(TITLE_STATE)} "
                   f"keys {struct.unpack('<H', bytes(c.read(0x027FFFA8, 2)))[0]:#06x}")

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{self.con.frames}_{tag}.png"))
        self.state(f"shot {tag}")

    def watch(self, play):
        con = self.con
        probe = probe_of(self.F)
        forward = probe.hit
        live = {"call": 0, "sp": 0, "ret": None, "seen": {}, "key": None}
        totals = {}
        hist = {}
        entry = con.add_breakpoint(HUB)
        points = {HUB + o: con.add_breakpoint(HUB + o) for o in POINTS}
        for p in points.values():
            con.enable_point(p, False)

        def label(off):
            return struct.unpack("<I", bytes(con.read(HUB + off, 4)))[0] >> 28

        def hit(brk):
            pc = brk.pc & ~1
            if pc == HUB:
                loaded = probe.rec.table.loaded_overlays(con)
                sym = probe.rec.function(pc, loaded)
                if sym is not None and sym.module == "ov017" and not live["ret"]:
                    regs = con.regs()
                    lr = regs["lr"] & ~1
                    live["call"] += 1
                    self.arg0 = regs["r0"]
                    live["sp"] = regs["sp"]
                    key = (self.u8(GAME_STATE + 4), self.u8(TITLE_STATE))
                    if key != live["key"]:
                        live["key"] = key
                        self.write(f"f{con.frames} call {live['call']} enter arg0 {regs['r0']:#x} lr {lr:#x} "
                                   f"mode {key[0]} titlestate {key[1]}")
                    for p in points.values():
                        con.enable_point(p, True)
                    live["ret"] = (lr, con.add_breakpoint(lr))
            elif live["ret"] and pc == live["ret"][0] and con.regs()["sp"] == live["sp"]:
                con.remove_point(live["ret"][1])
                live["ret"] = None
                for p in points.values():
                    con.enable_point(p, False)
            elif pc in points and live["ret"]:
                off = pc - HUB
                cond = label(off)
                regs = con.regs()
                tag = f"{off:#x}" if cond == 0xE else f"{off:#x}{'pass' if passes(cond, regs['cpsr']) else 'fail'}"
                totals[tag] = totals.get(tag, 0) + 1
                h = hist.setdefault(off, {})
                val = (regs["r0"], regs["r1"], regs["r6"], regs["r8"], regs["r9"])
                if val in h or len(h) < HIST:
                    h[val] = h.get(val, 0) + 1
                if totals[tag] == 1 and tag in SHOT:
                    self.shot('first_' + tag[2:])
                if totals[tag] <= LIMIT:
                    self.write(f"f{con.frames} call {live['call']} at +{tag} r0 {regs['r0']:#x} r1 {regs['r1']:#x} "
                               f"r6 {regs['r6']:#x} r8 {regs['r8']:#x} r9 {regs['r9']:#x}")
            forward(brk)

        probe.hit = hit
        try:
            play(self)
        finally:
            probe.hit = forward
            con.remove_point(entry)
            for p in points.values():
                con.remove_point(p)
            if live["ret"]:
                con.remove_point(live["ret"][1])
            self.write(f"f{con.frames} end calls {live['call']}")
            self.write("totals " + " ".join(f"+{k}x{n}" for k, n in sorted(
                totals.items(), key=lambda kv: int(kv[0].replace("pass", "").replace("fail", ""), 16))))
            for off in sorted(hist):
                self.write(f"hist +{off:#x} (r0 r1 r6 r8 r9 x n) " + " ".join(
                    f"{'/'.join(format(x, 'x') for x in v)}x{n}" for v, n in sorted(hist[off].items())))
            self.fh.close()
