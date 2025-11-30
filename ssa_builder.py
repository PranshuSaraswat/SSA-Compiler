# ssa_builder.py
# FULL SSA GENERATION:
# Blocks → CFG → Dominators → DomFrontiers → Phi Insertion → Rename (with phi args)

import re
from collections import defaultdict

assign_re = re.compile(r'^([A-Za-z_]\w*)\s*=\s*(.+)$')
label_re  = re.compile(r'^([A-Za-z_]\w*):$')
if_not_re = re.compile(r'^if_not\s+([A-Za-z_]\w*)\s+goto\s+([A-Za-z_]\w*)$')
goto_re   = re.compile(r'^goto\s+([A-Za-z_]\w*)$')

# -------------------------------------------------------
# STEP 1 — Build Basic Blocks
# -------------------------------------------------------
def build_blocks_from_tac(tac):
    label_to_idx = {}
    for i, line in enumerate(tac):
        m = label_re.match(line)
        if m:
            label_to_idx[m.group(1)] = i

    leaders = {0}
    for i, line in enumerate(tac):

        if label_re.match(line):
            leaders.add(i)

        if (m := if_not_re.match(line)):
            tgt = m.group(2)
            if tgt in label_to_idx:
                leaders.add(label_to_idx[tgt])
            if i+1 < len(tac):
                leaders.add(i+1)

        elif (m := goto_re.match(line)):
            tgt = m.group(1)
            if tgt in label_to_idx:
                leaders.add(label_to_idx[tgt])
            if i+1 < len(tac):
                leaders.add(i+1)

    sorted_leaders = sorted(leaders)
    blocks = []
    idx_to_block = {}

    for i, start in enumerate(sorted_leaders):
        end = sorted_leaders[i+1] if i+1 < len(sorted_leaders) else len(tac)
        block = {
            "id": i,
            "lines": tac[start:end]
        }
        blocks.append(block)
        for j in range(start, end):
            idx_to_block[j] = i

    # label→block
    label_to_block = {}
    for b in blocks:
        for line in b['lines']:
            m = label_re.match(line)
            if m:
                label_to_block[m.group(1)] = b['id']

    return blocks, label_to_block, idx_to_block

# -------------------------------------------------------
# STEP 2 — CFG
# -------------------------------------------------------
def build_cfg(blocks, label_to_block):
    succ = {b['id']: set() for b in blocks}
    pred = {b['id']: set() for b in blocks}
    n = len(blocks)

    for b in blocks:
        last = b['lines'][-1]
        bid = b['id']

        if m := if_not_re.match(last):
            tgt = m.group(2)
            succ[bid].add(label_to_block[tgt])
            if bid+1 < n:
                succ[bid].add(bid+1)

        elif m := goto_re.match(last):
            tgt = m.group(1)
            succ[bid].add(label_to_block[tgt])

        else:
            if bid+1 < n:
                succ[bid].add(bid+1)

    for u in succ:
        for v in succ[u]:
            pred[v].add(u)

    return succ, pred

# -------------------------------------------------------
# STEP 3 — Dominators & IDOM
# -------------------------------------------------------
def compute_dominators(entry, nodes, pred):
    dom = {n: set(nodes) for n in nodes}
    dom[entry] = {entry}
    changed = True

    while changed:
        changed = False
        for n in nodes:
            if n == entry:
                continue
            new = set(nodes)
            for p in pred[n]:
                new &= dom[p]
            new.add(n)
            if new != dom[n]:
                dom[n] = new
                changed = True

    return dom

def compute_idom_from_dom(dom, entry):
    idom = {}
    for n in dom:
        if n == entry:
            idom[n] = None
            continue
        strict = dom[n] - {n}
        # pick strict dominator with maximal dom-size
        idom[n] = max(strict, key=lambda x: len(dom[x])) if strict else None
    return idom

# -------------------------------------------------------
# STEP 4 — Dominance Frontier
# -------------------------------------------------------
def compute_dominance_frontier(nodes, succ, pred, idom):
    df = {n: set() for n in nodes}
    for n in nodes:
        if len(pred[n]) >= 2:
            for p in pred[n]:
                runner = p
                while runner is not None and runner != idom[n]:
                    df[runner].add(n)
                    runner = idom[runner]
    return df

# -------------------------------------------------------
# STEP 5 — Gather Var Definitions
# -------------------------------------------------------
def defs_uses_in_line(line):
    defs = set()
    uses = set()
    if m := assign_re.match(line):
        lhs, rhs = m.group(1), m.group(2)
        defs.add(lhs)
        for t in re.findall(r'[A-Za-z_]\w*', rhs):
            if t != lhs:
                uses.add(t)
    elif m := if_not_re.match(line):
        uses.add(m.group(1))
    return defs, uses

def gather_var_defs(blocks):
    var_defs = defaultdict(set)
    for b in blocks:
        for line in b['lines']:
            d, _ = defs_uses_in_line(line)
            for v in d:
                var_defs[v].add(b['id'])
    return var_defs

# -------------------------------------------------------
# STEP 6 — Phi Insertion
# -------------------------------------------------------
def insert_phi_nodes(blocks, var_defs, df, pred):
    block_phis = {b['id']: {} for b in blocks}

    for var, def_blocks in var_defs.items():
        work = set(def_blocks)
        added = set()

        while work:
            n = work.pop()
            for y in df[n]:
                if var not in block_phis[y]:
                    block_phis[y][var] = {p: None for p in pred[y]}
                    added.add(y)
                    if y not in def_blocks:
                        work.add(y)

    for b in blocks:
        b['phis'] = block_phis[b['id']]

# -------------------------------------------------------
# STEP 7 — Rename Variables (fills phi args)
# -------------------------------------------------------
def rename_variables(blocks, succ, pred, idom):
    entry = 0
    counters = defaultdict(int)
    stacks = defaultdict(list)
    children = defaultdict(list)

    for n, p in idom.items():
        if p is not None:
            children[p].append(n)

    def newname(v):
        counters[v] += 1
        name = f"{v}.{counters[v]}"
        stacks[v].append(name)
        return name

    def cur(v):
        return stacks[v][-1] if stacks[v] else v

    def rename_block(bid):
        block = blocks[bid]

        # rename phi LHS
        for var in block['phis']:
            lhs = newname(var)
            block['phis'][var]['lhs'] = lhs

        new_lines = []

        for line in block['lines']:

            if label_re.match(line):
                new_lines.append(line)
                continue

            if m := if_not_re.match(line):
                cond, tgt = m.group(1), m.group(2)
                new_lines.append(f"if_not {cur(cond)} goto {tgt}")
                continue

            if goto_re.match(line):
                new_lines.append(line)
                continue

            if m := assign_re.match(line):
                lhs, rhs = m.group(1), m.group(2)
                # rename RHS
                parts = re.split(r'(\W)', rhs)
                rhs2 = ''.join(cur(p) if re.fullmatch(r'[A-Za-z_]\w*', p) else p
                               for p in parts)
                new_lhs = newname(lhs)
                new_lines.append(f"{new_lhs} = {rhs2}")
                continue

            new_lines.append(line)

        block['lines'] = new_lines

        # fill phi args in successors
        for s in succ[bid]:
            s_block = blocks[s]
            for var, amap in s_block['phis'].items():
                amap[bid] = cur(var) if stacks[var] else var

        for c in children[bid]:
            rename_block(c)

        # pop definitions in this block (assignments)
        for line in new_lines:
            if m := assign_re.match(line):
                orig = m.group(1).split('.')[0]
                stacks[orig].pop()

        # pop phi lhs
        for var in block['phis']:
            stacks[var].pop()

    rename_block(entry)

# -------------------------------------------------------
# STEP 8 — Produce SSA Output
# -------------------------------------------------------
def blocks_to_ssa_lines(blocks):
    out = []
    for b in blocks:
        label = None
        for line in b['lines']:
            if label_re.match(line):
                label = line[:-1]
                break
        blocklabel = label if label else f"Block{b['id']}"
        out.append(f"{blocklabel}:")


        for var, amap in b['phis'].items():
            lhs = amap['lhs']
            preds = [p for p in amap.keys() if p != 'lhs']
            args = [amap[p] for p in sorted(preds)]
            out.append(f"{lhs} = phi({', '.join(args)})")

        for line in b['lines']:
            if not label_re.match(line):
                out.append(line)
        out.append("")
    return out

# -------------------------------------------------------
# MAIN BUILD FUNCTION
# -------------------------------------------------------
def build_ssa(tac):
    blocks, label_to_block, idx_to_block = build_blocks_from_tac(tac)
    succ, pred = build_cfg(blocks, label_to_block)

    nodes = [b['id'] for b in blocks]
    dom = compute_dominators(0, nodes, pred)
    idom = compute_idom_from_dom(dom, 0)
    df = compute_dominance_frontier(nodes, succ, pred, idom)

    var_defs = gather_var_defs(blocks)
    insert_phi_nodes(blocks, var_defs, df, pred)
    rename_variables(blocks, succ, pred, idom)

    return blocks_to_ssa_lines(blocks)
