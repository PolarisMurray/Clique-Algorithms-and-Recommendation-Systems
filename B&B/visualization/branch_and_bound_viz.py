import argparse
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "visualization"))

from common import esc, fmt_set, load_graph, svg_document
from graph_viz import PANEL, PANEL_H, circle_layout, draw_panel
from tree_viz import BOX_H, H_GAP, LEVEL_H, draw_box, place, tree_depth, walk


@dataclass
class Step:
    R: set
    P: set
    best: set
    state: str
    added: object = None
    children: list = field(default_factory=list)
    box_w: float = field(init=False)
    band_w: float = field(init=False)
    cx: float = field(init=False)
    top: float = field(init=False)

    @property
    def bound(self):
        return len(self.R) + len(self.P)


def trace(graph):
    """Record calls and the remaining candidates at each pruning point."""
    best = set()
    order = {v: i for i, v in enumerate(graph)}

    def search(R, P, added=None):
        nonlocal best
        improved = len(R) > len(best)
        if improved:
            best = R

        node = Step(R, P.copy(), best, "best" if improved else "call", added)
        for v in sorted(P, key=order.__getitem__):
            if len(R) + len(P) <= len(best):
                node.children.append(Step(R, P.copy(), best, "prune"))
                break

            node.children.append(search(R | {v}, P & graph[v], v))
            P.remove(v)
        return node

    root = search(set(), set(graph))
    return root, best


STYLES = {
    "call": ("var(--surface)", "var(--accent)", 1.5, None),
    "best": ("var(--good-tint)", "var(--good)", 2, None),
    "prune": ("var(--muted-tint)", "var(--ink-2)", 1.5, "5 3"),
}


def box_lines(node):
    status = f"|R| + |P| = {node.bound}"
    if node.state == "best":
        status = f"New best · |Best| = {len(node.best)}"
    elif node.state == "prune":
        status = f"Prune · {node.bound} ≤ {len(node.best)}"
    return [f"R = {fmt_set(node.R, 8)}", f"P = {fmt_set(node.P, 8)}", status]


def measure(node):
    node.box_w = max(160, 24 + 8 * max(map(len, box_lines(node))))
    children_w = sum(measure(child) for child in node.children)
    children_w += H_GAP * max(0, len(node.children) - 1)
    node.band_w = max(node.box_w, children_w)
    return node.band_w


def draw_tree(root):
    edges, boxes = [], []
    for node in walk(root):
        for child in node.children:
            x1, y1 = node.cx, node.top + BOX_H
            x2, y2 = child.cx, child.top
            mid_y = (y1 + y2) / 2
            dash = ' stroke-dasharray="5 3"' if child.state == "prune" else ""
            edges.append(f'<path d="M{x1},{y1} C{x1},{mid_y} {x2},{mid_y} {x2},{y2}" '
                         f'fill="none" stroke="var(--rule)" stroke-width="1.5"{dash}/>')
            if child.state != "prune":
                label = esc(f"+{child.added}")
                edges.append(f'<text class="mono halo" x="{x2}" y="{y2 - 12}" '
                             f'font-size="12" text-anchor="middle">{label}</text>')

        tooltip = (f"R = {fmt_set(node.R)}\nP = {fmt_set(node.P)}\n"
                   f"Best = {fmt_set(node.best)}\n|R| + |P| = {node.bound}")
        boxes.append(draw_box(node.cx - node.box_w / 2, node.top, node.box_w,
                              box_lines(node), STYLES[node.state], tooltip))
    return "\n".join(edges + boxes)


def render(graph, theme="light"):
    root, best = trace(graph)
    measure(root)
    place(root, 0, 0)

    margin, content_y = 24, 88
    tree_x = margin + PANEL + 32
    tree_width = max(root.band_w, 440)
    tree_height = (tree_depth(root) - 1) * LEVEL_H + BOX_H
    width = tree_x + tree_width + margin
    height = content_y + max(PANEL_H, tree_height) + margin

    title = "Maximum clique · Branch and bound"
    graph_label = f"{fmt_set(best, 8)} · ω(G) = {len(best)}"
    tooltips = {v: f"Vertex {v}\nNeighbors {fmt_set(graph[v])}" for v in graph}
    tree_offset = (tree_width - root.band_w) / 2
    body = [
        f'<text class="title" x="{margin}" y="38">{title}</text>',
        f'<text class="subtitle" x="{tree_x}" y="66">'
        'Search tree · green = new best · dashed = pruned remainder</text>',
        draw_panel(graph, circle_layout(graph), margin, content_y,
                   "Maximum clique", graph_label, best, tooltips),
        f'<g transform="translate({tree_x + tree_offset}, {content_y})">{draw_tree(root)}</g>',
    ]
    return svg_document(width, height, "\n".join(body), theme, title)


def main():
    parser = argparse.ArgumentParser(description="Draw the maximum clique and branch-and-bound search.")
    parser.add_argument("graph", nargs="?", help="edge-list file (default: example graph)")
    parser.add_argument("-o", "--output", type=Path,
                        default=Path(__file__).with_name("branch_and_bound.svg"))
    parser.add_argument("--theme", choices=("light", "dark", "auto"), default="light")
    args = parser.parse_args()

    graph = load_graph(args.graph)
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 4 * len(graph) + 100))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render(graph, args.theme), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
