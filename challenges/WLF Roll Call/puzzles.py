"""Solvers for the WLF Roll Call records, chosen by puzzle id."""
import itertools

SOLVERS = {}


def solver(name):
    def deco(f):
        SOLVERS[name] = f
        return f
    return deco


def solve(record):
    f = SOLVERS.get(record.get('id'))
    return None if f is None else f(record['data'])


def visible(line):
    best = count = 0
    for v in line:
        if v > best:
            best, count = v, count + 1
    return count


@solver('C01')
def skyscrapers(d):
    n = len(d['left'])
    given = {(r, c): v for r, c, v in d['givens']}
    perms = list(itertools.permutations(range(1, n + 1)))
    rows = [[p for p in perms if visible(p) == d['left'][r] and visible(p[::-1]) == d['right'][r]
             and all(p[c] == v for (rr, c), v in given.items() if rr == r)] for r in range(n)]
    sols = []

    def go(grid):
        if len(grid) == n:
            cols = list(zip(*grid))
            if all(visible(cols[c]) == d['top'][c] and visible(cols[c][::-1]) == d['bottom'][c] for c in range(n)):
                sols.append([list(x) for x in grid])
            return
        for p in rows[len(grid)]:
            if all(p[c] != g[c] for g in grid for c in range(n)):
                go(grid + [p])

    go([])
    assert len(sols) == 1, len(sols)
    return sols[0]


def csp(domains, constraints, limit=2):
    """domains: {var: iterable}; constraints: [(vars, predicate)].  Returns up to `limit` solutions.
    Propagates each constraint (generalised arc consistency) while its domain product is small."""
    domains = {v: set(d) for v, d in domains.items()}
    watch = {v: [] for v in domains}
    for i, (vs, _) in enumerate(constraints):
        for v in vs:
            watch[v].append(i)

    def propagate(dom, queue):
        pending = set(queue)
        while pending:
            vs, pred = constraints[pending.pop()]
            size = 1
            for v in vs:
                size *= len(dom[v])
            if size > 30000:
                continue
            support = [set() for _ in vs]
            for combo in itertools.product(*(dom[v] for v in vs)):
                if pred(*combo):
                    for s, x in zip(support, combo):
                        s.add(x)
            for v, s in zip(vs, support):
                if len(s) < len(dom[v]):
                    if not s:
                        return False
                    dom[v] = s
                    pending.update(watch[v])
        return True

    sols = []

    def go(dom):
        free = [v for v in dom if len(dom[v]) > 1]
        if not free:
            sol = {v: next(iter(d)) for v, d in dom.items()}
            if all(p(*(sol[v] for v in vs)) for vs, p in constraints):
                sols.append(sol)
            return
        v = min(free, key=lambda v: (len(dom[v]), -len(watch[v])))
        for x in sorted(dom[v]):
            d = dict(dom)
            d[v] = {x}
            if propagate(d, watch[v]):
                go(d)
            if len(sols) >= limit:
                return

    if propagate(domains, range(len(constraints))):
        go(domains)
    return sols


def unique(domains, constraints):
    sols = csp(domains, constraints)
    assert len(sols) == 1, f'{len(sols)} solutions'
    return sols[0]


def latin(n, values, regions=()):
    """Cell domains and pairwise-distinct constraints for rows, columns and extra regions."""
    dom = {(r, c): set(values) for r in range(n) for c in range(n)}
    groups = [[(r, c) for c in range(n)] for r in range(n)] + [[(r, c) for r in range(n)] for c in range(n)] + list(regions)
    cons = []
    for g in groups:
        for a, b in itertools.combinations(g, 2):
            cons.append(((a, b), lambda x, y: x != y))
    return dom, cons


def square(sol, n):
    return [[sol[r, c] for c in range(n)] for r in range(n)]


@solver('C02')
def futoshiki(d):
    n = 6
    dom, cons = latin(n, range(1, 7))
    for key, dr, dc in (('horizontal', 0, 1), ('vertical', 1, 0)):
        for r, c, less in d[key]:
            cons.append((((r, c), (r + dr, c + dc)), (lambda x, y: x < y) if less else (lambda x, y: x > y)))
    for r, c, v in d['givens']:
        dom[r, c] = {v}
    return square(unique(dom, cons), n)


@solver('C03')
def takuzu(d):
    n = d['n']
    half = n // 2
    pats = [p for p in itertools.product((0, 1), repeat=n)
            if sum(p) == half and all(len({p[i], p[i + 1], p[i + 2]}) > 1 for i in range(n - 2))]
    rows = [[p for p in pats if all(p[c] == v for rr, c, v in d['givens'] if rr == r)] for r in range(n)]
    sols = []

    def go(grid):
        if len(sols) > 1:
            return
        if len(grid) == n:
            if len(set(zip(*grid))) == n:
                sols.append([list(x) for x in grid])
            return
        for p in rows[len(grid)]:
            if p in grid:
                continue
            g = grid + [p]
            cols = list(zip(*g))
            if all(sum(c) <= half and len(g) - sum(c) <= half and not (len(c) > 2 and c[-1] == c[-2] == c[-3]) for c in cols):
                go(g)

    go([])
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C04')
def star_battle(d):
    reg = d['regions']
    n = len(reg)
    bad = {tuple(x) for x in d['forbidden']}
    sols = []

    def go(cols, used):
        r = len(cols)
        if len(sols) > 1:
            return
        if r == n:
            sols.append(cols)
            return
        for c in range(n):
            if (r, c) not in bad and c not in cols and reg[r][c] not in used and (not cols or abs(cols[-1] - c) > 1):
                go(cols + [c], used | {reg[r][c]})

    go([], set())
    assert len(sols) == 1, len(sols)
    return sols[0]


def exact_cover(universe, options, limit=2):
    """options: {key: frozenset of items}. Returns up to `limit` lists of keys covering every item once."""
    by = {u: [k for k, s in options.items() if u in s] for u in universe}
    sols = []

    def go(left, chosen):
        if len(sols) >= limit:
            return
        if not left:
            sols.append(list(chosen))
            return
        best = None
        for u in left:
            c = [k for k in by[u] if options[k] <= left]
            if best is None or len(c) < len(best):
                best = c
                if len(c) <= 1:
                    break
        for k in best:
            go(left - options[k], chosen + [k])

    go(frozenset(universe), [])
    return sols


@solver('C05')
def shikaku(d):
    n = d['size']
    clues = d['clues']
    assert not d['fixed']
    opts = {}
    for i, (r, c, a) in enumerate(clues):
        for h in range(1, n + 1):
            if a % h or a // h > n:
                continue
            w = a // h
            for top in range(max(0, r - h + 1), min(r, n - h) + 1):
                for left in range(max(0, c - w + 1), min(c, n - w) + 1):
                    cells = {(y, x) for y in range(top, top + h) for x in range(left, left + w)}
                    if sum((y, x) in cells for y, x, _ in clues) == 1:
                        opts[i, (top, left, top + h, left + w)] = frozenset(cells) | {('clue', i)}
    universe = [(y, x) for y in range(n) for x in range(n)] + [('clue', i) for i in range(len(clues))]
    sols = exact_cover(universe, opts)
    assert len(sols) == 1, len(sols)
    return [list(box) for _, box in sorted(sols[0])]


@solver('C06')
def minesweeper(d):
    n = d['size']
    clue = {(r, c): v for r, c, v in d['clues']}
    dom = {(r, c): {0, 1} for r in range(n) for c in range(n) if (r, c) not in clue}
    cons = []
    for (r, c), v in clue.items():
        near = tuple(x for x in dom if max(abs(x[0] - r), abs(x[1] - c)) == 1)
        cons.append((near, lambda *b, v=v: sum(b) == v))
    total = d['mine_count']
    cons.append((tuple(dom), lambda *b: sum(b) == total))
    sol = unique(dom, cons)
    return sorted([list(x) for x, v in sol.items() if v])


@solver('C07')
def tents(d):
    n = d['size']
    trees = [tuple(t) for t in d['trees']]
    bad = {tuple(x) for x in d['forbidden']} | set(trees)
    cand = [(r, c) for r in range(n) for c in range(n) if (r, c) not in bad
            and any(abs(r - y) + abs(c - x) == 1 for y, x in trees)]

    def matched(tents):
        owner = {}

        def augment(i, seen):
            y, x = trees[i]
            for t in tents:
                if abs(t[0] - y) + abs(t[1] - x) == 1 and t not in seen:
                    seen.add(t)
                    if t not in owner or augment(owner[t], seen):
                        owner[t] = i
                        return True
            return False
        return all(augment(i, set()) for i in range(len(trees)))

    sols = []

    def go(start, tents, rows, cols):
        if len(sols) > 1:
            return
        if len(tents) == len(trees):
            if list(rows) == d['row_counts'] and list(cols) == d['col_counts'] and matched(tents):
                sols.append(sorted(list(t) for t in tents))
            return
        for i in range(start, len(cand)):
            r, c = cand[i]
            if rows[r] < d['row_counts'][r] and cols[c] < d['col_counts'][c] and all(max(abs(r - y), abs(c - x)) > 1 for y, x in tents):
                rows[r] += 1
                cols[c] += 1
                go(i + 1, tents + [(r, c)], rows, cols)
                rows[r] -= 1
                cols[c] -= 1

    go(0, [], [0] * n, [0] * n)
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C08')
def liars(d):
    n = d['people']
    st = [[(int(m, 16), k) for m, k in person] for person in d['statements']]
    sols = []
    for h in range(1 << n):
        if all(all((bin(h & m).count('1') == k) == bool(h >> i & 1) for m, k in st[i]) for i in range(n)):
            sols.append([i for i in range(n) if h >> i & 1])
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C09')
def mastermind_permutation(d):
    sols = [list(p) for p in itertools.permutations(range(9))
            if all(sum(a == b for a, b in zip(p, g)) == k for g, k in d['guesses'])]
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C10')
def cryptarithm(d):
    letters = 'ABCDEFGH'
    b = d['base']
    sols = []
    for p in itertools.permutations(range(b), len(letters)):
        m = dict(zip(letters, p))

        def val(w):
            v = 0
            for ch in w:
                v = v * b + m[ch]
            return v
        if all((len(w) == 1 or m[w[0]]) for eq in d['equations'] for w in eq) and all(val(x) + val(y) == val(z) for x, y, z in d['equations']):
            sols.append(list(p))
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C11')
def word_square(d):
    words = d['columns']
    prefixes = {w[:i] for w in words for i in range(7)}
    sols = []

    def go(rows, cols):
        if len(sols) > 1:
            return
        if len(rows) == 6:
            sols.append(rows)
            return
        for w in d['rows']:
            if w in rows or any(r == len(rows) and w[c] != ch for r, c, ch in d['fixed']):
                continue
            nxt = [c + x for c, x in zip(cols, w)]
            if all(c in prefixes for c in nxt):
                go(rows + [w], nxt)

    go([], [''] * 6)
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C12')
def battleships(d):
    n = d['size']
    water = {tuple(x) for x in d['water']}
    places = {}
    for k in set(d['fleet']):
        out = set()
        for r in range(n):
            for c in range(n):
                for dr, dc in ((0, 1), (1, 0)):
                    cells = tuple((r + dr * i, c + dc * i) for i in range(k))
                    if all(y < n and x < n and (y, x) not in water for y, x in cells):
                        out.add(cells)
        places[k] = sorted(out)
    fleet = sorted(d['fleet'], reverse=True)
    sols = set()

    def go(i, ships, used, blocked):
        if len(sols) > 1:
            return
        if i == len(fleet):
            if [sum(y == r for y, x in used) for r in range(n)] == d['rows'] and [sum(x == c for y, x in used) for c in range(n)] == d['columns']:
                sols.add(tuple(sorted(used)))
            return
        for cells in places[fleet[i]]:
            if not blocked.isdisjoint(cells):
                continue
            new = used | set(cells)
            if any(sum(y == r for y, x in new) > d['rows'][r] for r in range(n)) or any(sum(x == c for y, x in new) > d['columns'][c] for c in range(n)):
                continue
            halo = {(y + a, x + b) for y, x in cells for a in (-1, 0, 1) for b in (-1, 0, 1)}
            go(i + 1, ships + [cells], new, blocked | halo)

    go(0, [], set(), set())
    assert len(sols) == 1, len(sols)
    return [list(x) for x in sols.pop()]


@solver('C13')
def bridges(d):
    edges = d['edges']
    deg = d['degree']
    fixed = dict((i, v) for i, v in d['fixed'])
    dom = {i: {fixed[i]} if i in fixed else {0, 1, 2} for i in range(len(edges))}
    cons = [(tuple(i for i, e in enumerate(edges) if v in e), lambda *x, k=k: sum(x) == k) for v, k in enumerate(deg)]
    good = []
    for s in csp(dom, cons, limit=10000):
        seen = {0}
        for _ in deg:
            for i, (a, b) in enumerate(edges):
                if s[i] and (a in seen or b in seen):
                    seen |= {a, b}
        if len(seen) == len(deg):
            good.append([s[i] for i in range(len(edges))])
    assert len(good) == 1, len(good)
    return good[0]


@solver('C14')
def mirrors(d):
    n = d['size']
    move = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    locs = [tuple(m) for m in d['mirrors']]
    fixed = dict((i, v) for i, v in d['fixed'])

    def trace(bits, r, c, way):
        seen = set()
        steps = 0
        while True:
            r, c = r + move[way][0], c + move[way][1]
            steps += 1
            if not (0 <= r < n and 0 <= c < n):
                return [r, c, steps]
            if (r, c) in bits:
                way = way ^ 1 if bits[r, c] else 3 - way
            if (r, c, way) in seen:
                return [-9, -9, steps]
            seen.add((r, c, way))

    sols = []
    for vals in itertools.product((0, 1), repeat=len(locs)):
        if any(vals[i] != v for i, v in fixed.items()):
            continue
        bits = dict(zip(locs, vals))
        if all(trace(bits, *start) == end for start, end in d['probes']):
            sols.append(list(vals))
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C15')
def kakuro(d):
    n = d['size']
    black = {tuple(x) for x in d['black']}
    dom = {(r, c): set(range(1, 10)) for r in range(n) for c in range(n) if (r, c) not in black}
    cons = []
    for cells, total in d['runs']:
        cells = [tuple(x) for x in cells]
        for a, b in itertools.combinations(cells, 2):
            cons.append(((a, b), lambda x, y: x != y))
        cons.append((tuple(cells), lambda *x, k=total: sum(x) == k and len(set(x)) == len(x)))
    for (r, c), v in d['fixed']:
        dom[r, c] = {v}
    sol = unique(dom, cons)
    return [sol[x] for x in sorted(dom)]


@solver('C16')
def slitherlink(d):
    n = d['size']
    edges = [tuple(sorted((tuple(a), tuple(b)))) for a, b in d['edges']]
    index = {e: i for i, e in enumerate(edges)}
    dom = {i: {0, 1} for i in range(len(edges))}
    for i, v in d['fixed']:
        dom[i] = {v}
    cons = []
    for r in range(n + 1):
        for c in range(n + 1):
            near = tuple(i for i, e in enumerate(edges) if (r, c) in e)
            cons.append((near, lambda *x: sum(x) in (0, 2)))
    for r in range(n):
        for c in range(n):
            sides = [((r, c), (r, c + 1)), ((r + 1, c), (r + 1, c + 1)), ((r, c), (r + 1, c)), ((r, c + 1), (r + 1, c + 1))]
            k = d['clues'][r][c]
            if k is not None and k >= 0:
                cons.append((tuple(index[s] for s in sides), lambda *x, k=k: sum(x) == k))
    good = []
    for s in csp(dom, cons, limit=20000):
        on = [edges[i] for i in s if s[i]]
        if not on:
            continue
        seen = {on[0][0]}
        for _ in on:
            for a, b in on:
                if a in seen or b in seen:
                    seen |= {a, b}
        if len(seen) == len({v for e in on for v in e}):
            good.append([s[i] for i in range(len(edges))])
    assert len(good) == 1, len(good)
    return good[0]


@solver('C17')
def queens(d):
    n = d['size']
    bad = {tuple(x) for x in d['blocked']}
    fixed = dict((r, c) for r, c in d['fixed'])
    sols = []

    def go(cols):
        r = len(cols)
        if len(sols) > 1:
            return
        if r == n:
            sols.append(cols)
            return
        for c in ([fixed[r]] if r in fixed else range(n)):
            if (r, c) not in bad and all(c != x and abs(c - x) != r - i for i, x in enumerate(cols)):
                go(cols + [c])

    go([])
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C18')
def dominoes(d):
    g = d['grid']
    h, w = len(g), len(g[0])
    fixed = {tuple(sorted(map(tuple, p))) for p in d['fixed']}
    used_cells = {c for p in fixed for c in p}
    key = lambda p: tuple(sorted(g[r][c] for r, c in p))
    opts = {}
    for r in range(h):
        for c in range(w):
            for y, x in ((r, c + 1), (r + 1, c)):
                p = ((r, c), (y, x))
                if y < h and x < w and (p in fixed or not used_cells & set(p)):
                    opts[p] = frozenset(p) | {("pair",) + key(p)}
    universe = [(r, c) for r in range(h) for c in range(w)] + [("pair", a, b) for a in range(6) for b in range(a, 6)]
    sols = exact_cover(universe, opts)
    assert len(sols) == 1, len(sols)
    return [[list(x) for x in p] for p in sorted(sols[0])]


@solver('C19')
def hidato(d):
    n = d['size']
    at = {k: (r, c) for k, r, c in d['givens']}
    taken = {v: k for k, v in at.items()}
    sols = []

    def go(path):
        k = len(path) + 1
        if len(sols) > 1:
            return
        if k > n * n:
            grid = [[0] * n for _ in range(n)]
            for i, (r, c) in enumerate(path):
                grid[r][c] = i + 1
            sols.append(grid)
            return
        if k in at:
            cand = [at[k]]
        else:
            r, c = path[-1] if path else (None, None)
            cand = [(y, x) for y in range(n) for x in range(n) if (y, x) not in taken]
        for p in cand:
            if p not in path and (not path or max(abs(p[0] - path[-1][0]), abs(p[1] - path[-1][1])) == 1):
                go(path + [p])

    go([])
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C20')
def kenken(d):
    n = d['size']
    dom, cons = latin(n, range(1, n + 1))
    ops = {'+': lambda x, k: sum(x) == k, '*': lambda x, k: x[0] * x[-1] == k if len(x) == 2 else x[0] == k,
           '-': lambda x, k: abs(x[0] - x[1]) == k, '=': lambda x, k: x[0] == k}
    for cells, op, k in d['cages']:
        cons.append((tuple(tuple(c) for c in cells), lambda *x, op=op, k=k: ops[op](x, k)))
    for r, c, v in d['fixed']:
        dom[r, c] = {v}
    return square(unique(dom, cons), n)


@solver('C21')
def pairings(d):
    n = d['people']
    dom = {(k, i): set(range(n)) for k in (0, 1) for i in range(n)}
    cons = [(((k, a), (k, b)), lambda x, y: x != y) for k in (0, 1) for a, b in itertools.combinations(range(n), 2)]
    for clue in d['clues']:
        i, kind = clue[0], clue[1]
        if kind == 'sum':
            cons.append((((0, i), (1, i)), lambda x, y, k=clue[2]: x + y == k))
        elif kind == 'cross':
            cons.append((((0, i), (1, clue[2])), lambda x, y, k=clue[3]: x - y == k))
        else:
            assert kind == 'first', kind
            dom[0, i] = {clue[2]}
    sols = csp(dom, cons)
    assert len(sols) == 1, f'{len(sols)} solutions'
    return [[sols[0][k, i] for i in range(n)] for k in (0, 1)]


@solver('C22')
def color_registry(d):
    totals = d['totals']
    n = sum(totals)
    dom = {i: set(range(5)) for i in range(n)}
    cons = [((i, j), lambda x, y, a=a, b=b, v=v: (a * x + b * y) % 5 == v) for i, j, a, b, v in d['relations']]
    good = [s for s in csp(dom, cons, limit=5000) if [list(s.values()).count(c) for c in range(5)] == totals]
    assert len(good) == 1, len(good)
    return [good[0][i] for i in range(n)]


@solver('C23')
def diagonal_sudoku(d):
    boxes = [[(r + y, c + x) for y in range(3) for x in range(3)] for r in (0, 3, 6) for c in (0, 3, 6)]
    diagonals = [[(i, i) for i in range(9)], [(i, 8 - i) for i in range(9)]]
    dom, cons = latin(9, range(1, 10), boxes + diagonals)
    for r, c, v in d['givens']:
        dom[r, c] = {v}
    return square(unique(dom, cons), 9)


@solver('C24')
def nonogram(d):
    rows, cols = d['rows'], d['columns']
    h, w = len(rows), len(cols)

    def runs(line):
        return [len(list(g)) for bit, g in itertools.groupby(line) if bit]
    row_opts = [[p for p in itertools.product((0, 1), repeat=w) if runs(p) == [x for x in rows[r] if x]
                 and all(p[c] == v for rr, c, v in d['givens'] if rr == r)] for r in range(h)]
    col_opts = [[p for p in itertools.product((0, 1), repeat=h) if runs(p) == [x for x in cols[c] if x]] for c in range(w)]
    sols = []

    def go(grid, live):
        if len(sols) > 1:
            return
        r = len(grid)
        if r == h:
            sols.append([list(x) for x in grid])
            return
        for p in row_opts[r]:
            nxt = [[q for q in live[c] if q[r] == p[c]] for c in range(w)]
            if all(nxt):
                go(grid + [p], nxt)

    go([], col_opts)
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C25')
def marked_walls(d):
    n = 5
    dom, cons = latin(n, range(1, 6))
    code = lambda x, y: (abs(x - y) == 1) + 2 * (x == 2 * y or y == 2 * x)
    for key, dr, dc in (('horizontal', 0, 1), ('vertical', 1, 0)):
        for r, c, v in d[key]:
            cons.append((((r, c), (r + dr, c + dc)), lambda x, y, v=v: code(x, y) == v))
    for r, c, v in d['givens']:
        dom[r, c] = {v}
    return square(unique(dom, cons), n)


@solver('C26')
def adjacency_sums(d):
    dom, cons = latin(6, range(1, 7))
    for r1, c1, r2, c2, s in d['sums']:
        cons.append((((r1, c1), (r2, c2)), lambda x, y, s=s: x + y == s))
    for r, c, v in d['givens']:
        dom[r, c] = {v}
    return square(unique(dom, cons), 6)


@solver('C27')
def zebra(d):
    perms = list(itertools.permutations(range(5)))
    sols = []
    for p1, p2, p3 in itertools.product(perms, repeat=3):
        t = (range(5), p1, p2, p3)
        if all(t[b][t[a].index(v)] == w for a, v, b, w in d['clues']):
            sols.append([list(x) for x in zip(p1, p2, p3)])
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C28')
def mosaic(d):
    h, w = len(d['rows']), len(d['cols'])
    dom = {(r, c): {0, 1, 2} for r in range(h) for c in range(w)}
    for r, c, v in d['givens']:
        dom[r, c] = {v}
    cons = []
    groups = [([(r, c) for c in range(w)], d['rows'][r]) for r in range(h)]
    groups += [([(r, c) for r in range(h)], d['cols'][c]) for c in range(w)]
    groups += [([(r + y, c + x) for y in (0, 1) for x in (0, 1)], k) for r, c, *k in d['windows']]
    for cells, want in groups:
        cons.append((tuple(cells), lambda *x, k=want: [x.count(0), x.count(1), x.count(2)] == k))
    sol = unique(dom, cons)
    return [[sol[r, c] for c in range(w)] for r in range(h)]


@solver('C29')
def rank_order(d):
    n = d['residents']
    sols = [list(p) for p in itertools.permutations(range(n))
            if all((p[a] < p[b]) == bool(v) for a, b, v in d['comparisons'])]
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C30')
def akari(d):
    n = d['size']
    walls = {(r, c): k for r, c, k in d['walls']}
    free = [(r, c) for r in range(n) for c in range(n) if (r, c) not in walls]
    anchors = {(r, c): v for r, c, v in d['anchors']}

    def seen(cell):
        out = {cell}
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            r, c = cell[0] + dr, cell[1] + dc
            while 0 <= r < n and 0 <= c < n and (r, c) not in walls:
                out.add((r, c))
                r, c = r + dr, c + dc
        return out
    lit = {c: seen(c) for c in free}
    sols = []
    for bits in itertools.product((0, 1), repeat=len(free)):
        bulbs = {c for c, b in zip(free, bits) if b}
        if any((c in bulbs) != bool(v) for c, v in anchors.items()):
            continue
        # a clue of -1 or None would mean an unnumbered wall
        if any(k is not None and k >= 0 and sum(abs(r - y) + abs(c - x) == 1 for y, x in bulbs) != k for (r, c), k in walls.items()):
            continue
        if any(lit[b] & bulbs != {b} for b in bulbs) or set().union(*(lit[b] for b in bulbs)) != set(free):
            continue
        sols.append(sorted(list(b) for b in bulbs))
        if len(sols) > 1:
            break
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C31')
def hitori(d):
    g = d['values']
    n = len(g)
    cells = [(r, c) for r in range(n) for c in range(n)]
    anchors = {(r, c): v for r, c, v in d['anchors']}
    sols = []
    for shade in itertools.combinations(cells, d['shaded_count']):
        s = set(shade)
        if any((c in s) != bool(v) for c, v in anchors.items()):
            continue
        if any(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in itertools.combinations(shade, 2)):
            continue
        rows = [[g[r][c] for c in range(n) if (r, c) not in s] for r in range(n)]
        cols = [[g[r][c] for r in range(n) if (r, c) not in s] for c in range(n)]
        if any(len(set(x)) != len(x) for x in rows + cols):
            continue
        left = set(cells) - s
        todo = [left.pop()]
        while todo:
            r, c = todo.pop()
            for p in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if p in left:
                    left.remove(p)
                    todo.append(p)
        if not left:
            sols.append(sorted(list(x) for x in s))
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C32')
def locker_sums(d):
    sols = [list(p) for p in itertools.permutations(range(1, 9))
            if all(sum(p[i] for i in idx) == t for idx, t in d['clues']) and all(p[i] == v for i, v in d['givens'])]
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C33')
def tally_image(d):
    n = 5
    dom = {(r, c): {0, 1} for r in range(n) for c in range(n)}
    for r, c, v in d['anchors']:
        dom[r, c] = {v}
    cons = []
    for r, c, k in d['clues']:
        near = tuple(x for x in dom if abs(x[0] - r) <= 1 and abs(x[1] - c) <= 1)
        cons.append((near, lambda *b, k=k: sum(b) == k))
    return square(unique(dom, cons), n)


@solver('C34')
def line_offsets(d):
    sols = []
    for order in itertools.permutations(range(8)):
        pos = {who: i for i, who in enumerate(order)}
        if all(pos[b] - pos[a] == k for a, b, k in d['offsets']):
            sols.append(list(order))
    assert len(sols) == 1, len(sols)
    return sols[0]


@solver('C35')
def parity(d):
    sols = [list(b) for b in itertools.product((0, 1), repeat=7)
            if all(sum(b[i] for i in g) % 2 == p for g, p in d['groups']) and all(b[i] == v for i, v in d['anchors'])]
    assert len(sols) == 1, len(sols)
    return sols[0]
