# -*- coding: utf-8 -*-
"""Немецкая сборка модулей «Мой день».
extract: python3 i18n.py extract day.py out.tsv   — список русских строк (id, текст)
build:   python3 i18n.py build day.py de_day.json day_de.py
Переводы хранятся в JSON {русский текст: немецкий текст}; f-строки в виде тела с {выражениями}."""
import ast
import json
import re
import sys

CYR = re.compile("[А-Яа-яЁё]")
SKIP_CALLS = {"notify_admins", "print"}
SKIP_ATTR_OBJ = {"log", "logging"}
SKIP_ATTR = {"ev"}


def _call_name(c):
    f = c.func
    if isinstance(f, ast.Name):
        return f.id, None
    if isinstance(f, ast.Attribute):
        obj = f.value.id if isinstance(f.value, ast.Name) else None
        return f.attr, obj
    return None, None


class Units(ast.NodeVisitor):
    def __init__(self, src, skip_funcs=()):
        self.src = src
        self.lines = src.splitlines(keepends=True)
        self.starts = [0]
        for l in self.lines:
            self.starts.append(self.starts[-1] + len(l))
        self.units = []
        self.skip_funcs = skip_funcs
        self.stack = []

    def off(self, line, col_bytes):
        l = self.lines[line - 1]
        return self.starts[line - 1] + len(l.encode()[:col_bytes].decode())

    def span(self, n):
        return self.off(n.lineno, n.col_offset), self.off(n.end_lineno, n.end_col_offset)

    def skipped(self):
        for n in self.stack:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(n.name.startswith(p) for p in self.skip_funcs):
                return True
            if isinstance(n, ast.Call):
                name, obj = _call_name(n)
                if name in SKIP_CALLS or obj in SKIP_ATTR_OBJ or name in SKIP_ATTR:
                    return True
        return False

    def generic_visit(self, node):
        self.stack.append(node)
        super().generic_visit(node)
        self.stack.pop()

    def visit_Expr(self, node):
        if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            return  # докстринги и одиночные строки
        self.generic_visit(node)

    def visit_JoinedStr(self, node):
        disp = display(self.src, node)
        if CYR.search(disp) and not self.skipped():
            a, b = self.span(node)
            self.units.append((a, b, disp, "f"))
        # вложенное не обходим: выражения переводятся вместе с внешней строкой

    def visit_Constant(self, node):
        if isinstance(node.value, str) and CYR.search(node.value) and not self.skipped():
            a, b = self.span(node)
            self.units.append((a, b, node.value, "s"))


def display(src, node):
    out = []
    for v in node.values:
        if isinstance(v, ast.Constant):
            out.append(v.value.replace("{", "{{").replace("}", "}}"))
        else:
            out.append(ast.get_source_segment(src, v))
    return "".join(out)


def units(src, skip_funcs=("admin_",)):
    u = Units(src, skip_funcs)
    u.visit(ast.parse(src))
    return sorted(u.units)


def esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")


def split_body(body):
    """Тело f-строки → [(literal|expr, text)]"""
    parts, i, lit = [], 0, []
    while i < len(body):
        ch = body[i]
        if ch == "{" and body[i:i + 2] == "{{":
            lit.append("{{"); i += 2; continue
        if ch == "}" and body[i:i + 2] == "}}":
            lit.append("}}"); i += 2; continue
        if ch == "{":
            if lit:
                parts.append(("l", "".join(lit))); lit = []
            depth, j, q = 0, i, None
            while j < len(body):
                c = body[j]
                if q:
                    if c == q:
                        q = None
                elif c in "'\"":
                    q = c
                elif c in "{[(":
                    depth += 1
                elif c in "}])":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            parts.append(("e", body[i:j + 1])); i = j + 1; continue
        lit.append(ch); i += 1
    if lit:
        parts.append(("l", "".join(lit)))
    return parts


def emit(text, kind):
    if kind == "s":
        return '"' + esc(text) + '"'
    return 'f"' + "".join(esc(t) if k == "l" else t for k, t in split_body(text)) + '"'


def exprs(text):
    return sorted(t for k, t in split_body(text) if k == "e")


def build(src, mapping, replace_extra=()):
    us = units(src)
    missing, warn = [], []
    out = src
    for a, b, disp, kind in reversed(us):
        de = mapping.get(disp)
        if de is None:
            missing.append(disp)
            continue
        if kind == "f":
            if not CYR.search("".join(exprs(disp))) and exprs(disp) != exprs(de):
                warn.append((disp, de))
        elif re.findall(r"\{[^{}]*\}", disp) != re.findall(r"\{[^{}]*\}", de) and sorted(re.findall(r"\{[^{}]*\}", disp)) != sorted(re.findall(r"\{[^{}]*\}", de)):
            warn.append((disp, de))
        out = out[:a] + emit(de, kind) + out[b:]
    for old, new in replace_extra:
        assert old in out, old
        out = out.replace(old, new)
    compile(out, "built", "exec")
    return out, missing[::-1], warn


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "extract":
        src = open(sys.argv[2]).read()
        mp = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else {}
        seen = set()
        with open(sys.argv[3], "w") as f:
            for i, (a, b, disp, kind) in enumerate(units(src)):
                if disp in seen or disp in mp:
                    continue
                seen.add(disp)
                f.write(f"@@{i}\t{esc(disp)}\n")
        print(len(seen), "new strings")
