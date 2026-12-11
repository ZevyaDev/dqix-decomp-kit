import os
import shutil
import struct
import tempfile

import kitpaths

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
PLAY = kitpaths.PLAY
OUT = os.path.join(kitpaths.SP, "names", "b481")
RESOURCES = 0x022A6C28
MESSAGE_WINDOW = 0x0210781C
HUB = 0x02189C70
HUB_SIZE = 0xDB4
KEYS = os.environ.get("B481_KEYS", "A A A A A A A A")
AGAIN = os.environ.get("B481_AGAIN", "")
TAG = os.environ.get("B481_TAG", "palhost")


def u8(con, a):
    return con.read(a, 1)[0]


def u32(con, a):
    return struct.unpack("<I", bytes(con.read(a, 4)))[0]


def ptr(v):
    return 0x02000000 <= v < 0x02400000


def status(con):
    node = u32(con, RESOURCES + 0x3B84)
    parts = []
    if ptr(node):
        b = bytes(con.read(node, 0x58))
        parts.append(f"node {node:#x} +0 {b[0]} +1 {b[1]} +8 {b[8]} +9 {b[9]} +24 {struct.unpack_from('<b', b, 0x24)[0]} "
                     f"+54 {struct.unpack_from('<I', b, 0x54)[0]:#x}")
        obj = struct.unpack_from("<I", b, 0x20)[0]
        if ptr(obj):
            o = bytes(con.read(obj + 0xE00, 0xD0))
            e98, e99, e9a, e9b, e9c = o[0x98], o[0x99], o[0x9A], o[0x9B], o[0x9C]
            parts.append(f"obj {obj:#x} e98 {e98:#x} e99 {e99} e9a {e9a} e9b {e9b} e9c {e9c} eac {struct.unpack_from('<i', o, 0xAC)[0]} "
                         f"eb0 {struct.unpack_from('<i', o, 0xB0)[0]} eb9 {struct.unpack_from('<b', o, 0xB9)[0]} eba {o[0xBA]} ebb {o[0xBB]} "
                         f"ebc {struct.unpack_from('<I', o, 0xBC)[0]:#x} ec0 {o[0xC0]:#x}")
            parts.append(f"e04 {o[4:0x1C].hex()} e1c {o[0x1C:0x28].hex()}")
    w = u32(con, MESSAGE_WINDOW)
    if ptr(w):
        parts.append(f"window +998 {u32(con, w + 0x998)} +9a0 {u32(con, w + 0x9A0)} +19b2 {u8(con, w + 0x19B2)} +99c {u32(con, w + 0x99C)}")
    return " | ".join(parts)


def play(F):
    from PIL import Image
    from melonds_mcp.native import Console

    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(OUT, TAG))
    os.makedirs(out)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    cov = open(os.path.join(out, "cov.log"), "w", encoding="utf-8")
    seen = set()
    last = [None]
    con.coverage(True)
    con.take_coverage(9)

    def check():
        fresh = sorted(a - HUB for a in con.take_coverage(9) if HUB <= a < HUB + HUB_SIZE and a not in seen)
        seen.update(a + HUB for a in fresh)
        if fresh:
            cov.write(f"f{con.frames} " + " ".join(f"{a:x}" for a in fresh) + "\n")
            cov.flush()
        line = status(con)
        if line != last[0]:
            log.write(f"f{con.frames} {line}\n")
            log.flush()
            last[0] = line

    def wait(frames):
        for _ in range(0, frames, 10):
            F.run(10)
            check()

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        log.write(f"f{con.frames} shot {name}\n")
        log.flush()

    def window_wait():
        for _ in range(60):
            w = u32(con, MESSAGE_WINDOW)
            if ptr(w) and u32(con, w + 0x9A0) == 1 and u32(con, w + 0x998) == 1:
                return
            F.run(10)
            check()

    def press(key, frames, name):
        if key == "A":
            window_wait()
        F.hold(0, [key], 10)
        log.write(f"f{con.frames} press {key}\n")
        wait(frames)
        shot(name)

    work = tempfile.mkdtemp(prefix="dyn_guest_")
    host = Console(nickname="NamingGuest")
    try:
        save = os.path.join(work, "guest.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "guest.sav"), save)
        host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        host.load_state(os.path.join(PLAY, "states", "mp_joined.1.mst"))
        F.cons.append(host)
        wait(30)
        hx, hz = F.pos(1)
        for axis, target in (("z", hz - 2.0), ("x", hx)):
            for _ in range(20):
                gx, gz = F.pos(0)
                cur = gz if axis == "z" else gx
                if abs(cur - target) <= 0.5:
                    break
                if axis == "z":
                    key = "Down" if cur < target else "Up"
                else:
                    key = "Right" if cur < target else "Left"
                F.hold(0, [key], 10)
        log.write(f"f{con.frames} near guest {F.pos(0)} host {F.pos(1)}\n")
        press("Down", 20, "facing")
        press("A", 120, "talk")
        wait(120)
        shot("greeting")
        for n, key in enumerate(KEYS.split()):
            press(key, 150, f"k{n}_{key}")
        wait(300)
        shot("end")
        if AGAIN:
            for n, key in enumerate(AGAIN.split()):
                press(key, 150, f"again{n}_{key}")
            wait(300)
            shot("again_end")
    finally:
        log.close()
        cov.close()
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
