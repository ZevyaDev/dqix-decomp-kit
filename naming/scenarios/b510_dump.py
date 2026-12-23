import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("b510_lib2", os.path.join(HERE, "b510_lib2.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
START = L.START
RUN = L.Run("dump")


def play(F):
    L.L.begin(F)
    con = F.cons[0]
    os.makedirs(RUN.out, exist_ok=True)
    with open(os.path.join(RUN.out, "dump.txt"), "w") as fh:
        for index in list(range(4)) + [0xC0, 0xC1, 0xC2]:
            obj = L.u32(F, L.GAME_STATE + 8 + 4 * index)
            if not 0x02000000 <= obj < 0x02400000:
                fh.write(f"index {index:#x} object {obj:#x}\n")
                continue
            fh.write(f"index {index:#x} object {obj:#x} +2 {bytes(con.read(obj + 2, 2)).hex()} +4 {bytes(con.read(obj + 4, 2)).hex()} +17c {con.read(obj + 0x17c, 1)[0]}\n")
            for off in (0x134, 0x138, 0x148, 0x150):
                ptr = L.u32(F, obj + off)
                fh.write(f"  +{off:#x} {ptr:#x}\n")
                if 0x02000000 <= ptr < 0x02400000:
                    fh.write(f"    {bytes(con.read(ptr, 0x80)).hex()}\n")
                    if off == 0x148:
                        fh.write(f"    +0x80 {bytes(con.read(ptr + 0x80, 0x40)).hex()}\n")
