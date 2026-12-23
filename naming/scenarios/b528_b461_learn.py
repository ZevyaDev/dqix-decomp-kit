import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import b528_lib as LIB

SRC = LIB.load("b461_learn")
START = SRC.START


def play(F):
    LIB.watch(F, "b461_learn")
    SRC.play(F)
