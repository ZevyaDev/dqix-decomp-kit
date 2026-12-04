import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
MENU = 0x0230FBBC
PART = [("A", 120), ("A", 180), ("Down", 30), ("Down", 30), ("Down", 30), ("A", 150), ("A", 150), ("A", 150),
        ("Up", 40), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("Down", 30), ("Down", 30),
        ("A", 150), ("A", 150)]


def fields(con, menu):
    u8 = lambda a: con.read(a, 1)[0]
    s8 = lambda a: struct.unpack("<b", con.read(a, 1))[0]
    u32 = lambda a: struct.unpack("<I", con.read(a, 4))[0]
    i32 = lambda a: struct.unpack("<i", con.read(a, 4))[0]
    line = (f"step {s8(menu + 0xC58)} sub {u8(menu + 0xC59)} task {i32(menu + 0xD90)} +d95 {u8(menu + 0xD95)} "
            f"+da2 {u8(menu + 0xDA2)} +da3.. {list(con.read(menu + 0xDA3, 13))} +d9c {u32(menu + 0xD9C):#x}")
    line += " ptrs " + " ".join(f"+{o:x} {u32(menu + o):#x}" for o in
                                (0xB4, 0xC0, 0xC4, 0xF8, 0x7D0, 0x7D4, 0x7D8, 0x7DC, 0x7E0, 0x7E4, 0x7E8, 0x7EC,
                                 0x7F0, 0x7F4, 0x7F8, 0x7FC, 0xD88))
    line += " bg1c " + " ".join(f"{u8(menu + 0x138 + 0x20 * i + 0x1C):#04x}" for i in range(6))
    line += (f" wm1f8 +98 {u32(menu + 0x1F8 + 0x98):#x} +b2 {u8(menu + 0x1F8 + 0xB2)}"
             f" wm2b4 +98 {u32(menu + 0x2B4 + 0x98):#x} +b2 {u8(menu + 0x2B4 + 0xB2)}"
             f" tw370+4 {u32(menu + 0x370 + 4):#x} tw450+4 "
             + ",".join(f"{u32(menu + 0x450 + 0xE0 * i + 4):#x}" for i in range(4)))
    for o in (0x7D8, 0x7E4):
        s = u32(menu + o)
        if 0x02000000 <= s < 0x02400000:
            line += (f" set{o:x} +3c {u32(s + 0x3C):#x} +40 {u32(s + 0x40):#x} "
                     f"+4c {struct.unpack('<h', con.read(s + 0x4C, 2))[0]} +50 {u8(s + 0x50)}")
    rec = u32(menu + 0xD88)
    if 0x02000000 <= rec < 0x02400000:
        a = con.read(rec + 0x488, 0x1C)
        line += (f" rec+488 {list(struct.unpack('<10h', a[:20]))} +49c {a[20]:#04x} +49d {a[21]:#04x} "
                 f"+49e {list(struct.unpack('<3h', a[22:28]))} +568 {struct.unpack('<h', con.read(rec + 0x568, 2))[0]}")
    return line


def shot(con, out, tag):
    from PIL import Image
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(out, f"f{con.frames:05d}_{tag}.png"))


def recruit(F, name, downs):
    import dqix_flows
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b459", name))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, f"{name}.log"), "w", encoding="utf-8", newline="\n")
    F.run(30)
    for _ in range(3):
        if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
            break
        F.hold(0, ["Down"], 20)
        F.run(20)
    else:
        raise RuntimeError(f"b459_{name}: Patty did not answer")
    for key, wait in PART + [("Down", 30)] * downs:
        F.hold(0, [key], 3)
        F.run(wait)
    shot(con, out, "vocation")
    log.write(f"f{con.frames} vocation list: {fields(con, MENU)}\n")
    F.hold(0, ["A"], 3)
    last = None
    for _ in range(400):
        F.run(1)
        now = fields(con, MENU)
        if now != last:
            log.write(f"f{con.frames} {now}\n")
            last = now
    shot(con, out, "loaded")
    for n, (key, wait) in enumerate([("Down", 60), ("A", 150), ("A", 150)]):
        F.hold(0, [key], 3)
        F.run(wait)
        log.write(f"f{con.frames} after {key}: {fields(con, MENU)}\n")
        shot(con, out, f"{n:02d}{key}")
    log.close()


def play(F):
    recruit(F, "recruit", 0)
