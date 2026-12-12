import os
import struct

import kitpaths

HUB = 0x0218B5C4
GAME_STATE = 0x020F33D8
TITLE_STATE = GAME_STATE + 0x7F6C
BLOCKS = (0x0, 0x180, 0x1a8, 0x1bc, 0x1d8, 0x208, 0x20c, 0x21c, 0x2c0, 0x2d4, 0x2f0, 0x31c, 0x334, 0x350, 0x398, 0x3a0,
          0x3b4, 0x3c8, 0x3d0, 0x3d4, 0x3ec, 0x400, 0x408, 0x418, 0x41c, 0x448, 0x458, 0x460, 0x48c, 0x498, 0x4e0,
          0x264, 0x4f4, 0x540, 0x548, 0x554, 0x58c, 0x594, 0x5a0, 0x5d4, 0x5e0, 0x614)
BRANCHES = (0x1a4, 0x1d4, 0x218, 0x2bc, 0x318, 0x34c, 0x39c, 0x3b0, 0x3c4, 0x3cc, 0x404, 0x444, 0x45c, 0x488, 0x494,
            0x4f0, 0x544, 0x550, 0x590, 0x59c, 0x5dc)
PREDICATED = (0x32c, 0x344, 0x348, 0x440, 0x454, 0x4e8, 0x4ec)
POINTS = tuple(sorted(set(BLOCKS) | set(BRANCHES) | set(PREDICATED)))
LIMIT = 4
MAIN = 0x02000C9C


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
        self.exits = 0
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b489", name))
        os.makedirs(self.out, exist_ok=True)
        self.fh = open(os.path.join(self.out, f"{name}.log"), "w", encoding="utf-8", newline="\n")

    def write(self, line):
        self.fh.write(line + "\n")
        self.fh.flush()

    def u8(self, addr):
        return self.con.read(addr, 1)[0]

    def u32(self, addr):
        return struct.unpack("<I", bytes(self.con.read(addr, 4)))[0]

    def state(self, tag):
        c = self.con
        self.write(f"f{c.frames} {tag}: mode {self.u8(GAME_STATE + 4)} requested {self.u8(GAME_STATE + 0x63D6)} "
                   f"titlestate {self.u8(TITLE_STATE)} keys {struct.unpack('<H', bytes(c.read(0x027FFFA8, 2)))[0]:#06x}")

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.out, f"f{self.con.frames}_{tag}.png"))
        self.state(f"shot {tag}")

    def press(self, keys, hold, wait, tag=None):
        self.F.hold(0, keys, hold)
        self.state("+".join(keys) or "none")
        self.F.run(wait)
        if tag:
            self.shot(tag)

    def skip(self, tag, limit=3000):
        start = self.exits
        self.con.set_keys(["B"])
        self.state("B held")
        for _ in range(limit):
            self.F.run(1)
            if self.exits > start:
                break
        self.con.set_keys([])
        self.state("B released after hub exit")
        self.F.run(300)
        self.shot(tag)

    def watch(self, play):
        con = self.con
        probe = probe_of(self.F)
        forward = probe.hit
        live = {"call": 0, "sp": 0, "ret": None, "seen": {}, "arg0": 0}
        totals = {}
        entry = con.add_breakpoint(HUB)
        points = {HUB + o: con.add_breakpoint(HUB + o) for o in POINTS}
        for p in points.values():
            con.enable_point(p, False)

        def label(off):
            word = struct.unpack("<I", bytes(con.read(HUB + off, 4)))[0]
            return word >> 28

        def hit(brk):
            pc = brk.pc & ~1
            if pc == HUB:
                loaded = probe.rec.table.loaded_overlays(con)
                sym = probe.rec.function(pc, loaded)
                if sym is not None and sym.module == "ov016" and not live["ret"]:
                    regs = con.regs()
                    lr = regs["lr"] & ~1
                    live["call"] += 1
                    live.update(sp=regs["sp"], seen={}, arg0=regs["r0"])
                    self.write(f"f{con.frames} call {live['call']} enter arg0 {regs['r0']:#x} lr {lr:#x} "
                               f"scene +0x94 {self.u32(regs['r0'] + 0x94)} "
                               f"requested {self.u8(GAME_STATE + 0x63D6)} titlestate {self.u8(TITLE_STATE)}")
                    for p in points.values():
                        con.enable_point(p, True)
                    live["ret"] = (lr, con.add_breakpoint(lr))
            elif live["ret"] and pc == live["ret"][0] and con.regs()["sp"] == live["sp"]:
                con.remove_point(live["ret"][1])
                live["ret"] = None
                self.exits += 1
                for p in points.values():
                    con.enable_point(p, False)
                self.write(f"f{con.frames} call {live['call']} exit scene +0x94 {self.u32(live['arg0'] + 0x94)}")
                self.write("  taken " + " ".join(f"+{k}x{n}" for k, n in sorted(
                    live["seen"].items(), key=lambda kv: int(kv[0].replace("pass", "").replace("fail", ""), 16))))
            elif pc in points and live["ret"]:
                off = pc - HUB
                cond = label(off)
                regs = con.regs()
                tag = f"{off:#x}" if cond == 0xE else f"{off:#x}{'pass' if passes(cond, regs['cpsr']) else 'fail'}"
                live["seen"][tag] = live["seen"].get(tag, 0) + 1
                totals[tag] = totals.get(tag, 0) + 1
                if off in (0x180, 0x264):
                    base = regs["sl"] if "sl" in regs else regs.get("r10", 0)
                    self.write(f"f{con.frames} call {live['call']} at +{tag} menu+0x70 {self.u8(base + 0x14 + 0x70)} menu+0x72 {self.u8(base + 0x14 + 0x72)}")
                if live["seen"][tag] <= LIMIT:
                    self.write(f"f{con.frames} call {live['call']} at +{tag} r0 {regs['r0']:#x} r1 {regs['r1']:#x} "
                               f"r2 {regs['r2']:#x} r3 {regs['r3']:#x} r9 {regs['r9']:#x} r10 {regs['sl'] if 'sl' in regs else regs.get('r10', 0):#x}")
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
            self.fh.close()
