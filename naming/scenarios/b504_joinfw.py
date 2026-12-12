import os
import shutil
import struct
import tempfile

import kitpaths

START = {"save": "states/guest.sav", "state": "states/found_world.1.mst"}
PLAY = kitpaths.PLAY
OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b504", "joinfw"))
OBJ = 0x02388BAC
LINK = 0x021015A0
WIRELESS = 0x020FEFEC


def play(F):
    import dqix_flows
    from melonds_mcp.native import Console
    from PIL import Image

    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "run.log"), "w", encoding="utf-8", newline="\n")
    work = tempfile.mkdtemp(prefix="dyn_host_")
    host = Console(nickname="NamingHost")
    guest = F.cons[0]

    def watch(tag, frames):
        for _ in range(frames // 20):
            F.run(20)
            b = bytes(guest.read(OBJ + 0x484, 0x28))
            count = struct.unpack("<h", bytes(guest.read(OBJ + 0x226, 2)))[0]
            flags = struct.unpack("<I", bytes(guest.read(OBJ + 0x464, 4)))[0]
            link = struct.unpack("<i", bytes(guest.read(LINK + 0x10, 4)))[0]
            layout = struct.unpack("<I", bytes(guest.read(OBJ + 0x324, 4)))[0]
            cursor = struct.unpack("<h", bytes(guest.read(layout + 0x36, 2)))[0] if 0x02000000 <= layout < 0x02400000 else -1
            entry = bytes(guest.read(OBJ, 0x37))
            log.write(f"f{guest.frames} {tag} screen {b[0x1f]} state {b[0x20]} message {struct.unpack_from('<h', b, 0)[0]} "
                      f"windowId {struct.unpack_from('<h', b, 4)[0]} cursor {struct.unpack_from('<h', b, 0x12)[0]} "
                      f"selected {struct.unpack_from('<h', b, 0x14)[0]} page {guest.read(OBJ + 0x4A0, 1)[0]} "
                      f"layoutCursor {cursor} count {count} entry0 {entry[0]:#04x} flags {flags:#x} link {link} found {guest.read(WIRELESS + 0xC, 1)[0]}\n")
        log.flush()

    def shot(tag):
        px = bytes(guest.screen())
        Image.frombuffer("RGBA", (256, 384), px, "raw", "BGRA", 0, 1).convert("RGB").save(
            os.path.join(OUT, f"f{guest.frames:05d}_{tag}.png"))

    try:
        save = os.path.join(work, "host.sav")
        shutil.copyfile(os.path.join(PLAY, "states", "host.sav"), save)
        host.load_rom(os.path.join(kitpaths.REPO, "extract", "baserom_dqix_usa.nds"), save=save)
        host.load_state(os.path.join(PLAY, "states", "found_world.0.mst"))
        F.cons.append(host)
        watch("start", 60)
        shot("list")
        dqix_flows.advance(F, 0, 1, 20)
        watch("select", 200)
        shot("prompt")
        dqix_flows.advance(F, 0, 1, 20)
        watch("yes", 160)
        shot("yes")
        for n in range(40):
            if guest.read(OBJ + 0x4A3, 1)[0] == 6:
                break
            watch(f"w{n}", 20)
        shot("joined")
    finally:
        log.close()
        if host in F.cons:
            F.cons.remove(host)
        host.close()
        shutil.rmtree(work, ignore_errors=True)
