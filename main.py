# main.py
from parser_py import parse_python_like
from tac_generator import generate_tac
from ssa_builder import build_ssa

def get_input_code():
    print("Enter input file name (or press ENTER to type manually):")
    path = input("> ").strip()

    if path:
        with open(path, "r") as f:
            return f.read()

    print("\nType your Python-like code below. End with an empty line:\n")
    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)
    return "\n".join(lines)


if __name__ == "__main__":
    code = get_input_code()

    print("\n=== INPUT CODE ===")
    print(code)

    ast = parse_python_like(code)
    tac = generate_tac(ast)

    print("\n=== GENERATED TAC ===")
    for t in tac:
        print(t)

    ssa = build_ssa(tac)

    print("\n=== FINAL SSA ===")
    for s in ssa:
        print(s)
