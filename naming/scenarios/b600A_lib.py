import os
import shutil
import struct
import tempfile

import kitpaths

PLAY = kitpaths.PLAY
WIRELESS = 0x020FEFEC
NOTICES = 0x02109030
RESOURCES = 0x021D82E4
GAME_STATE = 0x020F33D8
ZONE = 0x020FB3F0
RECEIVE = 0x021D15B0
WAIT = 0x021B11D8
VOTE = 0x02192654
REMOVE = 0x021905B8


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0] if ram(addr) else 0


def u8(con, addr):
    return bytes(con.read(addr, 1))[0] if ram(addr) else None


def bits(raw):
    low, high = raw[2], raw[3]
    return (f"2_0 {low & 1} 2_1 {low >> 1 & 15:04b} 3_3 {high >> 3 & 1} 3_4 {high >> 4 & 1} "
            f"3_5 {high >> 5 & 1} 3_6 {high >> 6 & 1} 3_7 {high >> 7}")


def slots(con):
    raw = bytes(con.read(GAME_STATE + 0x74C0, 30))
    return " | ".join(f"sender {struct.unpack('b', s[6:7])[0]} +7 {s[7]} offset {s[8]} record {struct.unpack('b', s[9:10])[0]}"
                      for s in (raw[i:i + 10] for i in (0, 10, 20)))


def fields(con):
    out = {"own": bits(bytes(con.read(WIRELESS + 0x7C0, 4))),
           "zone": hex(struct.unpack("<H", bytes(con.read(ZONE, 2)))[0]),
           "noticeQueue 3c9_0": u8(con, NOTICES + 0x3C9) & 1,
           "slots": slots(con)}
    owners = bytes(con.read(WIRELESS + 0x1038, 16))
    for player in range(4):
        console = owners.find(bytes([player]))
        out[f"record of player {player}"] = (
            bits(bytes(con.read(WIRELESS + 0xBC0 + console * 0x74, 4))) if console >= 0 else "none")
    res = u32(con, RESOURCES)
    if not ram(res):
        return out
    for tag, offset in (("zoneLoadTask", 0x370C), ("battleManager", 0x3718), ("battleTransitionTask", 0x3B5C)):
        node = u32(con, res + offset)
        out[tag] = f"+2 {u8(con, node + 2)} +3 {u8(con, node + 3)}"
    out["loadTasks +2"] = "".join(str(u8(con, res + 0x373C + i * 0x48 + 2)) for i in range(12))
    out["4488"] = f"{u8(con, res + 0x4488)} 4489 {u8(con, res + 0x4489)}"
    scene = u32(con, u32(con, res + 0x3718) + 0x6AC)
    out["scene ea8"] = u32(con, scene + 0xEA8) if ram(scene) else "none"
    held = []
    for i in range(0x70, 0xA0):
        monster = u32(con, GAME_STATE + 8 + 4 * i)
        if ram(monster):
            owner, votes = bytes(con.read(monster + 0x17D, 2))
            if owner & 8 or votes:
                held.append(f"[{i:#x}] 17d {owner:#x} 17e {votes:#x}")
    out["monsters"] = ", ".join(held)
    return out


def probe_of(F):
    for cell in type(F).run.__closure__ or ():
        if type(cell.cell_contents).__name__ == "Probe":
            return cell.cell_contents
    return None


class Log:
    def __init__(self, F, tag):
        self.F, self.con = F, F.cons[0]
        self.dir = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "A", tag))
        os.makedirs(self.dir, exist_ok=True)
        self.fh = open(os.path.join(self.dir, "run.log"), "w", encoding="utf-8", newline="\n")
        self.last = {}
        self.cons = [self.con]
        self.plain = F.run
        self.probe = probe_of(F)
        if self.probe:
            self.forward = self.probe.hit
            self.points = {self.con.add_breakpoint(a): a for a in (RECEIVE, WAIT, VOTE, REMOVE)}
            self.probe.hit = self.hit
        F.run = self.run

    def write(self, line):
        self.fh.write(f"f{self.con.frames} {line}\n")
        self.fh.flush()

    def hit(self, brk):
        pc = brk.pc & ~1
        if pc in self.points.values():
            regs = self.con.regs()
            if regs["lr"] >> 16 in range(0x0218, 0x021E):
                if pc == RECEIVE:
                    raw = bytes(self.con.read(regs["r1"], 0x14))
                    self.write(f"c0 enter 021d15b0 sender {regs['r0']} stored {raw[0x13] >> 7} section {raw[0x13] & 3} "
                               f"last {raw[0x13] >> 6 & 1}: {slots(self.con)}")
                elif pc == WAIT:
                    self.write(f"c0 enter 021b11d8: {slots(self.con)}")
                else:
                    self.write(f"c0 enter {pc:08x} r0 {regs['r0']:#x} r1 {regs['r1']:#x} r2 {regs['r2']:#x} lr {regs['lr']:#x}")
        self.forward(brk)

    def poll(self):
        for i, con in enumerate(self.cons):
            for tag, now in fields(con).items():
                if now != self.last.get((i, tag)):
                    self.write(f"c{i} {tag}: {now}")
                    self.last[(i, tag)] = now

    def run(self, frames):
        result = None
        while frames > 0:
            result = self.plain(1)
            frames -= 1
            self.poll()
        return result

    def shot(self, tag):
        from PIL import Image
        for i, con in enumerate(self.cons):
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(self.dir, f"f{self.con.frames:05d}_c{i}_{tag}.png"))

    def close(self):
        self.F.run = self.plain
        if self.probe:
            self.probe.hit = self.forward
            for point in self.points:
                self.con.remove_point(point)
        self.fh.close()


class Partner:
    def __init__(self, log, save, state):
        from melonds_mcp.native import Console

        self.log = log
        self.work = tempfile.mkdtemp(prefix="dyn_other_")
        self.con = Console(nickname="NamingOther")
        path = os.path.join(self.work, "other.sav")
        shutil.copyfile(os.path.join(PLAY, "states", save), path)
        self.con.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=path)
        self.con.load_state(os.path.join(PLAY, "states", state))
        log.cons.append(self.con)
        self.con.start()

    def stop(self):
        from melonds_mcp.native import wait_group

        self.con.interrupt()
        wait_group([self.con], 30000)

    def reset(self):
        self.con.stop_after(0)
        while self.con.wait(20)[0]:
            self.log.F.run(1)
        self.con.reset()
        self.con.start()

    def pos(self):
        x, _, z = struct.unpack("<3i", self.con.read(0x0210A134, 12))
        return x / 4096, z / 4096

    def hold(self, keys, frames):
        self.con.set_keys(keys)
        self.log.F.run(frames)
        self.con.set_keys([])

    def move_to(self, tx, tz, tol=0.35, steps=200):
        for _ in range(steps):
            x, z = self.pos()
            keys = (["Right" if x < tx else "Left"] if abs(x - tx) > tol else [])
            keys += (["Down" if z < tz else "Up"] if abs(z - tz) > tol else [])
            if not keys:
                break
            self.hold(keys, 3)

    def close(self):
        self.stop()
        self.con.close()
        shutil.rmtree(self.work, ignore_errors=True)
