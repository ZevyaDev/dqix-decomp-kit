import importlib.util
import os
import shutil
import struct
import tempfile

import kitpaths

_spec = importlib.util.spec_from_file_location("b486_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b486_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
KHEG = 0


def play(F):
    from PIL import Image
    from melonds_mcp.native import Console

    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "C", "hostheal"))
    os.makedirs(out, exist_ok=True)
    fh = open(os.path.join(out, "hostheal.log"), "w", encoding="utf-8")
    work = tempfile.mkdtemp(prefix="dyn_guest_")
    host, guest = F.cons[0], Console(nickname="NamingGuest")

    def kheg():
        return bytes(host.read(L.record(host, KHEG), 6))

    def note(tag):
        values = []
        for name, con in (("host", host), ("guest", guest)):
            r = L.record(con, KHEG)
            values.append(f"{name} Kheg status {L._u32(con, r):#x} HP {struct.unpack('<H', bytes(con.read(r + 4, 2)))[0]}")
        fh.write(f"f{host.frames} {tag}: {' | '.join(values)}\n")
        fh.flush()

    def shot(tag):
        for name, con in (("host", host), ("guest", guest)):
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(out, f"f{host.frames:05d}_{tag}_{name}.png"))
        note(f"shot {tag}")

    def tap(key, wait):
        F.hold(1, [key], 3)
        for _ in range(wait // 10):
            F.run(10)

    def cast(row, tag):
        tap("X", 60)
        tap("Right", 20)
        tap("A", 90)
        tap("A", 120)
        for _ in range(row):
            tap("Down", 30)
        tap("A", 90)
        shot(f"{tag}_target")
        before = kheg()
        for n in range(6):
            tap("A", 90)
            shot(f"{tag}{n:02d}")
            if kheg() != before:
                break

    try:
        save = os.path.join(work, "guest.sav")
        shutil.copyfile(os.path.join(kitpaths.PLAY, "states", "guest.sav"), save)
        guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        guest.load_state(os.path.join(kitpaths.PLAY, "states", "mp_joined.1.mst"))
        F.cons.append(guest)
        for _ in range(3):
            F.run(10)
        note("start")
        for con in (host, guest):
            L.poke_hp(con, KHEG, 100)
        note("hp 100")
        cast(2, "heal")
        note("end")
    finally:
        if guest in F.cons:
            F.cons.remove(guest)
        guest.close()
        fh.close()
        shutil.rmtree(work, ignore_errors=True)
