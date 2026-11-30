import os
import shutil
import struct
import tempfile

import kitpaths

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
PLAY = kitpaths.PLAY
OUT = os.path.join(kitpaths.SP, "names", "b13", "R4", "mprecords")
GAME_STATE = 0x020F33D8
RECORDS = GAME_STATE + 0x7200
SLOTS = GAME_STATE + 0x74C0
PLAYER_ID = GAME_STATE + 0x74FE


def fresh(base):
    path, n = base, 1
    while os.path.exists(path):
        n += 1
        path = f"{base}.r{n}"
    return path


def records(con):
    raw = con.read(RECORDS, 16 * 0x2C)
    rows = []
    for i in range(16):
        r = raw[i * 0x2C:(i + 1) * 0x2C]
        bits = struct.unpack_from("<H", r, 0x12)[0]
        if bits & 0x4000:
            rows.append(f"[{i}] id {r[:6].hex()} name {r[6:0x11].hex()} min {r[0x11]} hrs {bits & 0x3FFF} "
                        f"summary {r[0x14:0x2C].hex()}")
    slots = con.read(SLOTS, 3 * 0xA)
    cells = []
    for j in range(3):
        s = slots[j * 0xA:(j + 1) * 0xA]
        cells.append(f"{s[:6].hex()} sender {struct.unpack('b', s[6:7])[0]} busy {s[7]} at {s[8]} "
                     f"record {struct.unpack('b', s[9:10])[0]}")
    return "slots " + " | ".join(cells) + " || " + " ; ".join(rows)


class Watch:
    def __init__(self, field, log):
        self.field, self.log, self.last = field, log, {}

    def note(self):
        for i, c in enumerate(self.field.cons):
            now = records(c)
            if self.last.get(i) != now:
                self.log.write(f"f{self.field.cons[0].frames} c{i} {now}\n")
                self.last[i] = now
        self.log.flush()

    def run(self, frames, every=10):
        while frames > 0:
            n = min(every, frames)
            self.field.run(n)
            frames -= n
            self.note()


def shot(F, out, name):
    from PIL import Image

    for i, c in enumerate(F.cons):
        px = bytes(c.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{F.cons[0].frames}_{name}_c{i}.png"))


def play(F):
    from melonds_mcp.native import Console

    out = fresh(OUT)
    os.makedirs(out)
    work = tempfile.mkdtemp(prefix="dyn_guest_")
    guest = Console(nickname="NamingGuest")
    try:
        save = os.path.join(work, "guest.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "guest.sav"), save)
        guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        guest.load_state(os.path.join(PLAY, "states", "mp_joined.1.mst"))
        F.cons.append(guest)
        with open(os.path.join(out, "records.log"), "w", encoding="utf-8", newline="\n") as log:
            for i, c in enumerate(F.cons):
                log.write(f"c{i} player id {c.read(PLAYER_ID, 6).hex()}\n")
            W = Watch(F, log)
            W.note()
            W.run(30)
            hx, hz = F.pos(0)
            F.move_to(1, tz=hz + 1.1)
            F.move_to(1, tx=hx, tol=0.2)
            F.move_to(1, tz=hz + 1.0, tol=0.2)
            W.note()
            shot(F, out, "near")
            F.hold(1, ["Up"], 2)
            W.run(4)
            F.hold(1, ["A"], 3)
            for n in range(6):
                W.run(60)
                shot(F, out, f"talk{n}")
            for n in range(4):
                F.hold(1, ["A"], 3)
                W.run(90)
                shot(F, out, f"next{n}")
    finally:
        if guest in F.cons:
            F.cons.remove(guest)
        guest.close()
        shutil.rmtree(work, ignore_errors=True)
