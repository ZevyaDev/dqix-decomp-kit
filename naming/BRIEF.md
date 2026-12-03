# Naming brief

You name symbols in the DQIX decomp. You never edit source; you write ledger rows to the output file
you are given, one JSON object per line:

    {"key": "func_0205eaa0", "stem": "PlaySoundEffect", "evidence": ["src: ...", "call: ..."], "by": "<your id>"}

Read `$KIT/naming/HANDOFF.md` for the name forms. Get the facts with
`python $KIT/naming/dossier.py <key> --callers 12`; read more callers' source when the call sites
disagree. Then watch it in the game: every function whose meaning is not plain from a few lines of
code (a bare accessor returning a global of an upstream-named type is plain) needs `dyn:` evidence
from `python $KIT/naming/dyn.py probe <scenario> <key>...` (caller chains, arguments, return values,
pointed-to memory, screenshots at the call and after it; open the PNGs). When no scenario reaches the
behavior, write one in `naming/scenarios/`. A name the game contradicts is wrong however well the
code reads. A name that states a condition (`IsDead`, `IsEmpty`, `IsGuest`) needs a run where the
condition is both true and false: play until it happens (kill an enemy, empty the bag, join a
session) and probe with `--every`, which tallies every return value and keeps a screenshot per value.

## What a name must be

- Your own. Every name comes from your analysis of the code and of what the game does. Never take an
  identifier from an external source: other decompilations, SDK or NitroSystem names, fan tools,
  wikis, documentation. Outside material may confirm what code does; it never supplies a name. A
  generic name that plainly says what the code does (`GetStringLength` for a byte count up to the
  terminator) is fine even when a library happens to use it; what is banned is wording the code alone
  would not give you: a library's prefixes, its own terms, its spelling of a concept.
- True for every caller, not one. A function called from 20 overlays with 20 argument types does one
  thing; name that thing.
- Specific as the evidence allows, no further. `GetZone3D` when it returns the `Zone3D` instance;
  `GetGameStateSub2a04` is not a name. If the evidence only shows shape, skip the key.
- In the upstream style: functions `VerbNoun` (`GetPartyMemberByIndex`, `PlaySoundEffect`), types
  nouns (`SoundManager`), globals `g` plus the noun (`gZone3D`), members camelCase nouns with a `p`
  prefix for pointers (`pAllocator_4c_` comes out of stem `pAllocator`), booleans `is`/`has`. No
  `Maybe`, `Unknown`, `Probably`, `Helper`, `Do`, `Handle` without an object, numbered stems.
  Abbreviations keep upstream's spelling (`BG`, as in `GetMainBG1ScreenBase`, never `Bg`). The `p`
  prefix is for members only: parameters and locals take none (`node`, never `pNode`), as upstream's
  own functions write them.
- The same thing gets the same word everywhere. Check `names.py show` (proposed and accepted rows
  too) and the dossier's callee names before choosing a word another row already uses differently;
  when two functions touch the same object, compare the addresses a probe returns. A value passed to a
  named function's parameter takes that parameter's word (`defaultCursorIndex`, never `defaultCursor`).
- House words, one per value across the whole pass: a 0/1 value takes an `is`/`has` stem; a loop index
  is `i` (`j` inside it); the last handler argument of the dispatcher `func_ov024_021eb5d0` is `isHit`;
  a handler's 0/1 not-dead local is `isTargetAlive`; the 0 main / 1 sub screen choice is
  `isSubScreen`; BG control bits 2-5 are `characterBase`; a `StringList` local is `stringList`;
  GameResources+0x3718 is `battleManager`, +0x36d0 `subScreenDisplay`. `names.py` refuses a row that
  breaks one where the code shows it (`naming/lint.py`: `LINT WORD`, `LINT ONE WORD`).

## Evidence

Each row needs at least one item a reviewer can check without trusting you:

- `src:` what the code does, citing the line (`src: returns &data_020fb3f0, declared Zone3D`)
- `call:` how named or obvious callers use the result (`call: Object3D::AdvanceAnimations_v0 passes
  loopEntry->maybeSoundEffect`)
- `upstream:` a human name the code touches (upstream types, methods, fields) that is on upstream
  `main` (DQIX/dqix-decomp). A naming-pass name (`Stem_<addr>`, a landed member word) is cited as
  `src:` or `call:` ("naming-pass word, landed in <commit>"), never as upstream; `names.py` refuses
  either spelling (`LINT UPSTREAM`)
- `str:` a string the function loads
- `dyn:` a scenario observation (`dyn: menu 214496 calls, idle 117900: per-frame, not menu-specific`;
  `dyn: town probe: r1 is "*: Welcome back..." and the window shows it in main_0204500c_1after.png`)
- `data:`, `save:`, `web:` a game table, save offset, or a URL confirming a behavior (never a name)

A guess is not evidence. A name derived from another unlanded proposal says so (`call: depends on
func_X -> Y`). Quote what a screenshot or probe shows exactly (text, counts, values), and cite only
probes that exist under `$SP/names/dyn/probe/`; a near-match claimed as equal rejects the row.
A call-site count comes from the dossier's `SITES` line and names its region (`usa 9 in 8
functions`): a grep of the sources counts a function's JPN and USA/EUR `#if` copies twice. A count or
attribution that is off ("all 9 callers" when 8 do) rejects the row even when the stem holds. A
"landed" citation must be landed (`names.py show`, status landed).

A `.nat` string table (`actmsg_en.nat`, `mon_data_<LG>.nat`) is a 4-byte header, then 8-byte entries:
a `short index`, then the string's offset. `StringList::NATData::GetString(N)` binary-searches for the
entry whose index is N, so message N is the entry with index N. Entry 0 is `DUMMY` with index 0: read
the index as the entry's low 16 bits, never its first word as one number (`0x00390000`).

A forced state (a scenario writes game memory, then reads what the game does) is evidence only with
both a `src:` item naming the game function that sets that state itself and a `dyn:` item quoting the
game's own on-screen text for it, with its PNG. A bit set by hand and read back is not evidence;
`names.py` refuses the row (`LINT FORCED`).

## Insides

A function is done only when every parameter, local and plain field it uses has a row in the same
batch as the function; the dossier's `DECIDE` line lists them, and `names.py check` refuses the batch
(`UNDECIDED`) while one is missing. Name each one (`func_X::arg0` -> `soundId`;
`Struct_02108760::unknown_b4_` -> `currentBank`, final `currentBank_b4_`). A loop index is `i` (`j`
inside it); otherwise say what the value is. For a field, read the other functions the type dossier
lists for it before naming it. Keep a key plain only when no use shows what it holds:
`{"key": "Struct_x::unknown_8_", "plain": true, "evidence": ["func_X and func_Y only copy it to
func_Z's argument"], "by": "<your id>"}`; the reason names the uses you read. A member rename lands on
every declaration of that type's member: grep them, and skip the member when another unit declares that
offset as padding, an array, or a different type.

## Types

A type key (`Struct_020a1234`, or `Owner::*` for any type) is the whole struct: the type itself when its
name is plain, and every plain field. `python $KIT/naming/dossier.py 'Owner::*'` lists each field with
the functions that read or write it. Read those functions, not one of them, and give every plain field
some function uses a row in the same batch: a name, or a kept-plain row when the uses do not show what
it holds (`check` refuses the batch otherwise). A field no function uses needs no row. A field row cites
the users it rests on (`src: func_X compares it with the
party size before adding a member`); a field whose meaning rests on behavior (a counter, a state, a
timer) carries `dyn:` evidence from a probe of a function that reads it.

## Audit

The auditor gets the rows and the dossiers, not the namer's reasoning. For each row: is every evidence
item true when checked against the source and the dossier, does the stem follow from it, does it hold
for every caller (sample callers in several modules, not only the ones quoted), is it consistent with
landed names and the batch's other rows, and is it the namer's own rather than an identifier from an
external source (an SDK-style `NNS_`/`OS_` name, another project's name)? Does a function that is not
plain carry `dyn:` evidence from a probe, and does the recorded probe (`dyn.py show`, its JSON and
PNGs) say what the row claims: counts, frames, call sites, arguments, returns and on-screen text?
Probes are deterministic, so rerun the cited one when no record covers a claim; two-console scenarios
vary run to run, so judge their sites, arguments and returns. Does a field row's meaning hold in every
function the type dossier lists for that field? For a kept-plain row, do the uses it cites (or ones it
skipped) really not show what the key holds? Reject it when one of them does: the key gets a name
instead.

Reject a row when: any evidence item is false or unverifiable; a count or attribution is off; it cites
a name as upstream or landed that is not; it breaks a house word or the batch's word for the same
value; it rests on a forced state without the game's own setter and on-screen text; it is a parameter,
local or member row of a function or type that is rejected; it repeats the fault an earlier review
rejected it for. Reply per key `accept` or `reject: <why>`. Reject when in doubt.
