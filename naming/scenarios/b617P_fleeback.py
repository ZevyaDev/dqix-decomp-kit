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
START = E.START
PANEL_SIZE = 0x448


class Session(E.Session):
    def __init__(self, F, out):
        super().__init__(F, out)
        self.shots = 0

    def scene(self):
        host = self.cons[0]
        return A.u32(host, A.u32(host, A.u32(host, A.RESOURCES) + 0x3718) + 0x6AC)

    def panels(self, tag):
        from PIL import Image
        host = self.cons[0]
        scene = self.scene()
        if not A.ram(scene):
            self.log.write(f"f{host.frames} {tag} no battle scene\n")
            return
        ui = scene + 0x3760
        stack = bytes(host.read(ui + 0x1D60, 9))
        flags = struct.unpack("<H", bytes(host.read(ui + 0x1D72, 2)))[0]
        done = list(bytes(host.read(scene + 0x54F4, 4)))
        bits = []
        for i in range(4):
            raw = bytes(host.read(ui + 0x958 + i * PANEL_SIZE, 0x90))
            bits.append(f"{struct.unpack_from('<i', raw, 0x4C)[0]}:stack{list(raw[0x10:0x11 + raw[0x18]])} type {raw[0x1C]} "
                        f"action {struct.unpack_from('<H', raw, 0x26)[0]} flags {raw[0x24]:#x} +87 {raw[0x87]}")
        self.log.write(f"f{host.frames} {tag} stack {list(stack[:stack[8] + 1])} uiflags {flags:#x} done {done} "
                       f"scene {scene:#x} panels {' | '.join(bits)}\n")
        self.log.flush()
        for con, name in zip(self.cons, ("host", "guest")):
            px = bytes(con.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(self.out, f"f{host.frames}_{tag}_{name}.png"))


def play(F):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b617", "P", "fleeback"))
    os.makedirs(out, exist_ok=True)
    s = Session(F, out)
    guest = A.Partner(s, "guest.sav", "mp_joined.1.mst")

    def until(keys, reached, limit=60):
        for _ in range(limit):
            if reached(*guest.pos()):
                break
            guest.hold(keys, 6)
        F.run(150)

    def press(key, frames=30):
        F.hold(0, [key], 4)
        F.run(frames)

    try:
        F.run(30)
        hx, hz = F.pos(0)
        for keys, frames in E.HOST_ROUTE:
            F.hold(0, keys, frames) if keys else F.run(frames)
        for _ in range(12):
            if F.cons[0].read(E.BATTLE, 1)[0] == 3:
                break
            F.hold(0, ["Left"], 24)
        bx, bz = F.pos(0)
        F.run(300)
        s.panels("hostbattle")
        guest.move_to(hx, hz)
        guest.move_to(3.51, 16.02)
        guest.move_to(0.2, 16.02)
        until(["Down"], lambda x, z: z > 25)
        guest.move_to(-7.72, 31.73)
        guest.move_to(0.4, 32.12)
        until(["Down"], lambda x, z: x < -30)
        guest.move_to(-39.0, bz)
        guest.move_to(bx + 1.0, bz, steps=120)
        s.note("besidehost")
        for n in range(16):
            if s.cons[1].read(E.BATTLE, 1)[0]:
                break
            x, z = guest.pos()
            keys = (["Right" if x < bx else "Left"] if abs(x - bx) > 0.3 else [])
            keys += (["Down" if z < bz else "Up"] if abs(z - bz) > 0.3 else [])
            guest.hold(keys or ["Left"], 6)
            guest.hold(["A"], 4)
            F.run(50)
        s.note("joined")
        F.run(700)
        s.panels("menu0")
        for turn, key in enumerate(("B", "Y")):
            press("Down")
            press("Down")
            s.panels(f"onflee{turn}")
            press("A", 2)
            s.panels(f"flee{turn}_2")
            F.run(60)
            s.panels(f"flee{turn}_60")
            press(key, 2)
            s.panels(f"{key}{turn}_2")
            F.run(40)
            s.panels(f"{key}{turn}_40")
        press("Down")
        press("Down")
        press("A", 60)
        s.panels("lastflee")
        guest.hold(["Down"], 4)
        F.run(20)
        guest.hold(["Down"], 4)
        F.run(20)
        guest.hold(["A"], 4)
        for n in range(8):
            F.run(20)
            s.panels(f"both{n}")
    finally:
        s.log.close()
        guest.close()
