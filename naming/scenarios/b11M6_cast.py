"""b11M6_buffs with one chosen spell or ability: B11M6_CAST="member:page:row[:ability]" (member 0-3 in command
order, i.e. Kheg, Garrek, Natalia, Melanie; page and row as b11M6_buffs counts them) uses it while the other
three defend. Default "3:1:1" (Melanie's spell page 1, row 1)."""
import importlib.util
import os

_fields = os.environ.get("B11M6_CAST", "3:1:1").split(":")
MEMBER, PAGE, ROW = (int(x) for x in _fields[:3])
KIND = _fields[3] if len(_fields) > 3 else "spell"  # "spell" or "ability", as b11M6_buffs plans name them
os.environ["B11M6_SET"] = f"cast{MEMBER}{PAGE}{ROW}{'a' if KIND == 'ability' else ''}"
_spec = importlib.util.spec_from_file_location("b11M6_buffs", os.path.join(os.path.dirname(__file__), "b11M6_buffs.py"))
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
_round = [("defend",)] * 4
_round[MEMBER] = (KIND, PAGE, ROW)
# B11M6_ROUNDS (default 2): later rounds can pick a different spell, since the battle menu reopens
# where each member's cursor was left; 1 round casts exactly the chosen spell.
M.PLANS[os.environ["B11M6_SET"]] = [list(_round)] * int(os.environ.get("B11M6_ROUNDS", "2"))

START = M.START
play = M.play
