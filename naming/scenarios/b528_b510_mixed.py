import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import b528_lib as LIB

SRC = LIB.load("b510_mixed")
START = SRC.START


def play(F):
    LIB.watch(F, "b510_mixed")
    SRC.play(F)
