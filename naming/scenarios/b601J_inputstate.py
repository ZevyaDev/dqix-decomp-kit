import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b524_pickup", os.path.join(HERE, "b524_pickup.py"))
BASE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(BASE)
START = BASE.START
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "J", "inputstate"))
SCENE = 0x020F33D8
DISPLAY = 0x022A36C4
HERO = 0x022BBBDC
QUEUE = 0x02109030


def play(F):
    os.makedirs(OUT, exist_ok=True)
    con, plain, last = F.cons[0], F.run, {}

    def u32(address):
        return struct.unpack("<I", bytes(con.read(address, 4)))[0]

    def reads():
        resources = u32(SCENE)
        out = {"battle": con.read(BASE.BATTLE, 1)[0],
               "display +55c": con.read(DISPLAY + 0x55C, 1)[0], "display +9c0": con.read(DISPLAY + 0x9C0, 1)[0],
               "display +40": u32(DISPLAY + 0x40), "hero +be": con.read(HERO + 0xBE, 1)[0],
               "hero +250": con.read(HERO + 0x250, 1)[0], "hero +252": con.read(HERO + 0x252, 1)[0],
               "hero +255": con.read(HERO + 0x255, 1)[0], "queue +3c8": con.read(QUEUE + 0x3C8, 1)[0],
               "queue +3c9": con.read(QUEUE + 0x3C9, 1)[0]}
        arrows = u32(resources + 0x4328) if 0x02000000 <= resources < 0x02400000 else 0
        if 0x02000000 <= arrows < 0x02400000:
            out["arrows +224"] = con.read(arrows + 0x224, 1)[0]
            out["arrows +225"] = con.read(arrows + 0x225, 1)[0]
        return out

    with open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n") as log:
        def run(frames):
            result = None
            for _ in range(frames):
                result = plain(1)
                now = reads()
                changed = [f"{k} {last.get(k)} -> {v}" for k, v in now.items() if v != last.get(k)]
                last.update(now)
                if changed:
                    log.write(f"f{con.frames} " + " | ".join(changed) + "\n")
                    log.flush()
            return result

        F.run = run
        try:
            BASE.play(F)
            log.write(f"f{con.frames} hold Down\n")
            F.hold(0, ["Down"], 90)
            F.run(30)
            log.write(f"f{con.frames} stylus at (128, 60)\n")
            for _ in range(10):
                con.touch(128, 60)
                F.run(1)
            log.write(f"f{con.frames} stylus at (128, 100)\n")
            for _ in range(40):
                con.touch(128, 100)
                F.run(1)
            con.touch()
            log.write(f"f{con.frames} stylus lifted\n")
            F.run(60)
        finally:
            F.run = plain
