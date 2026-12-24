import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b507_lib

START = {"save": "saves/story/038 - Drak.sav",
         "state": "states/ladder.mst"}


def play(F):
    R = b507_lib.Run(F, "pause")
    R.idle(20)
    R.enter("Up")
    R.hold(["Up"], 8)
    R.idle(6)
    R.hold(["Down"], 6)
    R.idle(4)
    R.touch_drag(128, 140, 100, 10)
    R.idle(4)
    R.touch_drag(128, 100, 140, 6)
    R.idle(4)
    R.climb("Up", "D08M06", "D08M05")
    R.idle(150)
    R.enter("Down")
    R.hold(["Down"], 8)
    R.hold(["Up"], 6)
    R.idle(4)
    R.touch_drag(128, 100, 140, 10)
    R.idle(4)
    R.climb("Down", "D08M05", "D08M06")
    R.idle(150)
