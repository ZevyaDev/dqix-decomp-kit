"""Loading indicator (data/ani/obj_loading.pac, object at 0x0214e4c8): boot like M2_revive (title ->
continue -> first log) and log the indicator object's bytes every frame while the log loads into the
field, with a screenshot each time a slime's state byte changes.

B436_POKE=1 (output loadind_poke): once slime 1 and slime 2 reach state 1, write 2 into slime 1's
+0x24 byte and 4 into slime 2's, then screenshot 2 frames later.
B436_UNBLANK=1 (output loadind_unblank): once the show request's +0x50 byte is 1, write 0 into the
request's isScreenBlanked byte +0x53 before the indicator is shown."""
import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
OBJ = 0x0214E4C8
POKE = os.environ.get("B436_POKE") == "1"
UNBLANK = os.environ.get("B436_UNBLANK") == "1"
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b436",
                                  "loadind_poke" if POKE else "loadind_unblank" if UNBLANK else "loadind"))


def read(F, addr, n):
    return F.cons[0].read(addr, n)


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def log_frame(F, fh):
    con = F.cons[0]
    o = read(F, OBJ, 0xF0)
    b = lambda off: o[off]
    h = lambda off: struct.unpack_from("<h", o, off)[0]
    w = lambda off: struct.unpack_from("<i", o, off)[0]
    line = (f"f{con.frames} +3c {b(0x3c)} +40 {w(0x40):#x} +44 {w(0x44):#x} +48 {w(0x48):#x} "
            f"+4c {w(0x4c):#x} +50 {b(0x50)} +51 {b(0x51)} +52 {b(0x52)} +53 {b(0x53)} +54 {b(0x54)} "
            f"+58 {w(0x58):#x} +5c {w(0x5c):#x} +60 {w(0x60):#x} +64 {b(0x64)} +66 {h(0x66)} "
            f"+68 {h(0x68)} +6a {h(0x6a)} +6c {b(0x6c)} +6e {h(0x6e)}")
    states = []
    for i in range(3):
        d = 0x70 + i * 0x28
        line += (f" | s{i} +0 {h(d)} +2 {h(d + 2)} +4 {b(d + 4)} +8 {w(d + 8)} +c {w(d + 0xc)} "
                 f"+10 {w(d + 0x10)} +14 {w(d + 0x14)} +18 {w(d + 0x18):#x} +1c {w(d + 0x1c):#x} "
                 f"+20 {w(d + 0x20):#x} +24 {b(d + 0x24)}")
        states.append(b(d + 4))
    fh.write(line + "\n")
    return tuple(states), b(0x51)


def play(F):
    from dqix_flows import T
    F.run(T["power_on_to_title"])
    F.cons[0].set_keys(["Start"])
    F.run(4)
    F.cons[0].set_keys([])
    F.run(T["title_start_to_log_list"])
    os.makedirs(OUT, exist_ok=True)
    last = None
    poked = not POKE
    unblanked = not UNBLANK
    with open(os.path.join(OUT, "loadind.log"), "a", encoding="utf-8", newline="\n") as fh:
        for wait in (T["title_start_to_log_list"], T["log_select_to_field"] + 240):
            F.cons[0].set_keys(["A"])
            F.run(4)
            F.cons[0].set_keys([])
            for _ in range(wait):
                F.run(1)
                now = log_frame(F, fh)
                if not unblanked and read(F, OBJ + 0x50, 1)[0] == 1:
                    F.cons[0].write(OBJ + 0x53, bytes([0]))
                    fh.write(f"f{F.cons[0].frames} POKE +0x53 = 0\n")
                    unblanked = True
                if not poked and now[0][1] == 1 and now[0][2] == 1:
                    F.cons[0].write(OBJ + 0x70 + 0x28 + 0x24, bytes([2]))
                    F.cons[0].write(OBJ + 0x70 + 0x50 + 0x24, bytes([4]))
                    fh.write(f"f{F.cons[0].frames} POKE slime1 +0x24 = 2, slime2 +0x24 = 4\n")
                    F.run(2)
                    log_frame(F, fh)
                    shot(F, "poked")
                    poked = True
                if now != last:
                    shot(F, "s" + "".join(str(s) for s in now[0]) + f"_shown{now[1]}")
                    last = now
