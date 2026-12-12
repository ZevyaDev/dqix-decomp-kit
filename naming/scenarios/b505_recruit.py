import os

import kitpaths

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b505", "recruit"))
OBJ = 0x02388BAC
DROP = [("A", 120), ("A", 180), ("Down", 30), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150)]
PART = [("Down", 30), ("Down", 30), ("Down", 30), ("A", 150), ("A", 150), ("A", 150),
        ("Up", 40), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("Down", 30), ("Down", 30),
        ("A", 150), ("A", 150), ("A", 3)]
CREATE = [("Wait", 900), ("A", 150), ("A", 150), ("A", 150), ("A", 200), ("A", 200), ("A", 200), ("Right", 60),
          ("A", 200), ("A", 200), ("Start", 90), ("A", 200), ("A", 200), ("A", 200), ("A", 200), ("A", 200),
          ("A", 200), ("A", 200), ("A", 200), ("A", 200)]
AFTER = [("A", 200), ("A", 200), ("A", 200), ("A", 200)]


def play(F):
    import dqix_flows
    from PIL import Image
    con = F.cons[0]
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n")

    def shot(tag):
        px = bytes(con.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{con.frames:05d}_{tag}.png"))

    def line(tag):
        u = lambda a, n=1: int.from_bytes(bytes(con.read(a, n)), "little", signed=True)
        owners = [u(0x020F384C + 0x964 * i + 0x568, 2) for i in range(4)]
        log.write(f"f{con.frames} {tag} screen {u(OBJ + 0x4A3)} state {u(OBJ + 0x4A4)} hubStep {u(OBJ + 0x4BC)} "
                  f"slot {u(OBJ + 0x4A2)} selected {u(OBJ + 0x480, 2)} owners {owners}\n")

    F.run(30)
    for _ in range(3):
        if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
            break
        F.hold(0, ["Down"], 20)
        F.run(20)
    for n, (key, wait) in enumerate(DROP + PART[:-1]):
        F.hold(0, [key], 3)
        F.run(wait)
        line(f"s{n:02d}{key}")
    shot("vocation")
    F.hold(0, ["A"], 3)
    for n, (key, wait) in enumerate(CREATE + AFTER):
        if key != "Wait":
            F.hold(0, [key], 3)
        for _ in range(wait):
            F.run(1)
            if n % 1 == 0 and _ % 5 == 0:
                line(f"c{n:02d}{key}")
        shot(f"c{n:02d}{key}")
    log.close()
