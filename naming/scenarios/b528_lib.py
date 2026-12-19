import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = 0x02391A50
PHASE_POINTER = 0x021FFEFC
WINDOW = 0x0210781C
RESOURCES = 0x022A6C28


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def i32(con, addr):
    return struct.unpack("<i", bytes(con.read(addr, 4)))[0]


def ram(addr):
    return 0x02000000 <= addr < 0x02400000


def snapshot(con):
    s = {"step": f"{i32(con, SCENE + 0xEAC)}"}
    s["scene"] = (f"+58c9 {con.read(SCENE + 0x58C9, 1)[0]} +58ca {struct.unpack('<H', bytes(con.read(SCENE + 0x58CA, 2)))[0]} "
                  f"+6e38 {i32(con, SCENE + 0x6E38)} +6e4a {con.read(SCENE + 0x6E4A, 1)[0]}")
    battle = u32(con, SCENE + 0x29C)
    setup = u32(con, SCENE + 0x2A0)
    s["battle"] = f"+8e30 {i32(con, battle + 0x8E30)}" if ram(battle) else "none"
    s["setup"] = (f"+24 {con.read(setup + 0x24, 1)[0]} +25 {con.read(setup + 0x25, 1)[0]} +c {i32(con, setup + 0xC)}"
                  if ram(setup) else "none")
    manager = u32(con, RESOURCES + 0x3718)
    s["manager"] = f"+28 {i32(con, manager + 0x28)}" if ram(manager) else "none"
    ph = u32(con, PHASE_POINTER)
    if ram(ph):
        s["phase"] = (f"+0 {i32(con, ph)} +c {i32(con, ph + 0xC)} +10 {con.read(ph + 0x10, 1)[0]} "
                      f"+10c {bytes(con.read(ph + 0x10C, 12)).hex()}")
    w = u32(con, WINDOW)
    if ram(w):
        s["window"] = f"+998 {i32(con, w + 0x998)} +19b2 {con.read(w + 0x19B2, 1)[0]} +19d7 {con.read(w + 0x19D7, 1)[0]}"
    return s


def watch(F, tag):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b528", "b528_" + tag))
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
            snap = snapshot(con)
            for k, v in snap.items():
                if last.get(k) != v:
                    fh.write(f"f{con.frames} {k}: {v}\n")
                    fh.flush()
                    if k == "phase" and snap["step"] == "3" and (last.get("phase") is None or v.split()[1] != last["phase"].split()[1]):
                        pending.append((con.frames + 1, f"state{v.split()[1]}"))
                        pending.append((con.frames + 40, f"state{v.split()[1]}late"))
                        pending.sort()
                    last[k] = v
            while pending and con.frames >= pending[0][0]:
                shot(pending.pop(0)[1])
        return result

    F.run = run
    return out
