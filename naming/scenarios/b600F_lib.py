import os
import shutil
import struct
import tempfile

import kitpaths

RESOURCES = 0x022A6C28
PLAY = kitpaths.PLAY
WATCHED = ("ov003:021638e4", "ov003:0216512c", "ov001:02155d54", "ov001:02155dd0", "ov001:02156108")


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def task(con, slot):
    node = u32(con, RESOURCES + slot)
    return node if ram(node) else 0


class Log:
    def __init__(self, F, tag):
        self.F, self.con = F, F.cons[0]
        self.dir = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "F", tag))
        os.makedirs(self.dir, exist_ok=True)
        self.fh = open(os.path.join(self.dir, "run.log"), "w", encoding="utf-8", newline="\n")
        self.last = None
        run = type(F).run
        cells = dict(zip(run.__code__.co_freevars, run.__closure__))
        self.rec = cells["rec"].cell_contents

    def counts(self):
        return {key: self.rec.calls.get(key, 0) for key in WATCHED}

    def event(self):
        node = task(self.con, 0x3734)
        if not node:
            return None
        raw = bytes(self.con.read(node, 0xD0))
        return {"queued": raw[2], "id": struct.unpack_from("<H", raw, 8)[0], "state": struct.unpack_from("<H", raw, 0xA)[0],
                "cc": raw[0xCC], "cd": raw[0xCD], "ce": raw[0xCE], "cf": raw[0xCF]}

    def menu(self):
        node = task(self.con, 0x3B00)
        if not node:
            return None
        menu = u32(self.con, node + 0x24)
        if not self.con.read(node + 2, 1)[0] or not ram(menu):
            return None
        raw = bytes(self.con.read(menu + 0x464, 0x50))
        return {"flags": hex(struct.unpack_from("<I", raw, 0)[0]), "message": struct.unpack_from("<h", raw, 0x20)[0],
                "next": struct.unpack_from("<h", raw, 0x22)[0], "49e": raw[0x3A], "state": hex(raw[0x3F]), "step": raw[0x40],
                "messageStep": raw[0x41], "4a7": raw[0x43], "4b0": struct.unpack_from("<i", raw, 0x4C)[0]}

    def check(self):
        lost = self.con.read(RESOURCES + 0x42E2, 1)[0]
        now = f"event {self.event()} menu {self.menu()} hostLost {lost} calls {self.counts()}"
        if now != self.last:
            self.fh.write(f"f{self.con.frames} {now}\n")
            self.fh.flush()
            self.last = now

    def step(self, frames, every=2):
        for _ in range(frames // every):
            self.F.run(every)
            self.check()

    def press(self, key, wait):
        self.con.set_keys([key])
        self.step(4)
        self.con.set_keys([])
        self.step(wait)

    def shot(self, tag):
        from PIL import Image
        px = bytes(self.con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(self.dir, f"f{self.con.frames:05d}_{tag}.png"))


class Partner:
    def __init__(self, F, save, state):
        from melonds_mcp.native import Console, run_group

        self.work = tempfile.mkdtemp(prefix="dyn_other_")
        self.con = Console(nickname="NamingOther")
        path = os.path.join(self.work, "other.sav")
        shutil.copyfile(os.path.join(PLAY, "states", save), path)
        self.con.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=path)
        self.con.load_state(os.path.join(PLAY, "states", state))
        run_group([self.con], 1000000, 0)

    def stop(self):
        from melonds_mcp.native import wait_group

        self.con.interrupt()
        wait_group([self.con], 30000)

    def settle(self, log):
        self.con.stop_after(2)
        for _ in range(300):
            if self.con.state != 1:
                break
            log.step(2)

    def close(self):
        self.stop()
        self.con.close()
        shutil.rmtree(self.work, ignore_errors=True)
