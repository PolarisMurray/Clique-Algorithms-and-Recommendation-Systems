"""
Traced versions of the three Bron–Kerbosch variants.

They run the same algorithms as the files in ../bron_kerbosch, but instead of
only collecting cliques they record every recursive call as a node of the
recursion tree, so the search can be drawn.

To make the drawing reproducible, vertices are always tried in sorted order
and pivot ties are broken by the smallest vertex.
"""

from common import sorted_vertices
from bron_kerbosch3 import degeneracy_ordering


class CallNode:
    """One recursive call BronKerbosch(R, P, X) in the recursion tree."""

    def __init__(self, R, P, X, added=None, index=None):
        self.R = set(R)
        self.P = set(P)          # P and X as they were when the call started
        self.X = set(X)
        self.added = added       # the vertex v that was added to R to reach this call
        self.index = index       # order of the call (1 = first call)
        self.pivot = None
        self.children = []
        self.is_outer_loop = False  # True only for the BK3 outer-loop pseudo-node

    @property
    def is_clique(self):
        return not self.is_outer_loop and not self.P and not self.X

    @property
    def is_dead_end(self):
        """A call that neither reports a clique nor branches further."""
        return not self.is_outer_loop and not self.is_clique and not self.children


class Tracer:
    def __init__(self, graph):
        self.graph = graph
        self.calls = 0
        self.cliques = []

    def _new_node(self, R, P, X, added):
        self.calls += 1
        return CallNode(R, P, X, added, self.calls)

    def _pivot(self, P, X):
        """Pivot u in P ⋃ X maximizing |P ⋂ N(u)| (ties: smallest vertex)."""
        best, best_count = None, -1
        for u in sorted_vertices(P | X):
            c = len(P & self.graph[u])
            if c > best_count:
                best, best_count = u, c
        return best

    # ---- Version 1: no pivot -------------------------------------------
    def bk1(self, R, P, X, added=None):
        node = self._new_node(R, P, X, added)
        if not P and not X:
            self.cliques.append(set(R))
            return node
        for v in sorted_vertices(P):
            N_v = self.graph[v]
            node.children.append(self.bk1(R | {v}, P & N_v, X & N_v, v))
            P = P - {v}
            X = X | {v}
        return node

    # ---- Version 2: with pivot -----------------------------------------
    def bk2(self, R, P, X, added=None):
        node = self._new_node(R, P, X, added)
        if not P and not X:
            self.cliques.append(set(R))
            return node
        u = self._pivot(P, X)
        node.pivot = u
        for v in sorted_vertices(P - self.graph[u]):
            N_v = self.graph[v]
            node.children.append(self.bk2(R | {v}, P & N_v, X & N_v, v))
            P = P - {v}
            X = X | {v}
        return node

    # ---- Version 3: degeneracy ordering + pivot ------------------------
    def bk3(self):
        P, X = set(self.graph), set()
        order, d = degeneracy_ordering(self.graph)
        root = CallNode(set(), P, X)  # pseudo-node for the outer loop (not a call)
        root.is_outer_loop = True
        root.order, root.degeneracy = order, d
        for v in order:
            N_v = self.graph[v]
            root.children.append(self.bk2({v}, P & N_v, X & N_v, v))
            P = P - {v}
            X = X | {v}
        return root


def trace(graph, version):
    """Run version 1, 2 or 3 and return (root_node, tracer)."""
    t = Tracer(graph)
    if version == 1:
        root = t.bk1(set(), set(graph), set())
    elif version == 2:
        root = t.bk2(set(), set(graph), set())
    elif version == 3:
        root = t.bk3()
    else:
        raise ValueError("version must be 1, 2 or 3")
    return root, t
