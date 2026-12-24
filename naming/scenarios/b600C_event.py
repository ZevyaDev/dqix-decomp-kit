import importlib.util
import os

_spec = importlib.util.spec_from_file_location("b600C_lib", os.path.join(os.path.dirname(__file__), "b600C_lib.py"))
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)
E = L.load("event")
START = E.START
EVENT = L.resource(0x3734)
FIELDS = [("isFinished", EVENT, 1, 1), ("isQueued", EVENT, 2, 1), ("eventId", EVENT, 8, 2), ("state", EVENT, 0xA, 2),
          ("loadTask", EVENT, 0x74, 4), ("isZoneEntryEvent", EVENT, 0x9C, 1), ("cc", EVENT, 0xCC, 4),
          ("isChainedEvent", EVENT, 0xFD, 1), ("ff", EVENT, 0xFF, 1)]


def play(F):
    watch = L.Watch(F, "event", FIELDS)
    try:
        E.play(F)
    finally:
        watch.close()
