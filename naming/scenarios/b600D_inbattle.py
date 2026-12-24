import importlib.util
import os

import kitpaths

_spec = importlib.util.spec_from_file_location("battle", os.path.join(os.path.dirname(__file__), "battle.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

START = B.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b600", "D", "inbattle"))
MEMBERS = (0x022BBBDC, 0x022CD29C, 0x022DE95C, 0x022F001C)


def shot(F, name):
    from PIL import Image
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(os.path.join(OUT, f"{name}.png"))


def play(F):
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    out = open(os.path.join(OUT, "inbattle.log"), "w", encoding="utf-8")
    last = {}
    step = F.run

    def note():
        for member in MEMBERS:
            bit = con.read(member + 0xC2, 1)[0] >> 5 & 1
            if last.get(member) != bit:
                index = int.from_bytes(con.read(member + 4, 2), "little")
                out.write(f"f{con.frames} object {member:#x} index {index} +0xc2 bit 5 {last.get(member)} -> {bit}, "
                          f"battle byte {con.read(B.BATTLE, 1)[0]}\n")
                out.flush()
                if member == MEMBERS[0]:
                    shot(F, f"f{con.frames}_bit{bit}")
                last[member] = bit

    def run(frames):
        for _ in range(frames):
            step(1)
            note()

    F.run = run
    B.play(F)
    shot(F, "end")
    out.close()
