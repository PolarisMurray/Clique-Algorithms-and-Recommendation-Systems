"""
Practice: from finding one triangle to Bron-Kerbosch.

G is a simple undirected graph: G[v] is the set of neighbours of v.
Run python3 practice/check.py to check all four exercises.
"""

EXAMPLE_G = {1: {2, 5}, 2: {1, 3, 5}, 3: {2, 4}, 4: {3, 5, 6}, 5: {1, 2, 4}, 6: {4}}


# Exercise 1: return one triangle (u, v, w), or None if G has no triangle.
# find_triangle(EXAMPLE_G) -> (1, 2, 5), in any order
def find_triangle(G):
    for u in G:
        for v in G[u]:
            common = G[u] & G[v]
            if common:
                return u, v, next(iter(common))
    return None


# Exercise 2: return every triangle exactly once, as a list of (u, v, w).
# all_triangles(EXAMPLE_G) -> [(1, 2, 5)]
def all_triangles(G):
    triangles = []
    # Use the graph's key order so vertex labels do not need to be comparable.
    order = {v: i for i, v in enumerate(G)}
    for u in G:
        for v in G[u]:
            if order[u] >= order[v]:
                continue
            for w in G[u] & G[v]:
                if order[v] < order[w]:
                    triangles.append((u, v, w))
    return triangles


# Exercise 3: return the vertices that can be added to the clique R,
# i.e. the intersection of N(r) over all r in R. If R is empty, return set(G).
# candidates(EXAMPLE_G, {1, 2}) -> {5}
# candidates(EXAMPLE_G, {4}) -> {3, 5, 6}
def candidates(G, R):
    result = set(G)
    for r in R:
        result &= G[r]
    return result


# Exercise 4: basic Bron-Kerbosch (no pivot). Append every maximal clique to out.
# R: clique being built, P: vertices that may still join R, X: vertices already done.
def bron_kerbosch(G, R, P, X, out):
    if not P and not X:
        out.append(R)
        return
    for v in list(P):
        neighbours = G[v]
        bron_kerbosch(G, R | {v}, P & neighbours, X & neighbours, out)
        P = P - {v}
        X = X | {v}


# Already done: calls your bron_kerbosch with R = X = {}, P = all vertices.
def maximal_cliques(G):
    out = []
    bron_kerbosch(G, set(), set(G), set(), out)
    return out
