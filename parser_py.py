# parser_py.py

import re

class Node: pass

class Assign(Node):
    def __init__(self, lhs, expr):
        self.lhs = lhs
        self.expr = expr

class If(Node):
    def __init__(self, cond, then_body, else_body):
        self.cond = cond
        self.then_body = then_body
        self.else_body = else_body

class While(Node):
    def __init__(self, cond, body):
        self.cond = cond
        self.body = body


def parse_python_like(code):
    lines = [l.rstrip() for l in code.splitlines() if l.strip()]
    idx = 0

    def parse_block(expected_indent):
        nonlocal idx
        block = []

        while idx < len(lines):
            line = lines[idx]
            indent = len(line) - len(line.lstrip())
            if indent < expected_indent:
                break
            if indent > expected_indent:
                break

            stripped = line.strip()

            # IF
            if stripped.startswith("if "):
                cond = stripped[3:].rstrip(":")
                idx += 1
                then_body = parse_block(expected_indent + 4)

                else_body = []
                if idx < len(lines) and lines[idx].strip().startswith("else:"):
                    idx += 1
                    else_body = parse_block(expected_indent + 4)

                block.append(If(cond, then_body, else_body))
                continue

            # WHILE
            if stripped.startswith("while "):
                cond = stripped[6:].rstrip(":")
                idx += 1
                body = parse_block(expected_indent + 4)
                block.append(While(cond, body))
                continue

            # ASSIGNMENT
            if "=" in stripped:
                lhs, rhs = stripped.split("=", 1)
                block.append(Assign(lhs.strip(), rhs.strip()))
                idx += 1
                continue

            idx += 1

        return block

    return parse_block(0)
