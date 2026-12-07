"""
Check the functions you wrote in practice/exercises.py.

Usage:
    python3 practice/check.py  # check all exercises
    python3 practice/check.py 2  # check exercise 2 only

The answer key is brute force (try every triple / every subset), independent
of how you wrote your code. When a graph fails, it is saved to
practice/last_failed.txt so you can draw it:
    python3 visualization/triangle_viz.py practice/last_failed.txt
"""

import copy
import inspect
import itertools
import os
import random
import sys
import traceback
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import exercises  # noqa: E402

FAILED_PATH = os.path.join(HERE, "last_failed.txt")


# ---------------------------------------------------------------------------
# Test graphs
# ---------------------------------------------------------------------------

def make_graph(edges, vertices=()):
    G = {v: set() for v in vertices}
    for u, v in edges:
        G.setdefault(u, set()).add(v)
        G.setdefault(v, set()).add(u)
    return G


def complete(n):
    return make_graph(itertools.combinations(range(n), 2))


def cycle(n):
    return make_graph((i, (i + 1) % n) for i in range(n))


def random_graph(seed):
    rng = random.Random(seed)
    n = rng.randint(4, 11)
    p = rng.choice([0.2, 0.35, 0.5, 0.7])
    edges = [e for e in itertools.combinations(range(n), 2) if rng.random() < p]
    return make_graph(edges, range(n))


TEST_GRAPHS = [
    ("example graph", make_graph([(1, 2), (1, 5), (2, 3), (2, 5), (3, 4), (4, 5), (4, 6)])),
    ("empty graph (no vertices)", {}),
    ("single edge", make_graph([(0, 1)])),
    ("path 0-1-2-3", make_graph([(0, 1), (1, 2), (2, 3)])),
    ("star", make_graph([(0, i) for i in range(1, 6)])),
    ("5-cycle C5", cycle(5)),
    ("complete bipartite K3,3", make_graph([(a, b) for a in range(3) for b in range(3, 6)])),
    ("triangle K3", complete(3)),
    ("complete graph K4", complete(4)),
    ("complete graph K5", complete(5)),
    ("diamond (two triangles sharing an edge)", make_graph([(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)])),
    ("triangle + isolated vertices", make_graph([(0, 1), (1, 2), (0, 2)], vertices=[3, 4])),
] + [(f"random graph #{s}", random_graph(s)) for s in range(30)]


# ---------------------------------------------------------------------------
# Answer key (brute force)
# ---------------------------------------------------------------------------

def ref_triangles(G):
    return {frozenset(t) for t in itertools.combinations(sorted(G), 3)
            if t[1] in G[t[0]] and t[2] in G[t[0]] and t[2] in G[t[1]]}


def ref_candidates(G, R):
    return {x for x in G if x not in R and all(x in G[r] for r in R)}


def ref_maximal_cliques(G):
    if not G:
        # The only maximal clique of the empty graph is the empty set; BK reports R = {} once.
        return {frozenset()}
    found = set()
    for k in range(1, len(G) + 1):
        for S in itertools.combinations(sorted(G), k):
            is_clique = all(b in G[a] for a, b in itertools.combinations(S, 2))
            if is_clique and not ref_candidates(G, set(S)):
                found.add(frozenset(S))
    return found


# ---------------------------------------------------------------------------
# Validators: given your return value, say what is wrong (None = correct)
# ---------------------------------------------------------------------------

def fmt(s):
    s = sorted(s, key=str)
    return "{" + ", ".join(map(str, s)) + "}" if s else "{}"


def missing_edges(G, vs):
    return [f"{a}-{b}" for a, b in itertools.combinations(vs, 2) if b not in G.get(a, ())]


def as_triple(t):
    try:
        tt = tuple(t)
        if len(tt) != 3 or len(set(tt)) != 3:
            return None
    except TypeError:
        return None
    return tt


def validate_find_triangle(G, res):
    has = bool(ref_triangles(G))
    if res is None:
        return "G has a triangle, but you returned None" if has else None
    if not has:
        return f"G has no triangle, so return None; you returned {res!r}"
    t = as_triple(res)
    if t is None:
        return f"expected 3 different vertices (u, v, w), got {res!r}"
    miss = missing_edges(G, t)
    if miss:
        return f"{res!r} is not a triangle: missing edge {', '.join(miss)}"
    return None


def validate_all_triangles(G, res):
    if res is None:
        return "returned None (forgot to return?)"
    try:
        items = list(res)
    except TypeError:
        return f"expected a list of triples, got {res!r}"
    found = []
    for t in items:
        tt = as_triple(t)
        if tt is None:
            return f"{t!r} in your list is not 3 different vertices"
        miss = missing_edges(G, tt)
        if miss:
            return f"{t!r} is not a triangle: missing edge {', '.join(miss)}"
        found.append(frozenset(tt))
    counts = Counter(found)
    for t, c in counts.items():
        if c > 1:
            return f"triangle {fmt(t)} appears {c} times (each must appear once)"
    missing = ref_triangles(G) - set(found)
    if missing:
        example = min(missing, key=sorted)
        return f"missed {len(missing)} triangle(s), e.g. {fmt(example)}"
    return None


def validate_candidates(G, R, res):
    expected = ref_candidates(G, R)
    try:
        got = set(res)
    except TypeError:
        return f"R = {fmt(R)}: expected a set, got {res!r}"
    if got != expected:
        return f"R = {fmt(R)}: expected {fmt(expected)}, got {fmt(got)}"
    return None


def validate_cliques(G, res):
    try:
        found = [frozenset(c) for c in res]
    except TypeError:
        return f"out should contain sets, got {res!r}"
    counts = Counter(found)
    for c, k in counts.items():
        if k > 1:
            return f"clique {fmt(c)} was reported {k} times"
    expected = ref_maximal_cliques(G)
    wrong = set(found) - expected
    if wrong:
        c = min(wrong, key=sorted)
        return f"{fmt(c)} is not a maximal clique (not a clique, or a vertex can still be added)"
    missing = expected - set(found)
    if missing:
        c = min(missing, key=sorted)
        return f"missed {len(missing)} maximal clique(s), e.g. {fmt(c)}"
    return None


# ---------------------------------------------------------------------------
# Running your code
# ---------------------------------------------------------------------------

def todos_left(fn):
    """Number of lines in fn that still contain the template's `...` (comments ignored)."""
    lines = inspect.getsource(fn).splitlines()
    return sum("..." in line.split("#")[0] for line in lines)


def where(e):
    for fr in reversed(traceback.extract_tb(e.__traceback__)):
        if os.path.basename(fr.filename) == "exercises.py":
            return f" (exercises.py line {fr.lineno}: {fr.line})"
    return ""


def attempt(fn, *args):
    """Call your function. Returns (result, None) or (None, error message)."""
    try:
        return fn(*args), None
    except RecursionError:
        return None, "infinite recursion (RecursionError): the recursion never stops"
    except Exception as e:  # noqa: BLE001 - report any bug in the student's code
        return None, f"crashed with {type(e).__name__}: {e}{where(e)}"


def test_sets(G):
    """The R values tested in exercise 3: empty set, every vertex, edge and triangle."""
    yield set()
    for v in sorted(G):
        yield {v}
    for a in sorted(G):
        for b in sorted(G[a]):
            if a < b:
                yield {a, b}
    for t in sorted(ref_triangles(G), key=sorted):
        yield set(t)


def case_1(G):
    res, err = attempt(exercises.find_triangle, G)
    return err or validate_find_triangle(G, res)


def case_2(G):
    res, err = attempt(exercises.all_triangles, G)
    return err or validate_all_triangles(G, res)


def case_3(G):
    for R in test_sets(G):
        res, err = attempt(exercises.candidates, G, set(R))
        if err:
            return f"R = {fmt(R)}: {err}"
        msg = validate_candidates(G, R, res)
        if msg:
            return msg
    return None


def case_4(G):
    res, err = attempt(exercises.maximal_cliques, G)
    return err or validate_cliques(G, res)


# number -> (function you write, test case)
EXERCISES = {
    1: ("find_triangle", case_1),
    2: ("all_triangles", case_2),
    3: ("candidates", case_3),
    4: ("bron_kerbosch", case_4),
}


def describe(G):
    edges = sorted({tuple(sorted((a, b))) for a in G for b in G[a]})
    isolated = sorted(v for v in G if not G[v])
    text = "edges: " + (", ".join(f"{a}-{b}" for a, b in edges) or "none")
    if isolated:
        text += "; isolated: " + ", ".join(map(str, isolated))
    return text


def save_graph(G):
    edges = sorted({tuple(sorted((a, b))) for a in G for b in G[a]})
    with open(FAILED_PATH, "w", encoding="utf-8") as f:
        f.write("# last graph that failed in practice/check.py\n")
        for a, b in edges:
            f.write(f"{a} {b}\n")
        for v in sorted(G):
            if not G[v]:
                f.write(f"{v}\n")


def run(number):
    name, case = EXERCISES[number]
    label = f"Exercise {number} {name}:"
    todos = todos_left(getattr(exercises, name))
    if todos:
        print(f"{label} not done yet ({todos} line(s) still contain ...)")
        return None
    for gname, G in TEST_GRAPHS:
        G_in = copy.deepcopy(G)
        msg = case(G_in)
        if G_in != G:
            # Checked first: a changed G also changes what "correct" means.
            msg = "your function changed the input graph G (treat it as read-only)"
        if msg:
            print(f"{label} FAILED on '{gname}'")
            print(f"  {describe(G)}")
            print(f"  problem: {msg}")
            if G:
                save_graph(G)
                print("  saved to practice/last_failed.txt; draw it with:")
                print("  python3 visualization/triangle_viz.py practice/last_failed.txt")
            return False
    print(f"{label} OK, passed all {len(TEST_GRAPHS)} graphs")
    return True


def main():
    if len(sys.argv) > 1:
        try:
            numbers = [int(a) for a in sys.argv[1:]]
            assert all(n in EXERCISES for n in numbers)
        except (ValueError, AssertionError):
            sys.exit("usage: python3 practice/check.py [1|2|3|4]")
    else:
        numbers = sorted(EXERCISES)
    for n in numbers:
        if run(n) is False and len(numbers) > 1:
            print("  (fix this one first; later exercises were not checked)")
            break


if __name__ == "__main__":
    main()
