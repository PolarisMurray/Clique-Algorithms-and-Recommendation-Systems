"""
Shared helpers for the visualization scripts: loading a graph, formatting
vertex sets, and the SVG theme (colors for light / dark mode).

The scripts write plain SVG files, so no third-party packages are needed.
Open the .svg output in a browser or in VS Code.
"""

import os
import sys
from html import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bron_kerbosch"))

from bron_kerbosch1 import build_graph, read_edges  # noqa: E402

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")

# Example graph: the 6-vertex graph from the Wikipedia article on Bron–Kerbosch
EXAMPLE_EDGES = [(1, 2), (1, 5), (2, 3), (2, 5), (3, 4), (4, 5), (4, 6)]


def load_graph(path=None):
    """Load a graph from an edge-list file, or the example graph if path is None."""
    if path:
        edges, vertices = read_edges(path)
    else:
        edges, vertices = EXAMPLE_EDGES, []
    return build_graph(edges, vertices)


def vkey(v):
    """Sort key that orders integers numerically and puts strings after them."""
    return (0, v, "") if isinstance(v, int) else (1, 0, str(v))


def sorted_vertices(vertices):
    return sorted(vertices, key=vkey)


def fmt_set(s, limit=None):
    """Format a vertex set as {1, 2, 5}, or ∅ when empty."""
    if not s:
        return "∅"
    items = [str(v) for v in sorted_vertices(s)]
    if limit is not None and len(items) > limit:
        items = items[:limit] + [f"…+{len(items) - limit}"]
    return "{" + ", ".join(items) + "}"


def ensure_output_path(path, default_name):
    """Return the output path, creating the output folder if needed."""
    if not path:
        path = os.path.join(OUTPUT_DIR, default_name)
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    return path


def esc(text):
    return escape(str(text), quote=True)


# ---------------------------------------------------------------------------
# Theme: every color is referenced through a CSS variable, so light and dark
# mode only differ in this block.
# ---------------------------------------------------------------------------

_LIGHT = {
    "surface": "#ffffff",
    "ink": "#191919",           # primary text
    "ink-2": "#666666",         # secondary text
    "rule": "#c2c2c2",          # ordinary edges, outlines
    "hairline": "#e7e7e7",      # panel borders
    "accent": "#257de0",        # highlighted clique / recursive call
    "on-accent": "#ffffff",     # text on an accent fill
    "good": "#0aac23",          # reported maximal clique
    "good-tint": "#e8f7eb",
    "muted-tint": "#f4f4f4",    # dead-end call fill
}

_DARK = {
    "surface": "#191919",
    "ink": "#efefef",
    "ink-2": "#9c9c9c",
    "rule": "#474747",
    "hairline": "#303030",
    "accent": "#338ced",
    "on-accent": "#ffffff",
    "good": "#0aac23",
    "good-tint": "#15301b",
    "muted-tint": "#232323",
}


def _vars(colors):
    return " ".join(f"--{k}: {v};" for k, v in colors.items())


def svg_style(theme="light"):
    """CSS for the SVG. theme: 'light', 'dark', or 'auto' (follows the OS setting)."""
    if theme == "dark":
        base = f"svg {{ {_vars(_DARK)} }}"
    elif theme == "auto":
        base = (f"svg {{ {_vars(_LIGHT)} }}\n"
                f"@media (prefers-color-scheme: dark) {{ svg {{ {_vars(_DARK)} }} }}")
    else:
        base = f"svg {{ {_vars(_LIGHT)} }}"
    return base + """
text { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; fill: var(--ink); }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
.secondary { fill: var(--ink-2); }
.title { font-size: 18px; font-weight: 600; }
.subtitle { font-size: 13px; fill: var(--ink-2); }
.halo { paint-order: stroke; stroke: var(--surface); stroke-width: 4px; stroke-linejoin: round; }
"""


def svg_document(width, height, body, theme="light", title=None):
    """Wrap SVG body markup into a complete standalone SVG document."""
    head = f"<title>{esc(title)}</title>\n" if title else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.0f} {height:.0f}" role="img">\n'
        f"{head}<style>\n{svg_style(theme)}\n</style>\n"
        f'<rect width="100%" height="100%" fill="var(--surface)"/>\n'
        f"{body}\n</svg>\n"
    )
