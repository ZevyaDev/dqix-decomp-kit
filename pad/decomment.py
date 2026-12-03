import re
import sys

KEEP = re.compile(r"^\s*//\s*(?:(?:USA|JPN|EUR):\s*(?=\S*[0-9_])|KEEP-NAME)")


def scan(src):
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            yield False, i, min(j + 1, n)
            i = j + 1
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            yield True, i, j
            i = j
        elif src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            yield True, i, j
            i = j
        else:
            yield False, i, i + 1
            i += 1


def py_hash_comments(src):
    import io
    import tokenize
    found = set()
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type == tokenize.COMMENT and not (tok.start[0] == 1 and tok.string.startswith("#!")) \
                    and not (tok.start[0] <= 2 and re.match(r"#.*coding[:=]", tok.string)):
                found.add(tok.string.rstrip())
    except (tokenize.TokenError, IndentationError, SyntaxError):
        found |= {m.group(0).rstrip() for m in re.finditer(r"(?m)(?<![\"'\w])#(?!!).*$", src)}
    return found


def py_docstrings(src):
    import ast
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {}
    found = {}

    def visit(node, owner):
        body = getattr(node, "body", None)
        if body and isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            first = body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) \
                    and isinstance(first.value.value, str) and not (owner == "" and "__doc__" in src):
                found[owner] = (ast.get_source_segment(src, first) or first.value.value).strip()
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                visit(child, f"{owner}.{child.name}")
            elif not isinstance(child, ast.expr):
                visit(child, owner)

    visit(tree, "")
    return found


def py_comments(src):
    return py_hash_comments(src) | set(py_docstrings(src).values())


def sh_comments(src):
    found = set()
    for n, line in enumerate(src.splitlines(), 1):
        quote, i = None, 0
        while i < len(line):
            c = line[i]
            if quote:
                if c == "\\" and quote == '"':
                    i += 1
                elif c == quote:
                    quote = None
            elif c in "'\"":
                quote = c
            elif c == "\\":
                i += 1
            elif c == "#" and (i == 0 or line[i - 1] in " \t;|&(") and not (n == 1 and line.startswith("#!")):
                found.add(line[i:].rstrip())
                break
            i += 1
    return found


def comments(src, path=None):
    if path and path.endswith(".py"):
        return py_comments(src)
    if path and path.endswith((".sh", ".bash")):
        return sh_comments(src)
    return {src[a:b].rstrip() for is_comment, a, b in scan(src) if is_comment}


CODE = (".py", ".sh", ".bash", ".js", ".c", ".cpp", ".h", ".hpp", ".inc", ".s")


def added(old, new, path=None):
    if path and path.endswith(".py"):
        owners = py_docstrings(old)
        docs = [text for owner, text in py_docstrings(new).items() if owner not in owners]
        return sorted(list(py_hash_comments(new) - py_hash_comments(old)) + docs)
    keep = comments(old, path) if old else set()
    return sorted(c for c in comments(new, path) - keep if not KEEP.match(c))


def strip(src, keep=frozenset()):
    out = []
    for is_comment, a, b in scan(src):
        text = src[a:b]
        if not is_comment or text.rstrip() in keep:
            out.append(text)
        elif text.startswith("//") and KEEP.match(src[src.rfind("\n", 0, a) + 1:b]):
            out.append(text)
    lines, prev_blank = [], True
    orig = src.split("\n")
    for k, ln in enumerate("".join(out).split("\n")):
        ln = ln.rstrip()
        blank = not ln.strip()
        if blank and (prev_blank or (k < len(orig) and orig[k].strip())):
            continue
        lines.append(ln)
        prev_blank = blank
    return "\n".join(lines).rstrip("\n") + "\n"


if __name__ == "__main__":
    text = open(sys.argv[1], encoding="utf-8").read()
    open(sys.argv[2], "w", encoding="utf-8", newline="\n").write(strip(text))
