#!/usr/bin/env python3
"""Futoshiki Blitz solver.

Reads a batch of Futoshiki puzzles and prints each unique solution.

Input (stdin, or /input/<id>.in files):
    T
    For each puzzle:
        N K
        N lines: grid values (0 = empty, otherwise 1..N)
        K lines: r1 c1 r2 c2   meaning grid[r1][c1] < grid[r2][c2]

Output: for each puzzle, N lines of space-separated values,
consecutive puzzles with no blank lines between them.

Method: bitmask domains + constraint propagation (singleton
elimination, inequality arc consistency, hidden singles, naked
pairs) with MRV branching. Standard library only.
"""
import os
import sys


def _propagate(dom, units, ineq, full):
    """Propagate constraints in place. Return False on contradiction."""
    while True:
        # --- cheap propagation to fixpoint: singletons + inequalities ---
        while True:
            changed = False
            for unit in units:
                sing = 0
                for i in unit:
                    d = dom[i]
                    if d == 0:
                        return False
                    if d & (d - 1) == 0:
                        if sing & d:
                            return False
                        sing |= d
                if sing:
                    keep = ~sing
                    for i in unit:
                        d = dom[i]
                        if d & (d - 1):
                            nd = d & keep
                            if nd != d:
                                if nd == 0:
                                    return False
                                dom[i] = nd
                                changed = True
            for a, b in ineq:
                da = dom[a]
                db = dom[b]
                maxb = db.bit_length() - 1
                na = da & ((1 << maxb) - 1) if maxb else 0
                if na == 0:
                    return False
                if na != da:
                    dom[a] = na
                    da = na
                    changed = True
                mina = (da & -da).bit_length() - 1
                nb = db & (full ^ ((1 << (mina + 1)) - 1))
                if nb == 0:
                    return False
                if nb != db:
                    dom[b] = nb
                    changed = True
            if not changed:
                break

        # Solved boards need no further work: the cheap loop above has
        # already rejected duplicate singletons in every unit and any
        # violated inequality (its trimming would have emptied a domain),
        # so distinct singletons in each unit must cover 1..N exactly.
        # Skipping hidden-single/naked-pair scans here saves two full
        # unit sweeps at every leaf of the search tree.
        if all(d & (d - 1) == 0 for d in dom):
            return True

        # --- hidden singles + naked pairs ---
        changed = False
        for unit in units:
            once = 0
            twice = 0
            for i in unit:
                d = dom[i]
                twice |= once & d
                once |= d
            if once != full:
                return False
            hidden = once & ~twice
            if hidden:
                for i in unit:
                    d = dom[i]
                    h = d & hidden
                    if h and d != h:
                        if h & (h - 1):
                            return False
                        dom[i] = h
                        changed = True
        if changed:
            continue
        # Naked pairs only at the fixpoint of the cheaper rules:
        # two cells sharing the same 2-value domain.
        for unit in units:
            pair_dom = 0
            pair_cnt = 0
            seen = {}
            for i in unit:
                d = dom[i]
                if d.bit_count() == 2:
                    c = seen.get(d, 0) + 1
                    seen[d] = c
                    if c == 2:
                        pair_dom = d
                        pair_cnt += 1
                    elif c > 2:
                        return False
            if pair_cnt == 1:
                keep = ~pair_dom
                for i in unit:
                    d = dom[i]
                    if d != pair_dom and d & pair_dom:
                        nd = d & keep
                        if nd == 0:
                            return False
                        dom[i] = nd
                        changed = True
        if not changed:
            return True


def _search(dom, units, ineq, full, degree, bias):
    if not _propagate(dom, units, ineq, full):
        return None
    best = -1
    best_key = None
    for i, d in enumerate(dom):
        pc = d.bit_count()
        if pc > 1:
            key = (pc, -degree[i])
            if best_key is None or key < best_key:
                best_key = key
                best = i
                if pc == 2 and degree[i] >= 4:
                    break
    if best < 0:
        return dom
    d = dom[best]
    bits = []
    while d:
        bit = d & -d
        bits.append(bit)
        d ^= bit
    if bias[best] > 0:
        bits.reverse()
    for bit in bits:
        nd = dom[:]
        nd[best] = bit
        res = _search(nd, units, ineq, full, degree, bias)
        if res is not None:
            return res
    return None


def _apply_chain_bounds(dom, ineq, n):
    """Prune domains by longest inequality chains; False if cyclic.

    A cell at the end of a chain a1 < a2 < ... < ak must be >= k, and
    a cell heading a chain of length k must be <= n-k+1. Arc
    consistency in _propagate only discovers this one edge per sweep;
    computing it once up front (Kahn topological order) cuts those
    values before the first branch, which matters most on sparse
    N=7/8 boards where chains are the main constraint. A cycle in
    the inequality graph is unsatisfiable outright.
    """
    m = n * n
    succ = [[] for _ in range(m)]
    indeg = [0] * m
    for a, b in ineq:
        succ[a].append(b)
        indeg[b] += 1
    lo = [1] * m
    order = []
    stack = [i for i in range(m) if indeg[i] == 0]
    while stack:
        a = stack.pop()
        order.append(a)
        nxt = lo[a] + 1
        for b in succ[a]:
            if lo[b] < nxt:
                lo[b] = nxt
            indeg[b] -= 1
            if indeg[b] == 0:
                stack.append(b)
    if len(order) != m:
        return False
    hi = [n] * m
    for a in reversed(order):
        lim = hi[a] - 1
        # predecessors are not stored; bound a via its successors:
        # a < b implies a <= hi[b]-1 for every successor b.
        for b in succ[a]:
            if lim > hi[b] - 1:
                lim = hi[b] - 1
        if succ[a]:
            hi[a] = lim
    for i in range(m):
        if lo[i] > hi[i]:
            return False
        dom[i] &= ((1 << hi[i]) - 1) ^ ((1 << (lo[i] - 1)) - 1)
        if dom[i] == 0:
            return False
    return True


def _solve_once(n, grid, ineq):
    full = (1 << n) - 1
    dom = [full if v == 0 else 1 << (v - 1) for v in grid]
    if ineq and not _apply_chain_bounds(dom, ineq, n):
        return None
    units = []
    for r in range(n):
        units.append(tuple(r * n + c for c in range(n)))
    for c in range(n):
        units.append(tuple(r * n + c for r in range(n)))
    degree = [0] * (n * n)
    bias = [0] * (n * n)
    for a, b in ineq:
        degree[a] += 1
        degree[b] += 1
        bias[a] -= 1
        bias[b] += 1
    res = _search(dom, units, ineq, full, degree, bias)
    if res is None:
        return None
    return [d.bit_length() for d in res]


def solve_puzzle(n, grid, raw_ineq):
    """grid: flat list of N*N ints. raw_ineq: list of (r1,c1,r2,c2)."""
    coords = [x for quad in raw_ineq for x in quad]
    if coords and max(coords) == n:
        base = 1
    else:
        base = 0
    ineq = [
        ((r1 - base) * n + (c1 - base), (r2 - base) * n + (c2 - base))
        for r1, c1, r2, c2 in raw_ineq
    ]
    sol = _solve_once(n, grid, ineq)
    if sol is None and base == 0 and coords and min(coords) >= 1:
        # Ambiguous coordinates: retry as 1-based.
        ineq1 = [
            ((r1 - 1) * n + (c1 - 1), (r2 - 1) * n + (c2 - 1))
            for r1, c1, r2, c2 in raw_ineq
        ]
        sol = _solve_once(n, grid, ineq1)
    return sol


def _parse_puzzles(nums):
    """Return list of (n, grid, raw_ineq) or None if the layout fails."""
    # Primary layout: first number is T.
    for with_t in (True, False):
        pos = 0
        puzzles = []
        try:
            t = nums[pos] if with_t else 1
            pos += 1 if with_t else 0
            if t < 1 or t > 10000:
                continue
            ok = True
            for _ in range(t):
                n = nums[pos]
                k = nums[pos + 1]
                pos += 2
                if n < 1 or n > 64 or k < 0:
                    ok = False
                    break
                grid = nums[pos:pos + n * n]
                pos += n * n
                if len(grid) < n * n:
                    ok = False
                    break
                raw = []
                for _ in range(k):
                    raw.append(tuple(nums[pos:pos + 4]))
                    pos += 4
                    if len(raw[-1]) < 4:
                        ok = False
                        break
                if not ok:
                    break
                puzzles.append((n, grid, raw))
            if ok and pos == len(nums):
                return puzzles
        except IndexError:
            continue
    return None


def solve_text(text):
    if isinstance(text, bytes):
        nums = list(map(int, text.split()))
    else:
        nums = list(map(int, text.split()))
    if not nums:
        return ""
    puzzles = _parse_puzzles(nums)
    if puzzles is None:
        return ""
    out_lines = []
    for n, grid, raw in puzzles:
        sol = solve_puzzle(n, grid, raw)
        if sol is None:
            sol = grid
        for r in range(n):
            out_lines.append(" ".join(map(str, sol[r * n:(r + 1) * n])))
    return "\n".join(out_lines) + ("\n" if out_lines else "")


def process_directory(in_dir, out_dir):
    try:
        names = sorted(os.listdir(in_dir))
    except OSError:
        return 0
    os.makedirs(out_dir, exist_ok=True)
    done = 0
    for name in names:
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        result = solve_text(data)
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "w") as f:
            f.write(result)
        done += 1
    return done


def main():
    data = b""
    try:
        if not sys.stdin.isatty():
            data = sys.stdin.buffer.read()
    except Exception:
        data = b""
    if data.strip():
        sys.stdout.write(solve_text(data))
    else:
        process_directory("/input", "/output")


if __name__ == "__main__":
    main()
