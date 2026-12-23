import os
import shutil
import struct
import tempfile

import kitpaths

RESOURCES_SLOT = 0x021D82E4
MENU_SLOT = 0x021D83AC
WINDOW_SLOT = 0x0210781C
GIVE_MENU = "X A A A A 40 Down"
GIVE_SEND = "A 40 A 60 A"
GIVE = GIVE_MENU + " " + GIVE_SEND


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def ptr(v):
    return 0x02000000 <= v < 0x02400000


class Run:
    def __init__(self, F, name):
        self.F = F
        self.host, self.guest = F.cons[0], None
        self.out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b495", name))
        os.makedirs(self.out, exist_ok=True)
        self.log = open(os.path.join(self.out, "run.log"), "w", encoding="utf-8", newline="\n")
        self.last = {}

    def __enter__(self):
        from melonds_mcp.native import Console

        self.work = tempfile.mkdtemp(prefix="dyn_host_")
        self.guest = Console(nickname="NamingGuest")
        save = os.path.join(self.work, "guest.sav")
        shutil.copyfile(os.path.join(kitpaths.PLAY, "states", "guest.sav"), save)
        self.guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        self.guest.load_state(os.path.join(kitpaths.PLAY, "states", "mp_joined.1.mst"))
        self.F.cons.append(self.guest)
        self.orig = self.F.run

        def run(frames):
            result = None
            while frames > 0:
                n = min(10, frames)
                result = self.orig(n)
                frames -= n
                self.watch()
            return result

        self.F.run = run
        return self

    def __exit__(self, *exc):
        self.F.run = self.orig
        if self.guest in self.F.cons:
            self.F.cons.remove(self.guest)
        self.guest.close()
        self.log.close()
        shutil.rmtree(self.work, ignore_errors=True)

    def note(self, text):
        self.log.write(f"f{self.host.frames} {text}\n")
        self.log.flush()

    def node(self):
        res = u32(self.host, RESOURCES_SLOT)
        if not ptr(res):
            return 0
        return u32(self.host, res + 0x3B9C)

    def watch(self):
        rows = {}
        node = self.node()
        if ptr(node):
            rows["node"] = (node, bytes(self.host.read(node, 0x50)).hex())
        win = u32(self.host, WINDOW_SLOT)
        if ptr(win):
            rows["window"] = (win, struct.unpack("<iii", bytes(self.host.read(win + 0x998, 12))))
        menu = u32(self.guest, MENU_SLOT)
        if ptr(menu):
            rows["sender"] = (menu, bytes(self.guest.read(menu + 0x1C78, 4)).hex())
        gwin = u32(self.guest, WINDOW_SLOT)
        if ptr(gwin):
            rows["senderwindow"] = (gwin, struct.unpack("<iii", bytes(self.guest.read(gwin + 0x998, 12))))
        for tag, value in rows.items():
            if self.last.get(tag) != value:
                self.last[tag] = value
                self.note(f"{tag} {value}")

    def state(self):
        node = self.node()
        if not ptr(node):
            return -1
        return u32(self.host, node + 0x24)

    def shot(self, who, tag):
        from PIL import Image

        con = self.host if who == 0 else self.guest
        px = bytes(con.screen())
        name = f"f{self.host.frames:05d}_c{who}_{tag}.png"
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(self.out, name))
        self.note(f"shot {name}")

    def press(self, who, key, wait=3, tag=None):
        self.F.hold(who, [key], 10)
        self.note(f"press c{who} {key}")
        self.F.run(wait * 10)
        if tag:
            self.shot(0, tag)
            self.shot(1, tag)

    def keys(self, who, text, wait=3):
        for item in text.split():
            if item.isdigit():
                self.F.run(int(item))
            else:
                self.press(who, item, wait)

    def wait_state(self, state, limit=80):
        for _ in range(limit):
            if self.state() == state:
                return True
            self.F.run(10)
        return False

    def wait_question(self, limit=80):
        for _ in range(limit):
            win = u32(self.host, WINDOW_SLOT)
            if self.state() == 3 and ptr(win) and u32(self.host, win + 0x9A0) == 6:
                return True
            self.F.run(10)
        return False

    def answer(self, down, tries=6):
        for _ in range(2):
            self.F.run(10)
        if down:
            self.press(0, "Down", 2, "down")
        for _ in range(tries):
            self.press(0, "A", 2)
            if self.state() != 3:
                return True
        return False

    def withdraw(self, limit=40, tries=6):
        self.press(1, "B", 3, "ask")
        for _ in range(limit):
            gwin = u32(self.guest, WINDOW_SLOT)
            if ptr(gwin) and u32(self.guest, gwin + 0x9A0) == 3:
                break
            self.F.run(10)
        self.F.run(20)
        for _ in range(tries):
            self.press(1, "A", 2)
            if self.state() in (6, 7):
                return True
        return False

    def finish(self, key="A", limit=60):
        for _ in range(limit):
            node = self.node()
            if ptr(node) and bytes(self.host.read(node + 1, 1))[0] == 1:
                return True
            win = u32(self.host, WINDOW_SLOT)
            if self.state() >= 5 and ptr(win) and u32(self.host, win + 0x998) == 1 and u32(self.host, win + 0x9A0) != 5:
                self.press(0, key, 2)
            else:
                self.F.run(10)
        return False
