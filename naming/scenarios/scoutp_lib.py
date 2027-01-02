import os
import shutil
import struct
import tempfile
import threading
import time

import kitpaths

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
POSITION = 0x0210A134
BATTLE = 0x02114E04
LIMIT = 300
CHUNK = 60


class Pair:
    def __init__(self, F, shots="scoutp"):
        from melonds_mcp.native import Console

        self.F, self.work = F, tempfile.mkdtemp(prefix="dyn_guest_")
        guest = Console(nickname="NamingGuest")
        save = os.path.join(self.work, "guest.sav")
        shutil.copyfile(os.path.join(kitpaths.PLAY, "states", "guest.sav"), save)
        guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        guest.load_state(os.path.join(kitpaths.PLAY, "states", "mp_joined.1.mst"))
        F.cons.append(guest)
        self.cons = F.cons
        self.hook = getattr(F, "hook", lambda: None)
        self.since = 0
        self.thread, self.stop = None, False
        self.out = os.path.join(kitpaths.SP, "names", "scoutp", shots)
        os.makedirs(self.out, exist_ok=True)

    def run(self):
        from melonds_mcp.native import run_group

        while not self.stop:
            run_group(self.cons, CHUNK, LIMIT * 1000)

    def go(self):
        if self.thread is None:
            self.stop = False
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()

    def halt(self):
        if self.thread is not None:
            self.stop = True
            self.thread.join()
            self.thread = None

    def checkpoint(self):
        self.halt()
        self.hook()
        self.since = self.cons[0].frames

    def wait(self, frames):
        self.go()
        goal = self.cons[0].frames + frames
        while self.cons[0].frames < goal and self.thread.is_alive():
            time.sleep(0.01)
        if self.cons[0].frames - self.since > 240:
            self.checkpoint()

    def exact(self, keys, frames):
        from melonds_mcp.native import run_group

        self.halt()
        for c, k in zip(self.cons, keys):
            c.set_keys(k)
        run_group(self.cons, frames, LIMIT * 1000)
        for c in self.cons:
            c.set_keys([])
        if self.cons[0].frames - self.since > 240:
            self.checkpoint()

    def hold(self, i, keys, frames):
        self.cons[i].set_keys(keys)
        self.wait(frames)
        self.cons[i].set_keys([])

    def both(self, keys, frames):
        self.exact([keys or []] * len(self.cons), frames)

    def press(self, i, key, wait=20):
        self.hold(i, key.split("+"), 5)
        self.wait(wait)

    def seq(self, i, keys, wait=24):
        for key in keys.split():
            self.press(i, key, wait)

    def read(self, i, addr, size):
        self.halt()
        return bytes(self.cons[i].read(addr, size))

    def pos(self, i):
        x, _, z = struct.unpack("<3i", self.read(i, POSITION, 12))
        return x / 4096, z / 4096

    def move(self, i, tx=None, tz=None, tol=0.4, steps=60):
        last, stuck = None, 0
        for _ in range(steps):
            x, z = self.pos(i)
            keys = []
            if tx is not None and abs(x - tx) > tol:
                keys.append("Right" if x < tx else "Left")
            if tz is not None and abs(z - tz) > tol:
                keys.append("Down" if z < tz else "Up")
            stuck = stuck + 1 if last and abs(x - last[0]) + abs(z - last[1]) < 0.05 else 0
            if not keys or stuck >= 3:
                break
            last = (x, z)
            far = max(abs(x - tx) if tx is not None else 0, abs(z - tz) if tz is not None else 0)
            self.exact([keys if j == i else [] for j in range(len(self.cons))], max(3, min(24, int(far * 7))))
        return self.pos(i)

    def touch(self, i, x, y, wait=20):
        self.cons[i].touch(x, y)
        self.wait(6)
        self.cons[i].touch()
        self.wait(wait)

    def shot(self, tag="s"):
        from PIL import Image

        self.halt()
        im = Image.new("RGB", (520, 384), (255, 0, 0))
        for i, c in enumerate(self.cons):
            im.paste(Image.frombuffer("RGBA", (256, 384), bytes(c.screen()), "raw", "BGRA", 0, 1).convert("RGB"),
                     (i * 264, 0))
        im.save(os.path.join(self.out, f"f{self.cons[0].frames}_{tag}.png"))
        im.save(os.path.join(self.out, "last.png"))

    def close(self):
        self.checkpoint()
        guest = self.cons[1]
        self.cons.remove(guest)
        guest.close()
        shutil.rmtree(self.work, ignore_errors=True)


def play(F):
    pair = Pair(F)
    try:
        pair.wait(120)
    finally:
        pair.close()


FIELD_ROUTE = [
    (["Down"], 30), (["Left"], 45), (["Down"], 80), (["Left"], 40), (["Down"], 60), (None, 150),
    (["Down"], 16), (["Right"], 94), (["Down"], 150), (None, 150),
    (["Down"], 180), (["Left"], 180), (["Down", "Left"], 30),
]


def to_field(pair):
    pair.wait(30)
    pair.move(1, *pair.pos(0))
    for keys, frames in FIELD_ROUTE:
        pair.both(keys, frames)
    pair.wait(60)


def fighting(pair):
    return [pair.read(i, BATTLE, 1)[0] == 3 for i in (0, 1)]


def whistle_battle(pair, tries=3):
    for attempt in range(tries):
        if not any(fighting(pair)):
            pair.press(0, "X", 30)
            pair.press(0, "Right", 16)
            pair.press(0, "A", 40)
            pair.press(0, "A", 50)
            pair.seq(0, "Down Down Down", 16)
            pair.press(0, "A", 40)
        pair.wait(420)
        if all(fighting(pair)):
            pair.shot("met")
            return
        pair.shot(f"try{attempt}")
        if fighting(pair)[0]:
            pair.move(1, *pair.pos(0))
            pair.seq(1, "A A", 60)
            if all(fighting(pair)):
                return
        elif not any(fighting(pair)):
            pair.seq(0, "B B B", 20)
    raise RuntimeError(f"scoutp: no battle with both players after {tries} whistles: {fighting(pair)}")


def finish(pair, tries=40):
    for _ in range(tries):
        if not any(fighting(pair)):
            pair.wait(200)
            pair.shot("after")
            return
        pair.press(0, "A", 60)
        pair.press(1, "A", 60)
        pair.wait(120)
    raise RuntimeError(f"scoutp: battle still running after {tries} rounds of A: {fighting(pair)}")
