"""Optional Tree-sitter JS/TS analysis: real ASTs instead of regex.
Enable with: pip install tree-sitter tree-sitter-javascript tree-sitter-typescript
Without those packages every caller falls back to the regex rules."""
import re

try:
    import tree_sitter_javascript as _js
    import tree_sitter_typescript as _ts
    from tree_sitter import Language, Parser
    _LANGS = {".js": Language(_js.language()), ".jsx": Language(_js.language()), ".mjs": Language(_js.language()),
              ".cjs": Language(_js.language()), ".ts": Language(_ts.language_typescript()), ".tsx": Language(_ts.language_tsx())}
except ImportError:  # paradox: ignore (optional dependency)
    _LANGS = {}

FUNCS = {"function_declaration", "function_expression", "arrow_function", "method_definition", "function", "generator_function_declaration"}
STAT_NAME = re.compile(r"stat|count|total|metric|dashboard|revenue|summary|analytics", re.I)
SUCCESS = re.compile(r"success|saved|done|sent|complete|updated|created", re.I)
UI_ONLY_CALLS = re.compile(r"^(console\.\w+|alert|toast(\.\w+)?|notify|setStatus|setMessage|showToast)$")
NOOP = re.compile(r"no_?op|^_|ignore|identity|placeholder", re.I)
TEST_CALLS = {"it", "test"}
CHECK_CALL = re.compile(r"expect|assert|should|toMatch|verify|check")


def available():
    return bool(_LANGS)


def parse(src, ext):
    lang = _LANGS.get(ext)
    return Parser(lang).parse(src.encode("utf-8")) if lang else None


def _text(n):
    return n.text.decode("utf-8", errors="replace")


def _walk(n):
    stack = [n]
    while stack:
        cur = stack.pop()
        yield cur
        stack.extend(reversed(cur.children))


def _body(fn):
    return fn.child_by_field_name("body")


def _stmts(block):
    return [c for c in block.named_children if c.type != "comment"] if block is not None and block.type == "statement_block" else None


def _name(fn):
    n = fn.child_by_field_name("name")
    if n is not None:
        return _text(n)
    p = fn.parent
    if p is not None and p.type in ("variable_declarator", "pair", "public_field_definition", "assignment_expression"):
        k = p.child_by_field_name("name") or p.child_by_field_name("key") or p.child_by_field_name("left")
        return _text(k) if k is not None else ""
    return ""


def _callee(call):
    f = call.child_by_field_name("function")
    return _text(f) if f is not None else ""


def _literal(n):
    """True if `n` is a literal, or an object/array built only from literals."""
    if n.type in ("number", "string", "true", "false", "null", "template_string") and not any(c.type == "template_substitution" for c in n.children):
        return True
    if n.type in ("object", "array"):
        parts = [c.child_by_field_name("value") if c.type == "pair" else c for c in n.named_children if c.type != "comment"]
        return bool(parts) and all(p is not None and _literal(p) for p in parts)
    return n.type == "parenthesized_expression" and all(_literal(c) for c in n.named_children)


def symbols_imports(tree):
    syms, imps = [], []
    for n in _walk(tree.root_node):
        if n.type in FUNCS | {"class_declaration"} and (name := _name(n)):
            syms.append({"name": name, "kind": "class" if n.type == "class_declaration" else "function",
                         "line": n.start_point[0] + 1, "end": n.end_point[0] + 1})
        elif n.type == "import_statement" and (s := n.child_by_field_name("source")) is not None:
            imps.append({"module": _text(s).strip("'\"`"), "names": [], "level": 0})
        elif n.type == "call_expression" and _callee(n) in ("require", "import"):
            a = n.child_by_field_name("arguments")
            if a is not None and a.named_children and a.named_children[0].type == "string":
                imps.append({"module": _text(a.named_children[0]).strip("'\"`"), "names": [], "level": 0})
    return syms, imps


def reality(tree, is_test_file):
    """Yield (severity, title, line, evidence, classification, status)."""
    for n in _walk(tree.root_node):
        line = n.start_point[0] + 1
        if is_test_file:
            if n.type == "call_expression" and _callee(n) in TEST_CALLS:
                args = n.child_by_field_name("arguments")
                cb = next((a for a in (args.named_children if args else []) if a.type in FUNCS), None)
                if cb is not None and not any(c.type == "call_expression" and CHECK_CALL.search(_callee(c)) for c in _walk(cb)):
                    yield ("low", "Test validates nothing (no expect/assert)", line, _text(n).splitlines()[0][:160], "not verified", "inferred")
            continue
        if n.type == "catch_clause":
            if _stmts(n.child_by_field_name("body")) == []:
                yield ("medium", "Silently swallowed exception", line, _text(n).splitlines()[0][:160], "partially functional", "verified")
            continue
        if n.type not in FUNCS:
            continue
        name, body = _name(n), _body(n)
        stmts = _stmts(body)
        parent = n.parent
        attr = parent.parent if parent is not None and parent.type == "jsx_expression" else None
        handler = attr is not None and attr.type == "jsx_attribute" and _text(attr.named_children[0]).startswith("on")
        in_catch = parent is not None and parent.type == "arguments" and _callee(parent.parent).endswith(".catch")
        ev = _text(n).splitlines()[0][:160]
        if stmts == [] and name != "constructor":
            if in_catch:
                yield ("medium", "Silently swallowed exception (.catch with empty handler)", line, ev, "partially functional", "verified")
            elif handler:
                yield ("high", "Empty UI event handler", line, _text(attr)[:160], "non-functional", "verified")
            elif parent is not None and parent.type != "arguments" and not NOOP.search(name):  # callbacks/no-ops are often deliberate
                yield ("low", "Empty function body (may be an intentional no-op)", line, ev, "non-functional", "inferred")
            continue
        if stmts and len(stmts) == 1 and stmts[0].type == "throw_statement" and re.search(r"not\s*implemented|todo", _text(stmts[0]), re.I):
            yield ("high" if handler or STAT_NAME.search(name) else "medium", "Stub function does nothing (throws not implemented)", line, ev, "non-functional", "verified")
            continue
        if stmts:
            calls = [c for s in stmts for c in _walk(s) if c.type == "call_expression"]
            awaited = any(c.type == "await_expression" for s in stmts for c in _walk(s))
            if calls and not awaited and all(UI_ONLY_CALLS.match(_callee(c)) for c in calls) and all(s.type == "expression_statement" for s in stmts):
                msgs = " ".join(_text(c) for c in calls)
                if SUCCESS.search(msgs) and not _callee(calls[0]).startswith("console"):
                    yield ("high", "Shows success without doing anything", line, msgs[:160], "mock implementation", "verified")
                elif handler or re.match(r"(on|handle)[A-Z]", name):
                    yield ("medium", "Handler only logs or shows a message", line, msgs[:160], "partially functional", "verified")
        rets = [s for s in (stmts or []) if s.type == "return_statement" and s.named_children]
        if body is not None and body.type != "statement_block":  # concise arrow: () => ({...})
            rets = [body]
        lit = [r for r in rets if _literal(r.named_children[0] if r.type == "return_statement" else r)]
        if lit and len(lit) == len(rets) and STAT_NAME.search(name):
            yield ("medium", "Returns a hardcoded value", line, _text(lit[0])[:160], "mock implementation", "verified")
        for c in (x for x in _walk(n) if x.type == "call_expression" and re.search(r"\b(res|reply|ctx\.response)\.(json|send)$", _callee(x))):
            a = c.child_by_field_name("arguments")
            if a is not None and a.named_children and a.named_children[0].type in ("object", "array") and _literal(a.named_children[0]):
                yield ("medium", "API responds with hardcoded data", c.start_point[0] + 1, _text(c)[:160], "mock implementation", "verified")
