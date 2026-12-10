def find_maximum_clique(graph):
    """Return one maximum clique of a simple undirected adjacency map."""
    best = set()
    order = {v: i for i, v in enumerate(graph)}

    def search(R, P):
        nonlocal best
        if len(R) > len(best):
            best = R

        for v in sorted(P, key=order.__getitem__):
            if len(R) + len(P) <= len(best):
                return

            search(R | {v}, P & graph[v])
            P.remove(v)

    search(set(), set(graph))
    return best
