import importlib.util
import os
import struct

_spec = importlib.util.spec_from_file_location("b601I_lib", os.path.join(os.path.dirname(os.path.abspath(__file__)), "b601I_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

START = {"save": "states/host.sav", "state": "states/inn.0.mst"}
SLOTS = 0x2C8D


def sample(con):
    obj = L.game_object(con, 0)
    if not obj:
        return
    b = bytes(con.read(obj + 0x178, 0x24))
    task, extra_task = struct.unpack_from("<i", b, 8)[0], struct.unpack_from("<i", b, 0x1C)[0]
    name = L.animation_name(con, obj)
    value = (b[:8], b[0xC:0xF], task >= 0, extra_task >= 0, name)
    text = (f"ids {list(b[:4])} count {b[4]} index {b[5]} step {b[6]} +17f {b[7]} task {task} +194 {extra_task} "
            f"+184 {b[0xC]} +185 {b[0xD]} +186 {b[0xE]} anim '{name}'")
    yield "gesture", value, text, f"step{b[6]}_{name or 'none'}"


def gesture(F, key, frames):
    F.hold(0, ["B"], 10)
    F.hold(0, ["B", key], 4)
    F.hold(0, ["B"], 10)
    F.run(frames)


def actions(F):
    F.run(60)
    gesture(F, "Up", 240)
    gesture(F, "Right", 180)
    F.hold(0, ["A"], 4)
    F.run(150)
    gesture(F, "Down", 900)


def play(F):
    L.watch(F, actions, sample, "gesture")
