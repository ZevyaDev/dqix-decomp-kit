import json
import os
import re
import shutil
import struct
import sys
import tempfile
import time

import kitpaths

START = {"save": "states/host.sav", "state": "states/found_world.0.mst"}
PLAY = kitpaths.PLAY
WIRELESS = 0x020FEFEC
GAME_STATE = 0x020F33D8
HUB = "func_ov017_021b0bc0"
HUB_ADDR = 0x021B0BC0
HUB_SIZE = 0x420
HUB_DIS = os.path.join(kitpaths.SP, "names", "b534", "hub.dis")
TRACE = os.path.join(kitpaths.SP, "names", "b534", "trace")
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b534", "join_guest"))


def step(F, frames):
    from melonds_mcp.native import MelonError, wait_group

    try:
        F.run(frames)
    except MelonError as e:
        if "is running" not in str(e):
            raise
        wait_group(F.cons, 120000)


def note(F, log, tag):
    for n, c in enumerate(F.cons):
        state = struct.unpack("<i", c.read(WIRELESS, 4))[0]
        masks = c.read(WIRELESS + 0x100C, 2)
        log.write(f"t{time.time() % 10000:.0f} f{c.frames} {tag} con{n}: wireless {state} joined {masks[0]:#04x} count {masks[1]}\n")
    log.flush()


def shot(F, log, tag):
    from PIL import Image
    for n, c in enumerate(F.cons):
        px = bytes(c.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{c.frames:05d}_con{n}_{tag}.png"))
    note(F, log, tag)


def gs_party():
    return GAME_STATE + 0x2A04


def load_words():
    words, calls = {}, set()
    for line in open(HUB_DIS):
        m = re.match(r"\s+([0-9a-f]+):\s+([0-9a-f]{8})\s+(\S+)", line)
        if m:
            words[int(m[1], 16)] = int(m[2], 16)
            if m[3] == "bl":
                calls.add(int(m[1], 16))
    return words, calls


class Tracer:
    def __init__(self, con, name):
        self.con, self.name = con, name
        self.words, self.calls = load_words()
        self.counts, self.pred = {}, {}
        con.trace(1 << 16, 9, HUB_ADDR, HUB_ADDR + HUB_SIZE)

    def drain(self):
        for cyc, cpu, pc, instr, cpsr in self.con.take_trace():
            off = pc - HUB_ADDR
            if 0 <= off < HUB_SIZE and (instr == self.words.get(off) or (off in self.calls and (instr >> 24) == 0xEB)):
                self.counts[off] = self.counts.get(off, 0) + 1
                cond = instr >> 28
                if cond != 14:
                    n, z, c, v = (cpsr >> 31) & 1, (cpsr >> 30) & 1, (cpsr >> 29) & 1, (cpsr >> 28) & 1
                    ok = [z, not z, c, not c, n, not n, v, not v, c and not z, (not c) or z, n == v, n != v,
                          (not z) and n == v, z or n != v][cond]
                    key = (off, bool(ok))
                    self.pred[key] = self.pred.get(key, 0) + 1

    def save(self):
        os.makedirs(TRACE, exist_ok=True)
        data = {"scenario": "b534_join_guest", "console": self.name,
                "offsets": {f"{k:#x}": v for k, v in sorted(self.counts.items())},
                "pred": {f"{k[0]:#x}:{'exec' if k[1] else 'skip'}": v for k, v in sorted(self.pred.items())}}
        with open(os.path.join(TRACE, f"{self.name}.json"), "w") as fh:
            json.dump(data, fh, indent=0)
        out = os.path.join(kitpaths.SP, "names", "dyn", "probe", f"b534_tr_{self.name}")
        os.makedirs(out, exist_ok=True)
        sites = {f"{HUB}+{k}": v for k, v in data["offsets"].items() if int(k, 16) in self.calls}
        with open(os.path.join(out, "hub_sites.json"), "w") as fh:
            json.dump({"scenario": f"b534_tr_{self.name}", "function": "hub_trace", "sites": sites}, fh)


def make_probe(dyn, con, name):
    from melonds_mcp.symbols import SymbolTable

    table = SymbolTable()
    table.load(os.path.join(kitpaths.REPO, "config", "usa", "arm9", "config.yaml"))
    rec = dyn.Recorder(con, dyn.Graph("usa"), table)

    class GuestProbe(dyn.Probe):
        def row(self, regs, chain):
            r = super().row(regs, chain)
            task = regs["r0"]
            raw = bytes(self.con.read(task, 0x2a0))
            r["lr"] = f"{regs['lr']:08x}"
            r["task"] = raw.hex()
            pointer = struct.unpack_from("<I", raw, 4)[0]
            r["task_4_target"] = bytes(self.con.read(pointer, 4)).hex() if 0x02000000 <= pointer < 0x02400000 else None
            snap = struct.unpack_from("<I", raw, 0x288)[0]
            r["snapshot"] = bytes(self.con.read(snap, 0x2e0)).hex() if 0x02000000 <= snap < 0x02400000 else None
            r["before"] = self.world()
            return r

        def world(self):
            gs = GAME_STATE
            return {"field_item_spots": bytes(self.con.read(gs + 0x5cda, 2 + 0x190)).hex(),
                    "block_5e6c": bytes(self.con.read(gs + 0x5e6c, 0x110)).hex(),
                    "records_74de": bytes(self.con.read(gs + 0x74de, 0x20)).hex(),
                    "int_71f8": bytes(self.con.read(gs + 0x71f8, 4)).hex(),
                    "bag": self.bag()}

        def bag(self):
            head = bytes(self.con.read(gs_party(), 12))
            ids, counts, n = struct.unpack("<IIh", head[:10])
            n = max(0, min(n, 0x400))
            return {"head": head.hex(), "ids": bytes(self.con.read(ids, 2 * n)).hex(),
                    "counts": bytes(self.con.read(counts, n)).hex()}

        def returned(self, pc, regs):
            pending = self.returns.get(pc, [])
            for sp, row, sym in pending:
                if sp == regs["sp"]:
                    row["after"] = self.world()
                    row["task_after"] = bytes(self.con.read(row["args"][0], 0x2a0)).hex()
            super().returned(pc, regs)

    return GuestProbe(con, rec, [HUB], dyn.HITS, name)


def play(F):
    from melonds_mcp.native import Console

    dyn = sys.modules["__main__"]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "join_guest.log"), "w", encoding="utf-8", newline="\n")
    work = tempfile.mkdtemp(prefix="b534_guest_")
    guest = Console(nickname="NamingGuest")
    try:
        save = os.path.join(work, "guest.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "guest.sav"), save)
        guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        guest.load_state(os.path.join(PLAY, "states", "found_world.1.mst"))
        probes = [(F.cons[0], make_probe(dyn, F.cons[0], "b534_join_guest_con0")), (guest, make_probe(dyn, guest, "b534_join_guest_con1"))]
        tracers = [Tracer(F.cons[0], "join_host"), Tracer(guest, "join_guest")]
        F.cons.append(guest)

        def tick():
            for con, probe in probes:
                while brk := con.take_break():
                    probe.hit(brk)
                probe.tick()
            for t in tracers:
                t.drain()

        step(F, 60)
        shot(F, log, "start")
        for press in range(8):
            guest.set_keys(["A"])
            step(F, 4)
            guest.set_keys([])
            for _ in range(10):
                step(F, 10)
                tick()
                note(F, log, f"a{press}")
            shot(F, log, f"a{press}")
            if F.cons[0].read(WIRELESS + 0x100C, 1)[0] & 2:
                break
        for i in range(130):
            step(F, 10)
            tick()
            note(F, log, f"w{i}")
            if i % 20 == 19:
                shot(F, log, f"w{i}")
        shot(F, log, "end")
        for con, probe in probes:
            probe.save()
        for t in tracers:
            t.save()
    finally:
        log.close()
        if guest in F.cons:
            F.cons.remove(guest)
        guest.close()
        shutil.rmtree(work, ignore_errors=True)
