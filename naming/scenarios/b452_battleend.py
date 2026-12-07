import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(kitpaths.SP, "names", "b452")
GAME_STATE = 0x020F33D8
HUB = 0x021688DC
NAMES = 0x02072D58
INNER = 0x020D9538
FILE = 0x02075098
OBJECT_FIELDS = ((0x9C, "<i"), (0xC1, "B"), (0xC2, "B"), (0xC3, "B"), (0xE0, "B"), (0x130, "<I"), (0x138, "<I"),
                 (0x13C, "<I"), (0x150, "<I"), (0x154, "<I"), (0x158, "<i"), (0x15C, "<i"), (0x18C, "<i"),
                 (0x1B2, "<H"), (0x1C4, "<I"), (0x1CE, "B"), (0x264, "<i"))


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, f"{name}.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


B = load("battle")
START = B.START


def probe_of(F):
    for cell in type(F).run.__closure__ or ():
        if type(cell.cell_contents).__name__ == "Probe":
            return cell.cell_contents
    return None


def u(con, addr, fmt="<I"):
    return struct.unpack(fmt, con.read(addr, struct.calcsize(fmt)))[0]


def text(con, addr):
    return con.read(addr, 0x28).split(b"\0", 1)[0].decode("ascii", "replace")


def objects(con):
    out = []
    for i in range(4):
        obj = u(con, GAME_STATE + 8 + 4 * i)
        if not 0x02000000 <= obj < 0x02400000:
            out.append(f"[{i}] none")
            continue
        fields = " ".join(f"+{off:x} {u(con, obj + off, fmt):#x}" for off, fmt in OBJECT_FIELDS)
        status = u(con, obj + 0x130)
        stats = u(con, obj + 0x138)
        extra = f"status+0 {u(con, status):#x} status+4 {u(con, status + 4, '<H')} stats.hp {u(con, stats, '<H')}"
        out.append(f"[{i}] {obj:#x} pos ({u(con, obj + 0x44, '<i') / 4096:.2f}, {u(con, obj + 0x4C, '<i') / 4096:.2f}) "
                   f"{fields} {extra}")
    return out


def scene(con, scene_ptr):
    battle = u(con, scene_ptr + 0x29C)
    setup = u(con, scene_ptr + 0x2A0)
    resources = u(con, 0x021D82E4)
    positions = " ".join(f"({u(con, scene_ptr + 0x5910 + 16 * i, '<i') / 4096:.2f}, "
                         f"{u(con, scene_ptr + 0x5918 + 16 * i, '<i') / 4096:.2f}; {u(con, scene_ptr + 0x591C + 16 * i, '<h')})"
                         for i in range(4))
    events = " ".join(f"{u(con, scene_ptr + 0x5598 + 4 * i, '<i')}" for i in range(8))
    return [f"scene {scene_ptr:#x} +29c {battle:#x} +2a0 {setup:#x} +2a4 {u(con, scene_ptr + 0x2A4):#x} "
            f"+55f4 {u(con, scene_ptr + 0x55F4):#x} +77d2 {u(con, scene_ptr + 0x77D2, 'B')} "
            f"+55b8 {u(con, scene_ptr + 0x55B8, '<h')} +5598 [{events}] +6e24 {u(con, scene_ptr + 0x6E24, '<i')} "
            f"+6e2a {u(con, scene_ptr + 0x6E2A, 'B')} +6e2b {u(con, scene_ptr + 0x6E2B, 'B')} "
            f"+6e2c {u(con, scene_ptr + 0x6E2C, '<H')} +6e38 {u(con, scene_ptr + 0x6E38, '<i')}",
            f"positions {positions}",
            f"battle +8e14 {u(con, battle + 0x8E14, 'b')} +8e97 {u(con, battle + 0x8E97, 'B')} "
            f"+81fe {u(con, battle + 0x81FE, '<H'):#x} setup +8 {u(con, setup + 8, '<H'):#x} +c {u(con, setup + 0xC, '<i')} "
            f"+24 {u(con, setup + 0x24, 'B')} +25 {u(con, setup + 0x25, 'B')} +34 {u(con, setup + 0x34, 'B'):#x}",
            f"resources {resources:#x} +3718 {u(con, resources + 0x3718):#x} +36fc {u(con, resources + 0x36FC):#x} "
            f"+3734 {u(con, resources + 0x3734):#x} +370c {u(con, resources + 0x370C):#x} "
            f"gamestate +4 {u(con, GAME_STATE + 4, 'B')} +71f4 {u(con, GAME_STATE + 0x71F4, '<i')}"]


def logged(F, fight, name, files=True):
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    path = kitpaths.fresh(os.path.join(OUT, name)) + ".log"
    probe = probe_of(F)
    forward = probe.hit
    hub, names = con.add_breakpoint(HUB), con.add_breakpoint(NAMES)
    inner, file_ = (con.add_breakpoint(INNER), con.add_breakpoint(FILE)) if files else (None, None)
    pending = {}

    with open(path, "w", encoding="utf-8", newline="\n") as log:
        def write(line):
            log.write(f"f{con.frames} {line}\n")

        def hit(brk):
            regs = con.regs()
            pc = regs["pc"] & ~1
            if brk.id == hub:
                write(f"hub entry r0 {regs['r0']:#x} lr {regs['lr']:#x}")
                shot(F, f"{name}_hubentry")
                for line in scene(con, regs["r0"]) + objects(con):
                    write("  " + line)
                ret = con.add_breakpoint(regs["lr"] & ~1)
                pending[ret] = ("hub", regs["r0"])
            elif brk.id == names:
                ret = con.add_breakpoint(regs["lr"] & ~1)
                pending[ret] = ("names", regs["r0"], regs["r1"], regs["r2"])
            elif brk.id == inner:
                write(f"DecompressFileFromGPCByName filename {text(con, u(con, regs['sp'] + 4))!r}")
            elif brk.id == file_:
                write(f"LoadFileIntoMemory path {text(con, regs['r0'])!r}")
            elif brk.id in pending:
                what = pending.pop(brk.id)
                con.remove_point(brk.id)
                if what[0] == "hub":
                    write(f"hub return pc {pc:#x}")
                    shot(F, f"{name}_hubreturn")
                    for line in scene(con, what[1]) + objects(con):
                        write("  " + line)
                else:
                    write(f"func_02072d58 member {what[1]} arg1 {text(con, what[2])!r} arg2 {text(con, what[3])!r}")
            else:
                forward(brk)

        probe.hit = hit
        try:
            fight(F)
            for _ in range(40):
                if B.byte(F, B.BATTLE) == 0:
                    break
                if B.byte(F, B.PHASE) == B.WON:
                    B.press(F, "A")
                F.run(30)
            B.wait(F, "field", lambda: B.byte(F, B.BATTLE) == 0, 900)
            F.run(120)
            shot(F, f"{name}_end")
            for line in objects(con):
                write("  end " + line)
        finally:
            probe.hit = forward
            for point in (p for p in (hub, names, inner, file_, *pending) if p is not None):
                con.remove_point(point)


def shot(F, name):
    from PIL import Image
    os.makedirs(OUT, exist_ok=True)
    path = kitpaths.fresh(os.path.join(OUT, f"{name}_f{F.cons[0].frames}")) + ".png"
    px = bytes(F.cons[0].screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(path)


def touch(F):
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    B.wait(F, "battle", lambda: B.byte(F, B.BATTLE) != 0, 300)


def won(F):
    touch(F)
    for _ in range(B.ATTACK_TURNS + 2):
        B.wait(F, "round", lambda: B.round_over(F), 3000)
        if B.finished(F):
            return
        B.attack_turn(F)


def play(F):
    logged(F, won, "battleend")
