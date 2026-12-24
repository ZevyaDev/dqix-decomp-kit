import importlib.util
import os
import struct

import kitpaths

_spec = importlib.util.spec_from_file_location("b601I_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601I_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

B = L.load("battle")
START = B.START
CAMERA = L.GAME_STATE + 0x3B0
BONE_CAMERA_FLAG = 0x10
FOLLOWER = 1


def play(F):
    con = F.cons[0]
    out = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b602", "O", "bonecam"))
    os.makedirs(out, exist_ok=True)
    for _ in range(120):
        if B.byte(F, B.BATTLE):
            break
        F.hold(0, ["Left"], 4)
    armed, stopped = None, False
    with open(os.path.join(out, "bonecam.log"), "w", encoding="utf-8", newline="\n") as log:
        for _ in range(240):
            F.run(1)
            camera = L.u32(con, CAMERA)
            if not L.in_ram(camera):
                continue
            flags = L.u32(con, camera)
            tracked = L.u32(con, camera + 0x21C)
            log.write(f"f{con.frames} camera {camera:#x} +0 {flags:#x}")
            if flags & BONE_CAMERA_FLAG and L.in_ram(tracked):
                follower = L.u32(con, camera + 0x220)
                bones = [bytes(con.read(camera + at, 16)).split(b"\0")[0].decode("latin-1") for at in (0x224, 0x234, 0x244)]
                anchor = struct.unpack("<i", bytes(con.read(camera + 0x260, 4)))[0]
                counter, flag = bytes(con.read(camera + 0x264, 2))
                eye = struct.unpack("<iii", bytes(con.read(camera + 4, 12)))
                target = struct.unpack("<iii", bytes(con.read(camera + 0x10, 12)))
                log.write(f" tracked {tracked:#x} follower {follower:#x} bones {bones} anchor {anchor} +264 {counter} +265 {flag} "
                          f"eye {eye} target {target}")
                if L.in_ram(follower):
                    position = struct.unpack("<iii", bytes(con.read(follower + 0x44, 12)))
                    yaw = struct.unpack("<i", bytes(con.read(follower + 0x54, 4)))[0]
                    log.write(f" follower position {position} yaw {yaw}")
                if armed is None:
                    con.write(camera + 0x244, bytes(con.read(camera + 0x224, 16)))
                    con.write(camera + 0x220, struct.pack("<I", L.game_object(con, FOLLOWER)))
                    armed = con.frames
                    log.write(" | wrote +0x220 = party member 1 and +0x244 = the name at +0x224")
                elif not stopped and con.frames - armed >= 24:
                    con.write(camera + 0x265, b"\x01")
                    stopped = True
                    log.write(" | wrote +0x265 = 1")
            log.write("\n")
