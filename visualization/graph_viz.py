"""
Draw a graph and its maximal cliques as an SVG file.

The first panel shows the whole graph G. Every following panel shows G again
with one maximal clique highlighted (its vertices filled, its edges thick),
so each clique can be read on its own even when cliques share vertices.
Cliques are found with Bron–Kerbosch version 2 and listed largest first.
Hover over a vertex (in a browser) to see its degree and its cliques.

Usage:
    python3 graph_viz.py                       # example graph
    python3 graph_viz.py graph.txt -o g.svg
    python3 graph_viz.py --layout circle       # spring (default) or circle
    python3 graph_viz.py --cols 4 --max-panels 12 --theme dark

Output goes to visualization/output/ unless -o is given.
"""

import argparse
import math
import random
import sys

from common import (esc, ensure_output_path, fmt_set, load_graph, sorted_vertices,
                    svg_document, vkey)
from bron_kerbosch2 import find_maximal_cliques

MARGIN = 24
PANEL = 280          # panel width
PANEL_GAP = 16
PANEL_HEAD = 50      # space for the panel title
PANEL_PAD = 26       # padding between the panel border and the drawing
DRAW = PANEL - 2 * PANEL_PAD           # side of the square drawing area
NODE_BAND = 16       # keeps vertices on the top edge clear of the title
PANEL_H = PANEL_HEAD + NODE_BAND + DRAW + PANEL_PAD  # panel height


# ---------------------------------------------------------------------------
# Layouts: return {vertex: (x, y)} with coordinates in [0, 1]
# ---------------------------------------------------------------------------

def circle_layout(graph):
    vs = sorted_vertices(graph)
    n = len(vs)
    if n == 1:
        return {vs[0]: (0.5, 0.5)}
    pos = {}
    for i, v in enumerate(vs):
        a = -math.pi / 2 + 2 * math.pi * i / n   # start at the top, go clockwise
        pos[v] = (0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a))
    return pos


def spring_layout(graph, iterations=400, seed=0):
    """Fruchterman–Reingold force-directed layout in the unit square
    (deterministic for a fixed seed)."""
    vs = sorted_vertices(graph)
    n = len(vs)
    if n <= 2:
        return circle_layout(graph)
    rng = random.Random(seed)
    # start from a slightly jittered circle
    pos = {v: [x + rng.uniform(-0.02, 0.02), y + rng.uniform(-0.02, 0.02)]
           for v, (x, y) in circle_layout(graph).items()}
    k = math.sqrt(1.0 / n)          # ideal edge length
    temp = 0.1
    cool = temp / (iterations + 1)
    for _ in range(iterations):
        disp = {v: [0.0, 0.0] for v in vs}
        for i in range(n):          # repulsion between every pair
            a = vs[i]
            for j in range(i + 1, n):
                b = vs[j]
                dx = pos[a][0] - pos[b][0]
                dy = pos[a][1] - pos[b][1]
                d = max(math.hypot(dx, dy), 1e-4)
                f = k * k / d
                disp[a][0] += dx / d * f
                disp[a][1] += dy / d * f
                disp[b][0] -= dx / d * f
                disp[b][1] -= dy / d * f
        for a in vs:                # attraction along edges
            for b in graph[a]:
                dx = pos[a][0] - pos[b][0]
                dy = pos[a][1] - pos[b][1]
                d = max(math.hypot(dx, dy), 1e-4)
                f = d * d / k / 2   # each edge is seen from both ends
                disp[a][0] -= dx / d * f
                disp[a][1] -= dy / d * f
        for v in vs:                # move at most `temp`, staying inside the unit frame
            dx, dy = disp[v]
            d = max(math.hypot(dx, dy), 1e-9)
            step = min(d, temp)
            pos[v][0] = min(1.0, max(0.0, pos[v][0] + dx / d * step))
            pos[v][1] = min(1.0, max(0.0, pos[v][1] + dy / d * step))
        temp -= cool
    # rescale into [0, 1] x [0, 1], keeping the aspect ratio
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1e-9)
    ox = (1 - (max(xs) - min(xs)) / span) / 2
    oy = (1 - (max(ys) - min(ys)) / span) / 2
    return {v: ((p[0] - min(xs)) / span + ox, (p[1] - min(ys)) / span + oy)
            for v, p in pos.items()}


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------

def node_radius(n):
    if n <= 15:
        return 14
    if n <= 30:
        return 11
    if n <= 60:
        return 8
    return 5


def draw_panel(graph, pos, x, y, title, subtitle, clique, tooltips):
    """One panel: the whole graph, with `clique` (a set, possibly empty) highlighted."""
    n = len(graph)
    r = node_radius(n)
    top = y + PANEL_HEAD + NODE_BAND

    def at(v):
        px, py = pos[v]
        return x + PANEL_PAD + px * DRAW, top + py * DRAW

    out = [f'<rect x="{x}" y="{y}" width="{PANEL}" height="{PANEL_H}" '
           f'rx="8" fill="var(--surface)" stroke="var(--hairline)"/>',
           f'<text x="{x + 14}" y="{y + 22}" font-size="14" font-weight="600">{esc(title)}</text>',
           f'<text class="mono secondary" x="{x + 14}" y="{y + 39}" font-size="12">{esc(subtitle)}</text>']

    plain, strong = [], []
    for a in sorted_vertices(graph):
        for b in sorted_vertices(graph[a]):
            if vkey(a) >= vkey(b):
                continue  # draw each edge once
            (x1, y1), (x2, y2) = at(a), at(b)
            line = f'x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"'
            if a in clique and b in clique:
                strong.append(f'<line {line} stroke="var(--accent)" stroke-width="3" '
                              f'stroke-linecap="round"/>')
            else:
                plain.append(f'<line {line} stroke="var(--rule)" stroke-width="1.5"/>')
    out += plain + strong   # highlighted edges on top

    show_labels = r >= 8
    for v in sorted_vertices(graph):
        cx, cy = at(v)
        if v in clique:
            fill, stroke, ink, weight = "var(--accent)", "var(--surface)", "var(--on-accent)", 600
        elif clique:
            fill, stroke, ink, weight = "var(--surface)", "var(--rule)", "var(--ink-2)", 400
        else:   # overview panel: every vertex at full strength
            fill, stroke, ink, weight = "var(--surface)", "var(--ink-2)", "var(--ink)", 600
        out.append(f'<g class="node"><title>{esc(tooltips[v])}</title>'
                   f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}" '
                   f'stroke="{stroke}" stroke-width="2"/>')
        if show_labels:
            fs = max(9, round(r * 0.9))
            out.append(f'<text x="{cx:.1f}" y="{cy + fs * 0.35:.1f}" font-size="{fs}" '
                       f'font-weight="{weight}" text-anchor="middle" style="fill: {ink}">'
                       f'{esc(v)}</text>')
        out.append("</g>")
    return "\n".join(out)


def render(graph, layout, cols, max_panels, theme, seed):
    n = len(graph)
    m = sum(len(nb) for nb in graph.values()) // 2
    pos = circle_layout(graph) if layout == "circle" else spring_layout(graph, seed=seed)

    cliques = [set(c) for c in find_maximal_cliques(graph)]
    cliques.sort(key=lambda c: (-len(c), [vkey(v) for v in sorted_vertices(c)]))
    omega = len(cliques[0]) if cliques else 0

    member_of = {v: [] for v in graph}
    for i, c in enumerate(cliques, start=1):
        for v in c:
            member_of[v].append(i)
    tooltips = {v: f"vertex {v}\ndegree {len(graph[v])}\nneighbors {fmt_set(graph[v])}\n"
                   f"in maximal cliques: {', '.join(f'#{i}' for i in member_of[v]) or 'none'}"
                for v in graph}

    shown = cliques[:max_panels]
    panels = [("Graph G", f"{n} vertices, {m} edges", set())]
    for i, c in enumerate(shown, start=1):
        panels.append((f"Maximal clique #{i}", f"{fmt_set(c, 10)} · size {len(c)}", c))

    cols = max(1, min(cols, len(panels)))
    rows = math.ceil(len(panels) / cols)
    panel_h = PANEL_H
    width = 2 * MARGIN + cols * PANEL + (cols - 1) * PANEL_GAP
    head_h = 80
    height = MARGIN + head_h + rows * panel_h + (rows - 1) * PANEL_GAP + MARGIN

    title = "Maximal cliques of G (Bron–Kerbosch)"
    subtitle = (f"{n} vertices, {m} edges · {len(cliques)} maximal cliques · "
                f"largest clique size ω(G) = {omega}")
    if len(shown) < len(cliques):
        subtitle += f" · showing the {len(shown)} largest"

    body = [f'<text class="title" x="{MARGIN}" y="{MARGIN + 14}">{esc(title)}</text>',
            f'<text class="subtitle" x="{MARGIN}" y="{MARGIN + 36}">{esc(subtitle)}</text>']
    # legend
    lx, ly = MARGIN, MARGIN + 62
    body.append(f'<circle cx="{lx + 7}" cy="{ly - 4}" r="7" fill="var(--accent)"/>')
    body.append(f'<text class="secondary" x="{lx + 20}" y="{ly}" font-size="12">'
                f'vertex in the highlighted clique</text>')
    lx += 230
    body.append(f'<circle cx="{lx + 7}" cy="{ly - 4}" r="6" fill="var(--surface)" '
                f'stroke="var(--rule)" stroke-width="2"/>')
    body.append(f'<text class="secondary" x="{lx + 20}" y="{ly}" font-size="12">other vertex</text>')

    for k, (ptitle, psub, clique) in enumerate(panels):
        px = MARGIN + (k % cols) * (PANEL + PANEL_GAP)
        py = MARGIN + head_h + (k // cols) * (panel_h + PANEL_GAP)
        body.append(draw_panel(graph, pos, px, py, ptitle, psub, clique, tooltips))

    return svg_document(width, height, "\n".join(body), theme, title)


def main():
    parser = argparse.ArgumentParser(description="Draw a graph and its maximal cliques as SVG.")
    parser.add_argument("graph", nargs="?", help="edge-list file (default: example graph)")
    parser.add_argument("-o", "--output", help="output .svg path")
    parser.add_argument("--layout", default="spring", choices=["spring", "circle"])
    parser.add_argument("--cols", type=int, default=3, help="panels per row (default 3)")
    parser.add_argument("--max-panels", type=int, default=24,
                        help="draw at most this many cliques, largest first (default 24)")
    parser.add_argument("--seed", type=int, default=0, help="random seed for the spring layout")
    parser.add_argument("--theme", default="light", choices=["light", "dark", "auto"])
    args = parser.parse_args()

    graph = load_graph(args.graph)
    if not graph:
        sys.exit("the graph has no vertices")
    sys.setrecursionlimit(max(1000, 4 * len(graph) + 100))

    out = ensure_output_path(args.output, "graph.svg")
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(graph, args.layout, args.cols, args.max_panels, args.theme, args.seed))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
