import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = 0x02391A50
WINDOW = 0x0210781C


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def snapshot(con):
    sc = bytes(con.read(SCENE, 0x77D4))
    win = u32(con, WINDOW)
    s = {}
    s["state"] = f"+ea8 {struct.unpack_from('<i', sc, 0xEA8)[0]} +eac {struct.unpack_from('<i', sc, 0xEAC)[0]}"
    s["flags"] = f"+55f4 {struct.unpack_from('<I', sc, 0x55F4)[0]:#x}"
    s["slow"] = f"+6e44 {struct.unpack_from('<h', sc, 0x6E44)[0]} +6e46 {struct.unpack_from('<H', sc, 0x6E46)[0]} +6e48 {struct.unpack_from('<H', sc, 0x6E48)[0]}"
    s["sound"] = f"+7710 {struct.unpack_from('<b', sc, 0x7710)[0]} +7711 {sc[0x7711]}"
    s["banner"] = f"+76e4 {sc[0x76E4]} +76e5 {sc[0x76E5]} +76e6 {struct.unpack_from('<h', sc, 0x76E6)[0]} +76e8 {struct.unpack_from('<h', sc, 0x76E8)[0]}"
    s["task"] = f"+7730 {struct.unpack_from('<h', sc, 0x7730)[0]}"
    s["guest"] = f"+77d0 {sc[0x77D0]}"
    s["ptrs"] = f"+29c {struct.unpack_from('<I', sc, 0x29C)[0]:#x} +5574 {struct.unpack_from('<I', sc, 0x5574)[0]:#x} +55cc {struct.unpack_from('<I', sc, 0x55CC)[0]:#x}"
    s["window"] = f"{win:#x} +998 {u32(con, win + 0x998) if 0x02000000 <= win < 0x02400000 else '-'}"
    return s


def watch(F, tag):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b508", "b508_" + tag))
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
                if k == "banner":
                    was_idle = last.get(k, "+76e4 0 ").startswith("+76e4 0 ")
                if last.get(k) != v:
                    fh.write(f"f{con.frames} {k}: {v}\n")
                    fh.flush()
                    last[k] = v
                    if k == "banner" and con.frames > 30 and was_idle and not v.startswith("+76e4 0 "):
                        pending.extend([con.frames + 4, con.frames + 14, con.frames + 30])
            while pending and con.frames >= pending[0]:
                shot(f"banner{pending.pop(0)}")
        return result

    F.run = run
    return out
