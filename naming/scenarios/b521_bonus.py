import json
import os
import struct

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = os.path.join(kitpaths.SP, "names", "b521")
MENU = 0x021D83EC
PARTY = 0x020F33D8 + 0x2A04
WRITES = [('item', 22111, 3), (0, 20027, 1)]
ADD = [(0, 20027, 1), (8, 22264, 3), (8, 22111, 3)]
START_WAIT = 30
TAIL = [('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90), ('A', 90)]
ATTEMPTS = 1


def play(F):
    from PIL import Image
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(OUT, "bonus"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    last = [None]

    def u32(a):
        return struct.unpack("<I", bytes(con.read(a, 4)))[0]

    def status():
        m = u32(MENU)
        if not 0x02000000 <= m < 0x02400000:
            return "no menu"
        b = bytes(con.read(m, 0x440))
        h = lambda o: struct.unpack_from("<h", b, o)[0]
        scene = struct.unpack_from("<I", b, 0x10)[0]
        ae2 = struct.unpack("<H", bytes(con.read(scene + 0xAE2, 2)))[0] if 0x02000000 <= scene < 0x02400000 else -1
        return (f"menu {m:#x} state {b[0x38F]} step {b[0x390]} flags {struct.unpack_from('<H', b, 0x394)[0]:#x} "
                f"+37e {h(0x37E)} +382 {h(0x382)} +387 {b[0x387]} +396 {b[0x396]} +3b4 {struct.unpack_from('<i', b, 0x3B4)[0]} "
                f"+428 {struct.unpack_from('<i', b, 0x428)[0]} +42c {struct.unpack_from('<b', b, 0x42C)[0]} +42d {b[0x42D]} "
                f"+42e {b[0x42E]} +42f {b[0x42F]} +432 {b[0x432]} scene+ae2 {ae2:#x}")

    def wait(frames):
        for _ in range(frames):
            F.run(1)
            line = status()
            if line != last[0]:
                log.write(f"f{con.frames} {line}\n")
                log.flush()
                last[0] = line

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))
        log.write(f"f{con.frames} shot {name}\n")

    def press(key, frames, name=None):
        F.hold(0, [key], 3)
        log.write(f"f{con.frames} press {key}\n")
        wait(frames)
        if name:
            shot(name)

    def lists():
        m = u32(MENU)
        ids_p, cnt_p, n_p = u32(m + 0x48), u32(m + 0x4C), u32(m + 0x50)
        res = []
        for c in range(9):
            n = struct.unpack("<H", bytes(con.read(n_p + 2 * c, 2)))[0]
            ip, cp = u32(ids_p + 4 * c), u32(cnt_p + 4 * c)
            res.append([list(struct.unpack(f"<{n}h", bytes(con.read(ip, 2 * n)))), list(bytes(con.read(cp, n)))])
        return res

    wait(START_WAIT)
    ids = struct.unpack("<152h", bytes(con.read(PARTY + 0xC, 304)))
    bag = PARTY + 0x1D4
    for kind, item, n in WRITES:
        if kind == "item":
            con.write(PARTY + 0x13C + ids.index(item), bytes([n]))
        else:
            cap = struct.unpack("<h", bytes(con.read(bag + 0xC10 + 2 * kind, 2)))[0]
            idp, cntp = u32(bag + 0xBD0 + 4 * kind), u32(bag + 0xBF0 + 4 * kind)
            wid = struct.unpack(f"<{cap}h", bytes(con.read(idp, 2 * cap)))
            wcnt = bytes(con.read(cntp, cap))
            slot = next(i for i in range(cap) if wid[i] <= 0 or wcnt[i] == 0)
            con.write(idp + 2 * slot, struct.pack("<h", item))
            con.write(cntp + slot, bytes([n]))
            log.write(f"f{con.frames} wrote category {kind} id {item} count {n} slot {slot} of {cap}\n")
    F.move_to(0, tz=9.12)
    F.move_to(0, tx=1.74)
    F.align(0, tx=1.74)
    F.move_to(0, tz=7.92)
    F.hold(0, ["Up"], 2)
    wait(4)
    for n in range(4):
        press("A", 90, f"talk{n}")
    press("Down", 30, "menu_down")
    press("A", 120, "try")
    def cursor():
        return struct.unpack("<h", bytes(con.read(0x0238DEC0 + 0x36, 2)))[0]

    def attempt(n):
        for _ in range(12):
            if 0x5B <= cursor() <= 0x63:
                break
            press("A", 60, f"a{n}_cats")
        held = lists()
        for k, (c, item, cnt) in enumerate(ADD):
            ids_c = held[c][0]
            idx = ids_c.index(item)
            for _ in range(12):
                cur = cursor()
                if cur == 0x5B + c:
                    break
                press("Down" if cur < 0x5B + c else "Up", 25)
            press("A", 60, f"a{n}_list{k}")
            for _ in range(idx // 8):
                press("Right", 40)
            for _ in range(idx % 8):
                press("Down", 30)
            press("A", 90, f"a{n}_howmany{k}")
            if held[c][1][idx] > 1:
                for _ in range(cnt - 1):
                    press("Up", 30)
                press("A", 90, f"a{n}_added{k}")
            press("A", 90, f"a{n}_dismiss{k}")
            wait(60)
            shot(f"a{n}_settle{k}")

    def step():
        m = u32(MENU)
        return bytes(con.read(m + 0x38F, 2))

    def flags():
        m = u32(MENU)
        return struct.unpack("<H", bytes(con.read(m + 0x394, 2)))[0]

    def run_tail():
        for key, frames in TAIL:
            if key == "A_until":
                for _ in range(30):
                    if step() == bytes([8, frames]):
                        break
                    press("A", 60, f"u{con.frames}")
            else:
                press(key, frames, f"t{con.frames}")

    hit = False
    for n in range(ATTEMPTS):
        attempt(n)
        if TAIL:
            run_tail()
            break
        for _ in range(60):
            if flags() & 0x40:
                hit = True
            if step()[0] == 5 and n + 1 < ATTEMPTS and step()[1] == 0 and _ > 3:
                break
            press("A", 60, f"a{n}_t{con.frames}")
        if hit:
            for _ in range(40):
                press("A", 60, f"hit_t{con.frames}")
            break
    log.close()
