import os
import shutil
import tempfile

import kitpaths

START = {"save": "states/host.sav", "state": "states/mp_joined.0.mst"}
PLAY = kitpaths.PLAY
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b505", "callupmp"))
OBJ = 0x02388BAC
KEYS = [("A", 120), ("A", 180), ("Down", 30), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150), ("A", 150),
        ("Up", 30)]
AFTER = [("A", 150), ("A", 150), ("A", 150)]


def play(F):
    import dqix_flows
    from melonds_mcp.native import Console
    from PIL import Image

    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n")
    work = tempfile.mkdtemp(prefix="dyn_guest_")
    guest = Console(nickname="NamingGuest")
    host = F.cons[0]

    def run(frames):
        for _ in range(frames // 10):
            F.run(10)

    def shot(tag):
        for n, c in enumerate(F.cons):
            px = bytes(c.screen())
            Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
                os.path.join(OUT, f"f{host.frames:05d}_con{n}_{tag}.png"))

    def line(tag):
        u = lambda a, n=1: int.from_bytes(bytes(host.read(a, n)), "little", signed=True)
        owners = [u(0x020F384C + 0x964 * i + 0x568, 2) for i in range(4)]
        log.write(f"f{host.frames} {tag} screen {u(OBJ + 0x4A3)} state {u(OBJ + 0x4A4)} hubStep {u(OBJ + 0x4BC)} "
                  f"slot {u(OBJ + 0x4A2)} selected {u(OBJ + 0x480, 2)} owners {owners} "
                  f"wireless {u(0x020FEFEC, 4)}\n")

    try:
        save = os.path.join(work, "guest.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "guest.sav"), save)
        guest.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        guest.load_state(os.path.join(PLAY, "states", "mp_joined.1.mst"))
        F.cons.append(guest)
        run(30)
        for _ in range(3):
            if "Patty" in F.go_npc(0, dqix_flows.NPC["Patty"]):
                break
            F.hold(0, ["Down"], 20)
            run(20)
        for n, (key, wait) in enumerate(KEYS):
            F.hold(0, [key], 3)
            run(wait)
            shot(f"p{n:02d}{key}")
            line(f"p{n:02d}{key}")
        F.hold(0, ["A"], 3)
        run(150)
        line("selected")
        F.hold(0, ["A"], 3)
        for n in range(40):
            run(10)
            line("callup")
            if n % 10 == 0:
                shot(f"c{n:03d}")
        for n, (key, wait) in enumerate(AFTER):
            F.hold(0, [key], 3)
            run(wait)
            shot(f"a{n:02d}{key}")
            line(f"a{n:02d}{key}")
    finally:
        log.close()
        if guest in F.cons:
            F.cons.remove(guest)
        guest.close()
        shutil.rmtree(work, ignore_errors=True)
