"""
Step-by-step picture of triangle finding: for an edge (u, v), intersect
N(u) and N(v); every common neighbour w closes a triangle {u, v, w}.

Panel 1 is the graph. Then one panel per step (u, v): u and v are filled
blue, their other neighbours get a blue ring, and the common neighbours
N(u) ∩ N(v) are filled green together with the triangle edges. The last
panel(s) run your own function from practice/exercises.py and check it.

Two modes, one per exercise:
    --first: trace find_triangle literally, every ordered pair (u, v),
        stopping at the first non-empty intersection (exercise 1).
    default: every edge once (u < v), all triangles. Shows that each
        triangle is met three times, once per edge (exercise 2).

Vertices are tried in sorted order so the picture is reproducible; your own
code may visit them in another order and still be correct.

Usage (from the repository root):
    python3 visualization/triangle_viz.py  # example graph, all edges
    python3 visualization/triangle_viz.py --first  # stop at the first triangle
    python3 visualization/triangle_viz.py practice/last_failed.txt --layout circle

Output goes to visualization/output/ unless -o is given.
"""

import argparse
import copy
import math
import os
import sys

from common import (ROOT, esc, ensure_output_path, fmt_set, load_graph, sorted_vertices,
                    svg_document, vkey)
from graph_viz import (DRAW, MARGIN, NODE_BAND, PANEL, PANEL_GAP, PANEL_PAD, circle_layout,
                       node_radius, spring_layout)

sys.path.insert(0, os.path.join(ROOT, "practice"))
try:
    import check  # also imports practice/exercises.py
    LOAD_ERROR = None
except Exception as e:  # noqa: BLE001 - e.g. a syntax error in exercises.py
    check = None
    LOAD_ERROR = f"{type(e).__name__}: {e}"

HEAD = 104  # title + four text lines
PANEL_H = HEAD + NODE_BAND + DRAW + PANEL_PAD
LINE_PX = PANEL - 28  # usable text width inside a panel


def edge(a, b):
    return frozenset((a, b))


def wrap(text, max_px=LINE_PX, size=12):
    """Split text into lines that fit max_px (CJK ≈ 1 em wide, other chars ≈ 0.6 em)."""
    lines, cur, width = [], "", 0.0
    for ch in text:
        w = size if ord(ch) >= 0x2E80 else size * 0.6
        if width + w > max_px and cur:
            lines.append(cur)
            cur, width = "", 0.0
        cur += ch
        width += w
    if cur:
        lines.append(cur)
    return lines


def short(value, limit=30):
    text = repr(value)
    return text if len(text) <= limit else text[:limit - 1] + "…"


# ---------------------------------------------------------------------------
# Trace
# ---------------------------------------------------------------------------

def trace_steps(graph, first_only):
    """Return (steps, seen): one step per (u, v) examined, and the triangles found,
    each mapped to the edge where it was found first."""
    steps, seen = [], {}
    for u in sorted_vertices(graph):
        for v in sorted_vertices(graph[u]):
            if not first_only and vkey(v) <= vkey(u):
                continue  # all-triangles mode: each edge once
            common = graph[u] & graph[v]
            new, old = [], []
            for w in sorted_vertices(common):
                t = frozenset((u, v, w))
                if t in seen:
                    old.append((w, seen[t]))
                else:
                    seen[t] = (u, v)
                    new.append(w)
            steps.append({"u": u, "v": v, "common": common, "new": new, "old": old})
            if first_only and common:
                return steps, seen
    return steps, seen


# ---------------------------------------------------------------------------
# Panels: each is a dict with text lines, vertex roles, edge styles, tags
# ---------------------------------------------------------------------------

def overview_panel(graph):
    n = len(graph)
    m = sum(len(nb) for nb in graph.values()) // 2
    return {"lines": [("Graph G", "title"), (f"{n} vertices, {m} edges", "secondary"),
                      ("hover a vertex to see N(v)", "secondary")],
            "roles": {}, "edges": {}, "near": set(), "tags": {}}


def step_panel(graph, step, i, first_only):
    u, v, common = step["u"], step["v"], step["common"]
    roles = {x: "ring" for x in (graph[u] | graph[v]) - {u, v}}
    for w in common:
        roles[w] = "common"
    roles[u] = roles[v] = "uv"
    edges = {edge(u, v): "good" if common else "accent"}
    for w in common:
        edges[edge(u, w)] = edges[edge(v, w)] = "good"
    near = {edge(u, x) for x in graph[u]} | {edge(v, x) for x in graph[v]}

    if not common:
        status = ("no common neighbour → no triangle here", "secondary")
    elif first_only:
        w = sorted_vertices(common)[0]
        status = (f"common is non-empty → return ({u}, {v}, {w})", "good")
    elif len(step["new"]) + len(step["old"]) == 1:
        if step["new"]:
            w = step["new"][0]
            status = (f"new triangle {fmt_set({u, v, w})}", "good")
        else:
            w, (a, b) = step["old"][0]
            status = (f"{fmt_set({u, v, w})} again (found at {a}–{b})", "secondary")
    else:
        k_new, k_old = len(step["new"]), len(step["old"])
        status = (f"{k_new} new triangle(s), {k_old} found before",
                  "good" if k_new else "secondary")

    lines = [(f"{i}. u = {u}, v = {v}", "title"),
             (f"N({u}) = {fmt_set(graph[u], 5)}", "mono"),
             (f"N({v}) = {fmt_set(graph[v], 5)}", "mono"),
             (f"N({u}) ∩ N({v}) = {fmt_set(common, 5)}", "mono-strong"),
             status]
    return {"lines": lines, "roles": roles, "edges": edges, "near": near,
            "tags": {u: "u", v: "v"}}


def all_triangles_panel(graph, seen):
    tris = sorted((sorted_vertices(t) for t in seen), key=lambda t: [vkey(x) for x in t])
    roles = {x: "dim" for x in graph}
    edges = {}
    for t in tris:
        for x in t:
            roles[x] = "common"
        a, b, c = t
        edges[edge(a, b)] = edges[edge(a, c)] = edges[edge(b, c)] = "good"
    listing = wrap("  ".join(fmt_set(t) for t in tris) or "none", size=12)
    if len(listing) > 2:
        listing = listing[:2]
        listing[1] = listing[1][:-1] + "…"
    lines = [("All triangles (answer key)", "title"),
             (f"{len(tris)} distinct triangle(s)", "secondary")]
    lines += [(text, "mono") for text in listing]
    if tris:
        lines.append(("each one was met 3 times, once per edge", "secondary"))
    return {"lines": lines, "roles": roles, "edges": edges, "near": set(), "tags": {}}


def user_panel(graph, which):
    """Run your find_triangle / all_triangles and show whether the answer is right."""
    title = f"Your {which}(G)"
    empty = {"roles": {}, "edges": {}, "near": set(), "tags": {}}
    if check is None:
        lines = [(title, "title"), ("✗ practice/exercises.py failed to load", "bad")]
        lines += [(t, "secondary") for t in wrap(LOAD_ERROR)[:3]]
        return {"lines": lines, **empty}

    fn = getattr(check.exercises, which)
    validate = (check.validate_find_triangle if which == "find_triangle"
                else check.validate_all_triangles)
    if check.todos_left(fn):
        return {"lines": [(title, "title"), ("not done yet: fill in the TODOs", "secondary"),
                          ("in practice/exercises.py", "secondary")], **empty}
    res, err = check.attempt(fn, copy.deepcopy(graph))
    if err:
        lines = [(title, "title")] + [(t, "bad") for t in wrap("✗ " + err)[:4]]
        return {"lines": lines, **empty}
    try:
        msg = validate(graph, res)
    except Exception as e:  # noqa: BLE001 - malformed return value
        msg = f"bad return value: {type(e).__name__}: {e}"

    # highlight what was returned
    triples = [res] if which == "find_triangle" and res is not None else []
    if which == "all_triangles":
        try:
            triples = list(res)
        except TypeError:
            triples = []
    roles, edges = {x: "dim" for x in graph}, {}
    style = "good" if msg is None else "accent"
    for t in triples:
        t = check.as_triple(t)
        if t is None or not all(x in graph for x in t):
            continue
        for x in t:
            roles[x] = "common" if msg is None else "uv"
        for a, b in ((t[0], t[1]), (t[0], t[2]), (t[1], t[2])):
            if b in graph[a]:
                edges[edge(a, b)] = style

    lines = [(title, "title"), ("returns " + short(res), "mono")]
    if msg is None:
        lines.append(("✓ correct", "good"))
    else:
        lines += [(t, "bad") for t in wrap("✗ " + msg)[:3]]
    return {"lines": lines, "roles": roles, "edges": edges, "near": set(), "tags": {}}


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------

# role -> (fill, stroke, stroke width, label color, font weight)
NODE_STYLE = {
    "uv": ("var(--accent)", "var(--surface)", 2, "var(--on-accent)", 600),
    "common": ("var(--good)", "var(--surface)", 2, "var(--on-accent)", 600),
    "ring": ("var(--surface)", "var(--accent)", 2.5, "var(--ink)", 600),
    "dim": ("var(--surface)", "var(--rule)", 2, "var(--ink-2)", 400),
    "normal": ("var(--surface)", "var(--ink-2)", 2, "var(--ink)", 600),
}

# line style -> (font size, extra attributes)
TEXT_STYLE = {
    "title": (14, 'font-weight="600"'),
    "mono": (12, 'class="mono"'),
    "mono-strong": (12, 'class="mono" font-weight="600"'),
    "secondary": (12, 'class="secondary"'),
    "good": (12, 'font-weight="600" style="fill: var(--good)"'),
    "bad": (12, 'font-weight="600"'),
}


def draw_panel(graph, pos, x, y, panel, tooltips):
    n = len(graph)
    r = node_radius(n)
    top = y + HEAD + NODE_BAND

    def at(v):
        px, py = pos[v]
        return x + PANEL_PAD + px * DRAW, top + py * DRAW

    out = [f'<rect x="{x}" y="{y}" width="{PANEL}" height="{PANEL_H}" '
           f'rx="8" fill="var(--surface)" stroke="var(--hairline)"/>']
    ty = y + 22
    for text, style in panel["lines"]:
        size, attrs = TEXT_STYLE[style]
        out.append(f'<text x="{x + 14}" y="{ty}" font-size="{size}" {attrs}>{esc(text)}</text>')
        ty += 18 if style == "title" else 17

    plain, near, strong = [], [], []
    for a in sorted_vertices(graph):
        for b in sorted_vertices(graph[a]):
            if vkey(a) >= vkey(b):
                continue
            (x1, y1), (x2, y2) = at(a), at(b)
            line = f'x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}"'
            e = edge(a, b)
            if e in panel["edges"]:
                strong.append(f'<line {line} stroke="var(--{panel["edges"][e]})" '
                              f'stroke-width="3.5" stroke-linecap="round"/>')
            elif e in panel["near"]:
                near.append(f'<line {line} stroke="var(--accent)" stroke-width="1.5" '
                            f'stroke-opacity="0.55"/>')
            else:
                plain.append(f'<line {line} stroke="var(--rule)" stroke-width="1.5"/>')
    out += plain + near + strong

    any_role = bool(panel["roles"])
    for v in sorted_vertices(graph):
        cx, cy = at(v)
        role = panel["roles"].get(v, "dim" if any_role else "normal")
        fill, stroke, sw, ink, weight = NODE_STYLE[role]
        out.append(f'<g><title>{esc(tooltips[v])}</title>'
                   f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}" '
                   f'stroke="{stroke}" stroke-width="{sw}"/>')
        if r >= 8:
            fs = max(9, round(r * 0.9))
            out.append(f'<text x="{cx:.1f}" y="{cy + fs * 0.35:.1f}" font-size="{fs}" '
                       f'font-weight="{weight}" text-anchor="middle" style="fill: {ink}">'
                       f'{esc(v)}</text>')
        out.append("</g>")
        if v in panel["tags"]:
            out.append(f'<text class="halo" x="{cx + r + 3:.1f}" y="{cy - r + 2:.1f}" '
                       f'font-size="12" font-weight="700" style="fill: var(--accent)">'
                       f'{panel["tags"][v]}</text>')
    return "\n".join(out)


def render(graph, layout, cols, theme, seed, first_only, max_steps):
    pos = circle_layout(graph) if layout == "circle" else spring_layout(graph, seed=seed)
    tooltips = {v: f"vertex {v}\nN({v}) = {fmt_set(graph[v])}" for v in graph}

    steps, seen = trace_steps(graph, first_only)
    panels = [overview_panel(graph)]
    panels += [step_panel(graph, s, i, first_only)
               for i, s in enumerate(steps[:max_steps], start=1)]
    if first_only:
        panels.append(user_panel(graph, "find_triangle"))
    else:
        panels.append(all_triangles_panel(graph, seen))
        panels.append(user_panel(graph, "all_triangles"))

    cols = max(1, min(cols, len(panels)))
    rows = math.ceil(len(panels) / cols)
    head_h = 84
    width = 2 * MARGIN + cols * PANEL + (cols - 1) * PANEL_GAP
    height = MARGIN + head_h + rows * PANEL_H + (rows - 1) * PANEL_GAP + MARGIN

    if first_only:
        title = "find_triangle: try edges until N(u) ∩ N(v) is non-empty"
        sub = (f"{len(steps)} step(s) · " +
               ("found a triangle" if seen else "no triangle in G → return None"))
    else:
        title = "All triangles: intersect N(u) and N(v) for every edge u–v (u < v)"
        sub = f"{len(steps)} edges · {len(seen)} distinct triangle(s)"
    if len(steps) > max_steps:
        sub += f" · showing the first {max_steps} steps"

    body = [f'<text class="title" x="{MARGIN}" y="{MARGIN + 14}">{esc(title)}</text>',
            f'<text class="subtitle" x="{MARGIN}" y="{MARGIN + 36}">{esc(sub)}</text>']
    lx, ly = MARGIN, MARGIN + 64
    legend = [("uv", "u, v: the edge being checked"),
              ("ring", "neighbour of u or v"),
              ("common", "common neighbour → triangle")]
    for role, label in legend:
        fill, stroke, sw, _, _ = NODE_STYLE[role]
        body.append(f'<circle cx="{lx + 7}" cy="{ly - 4}" r="7" fill="{fill}" '
                    f'stroke="{stroke}" stroke-width="{sw}"/>')
        body.append(f'<text class="secondary" x="{lx + 20}" y="{ly}" font-size="12">'
                    f'{esc(label)}</text>')
        lx += 230

    for k, panel in enumerate(panels):
        px = MARGIN + (k % cols) * (PANEL + PANEL_GAP)
        py = MARGIN + head_h + (k // cols) * (PANEL_H + PANEL_GAP)
        body.append(draw_panel(graph, pos, px, py, panel, tooltips))

    return svg_document(width, height, "\n".join(body), theme, title)


def main():
    parser = argparse.ArgumentParser(description="Draw triangle finding step by step as SVG.")
    parser.add_argument("graph", nargs="?", help="edge-list file (default: example graph)")
    parser.add_argument("-o", "--output", help="output .svg path")
    parser.add_argument("--first", action="store_true",
                        help="trace find_triangle: stop at the first triangle")
    parser.add_argument("--layout", default="spring", choices=["spring", "circle"])
    parser.add_argument("--cols", type=int, default=4, help="panels per row (default 4)")
    parser.add_argument("--max-steps", type=int, default=30,
                        help="draw at most this many steps (default 30)")
    parser.add_argument("--seed", type=int, default=0, help="random seed for the spring layout")
    parser.add_argument("--theme", default="light", choices=["light", "dark", "auto"])
    args = parser.parse_args()

    graph = load_graph(args.graph)
    if not graph:
        sys.exit("the graph has no vertices")

    name = "triangle_first.svg" if args.first else "triangles.svg"
    out = ensure_output_path(args.output, name)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(graph, args.layout, args.cols, args.theme, args.seed,
                       args.first, args.max_steps))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
