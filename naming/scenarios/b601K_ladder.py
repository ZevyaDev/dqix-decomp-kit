import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b507_lib
import kitpaths

START = {"save": "saves/story/038 - Drak.sav",
         "state": "states/ladder.mst"}


def play(F):
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b601", "K", "ladder"))
    os.makedirs(out, exist_ok=True)
    fh = open(os.path.join(out, "ladder.log"), "w", encoding="utf-8")
    advance, last = F.run, [None]
    R = b507_lib.Run(F, "pause")

    def run(frames):
        result = advance(frames)
        bit = R.con.read(R.hero() + 0xE0, 1)[0] & 1
        if bit != last[0]:
            last[0] = bit
            fh.write(f"f{R.con.frames} hero {R.hero():#x} +0xe0 bit 0 {bit} ladder phase {R.con.read(R.hero() + b507_lib.LADDER + 1, 1)[0]}\n")
            fh.flush()
        return result

    F.run = run
    R.idle(20)
    R.enter("Up")
    R.hold(["Up"], 8)
    R.idle(6)
    R.shot("climbing") if hasattr(R, "shot") else None
    R.climb("Up", "D08M06", "D08M05")
    R.idle(150)
    fh.write(f"f{R.con.frames} end\n")
    fh.close()
