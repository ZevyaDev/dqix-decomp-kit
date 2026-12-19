import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import b528_lib as LIB

SRC = LIB.load("b457_questbattle")
START = SRC.START


def play(F):
    LIB.watch(F, "b457_questbattle")
    SRC.play(F)
