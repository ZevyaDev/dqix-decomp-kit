import os
import struct
import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b13", "O2", "equipmodel")
MODEL = 0x02310468
PARTS = (0x0, 0x408, 0xAC, 0x35C)
ROTATION = 0x50
LAYOUT = 0x02352C70


def run_name(base):
    os.makedirs(OUT, exist_ok=True)
    name, n = base, 1
    while True:
        try:
            os.makedirs(os.path.join(OUT, name))
            return name
        except FileExistsError:
            n += 1
            name = f"{base}.r{n}"


def play(F):
    from PIL import Image
    con = F.cons[0]
    run = run_name("run")
    log = open(os.path.join(OUT, run, "model.log"), "w", encoding="utf-8", newline="\n")
    last = [None]

    def snap(label):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, run, f"f{con.frames}_{label}.png"))
        log.write(f"f{con.frames} shot f{con.frames}_{label}.png\n")

    def state():
        out = []
        for part in PARTS:
            x, y, z = struct.unpack("<3i", con.read(MODEL + part + ROTATION, 12))
            out.append(f"+{part:x}:({x:x},{y:x},{z:x})")
        return " ".join(out)

    def step(frames, keys=None, point=None):
        for _ in range(frames):
            con.set_keys(keys or [])
            if point:
                con.touch(*point)
            F.run(1)
            now = state()
            if now != last[0]:
                log.write(f"f{con.frames} keys={keys or []} touch={point} {now}\n")
                last[0] = now
        con.set_keys([])
        con.touch()

    def dump_layout():
        groups, elements = struct.unpack("<II", con.read(LAYOUT + 8, 8))
        group_count, element_count = struct.unpack("<HH", con.read(LAYOUT + 0x14, 4))
        log.write(f"f{con.frames} layout={LAYOUT:08x} groups={group_count} elements={element_count}\n")
        for i in range(group_count):
            g = con.read(groups + i * 0x18, 0x18)
            gid, n, ids = struct.unpack("<hHI", g[:8])
            first = struct.unpack("<h", con.read(ids, 2))[0] if n and ids else None
            log.write(f"  group {gid:#x} first={first if first is None else hex(first)} flags16={g[0x16]:#x}\n")
        for i in range(element_count):
            e = con.read(elements + i * 0x14, 0x14)
            eid, etype, _, x, y, w, h = struct.unpack("<hBBhhhh", e[:0xc])
            log.write(f"  element {eid:#x} type={etype} x={x} y={y} w={w} h={h}\n")

    step(30)
    for key, wait in (("X", 40), ("Down", 15), ("A", 60), ("A", 200)):
        step(3, [key])
        step(wait)
    snap("front")
    dump_layout()
    step(30, ["R"])
    step(10)
    snap("turned_r")
    step(30, ["L"])
    step(10)
    snap("turned_l")
    step(20, point=(128, 96))
    step(40)
    snap("touched_middle")
    step(6, point=(80, 184))
    step(120)
    snap("touched_change")
    step(6, point=(16, 184))
    step(120)
    snap("touched_back")
    log.close()
