# CDProject: Python-like to SSA Compiler

## Overview
This project implements a compiler pipeline for a Python-like language subset, transforming source code into Static Single Assignment (SSA) form. The pipeline consists of three main stages:

1. **Parsing** (`parser_py.py`): Converts indentation-based Python-like code into an Abstract Syntax Tree (AST).
2. **Three-Address Code Generation** (`tac_generator.py`): Translates the AST into three-address code (TAC) with temporaries and labels.
3. **SSA Construction** (`ssa_builder.py`): Builds control flow graphs, computes dominators, inserts φ-functions, and renames variables to produce SSA form.

## File Structure
- `main.py` — Entry point; runs the full pipeline and prints results.
- `parser_py.py` — AST node definitions and parser for Python-like syntax.
- `tac_generator.py` — TAC generation from AST.
- `ssa_builder.py` — SSA construction from TAC.
- `__pycache__/` — Python bytecode cache (auto-generated).

## How to Run
1. Make sure you have Python 3 installed.
2. Run the main script:
   ```powershell
   python main.py
   ```
3. Enter a filename containing code, or type code directly (end with an empty line).
4. The program will print:
   - The input code
   - The generated TAC
   - The final SSA form

## Example Input
```python
x = 1
if x > 0:
    y = 2
else:
    y = 3
z = y
```

## Example Output
```
=== INPUT CODE ===
x = 1
if x > 0:
    y = 2
else:
    y = 3
z = y

=== GENERATED TAC ===
t0 = x > 0
if_not t0 goto L0
y = 2
goto L1
L0:
y = 3
L1:
z = y

=== FINAL SSA ===
Block0:
x.1 = 1
t0.1 = x.1 > 0
if_not t0.1 goto L0
y.1 = 2
goto L1

L0:
y.2 = 3

L1:
z.1 = phi(y.1, y.2)

z.2 = z.1
```

## Extending the Project
- To add new statement types, define a new AST node in `parser_py.py` and update parsing and TAC generation logic.
- To support new operators, update the precedence dictionary and tokenization in `tac_generator.py`.
- SSA construction follows standard algorithms (dominators, dominance frontiers, φ-insertion, renaming).

## License
MIT
