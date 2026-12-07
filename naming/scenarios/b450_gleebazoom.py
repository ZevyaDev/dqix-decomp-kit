import importlib.util
import os
import struct

import kitpaths

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("b450_zoneload", os.path.join(HERE, "b450_zoneload.py"))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)

START = {"save": "saves/story/036 - Arrival at Gleeba.sav"}
OUT = A.OUT = kitpaths.fresh(os.path.join(kitpaths.SP, "names", "b450", "gleebazoom"))


def camera(L):
    cam = L.u32(A.GAME_STATE + 0x3B0)
    zoom = bytes(L.con.read(cam + 0x2C4, 4)) if 0x02000000 <= cam < 0x02800000 else b""
    return cam, zoom


def zoom_test(F, L, tag):
    cam, zoom = camera(L)
    L.note(f"{tag}: zone {A.zone(L.con)} camera {cam:#x} +2c4 {zoom.hex()}")
    L.shot(f"{tag}_before")
    L.con.set_keys(["B"])
    for i in range(60):
        F.run(1)
        if i in (0, 29, 59):
            cam, zoom = camera(L)
            L.note(f"{tag}: B held {i + 1} frames: +2c4 {zoom.hex()}")
    L.shot(f"{tag}_b_held")
    L.con.set_keys([])
    F.run(60)
    cam, zoom = camera(L)
    L.note(f"{tag}: B released 60 frames: +2c4 {zoom.hex()}")
    L.shot(f"{tag}_released")


def play(F):
    import dqix_flows
    L = A.Logger(F, "gleebazoom")
    dqix_flows.boot_all(F)
    F.run(300)
    for _ in range(4):
        F.hold(0, ["B"], 3)
        F.run(60)
    F.run(120)
    zoom_test(F, L, "church")
    start = A.zone(L.con)
    for _ in range(150):
        F.hold(0, ["Down"], 4)
        if A.zone(L.con) != start:
            break
    F.run(300)
    zoom_test(F, L, "gleeba")
