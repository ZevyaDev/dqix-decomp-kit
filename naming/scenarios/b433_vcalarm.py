import os
import struct

import kitpaths

START = {"save": "saves/dq9ds_kheg_aug30.sav"}
LIST = 0x02111654
STAGING = 0x0214E5BC
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b433", "vcalarm"))


def words(F, addr, n):
    return struct.unpack(f"<{n}I", F.cons[0].read(addr, 4 * n))


def alarms(F):
    out, a = [], words(F, LIST + 0xC, 1)[0]
    while a and len(out) < 8:
        out.append(a)
        a = words(F, a + 0x18, 1)[0]
    return out


def report(F, tag, other):
    g = words(F, LIST, 5)
    lines = [f"{tag} f{F.cons[0].frames} list +0 {g[0] & 0xffff:#x} +4 {g[1]} +8 {g[2]} "
             f"+c {g[3]:#x} +10 {g[4]:#x} queued {' '.join(hex(a) for a in alarms(F))}"]
    for name, a in (("staging", STAGING), ("other", other)) if other else ():
        w = words(F, a, 10)
        lines.append(f"  {name} {a:#x} +0 {w[0]:#x} +4 {w[1]:#x} +8 {w[2]:#x} +c {w[3]} "
                     f"+10 {w[4] & 0xffff:#x} +12 {w[4] >> 16:#x} +14 {w[5]:#x} +18 {w[6]:#x} "
                     f"+1c {w[7]} +20 {w[8]} +24 {w[9]}")
    with open(os.path.join(OUT, "vcalarm.log"), "a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def shot(F, tag):
    from PIL import Image
    con = F.cons[0]
    px = bytes(con.screen())
    Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
        os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))


def watch(F, tag, other):
    for _ in range(4):
        report(F, tag, other)
        F.run(30)


def play(F):
    import dqix_flows
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "vcalarm.log"), "w").close()
    F.run(10)
    report(F, "boot", None)
    F.run(dqix_flows.T["power_on_to_title"] - 10)
    other = next(a for a in alarms(F) if a != STAGING)
    shot(F, "title")
    watch(F, "normal", other)
    F.cons[0].write(STAGING + 0x1C, struct.pack("<I", 0))
    report(F, "poked staging +1c=0", other)
    watch(F, "after-1c", other)
    shot(F, "after-1c")
    F.cons[0].write(other + 0x24, struct.pack("<I", 1))
    report(F, "poked other +24=1", other)
    watch(F, "after-24", other)
    shot(F, "after-24")
