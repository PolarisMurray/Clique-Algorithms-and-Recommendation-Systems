"""
Bron–Kerbosch algorithm, version 3: with vertex ordering (degeneracy ordering).
Enumerates all maximal cliques of an undirected graph.

Pseudocode:
    BronKerbosch3(G):
        P = V(G)
        R = X = {}
        for each vertex v in a degeneracy ordering of G:
            BronKerbosch2({v}, P ⋂ N(v), X ⋂ N(v))
            P := P \\ {v}
            X := X ⋃ {v}

The outer loop visits vertices in degeneracy order, so the candidate set P of
each top-level call has at most d vertices (d = degeneracy of G). Below the
top level, the pivoting version BronKerbosch2 is used.

Degeneracy ordering: repeatedly remove a vertex of minimum degree from the
remaining graph (implemented with a bucket queue, O(n + m)).

Usage:
    python3 bron_kerbosch3.py              # run on the built-in example graph
    python3 bron_kerbosch3.py graph.txt    # read an edge list from a file

Edge-list format: one undirected edge "u v" per line (integers or strings);
a line with a single vertex declares an isolated vertex; lines starting
with # are comments.
"""

import sys
from collections import defaultdict

call_count = 0  # number of recursive calls, to compare efficiency between versions


def build_graph(edges, vertices=()):
    """Build the adjacency map v -> N(v) from an edge list."""
    graph = defaultdict(set)
    for v in vertices:
        graph[v]  # make sure isolated vertices are in the graph
    for u, v in edges:
        graph[u]
        graph[v]
        if u == v:
            continue  # ignore self-loops
        graph[u].add(v)
        graph[v].add(u)
    return dict(graph)


def degeneracy_ordering(graph):
    """
    Return (order, d): a degeneracy ordering of the vertices and the
    degeneracy d of the graph. Each step removes a vertex of minimum degree
    among the remaining vertices; vertices are kept in buckets by degree.
    """
    degree = {v: len(graph[v]) for v in graph}
    max_deg = max(degree.values(), default=0)
    buckets = [set() for _ in range(max_deg + 1)]  # buckets[k] = vertices of current degree k
    for v, k in degree.items():
        buckets[k].add(v)

    removed = set()
    order = []
    d = 0
    i = 0  # index of the smallest non-empty bucket
    for _ in range(len(graph)):
        while not buckets[i]:
            i += 1
        v = buckets[i].pop()
        d = max(d, i)
        order.append(v)
        removed.add(v)
        for w in graph[v]:
            if w not in removed:
                buckets[degree[w]].remove(w)
                degree[w] -= 1
                buckets[degree[w]].add(w)
        i = max(i - 1, 0)  # a neighbor's degree drops by at most 1
    return order, d


def choose_pivot(P, X, graph):
    """Choose the pivot u in P ⋃ X that maximizes |P ⋂ N(u)|."""
    return max(P | X, key=lambda u: len(P & graph[u]))


def bron_kerbosch2(R, P, X, graph, cliques):
    """Inner recursion with pivoting (same as bron_kerbosch2.py)."""
    global call_count
    call_count += 1
    if not P and not X:
        cliques.append(R)  # report R as a maximal clique
        return
    u = choose_pivot(P, X, graph)
    for v in list(P - graph[u]):
        N_v = graph[v]
        bron_kerbosch2(R | {v}, P & N_v, X & N_v, graph, cliques)
        P = P - {v}   # P := P \ {v}
        X = X | {v}   # X := X ⋃ {v}


def bron_kerbosch3(graph, cliques):
    """Outer level: visit vertices in degeneracy order, without a pivot.
    Returns the degeneracy d."""
    P = set(graph)
    X = set()
    order, d = degeneracy_ordering(graph)
    for v in order:
        N_v = graph[v]
        bron_kerbosch2({v}, P & N_v, X & N_v, graph, cliques)
        P.discard(v)   # P := P \ {v}
        X.add(v)       # X := X ⋃ {v}
    return d


def find_maximal_cliques(graph):
    cliques = []
    d = bron_kerbosch3(graph, cliques)
    return cliques, d


def read_edges(path):
    """Read an edge-list file; returns (edges, isolated_vertices)."""
    edges, vertices = [], []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            parts = [int(p) if p.lstrip("-").isdigit() else p for p in parts]
            if len(parts) == 1:
                vertices.append(parts[0])
            else:
                edges.append((parts[0], parts[1]))
    return edges, vertices


def main():
    if len(sys.argv) > 1:
        edges, vertices = read_edges(sys.argv[1])
    else:
        # Example graph: the 6-vertex graph from the Wikipedia article on Bron–Kerbosch
        edges = [(1, 2), (1, 5), (2, 3), (2, 5), (3, 4), (4, 5), (4, 6)]
        vertices = []

    graph = build_graph(edges, vertices)
    sys.setrecursionlimit(max(1000, 2 * len(graph) + 100))
    cliques, d = find_maximal_cliques(graph)

    # Sort by size (descending), then lexicographically, for readability
    cliques = sorted((sorted(c, key=str) for c in cliques),
                     key=lambda c: (-len(c), [str(x) for x in c]))
    print(f"Degeneracy of the graph: d = {d}")
    print(f"Found {len(cliques)} maximal cliques ({call_count} recursive calls):")
    for c in cliques:
        print("{" + ", ".join(map(str, c)) + "}")


if __name__ == "__main__":
    main()
