import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = 0x02391A50
PHASE_POINTER = 0x021FFEFC
GOLD = 0x020F6D48
MEMBERS = 0x020F384C


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def i32(con, addr):
    return struct.unpack("<i", bytes(con.read(addr, 4)))[0]


def u16(con, addr):
    return struct.unpack("<H", bytes(con.read(addr, 2)))[0]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def snapshot(con):
    s = {}
    step = i32(con, SCENE + 0xEAC)
    s["step"] = f"{step}"
    s["totals"] = (f"exp {[i32(con, SCENE + 0x5758 + 4 * n) for n in range(4)]} gold {i32(con, SCENE + 0x5768)} "
                   f"+58c0 {u32(con, SCENE + 0x58C0)} +58c4 {u32(con, SCENE + 0x58C4)} +58c8 {con.read(SCENE + 0x58C8, 1)[0]} "
                   f"+58c9 {con.read(SCENE + 0x58C9, 1)[0]} +58ca {u16(con, SCENE + 0x58CA)} +58cc {u16(con, SCENE + 0x58CC)} "
                   f"+58ce {u16(con, SCENE + 0x58CE)}")
    s["drops"] = (f"count {con.read(SCENE + 0x5900, 1)[0]} mask {con.read(SCENE + 0x5901, 1)[0]:#04x} "
                  f"map {u32(con, SCENE + 0x6E24)} {u16(con, SCENE + 0x6E28)} " + bytes(con.read(SCENE + 0x58D0, 0x30)).hex())
    battle = u32(con, SCENE + 0x29C)
    if ram(battle):
        f1 = struct.unpack("<f", bytes(con.read(battle + 0x8E3C, 4)))[0]
        f2 = struct.unpack("<f", bytes(con.read(battle + 0x8E40, 4)))[0]
        count = i32(con, battle + 0x8E30)
        s["battle"] = (f"{battle:#x} +8e15 {con.read(battle + 0x8E15, 1)[0]} turns +8e20 {i32(con, battle + 0x8E20)} "
                       f"exp +8e28 {i32(con, battle + 0x8E28)} gold +8e2c {i32(con, battle + 0x8E2C)} entries +8e30 {count} "
                       f"+8e34 {u32(con, battle + 0x8E34)} mult +8e3c {f1} +8e40 {f2} +81b0 {bytes(con.read(battle + 0x81B0, 2)).hex()} "
                       f"+81fe {u16(con, battle + 0x81FE)}")
        s["entries"] = " ".join(bytes(con.read(battle + 0x8D66 + 10 * n, 10)).hex() for n in range(max(0, min(count, 17))))
    setup = u32(con, SCENE + 0x2A0)
    if ram(setup):
        s["setup"] = (f"{setup:#x} +8 {u16(con, setup + 8)} +c {i32(con, setup + 0xC)} +24 {con.read(setup + 0x24, 1)[0]} "
                      f"+25 {con.read(setup + 0x25, 1)[0]} +2a {struct.unpack('<b', bytes(con.read(setup + 0x2A, 1)))[0]}")
    ph = u32(con, PHASE_POINTER)
    if ram(ph):
        count = con.read(ph + 0x2788, 1)[0]
        rec = ph + 0x118
        s["records"] = (f"+10 {con.read(ph + 0x10, 1)[0]} count {count} order {bytes(con.read(ph + 0x2789, 4)).hex()} n {con.read(ph + 0x278D, 1)[0]} "
                        + " ".join(f"[{bytes(con.read(rec + 0x99C * n, 4)).hex()} {i32(con, rec + 0x99C * n + 4)} "
                                   f"{bytes(con.read(rec + 0x99C * n + 8, 12)).split(bytes(1))[0].decode('latin1')}]"
                                   for n in range(min(count, 4))))
    s["gold"] = f"{u32(con, GOLD)}"
    members = []
    for n in range(4):
        record = MEMBERS + n * 0x964
        vocation = u32(con, record + 0x950)
        members.append(f"[{n} voc {vocation} lv {u16(con, record + 0x16C + 2 * vocation)} exp {u32(con, record + 0x138 + 4 * vocation)}]")
    s["members"] = " ".join(members)
    return s


def watch(F, tag):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b519", "b519_" + tag))
    os.makedirs(out, exist_ok=True)
    con = F.cons[0]
    last = {}
    fh = open(os.path.join(out, "run.log"), "w", encoding="utf-8")
    original = F.run
    pending = []

    def shot(name):
        from PIL import Image
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(out, f"f{con.frames:05d}_{name}.png"))

    def run(frames):
        result = None
        for _ in range(frames):
            result = original(1)
            for k, v in snapshot(con).items():
                if last.get(k) != v:
                    fh.write(f"f{con.frames} {k}: {v}\n")
                    fh.flush()
                    if k == "step" and v in ("1", "2", "3"):
                        pending.append((con.frames + (25 if v == "3" else 1), f"step{v}"))
                        if v == "3":
                            pending.append((con.frames + 70, "step3late"))
                    last[k] = v
            while pending and con.frames >= pending[0][0]:
                shot(pending.pop(0)[1])
        return result

    F.run = run
    return out
