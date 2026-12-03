"""
Bron–Kerbosch algorithm, version 1: without pivoting (basic form).
Enumerates all maximal cliques of an undirected graph.

Pseudocode:
    BronKerbosch1(R, P, X):
        if P and X are both empty:
            report R as a maximal clique
        for each vertex v in P:
            BronKerbosch1(R ⋃ {v}, P ⋂ N(v), X ⋂ N(v))
            P := P \\ {v}
            X := X ⋃ {v}

    Initial call: R = X = {}, P = V(G)

Usage:
    python3 bron_kerbosch1.py              # run on the built-in example graph
    python3 bron_kerbosch1.py graph.txt    # read an edge list from a file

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


def bron_kerbosch1(R, P, X, graph, cliques):
    """
    R: the clique currently being built
    P: candidate vertices that may still be added to R
    X: excluded vertices (already processed; must not be added again)
    """
    global call_count
    call_count += 1
    if not P and not X:
        cliques.append(R)  # report R as a maximal clique
        return
    # Iterate over a snapshot of P, because P is modified inside the loop
    for v in list(P):
        N_v = graph[v]
        bron_kerbosch1(R | {v}, P & N_v, X & N_v, graph, cliques)
        P = P - {v}   # P := P \ {v}
        X = X | {v}   # X := X ⋃ {v}


def find_maximal_cliques(graph):
    cliques = []
    bron_kerbosch1(set(), set(graph), set(), graph, cliques)
    return cliques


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
    cliques = find_maximal_cliques(graph)

    # Sort by size (descending), then lexicographically, for readability
    cliques = sorted((sorted(c, key=str) for c in cliques),
                     key=lambda c: (-len(c), [str(x) for x in c]))
    print(f"Found {len(cliques)} maximal cliques ({call_count} recursive calls):")
    for c in cliques:
        print("{" + ", ".join(map(str, c)) + "}")


if __name__ == "__main__":
    main()
