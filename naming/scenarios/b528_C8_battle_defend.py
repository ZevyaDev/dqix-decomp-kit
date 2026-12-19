import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import b528_lib as LIB

SRC = LIB.load("C8_battle_defend")
START = SRC.START


def play(F):
    LIB.watch(F, "C8_battle_defend")
    SRC.play(F)
