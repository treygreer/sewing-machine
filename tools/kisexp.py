"""Minimal KiCad s-expression reader/writer used by the schematic generator."""
import re


class Str(str):
    """A quoted string (as opposed to a bare atom)."""


_TOK = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')


def parse(text):
    stack = [[]]
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOK.match(text, pos)
        if not m:
            break
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            done = stack.pop()
            stack[-1].append(done)
        elif m.group(3) is not None:
            stack[-1].append(Str(m.group(3).replace('\\"', '"').replace('\\\\', '\\')))
        else:
            stack[-1].append(m.group(4))
    return stack[0][0]


def dump(node, indent=0):
    if isinstance(node, Str):
        return '"' + node.replace('\\', '\\\\').replace('"', '\\"') + '"'
    if isinstance(node, str):
        return node
    inner = [dump(c, indent + 1) for c in node]
    # keep leaf-only lists on one line, nested lists on their own lines
    if all(not isinstance(c, list) for c in node):
        return '(' + ' '.join(inner) + ')'
    head = []
    rest = []
    for c, d in zip(node, inner):
        if isinstance(c, list):
            rest.append(d)
        elif rest:
            rest.append(d)
        else:
            head.append(d)
    pad = '\t' * (indent + 1)
    return '(' + ' '.join(head) + '\n' + '\n'.join(pad + r for r in rest) + '\n' + '\t' * indent + ')'


def find(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def walk(node, name):
    out = []
    if isinstance(node, list):
        if node and node[0] == name:
            out.append(node)
        for c in node:
            out.extend(walk(c, name))
    return out
