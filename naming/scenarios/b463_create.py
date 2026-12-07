import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
PART = [("A", 120), ("A", 180), ("Down", 30), ("Down", 30), ("Down", 30), ("A", 150), ("A", 150), ("A", 150),
        ("Up", 40), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("Down", 30), ("Down", 30),
        ("A", 150), ("A", 150), ("A", 3)]
CREATE = [("Wait", 900), ("A", 150), ("A", 150), ("A", 150), ("A", 200), ("A", 200), ("A", 200), ("Right", 60),
          ("A", 200), ("A", 200), ("Start", 90), ("A", 200), ("A", 200), ("A", 200), ("A", 200), ("A", 200),
          ("A", 200), ("A", 200), ("A", 200), ("A", 200)]


def u32(con, a):
    return struct.unpack("<I", con.read(a, 4))[0]


def ram(a):
    return 0x02000000 <= a < 0x02400000


def shot(con, out, tag):
    from PIL import Image
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(out, f"f{con.frames:05d}_{tag}.png"))


def find_task(con, gr):
    q = u32(con, gr + 0x36FC)
    node = u32(con, q) if ram(q) else 0
    for _ in range(20):
        if not ram(node):
            return 0
        if con.read(node, 1)[0] == 24:
            return node
        node = u32(con, node + 4)
    return 0


def snapshot(con, gr, task):
    b = con.read(task, 0xB8)
    menu = u32(con, task + 0x1C)
    q1 = u32(con, gr + 0x3700)
    patty = u32(con, gr + 0x3B00)
    words = " ".join(f"+{o:x} {struct.unpack_from('<I', b, o)[0]:#x}" for o in range(0x38, 0xB4, 4))
    line = (f"type {b[0]} fin {b[1]} queued {b[2]} running {b[3]} state {struct.unpack_from('<i', b, 0x20)[0]} "
            f"+1c {menu:#x} +24 {b[0x24:0x34].hex()} +34 {b[0x34]} +35 {b[0x35]} {words} +b4 {b[0xB4]} "
            f"flags {u32(con, gr):#x} {u32(con, gr + 4):#x} {u32(con, gr + 8):#x} "
            f"queue1head {u32(con, q1) if ram(q1) else -1:#x}")
    if ram(menu):
        line += f" menu step {con.read(menu + 0xC58, 2).hex()} d9c {u32(con, menu + 0xD9C):#x}"
    if ram(patty):
        p = con.read(patty, 0x24)
        line += f" patty node {patty:#x} type {p[0]} fin {p[1]} queued {p[2]} +1f {p[0x1F]}"
    return line


def recruit(F, name, keys):
    import dqix_flows
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b463", name))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, f"{name}.log"), "w", encoding="utf-8", newline="\n")
    F.run(30)
    for _ in range(3):
        if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
            break
        F.hold(0, ["Down"], 20)
        F.run(20)
    else:
        raise RuntimeError(f"b463_{name}: Patty did not answer")
    gr = u32(con, 0x020F33D8)
    log.write(f"f{con.frames} GameResources {gr:#x}\n")
    for key, wait in PART[:-1]:
        F.hold(0, [key], 3)
        F.run(wait)
    shot(con, out, "vocation")
    task = 0
    last = None
    for n, (key, wait) in enumerate([PART[-1]] + keys):
        if key != "Wait":
            F.hold(0, [key], 3)
        for _ in range(wait):
            F.run(1)
            if not task:
                task = find_task(con, gr)
                if task:
                    log.write(f"f{con.frames} task {task:#x}\n")
            if task:
                now = snapshot(con, gr, task)
                if now != last:
                    log.write(f"f{con.frames} {now}\n")
                    if last is None or now.split(" state ")[1].split()[0] != last.split(" state ")[1].split()[0]:
                        shot(con, out, "state" + now.split(" state ")[1].split()[0])
                    last = now
        shot(con, out, f"{n:02d}{key}")
    log.close()


def play(F):
    recruit(F, "create", CREATE)
