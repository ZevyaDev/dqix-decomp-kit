import b507_lib

START = {"save": "saves/story/038 - Drak.sav",
         "state": "states/ladder.mst"}


def play(F):
    R = b507_lib.Run(F, "updown")
    R.idle(20)
    R.shot("bottom")
    R.climb("Up", "D08M06", "D08M05")
    R.shot("top")
    R.climb("Down", "D08M05", "D08M06")
    R.shot("back")
