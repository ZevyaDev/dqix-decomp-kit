import os
import struct
import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b14", "O1", "dqvcwfc"))
WATCH = {
    "e580": 0x0224E580,
    "e588": 0x0224E588,
    "e590": 0x0224E590,
    "e53c": 0x0224E53C,
}
FRAMES = 3600


def play(F):
    from PIL import Image
    import dqix_flows
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "connect.log"), "w", encoding="utf-8", newline="\n")

    def u32(a):
        return struct.unpack("<I", bytes(con.read(a, 4)))[0]

    def shot(name):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames}_{name}.png"))

    def state():
        parts = []
        for name, addr in WATCH.items():
            value = u32(addr)
            parts.append(f"{name}={value:08x}")
            if name == "e580" and 0x02000000 <= value < 0x02400000:
                parts.append(f"e580+2c={u32(value + 0x2c)}")
            if name == "e588" and 0x02000000 <= value < 0x02400000:
                parts.append(f"e588+0={u32(value)}")
        return " ".join(parts)

    last = None
    F.run(30)
    if "Sellma" not in F.go_npc(0, dqix_flows.NPC["Sellma"]):
        raise RuntimeError("b14O1_dqvc_connect: Sellma did not answer")
    F.run(60)
    for n in range(4):
        F.hold(0, ["A"], 3)
        F.run(90)
    shot("question")
    log.write(f"{con.frames} press A (Yes on 'Connect to Nintendo Wi-Fi Connection?')\n")
    F.hold(0, ["A"], 3)
    for i in range(FRAMES):
        F.run(1)
        now = state()
        if now != last:
            log.write(f"{con.frames} {now}\n")
            last = now
        if i % 120 == 0:
            shot(f"t{i:05d}")
    shot("end")
    log.close()
