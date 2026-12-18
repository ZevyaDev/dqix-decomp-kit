import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
QUEUE = 0x023922E0
WINDOW = 0x0210781C
SCENE = 0x02391A50


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def u32(con, addr):
    return struct.unpack("<I", bytes(con.read(addr, 4)))[0]


def snapshot(con):
    q = bytes(con.read(QUEUE, 0x1B0))
    win = u32(con, WINDOW)
    s = {}
    s["count"] = f"+150 {q[0x150]} +151 {q[0x151]} +152 {struct.unpack_from('<h', q, 0x152)[0]} +15c {struct.unpack_from('<h', q, 0x15C)[0]}"
    s["state"] = f"+15e {struct.unpack_from('<H', q, 0x15E)[0]} +160 {struct.unpack_from('<H', q, 0x160)[0]} +162 {struct.unpack_from('<H', q, 0x162)[0]}"
    s["current"] = f"+154 {struct.unpack_from('<h', q, 0x154)[0]} +158 {struct.unpack_from('<I', q, 0x158)[0]:#x} +164 {struct.unpack_from('<I', q, 0x164)[0]:#x} +1ac {struct.unpack_from('<H', q, 0x1AC)[0]}"
    ids = struct.unpack_from("<4H", q, 0)
    tgt = struct.unpack_from("<4h", q, 0x20)
    act = struct.unpack_from("<4h", q, 0x40)
    ser = struct.unpack_from("<4h", q, 0x60)
    dur = struct.unpack_from("<4H", q, 0x80)
    kind = tuple(q[0xA0:0xA4])
    s["head"] = f"ids {tuple(hex(i) for i in ids)} target {tgt} actor {act} serial {ser} wait {dur} kind {kind}"
    ok = 0x02000000 <= win < 0x02400000
    s["window"] = f"{win:#x} +998 {u32(con, win + 0x998) if ok else '-'} +9a0 {u32(con, win + 0x9A0) if ok else '-'} +8b0 {struct.unpack('<i', bytes(con.read(win + 0x8B0, 4)))[0] if ok else '-'} +30 {con.read(win + 0x30, 1)[0] if ok else '-'} +31 {con.read(win + 0x31, 1)[0] if ok else '-'} +19d7 {con.read(win + 0x19D7, 1)[0] if ok else '-'}"
    res = struct.unpack_from("<I", q, 0x158)[0]
    s["result"] = f"{res:#x} +c {struct.unpack('<h', bytes(con.read(res + 0xC, 2)))[0] if 0x02000000 <= res < 0x02400000 else '-'}"
    scene = SCENE
    ui = scene + 0x3760
    panels = []
    for k in range(4):
        base = ui + 0x958 + k * 0x448
        panels.append((struct.unpack("<i", bytes(con.read(base + 0x4C, 4)))[0],
                       struct.unpack("<h", bytes(con.read(base + 0xC, 2)))[0],
                       struct.unpack("<h", bytes(con.read(base + 0x2C, 2)))[0]))
    s["panels"] = "member/+c/+2c " + " ".join(f"{m}/{a}/{b}" for m, a, b in panels)
    return s


def watch(F, tag):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b516", "b516_" + tag))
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
                    if k == "state" and v.startswith("+15e 1 ") and not last.get(k, "").startswith("+15e 1 "):
                        pending.extend([con.frames + 20, con.frames + 60])
                    last[k] = v
            while pending and con.frames >= pending[0]:
                shot(f"msg{pending.pop(0)}")
        return result

    F.run = run
    return out
