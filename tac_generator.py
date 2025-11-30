# tac_generator.py

import itertools
import re
from parser_py import Assign, If, While

temp_counter = itertools.count()
label_counter = itertools.count()

def new_temp():
    return f"t{next(temp_counter)}"

def new_label():
    return f"L{next(label_counter)}"


def expr_to_tac(expr, code):
    tokens = re.findall(r"[A-Za-z_]\w*|\d+|==|!=|<=|>=|[+\-*/<>()]", expr)

    prec = {
        "or":1, "and":2,
        "==":3, "!=":3,
        "<":4, ">":4, "<=":4, ">=":4,
        "+":5, "-":5,
        "*":6, "/":6
    }

    opstack = []
    valstack = []

    def apply_op():
        op = opstack.pop()
        b = valstack.pop()
        a = valstack.pop()
        t = new_temp()
        code.append(f"{t} = {a} {op} {b}")
        valstack.append(t)

    i = 0
    while i < len(tokens):
        tok = tokens[i]

        if tok.isdigit() or re.match(r"[A-Za-z_]\w*", tok):
            valstack.append(tok)

        elif tok == "(":
            opstack.append(tok)

        elif tok == ")":
            while opstack and opstack[-1] != "(":
                apply_op()
            opstack.pop()

        elif tok in prec:
            while opstack and opstack[-1] != "(" and prec[opstack[-1]] >= prec[tok]:
                apply_op()
            opstack.append(tok)

        i += 1

    while opstack:
        apply_op()

    return valstack[-1]


def gen_tac_block(stmts, code):
    for node in stmts:

        if isinstance(node, Assign):
            rhs = expr_to_tac(node.expr, code)
            code.append(f"{node.lhs} = {rhs}")

        elif isinstance(node, If):
            Lelse = new_label()
            Lend = new_label()
            cond = expr_to_tac(node.cond, code)
            code.append(f"if_not {cond} goto {Lelse}")
            gen_tac_block(node.then_body, code)
            code.append(f"goto {Lend}")
            code.append(f"{Lelse}:")
            gen_tac_block(node.else_body, code)
            code.append(f"{Lend}:")

        elif isinstance(node, While):
            Lstart = new_label()
            Lexit = new_label()
            code.append(f"{Lstart}:")
            cond = expr_to_tac(node.cond, code)
            code.append(f"if_not {cond} goto {Lexit}")
            gen_tac_block(node.body, code)
            code.append(f"goto {Lstart}")
            code.append(f"{Lexit}:")


def generate_tac(ast):
    code = []
    gen_tac_block(ast, code)
    return code
