"""Refuse a naming row whose evidence or word a review would send back.

    python naming/lint.py FILE [--tree DIR]    lint every row of FILE (JSON lines, or a pull request body)

CLAUSE: a stated fact the game contradicts (CLAUSES). UPSTREAM: an `upstream:` item that names nothing
on upstream main, or a name ending in an address that upstream main does not have. WORD: the house word
for a value (WORDS), `is`/`has` for a 0/1 value, `i`/`j`/`k` for a loop index, `stringList` for a
StringList. ONE WORD: a parameter or local passed straight to a named parameter of another function;
a kept-plain one is named by that use, a named one takes that word. FORCED: a state name whose `dyn:`
run comes from a scenario that writes game memory needs the game function that sets the state and a
screenshot of the game's own text. names.py add, plain and import refuse a row this flags; names.py
check flags the accepted batch. Exit 1 when a row is flagged.
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitpaths
import namerules

SCENARIOS = os.path.join(kitpaths.KIT, "naming", "scenarios")

CLAUSES = (
    (re.compile(r"(?i)\bkey\s*(?:N\s*\+\s*1|=\s*(?:index|id|N)\s*\+\s*1)|\bindex N is the entry with key N\s*\+\s*1"),
     "a .nat string N is the entry whose key is N (StringList::NATData::GetString binary-searches "
     "TableEntry.index == N)"),
)

WORDS = (
    ("isHit", re.compile(r"::arg6$"), re.compile(r"\bfunc_ov024_021eb5d0\b"),
     "the dispatcher func_ov024_021eb5d0's last handler argument"),
    ("characterBase", re.compile(r"::"),
     re.compile(r"(?i)\bbits? 2-5 of (?:the )?(?:sub )?BG|\bBG\w*CNT\w* bits? 2-5\b"),
     "BG control bits 2-5"),
)
STEM_WORDS = {"engine": ("isSubScreen", "the 0 main / 1 sub screen choice")}
HOUSE_WORDS = {w for w, *_ in WORDS} | {w for w, _ in STEM_WORDS.values()} | {"stringList"}
FLAG_EVIDENCE = re.compile(r"(?i)^src: (?:a |the )?(?:0 or 1|1 or 0|0/1)\b|\bresult of\b[^;]*\breturns "
                           r"(?:whether|[01] (?:when|if)\b[^;]*\belse [01]\b)")
FLAG_STEM = re.compile(r"(?:is|has)[A-Z0-9]")
ZERO_ONE = re.compile(r"0|1|true|false|TRUE|FALSE|!\s*[\w(][^;]*"
                      r"|[^;?]*(?:==|!=|<=|>=|(?<![<>-])>(?![>=])|(?<!<)<(?![<=]))[^;?]*")
BOOL_TYPES = {"bool", "CBool", "BOOL"}
LOOP_STEMS = {"i", "j", "k"}
STATE_STEM = re.compile(r"(?:Is|Has|is|has)[A-Z0-9]")
POKES = re.compile(r"\bcon\.write\(|\.put\(|\bpoke\(|\.set_reg\(")
POKED = re.compile(r"(?i)\bPOKES?\b|\bpoked?\b|\bby hand\b|scenario's own\b[^;]*\bwrites?\b")
SOURCE_WORDS = (
    ("characterBase", r"&\s*0x43\s*\)[^;]*\(\s*{slot}\s*<<\s*(?:0x)?2\s*\)", "BG control bits 2-5"),
)
SETTER = re.compile(r"\bsets?\b|\bsetter\b|\bwrites?\b")
FUNCTION_NAME = re.compile(r"\b(?:func_(?:ov\d{3}_)?[0-9a-f]{8}|[A-Z]\w*_(?:ov\d{3}_)?[0-9a-f]{8}|\w+::\w+)\b")
SCREEN_TEXT = re.compile(r"\.png\b[^;]*['\"]|['\"][^'\"]{3,}['\"][^;]*\.png\b")
CODE_TOKEN = re.compile(r"`(\w+)`|\b(\w*[a-z0-9][A-Z_]\w*|_\w+|[A-Z]\w*_\w*)\b")
PATH = re.compile(r"[\w./-]+\.(?:cpp|c|h|hpp|s|inc)\b")
MEMBER_OF = re.compile(r"\b(\w+)::(\w+)\b")
UPSTREAM_SAYS = re.compile(r"\bupstream (?:names?|calls?|spells?)\b")
CALL = re.compile(r"\b([A-Za-z_]\w*)\s*\(")
CAST = re.compile(r"^\(\s*(?:const\s+)?[A-Za-z_][\w\s:<>]*\**\s*\)\s*")
TYPE_WORDS = {"unsigned", "signed", "short", "long", "const", "volatile", "struct", "enum", "union", "class"}
KEYWORDS = {"if", "while", "for", "switch", "return", "sizeof", "else", "do"}


def kind_of(key, stem):
    if stem is None:
        return "plain"
    return namerules.final(key, stem)[0]


def split_args(text):
    out, depth, cur = [], 0, ""
    for c in text:
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if c == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
    if cur.strip():
        out.append(cur.strip())
    return out


def bare(arg):
    arg = arg.strip()
    while True:
        m = CAST.match(arg)
        if not m or m.end() == len(arg):
            return arg
        arg = arg[m.end():].strip()


def closing(text, i):
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "(":
            depth += 1
        elif text[j] == ")":
            depth -= 1
            if depth == 0:
                return j
    return -1


def calls(body):
    for m in CALL.finditer(body):
        if m.group(1) in KEYWORDS:
            continue
        end = closing(body, m.end() - 1)
        if end > 0:
            yield m.group(1), split_args(body[m.end():end]), m.start()


def param_names(text, callee):
    for m in re.finditer(rf"\b{re.escape(callee)}\s*\(", text):
        line = text[text.rfind("\n", 0, m.start()) + 1:m.start()]
        if not line.strip() or re.search(r"[=(;,!&|?]|\breturn\b|\belse\b|->|\.\s*$", line):
            continue
        end = closing(text, m.end() - 1)
        if end < 0:
            continue
        names = []
        for p in split_args(text[m.end():end]):
            words = re.findall(r"[A-Za-z_]\w*", p.split("=")[0])
            names.append(words[-1] if len(words) > 1 and words[-2] not in TYPE_WORDS else None)
        if any(names):
            return names
    return None


def declared_type(body, slot):
    head = body[:body.find("{")] if "{" in body else ""
    for text in (head, body):
        m = re.search(rf"([A-Za-z_][\w:<>]*)\s*\**\s*&?\s*\b{slot}\b\s*(?:[,;=)\[])", text)
        if m and m.group(1) not in KEYWORDS:
            return m.group(1)
    return None


def is_shared_name(body, slot):
    return len({" ".join(m.group(1).split()) for m in re.finditer(
        rf"[;{{}}\n]\s*((?!return\b)[A-Za-z_][\w:<>]*(?:\s+[A-Za-z_][\w:<>]*)*[\s*&]*?[\s*&])\s*{slot}\s*[;=\[]", body)}) > 1


def is_region_parameter(text, function, slot, callees):
    import dossier
    heads, passed = set(), []
    for body in dossier.definitions(text, function):
        start = body.find("(")
        params = split_args(body[start + 1:closing(body, start)])
        if any(re.search(rf"\b{slot}\s*$", p) for p in params):
            heads.add(tuple(re.sub(r"\s*\b\w+\s*$", "", p).strip() for p in params))
            passed.append(any(c in callees and slot in map(bare, args) for c, args, _ in calls(body)))
    return len(heads) > 1 and not all(passed)


def loop_counters(body):
    found = {}
    for m in re.finditer(r"\bfor\s*\(\s*((?:[A-Za-z_][\w\s]*\s+)?)((?:arg|var)\d+)\s*=\s*\d+\s*;[^;]*;\s*"
                         r"(?:\+\+|--)?\s*(\w+)\s*(?:\+\+|--|\+=\s*1\b|-=\s*1\b)?", body):
        if m.group(3) == m.group(2):
            found[m.group(2)] = found.get(m.group(2), False) or bool(m.group(1).strip())
    return found


def loop_index(body, slot):
    counters = loop_counters(body)
    if slot not in counters or slot.startswith("arg"):
        return False
    return counters[slot] or sum(1 for scoped in counters.values() if not scoped) == 1


def assigned(body, slot):
    out = []
    for m in re.finditer(rf"(?<![=!<>.>])\b{slot}\s*=(?!=)\s*", body):
        depth, j = 0, m.end()
        while j < len(body) and body[j] != ";" and depth >= 0 and not (depth == 0 and body[j] == ","):
            depth += {"(": 1, ")": -1}.get(body[j], 0)
            j += 1
        out.append(body[m.end():j - (depth < 0)].strip())
    return out


def is_arithmetic(value):
    outer = value.replace("->", ".")
    while (inner := re.sub(r"\([^()]*\)|\[[^\[\]]*\]", "_", outer)) != outer:
        outer = inner
    return not re.search(r"[=!<>]=|&&|\|\||(?<!<)<(?!<)|(?<!>)>(?!>)", outer) \
        and bool(re.search(r"\w\s*(?:[-+*/%]|<<|>>)\s*[\w(*]", outer))


def zero_one(body, slot):
    if re.search(rf"\b{slot}\s*(?:\+\+|--|[-+*/|&^]=)|(?:\+\+|--)\s*{slot}\b|&\s*{slot}\b", body):
        return False
    body = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', body)
    values = [re.sub(r"\w+_cast\s*<[^>]*>|<[\w\s:*]*>(?=\s*\()", " ", v) for v in assigned(body, slot)]
    if not values or not all(ZERO_ONE.fullmatch(v) and not is_arithmetic(v) for v in values):
        return False
    literal = {v.lower() for v in values if v.lower() in ("0", "1", "true", "false")}
    computed = [v for v in values if v.lower() not in ("0", "1", "true", "false")]
    return bool(computed) or {"0", "1"} <= literal or {"true", "false"} <= literal


class Linter:
    def __init__(self, tree=None, upstream=None, moved=None, scenarios=SCENARIOS):
        self.tree = tree or kitpaths.REPO
        self._upstream = upstream
        self.moved = moved or {}
        self.scenarios = scenarios
        self._graph = None
        self._texts = {}
        self._pokes = {}
        self._params = {}
        self._headers = None

    def upstream(self):
        if self._upstream is None:
            import gitread
            import prready
            git = ["git", "-C", self.tree]
            if subprocess.run(git + ["fetch", "-q", kitpaths.UPSTREAM_URL, kitpaths.UPSTREAM_BRANCH]).returncode:
                sys.exit(f"FETCH FAILED {kitpaths.UPSTREAM_URL} {kitpaths.UPSTREAM_BRANCH}")
            tip = subprocess.run(git + ["rev-parse", "FETCH_HEAD"], capture_output=True, text=True).stdout.strip()
            full, idents = prready.upstream_names(tip, self.tree)
            paths = prready.files(self.tree, tip, "src") + prready.files(self.tree, tip, "include")
            tokens = set()
            for text in gitread.blobs(self.tree, [f"{tip}:{p}" for p in paths]).values():
                tokens.update(re.findall(r"[A-Za-z_]\w*", text))
            self._upstream = full | idents | tokens
        return self._upstream

    def graph(self):
        if self._graph is None:
            from graph import Graph
            self._graph = Graph("usa", self.tree)
        return self._graph

    def body(self, function):
        name = self.moved.get(function, function)
        sym = self.graph().by_name.get(name)
        file = self.graph().source_file(sym) if sym else None
        if not file:
            return None, None
        if file not in self._texts:
            try:
                with open(os.path.join(self.tree, file), encoding="utf-8", errors="replace") as fh:
                    self._texts[file] = fh.read()
            except OSError:
                self._texts[file] = ""
        import dossier
        return dossier.definition(self._texts[file], name), self._texts[file]

    def params(self, text, callee):
        found = param_names(text, callee)
        if found is not None:
            return found
        if callee not in self._params:
            if self._headers is None:
                chunks = []
                for folder, _, files in os.walk(os.path.join(self.tree, "include")):
                    for name in files:
                        if name.endswith((".h", ".hpp", ".inc")):
                            with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as fh:
                                chunks.append(fh.read())
                self._headers = "\n".join(chunks)
            self._params[callee] = param_names(self._headers, callee) if callee in self._headers else None
        return self._params[callee]

    def word_is_shared(self, body, text, slot, callee, word):
        params = self.params(text, callee)
        return any(name == callee and param == word and bare(arg) != slot and namerules.SLOT.fullmatch(bare(arg))
                   for name, args, _ in calls(body) for arg, param in zip(args, params))

    def pokes(self, scenario):
        if scenario not in self._pokes:
            path = os.path.join(self.scenarios, f"{scenario}.py")
            try:
                with open(path, encoding="utf-8") as fh:
                    self._pokes[scenario] = bool(POKES.search(fh.read()))
            except OSError:
                self._pokes[scenario] = None
        return self._pokes[scenario]

    def clauses(self, row):
        return [f"CLAUSE {row['key']}: {why}" for item in row["evidence"] for pattern, why in CLAUSES
                if pattern.search(item)]

    def upstream_items(self, row):
        out = []
        for item in row["evidence"]:
            if not item.startswith("upstream:"):
                for part in item.split(";"):
                    if UPSTREAM_SAYS.search(part):
                        foreign = sorted({t for t in re.findall(r"\w+", part)
                                          if namerules.address_of(t) and t not in self.upstream()})
                        if foreign:
                            out.append(f"UPSTREAM {row['key']}: says upstream names it, but {', '.join(foreign)} "
                                       "is not on upstream main")
                continue
            text = PATH.sub(" ", item[len("upstream:"):])
            tokens = {a or b for a, b in CODE_TOKEN.findall(text)}
            tokens.update(t for pair in MEMBER_OF.findall(text) for t in pair)
            up = self.upstream()
            foreign = sorted(t for t in tokens if namerules.address_of(t) and t not in up
                             and not namerules.DEFAULT.fullmatch(t))
            if foreign:
                out.append(f"UPSTREAM {row['key']}: {', '.join(foreign)} not on upstream main; an upstream: item "
                           "cites upstream's own names, a naming-pass name goes in a src: or call: item")
            elif not tokens & up:
                out.append(f"UPSTREAM {row['key']}: names nothing on upstream main; an upstream: item cites "
                           "upstream's own names, a naming-pass name goes in a src: or call: item")
        return out

    def words(self, row, kind):
        key, stem, text = row["key"], row.get("stem"), "\n".join(row["evidence"])
        if kind not in ("member", "local", "plain"):
            return []
        out = []
        for required, key_re, evidence_re, why in WORDS:
            if stem != required and key_re.search(key) and evidence_re.search(text):
                out.append(f"WORD {key}: {why} is `{required}`")
        if stem in STEM_WORDS:
            required, why = STEM_WORDS[stem]
            out.append(f"WORD {key}: {why} is `{required}`")
        flag = any(FLAG_EVIDENCE.search(item) for item in row["evidence"])
        if stem and not out and not FLAG_STEM.match(stem) and flag:
            out.append(f"WORD {key}: {self.flag_word(stem)}")
        return out

    @staticmethod
    def flag_word(stem):
        return f"a 0/1 value takes an is/has stem (`is{stem[0].upper()}{stem[1:]}` or a has form)"

    def state(self, row, kind):
        stem = row.get("stem")
        if kind != "member" or not stem or not STATE_STEM.match(stem):
            return []
        if any(item.startswith("dyn:") for item in row["evidence"]):
            return []
        return [f"STATE {row['key']}: a field that holds a state needs a dyn: item from a probe of a function "
                "that reads it, with the state both set and clear"]

    def slot_words(self, row, kind):
        function, _, slot = row["key"].partition("::")
        if not namerules.SLOT.fullmatch(slot):
            return []
        body, text = self.body(function)
        if not body:
            return []
        key, stem, out = row["key"], row.get("stem"), []
        if stem and stem not in LOOP_STEMS and loop_index(body, slot):
            out.append(f"WORD {key}: a loop index is `i` (`j` inside it)")
        typ = declared_type(body, slot)
        if stem and not FLAG_STEM.match(stem) and not any(o.startswith("WORD") for o in self.words(row, kind)) \
                and (typ in BOOL_TYPES or slot.startswith("var") and zero_one(body, slot)):
            out.append(f"WORD {key}: {self.flag_word(stem)}")
        string_list = typ == "StringList" or slot.startswith("var") and re.search(
            rf"\(\s*StringList\s*\*\s*\)\s*\(?\s*{slot}\b", body)
        if stem and string_list and stem != "stringList":
            out.append(f"WORD {key}: a StringList is `stringList`")
        for required, pattern, why in SOURCE_WORDS:
            if stem != required and re.search(pattern.format(slot=slot), body):
                out.append(f"WORD {key}: {why} is `{required}`")
        named = set()
        for callee, args, _ in calls(body):
            for i, arg in enumerate(args):
                if bare(arg) != slot or callee.startswith(("func_", "inline_")):
                    continue
                params = self.params(text, callee)
                p = params[i] if params and i < len(params) else None
                if p and namerules.CAMEL.fullmatch(p) and not namerules.SLOT.fullmatch(p):
                    named.add((callee, p))
        if kind == "plain" and named and not is_shared_name(body, slot) and not is_region_parameter(
                text, self.moved.get(function, function), slot, {callee for callee, _ in named}):
            callee, p = sorted(named)[0]
            out.append(f"ONE WORD {key}: kept plain, but it is passed as {callee}'s `{p}`; name it")
        for callee, p in sorted(named):
            shorter = re.fullmatch(rf"{re.escape(stem or '')}[A-Z]\w*", p) and namerules.address_of(callee)
            if (stem or "").endswith(p[0].upper() + p[1:]) and self.word_is_shared(body, text, slot, callee, p):
                continue
            if stem and stem != p and (p in HOUSE_WORDS or shorter):
                out.append(f"ONE WORD {key}: passed as {callee}'s `{p}`; the same value takes the same word")
                break
        return out

    def forced(self, row, kind):
        stem = row.get("stem")
        if not stem or not STATE_STEM.match(stem):
            return []
        dyn = [item for item in row["evidence"] if item.startswith("dyn:")]
        runs = sorted({s for item in dyn for s in re.findall(r"\b[A-Za-z]\w*_\w+\b", item) if self.pokes(s)})
        if not runs or not any(POKED.search(item) for item in dyn):
            return []
        setter = any(SETTER.search(item) and FUNCTION_NAME.search(item) for item in row["evidence"]
                     if item.startswith(("src:", "call:")))
        screen = any(SCREEN_TEXT.search(item) for item in row["evidence"] if item.startswith("dyn:"))
        if setter and screen:
            return []
        missing = [w for w, ok in (("the game function that sets it (src: or call:)", setter),
                                   ("a screenshot of the game's own text (dyn: <png> reads '...')", screen)) if not ok]
        return [f"FORCED {row['key']}: {', '.join(runs)} writes game memory; cite {' and '.join(missing)}"]

    def row(self, row):
        try:
            kind = kind_of(row["key"], row.get("stem"))
        except ValueError as refused:
            return [f"NAME {row['key']}: {refused}"]
        return (self.clauses(row) + self.upstream_items(row) + self.words(row, kind)
                + self.slot_words(row, kind) + self.state(row, kind) + self.forced(row, kind))


def main():
    args = sys.argv[1:]
    tree = None
    if "--tree" in args:
        i = args.index("--tree")
        tree, args = args[i + 1], args[:i] + args[i + 2:]
    if len(args) != 1:
        sys.exit(__doc__)
    import names
    linter = Linter(tree)
    found = []
    for r in names.read_rows(args[0]):
        found += linter.row(r)
    print("\n".join(found + [f"{len(found)} problem(s)"]))
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
