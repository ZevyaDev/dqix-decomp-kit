import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


E = load("b600E_latejoin")
A = E.A
START = {"save": "states/host.sav", "state": "states/found_world.0.mst"}
INN = (3.80, 9.02)
JOIN_TASK = 0x3B30


class Session:
    def __init__(self, F, out):
        self.F, self.out = F, out
        self.cons = [F.cons[0]]
        self.log = open(os.path.join(out, "run.log"), "w", encoding="utf-8")

    def note(self, tag):
        from PIL import Image
        host = self.cons[0]
        res = A.u32(host, A.RESOURCES)
        manager, task = A.u32(host, res + 0x3718), A.u32(host, res + JOIN_TASK)
        scene = A.u32(host, manager + 0x6AC)
        x, _, z = struct.unpack("<3i", bytes(host.read(0x0210A134, 12)))
        players = list(bytes(host.read(task + 0x1B, 4)))
        self.log.write(f"f{host.frames} {tag} host {x / 4096:.2f},{z / 4096:.2f} battle state {host.read(E.BATTLE, 1)[0]} "
                       f"manager queued {A.u8(host, manager + 2)} scene {scene:#x} join task queued {A.u8(host, task + 2)} "
                       f"step {A.u8(host, task + 0xA)} role {A.u8(host, task + 9)} players {players} "
                       f"pending {bytes(host.read(E.PENDING, 4)).hex()} members {host.read(E.SETUP_MEMBERS, 1)[0]:#x}\n")
        self.log.flush()
        for con, name in zip(self.cons, ("host", "guest")):
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(self.out, f"f{host.frames}_{tag}_{name}.png"))


def play(F):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b617", "P", "joinbattle"))
    os.makedirs(out, exist_ok=True)
    s = Session(F, out)
    guest = A.Partner(s, "guest.sav", "found_world.1.mst")
    try:
        F.run(60)
        s.note("start")
        for _ in range(120):
            x, z = F.pos(0)
            keys = (["Right" if x < INN[0] else "Left"] if abs(x - INN[0]) > 0.2 else [])
            keys += (["Down" if z < INN[1] else "Up"] if abs(z - INN[1]) > 0.2 else [])
            if not keys:
                break
            F.hold(0, keys, 3)
        s.note("inn")
        for keys, frames in E.HOST_ROUTE:
            F.hold(0, keys, frames) if keys else F.run(frames)
        for _ in range(12):
            if F.cons[0].read(E.BATTLE, 1)[0] == 3:
                break
            F.hold(0, ["Left"], 24)
        s.note("hostwalked")
        F.run(400)
        s.note("hostbattle")
        for n in range(8):
            guest.hold(["A"], 5)
            F.run(120)
            s.note(f"join{n}")
        for n in range(12):
            F.run(90)
            s.note(f"after{n}")
    finally:
        s.log.close()
        guest.close()
