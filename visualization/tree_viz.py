"""
Draw the recursion tree of the Bron–Kerbosch algorithm as an SVG file.

Each box is one recursive call BronKerbosch(R, P, X):
  - blue outline        : a call that branches further
  - green, "✓"          : P and X are both empty -> R is reported as a maximal clique
  - gray dashed, "✗"    : a dead end (backtrack) -- no clique reported, no branches
The label "+v" on an edge is the vertex added to R for that recursive call.
Hover over a box (in a browser) to see the full R, P, X sets.

Usage:
    python3 tree_viz.py                          # example graph, all three versions
    python3 tree_viz.py --version 2              # only version 2
    python3 tree_viz.py graph.txt --version 1 -o my_tree.svg
    python3 tree_viz.py --theme dark             # light (default), dark, or auto

Output goes to visualization/output/ unless -o is given.
"""

import argparse
import sys

from common import esc, ensure_output_path, fmt_set, load_graph, svg_document
from bk_trace import trace

VERSION_NAMES = {
    1: "Version 1 — no pivot",
    2: "Version 2 — with pivot",
    3: "Version 3 — degeneracy ordering + pivot",
}

# Geometry (pixels)
MARGIN = 24
FONT_MAIN = 13          # first line of a box
FONT_SMALL = 12         # other lines
CHAR_W_MAIN = 7.9       # approximate monospace glyph widths
CHAR_W_SMALL = 7.3
LINE_H = 17
PAD_X, PAD_Y = 10, 8
BOX_H = 2 * PAD_Y + 3 * LINE_H
H_GAP = 18              # horizontal gap between sibling subtrees
LEVEL_H = BOX_H + 58    # vertical distance between tree levels
SET_LIMIT = 8           # longer sets are shortened in the box (full set in tooltip)


# ---------------------------------------------------------------------------
# Box contents
# ---------------------------------------------------------------------------

def box_lines(node):
    """Return the three text lines of a node's box."""
    if node.is_outer_loop:
        order = ", ".join(str(v) for v in node.order[:SET_LIMIT])
        if len(node.order) > SET_LIMIT:
            order += ", …"
        return ["BK3 outer loop",
                f"order: {order}",
                f"degeneracy d = {node.degeneracy}"]
    line1 = f"R = {fmt_set(node.R, SET_LIMIT)}"
    line2 = f"P = {fmt_set(node.P, SET_LIMIT)}  X = {fmt_set(node.X, SET_LIMIT)}"
    if node.is_clique:
        line3 = "✓ maximal clique"
    elif node.is_dead_end:
        line3 = "✗ backtrack"
        if node.pivot is not None:
            line3 += f" (pivot {node.pivot})"
    elif node.pivot is not None:
        line3 = f"pivot u = {node.pivot}"
    else:
        line3 = f"branches: {len(node.children)}"
    return [line1, line2, line3]


def box_width(node):
    l1, l2, l3 = box_lines(node)
    return 2 * PAD_X + max(len(l1) * CHAR_W_MAIN, len(l2) * CHAR_W_SMALL,
                           len(l3) * CHAR_W_SMALL)


def tooltip(node):
    if node.is_outer_loop:
        return ("BK3 outer loop (not a recursive call)\n"
                f"degeneracy order: {', '.join(map(str, node.order))}\n"
                f"degeneracy d = {node.degeneracy}")
    lines = [f"Call #{node.index}"]
    if node.added is not None:
        lines.append(f"added v = {node.added}")
    lines += [f"R = {fmt_set(node.R)}", f"P = {fmt_set(node.P)}", f"X = {fmt_set(node.X)}"]
    if node.pivot is not None:
        lines.append(f"pivot u = {node.pivot}")
    if node.is_clique:
        lines.append("P and X are empty: R is a maximal clique")
    elif node.is_dead_end:
        lines.append("dead end: backtrack")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Layout: every subtree gets a horizontal band wide enough for its own box and
# for all of its children's bands; a parent is centered above its children.
# ---------------------------------------------------------------------------

def measure(node):
    node.box_w = box_width(node)
    if node.children:
        kids = sum(measure(c) for c in node.children) + H_GAP * (len(node.children) - 1)
    else:
        kids = 0
    node.band_w = max(node.box_w, kids)
    return node.band_w


def place(node, left, depth):
    node.cx = left + node.band_w / 2
    node.top = depth * LEVEL_H
    kids = sum(c.band_w for c in node.children) + H_GAP * (len(node.children) - 1)
    x = left + (node.band_w - kids) / 2
    for c in node.children:
        place(c, x, depth + 1)
        x += c.band_w + H_GAP


def tree_depth(node):
    return 1 + max((tree_depth(c) for c in node.children), default=0)


def walk(node):
    yield node
    for c in node.children:
        yield from walk(c)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------

def box_style(node):
    """(fill, stroke, stroke-width, dash) for a node box."""
    if node.is_outer_loop:
        return "var(--surface)", "var(--ink-2)", 1.5, None
    if node.is_clique:
        return "var(--good-tint)", "var(--good)", 2, None
    if node.is_dead_end:
        return "var(--muted-tint)", "var(--rule)", 1.5, "5 3"
    return "var(--surface)", "var(--accent)", 1.5, None


def draw_box(x, y, w, lines, style, title=None, index=None):
    fill, stroke, sw, dash = style
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    out = ['<g class="node">']
    if title:
        out.append(f"<title>{esc(title)}</title>")
    out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{BOX_H}" rx="6" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash_attr}/>')
    cx = x + w / 2
    ty = y + PAD_Y + LINE_H - 4
    out.append(f'<text class="mono" x="{cx:.1f}" y="{ty:.1f}" font-size="{FONT_MAIN}" '
               f'font-weight="600" text-anchor="middle">{esc(lines[0])}</text>')
    for i, line in enumerate(lines[1:], start=1):
        out.append(f'<text class="mono secondary" x="{cx:.1f}" y="{ty + i * LINE_H:.1f}" '
                   f'font-size="{FONT_SMALL}" text-anchor="middle">{esc(line)}</text>')
    if index is not None:
        out.append(f'<text class="secondary" x="{x + 2:.1f}" y="{y - 5:.1f}" '
                   f'font-size="10">#{index}</text>')
    out.append("</g>")
    return "\n".join(out)


def draw_tree(root, x0, y0):
    """Return SVG markup for a laid-out tree, offset by (x0, y0)."""
    edges, labels, boxes = [], [], []
    for node in walk(root):
        bottom = y0 + node.top + BOX_H
        for c in node.children:
            x1, y1 = x0 + node.cx, bottom
            x2, y2 = x0 + c.cx, y0 + c.top
            my = (y1 + y2) / 2
            edges.append(f'<path d="M{x1:.1f},{y1:.1f} C{x1:.1f},{my:.1f} {x2:.1f},{my:.1f} '
                         f'{x2:.1f},{y2:.1f}" fill="none" stroke="var(--rule)" stroke-width="1.5"/>')
            # "+v" label on the lower part of the edge, close to the child
            lx, ly = x1 + 0.8 * (x2 - x1), y1 + 0.68 * (y2 - y1)
            labels.append(f'<text class="mono halo" x="{lx:.1f}" y="{ly:.1f}" font-size="12" '
                          f'font-weight="600" text-anchor="middle">+{esc(c.added)}</text>')
        index = None if node.is_outer_loop else node.index
        boxes.append(draw_box(x0 + node.cx - node.box_w / 2, y0 + node.top, node.box_w,
                              box_lines(node), box_style(node), tooltip(node), index))
    return "\n".join(edges + labels + boxes)


def draw_legend(x, y):
    """Legend: one small sample box per node kind, with its name."""
    items = [
        ((("var(--surface)", "var(--accent)", 1.5, None)), "recursive call that branches"),
        ((("var(--good-tint)", "var(--good)", 2, None)), "✓ P = X = ∅: report R as a maximal clique"),
        ((("var(--muted-tint)", "var(--rule)", 1.5, "5 3")), "✗ dead end: backtrack"),
    ]
    out = []
    for style, label in items:
        fill, stroke, sw, dash = style
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
        out.append(f'<rect x="{x}" y="{y - 11}" width="22" height="14" rx="3" fill="{fill}" '
                   f'stroke="{stroke}" stroke-width="{sw}"{dash_attr}/>')
        out.append(f'<text x="{x + 30}" y="{y}" font-size="12" class="secondary">{esc(label)}</text>')
        x += 30 + len(label) * 6.6 + 28
    return "\n".join(out)


def render(graph, versions, theme):
    n = len(graph)
    m = sum(len(nb) for nb in graph.values()) // 2

    runs = []
    for v in versions:
        root, tracer = trace(graph, v)
        measure(root)
        place(root, 0, 0)
        runs.append((v, root, tracer))
        if tracer.calls > 500:
            print(f"warning: version {v} makes {tracer.calls} calls; the tree will be very large",
                  file=sys.stderr)

    # Header text
    n_cliques = len(runs[0][2].cliques)
    if len(runs) == 1:
        v, _, tracer = runs[0]
        title = f"Bron–Kerbosch recursion tree: {VERSION_NAMES[v].lower()}"
        subtitle = (f"Graph with {n} vertices and {m} edges · {tracer.calls} recursive calls · "
                    f"{n_cliques} maximal cliques")
    else:
        title = "Bron–Kerbosch recursion trees: the three versions compared"
        counts = " · ".join(f"version {v}: {t.calls}" for v, _, t in runs)
        subtitle = (f"Graph with {n} vertices and {m} edges · {n_cliques} maximal cliques · "
                    f"recursive calls — {counts}")

    body = [f'<text class="title" x="{MARGIN}" y="{MARGIN + 14}">{esc(title)}</text>',
            f'<text class="subtitle" x="{MARGIN}" y="{MARGIN + 36}">{esc(subtitle)}</text>',
            draw_legend(MARGIN, MARGIN + 64)]

    y = MARGIN + 96
    width = 760
    for v, root, tracer in runs:
        if len(runs) > 1:
            header = f"{VERSION_NAMES[v]} · {tracer.calls} recursive calls"
            body.append(f'<text x="{MARGIN}" y="{y + 4}" font-size="15" font-weight="600">'
                        f"{esc(header)}</text>")
            y += 30
        body.append(draw_tree(root, MARGIN, y + 14))  # +14 leaves room for the "#n" labels
        y += 14 + tree_depth(root) * LEVEL_H - (LEVEL_H - BOX_H) + 40
        width = max(width, root.band_w + 2 * MARGIN)

    height = y - 40 + MARGIN
    return svg_document(width, height, "\n".join(body), theme, title)


def main():
    parser = argparse.ArgumentParser(description="Draw Bron–Kerbosch recursion trees as SVG.")
    parser.add_argument("graph", nargs="?", help="edge-list file (default: example graph)")
    parser.add_argument("--version", default="all", choices=["1", "2", "3", "all"],
                        help="which version to draw (default: all, stacked for comparison)")
    parser.add_argument("-o", "--output", help="output .svg path")
    parser.add_argument("--theme", default="light", choices=["light", "dark", "auto"])
    args = parser.parse_args()

    graph = load_graph(args.graph)
    if not graph:
        sys.exit("the graph has no vertices")
    sys.setrecursionlimit(max(1000, 4 * len(graph) + 100))

    versions = [1, 2, 3] if args.version == "all" else [int(args.version)]
    default_name = "tree_all.svg" if args.version == "all" else f"tree_v{args.version}.svg"
    out = ensure_output_path(args.output, default_name)
    with open(out, "w", encoding="utf-8") as f:
        f.write(render(graph, versions, args.theme))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
