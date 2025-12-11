"""
Graph visualisation utilities for the Wikipedia Speed Runner.

Creates a NetworkX graph from the search trace and saves a plot to disk.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import networkx as nx
from typing import Dict, Iterable, List, Tuple, Optional


def build_search_graph(
    edges: Iterable[Tuple[str, str]],
    scores: Dict[str, float],
    depths: Dict[str, int],
    path: Optional[List[str]] = None,
) -> nx.DiGraph:
    """
    Build a NetworkX directed graph from the search trace.
    """
    G = nx.DiGraph()
    G.add_edges_from(edges)

    # attach attributes
    for node, score in scores.items():
        G.nodes[node]["score"] = score
        G.nodes[node]["depth"] = depths.get(node, 0)

    # mark path nodes
    path_set = set(path) if path else set()
    for node in G.nodes:
        G.nodes[node]["on_path"] = node in path_set

    return G


def plot_search_graph(
    G: nx.DiGraph,
    output_path: str = "search_graph.png",
    figsize: Tuple[int, int] = (12, 9),
    node_label_limit: int = 30,
) -> None:
    """
    Plot the search graph and save as an image.
    No plt.show(), always save & close.
    """
    if not G:
        print("[WARN] Empty graph, nothing to plot.")
        return

    pos = nx.spring_layout(G, k=0.6, iterations=50, seed=42)

    scores = {n: G.nodes[n].get("score", 0.0) for n in G.nodes}
    on_path = {n: G.nodes[n].get("on_path", False) for n in G.nodes}

    # scale node sizes
    svals = list(scores.values())
    smin, smax = min(svals), max(svals)
    if smax == smin:
        node_sizes = [300] * len(G.nodes)
    else:
        node_sizes = [
            300 + 1700 * ((scores[n] - smin) / (smax - smin))
            for n in G.nodes
        ]

    # split nodes
    path_nodes = [n for n in G.nodes if G.nodes[n]["on_path"]]
    others = [n for n in G.nodes if not G.nodes[n]["on_path"]]

    plt.figure(figsize=figsize)

    # edges
    nx.draw_networkx_edges(G, pos, alpha=0.25, arrows=True, arrowstyle="-|>")

    # non-path nodes
    nx.draw_networkx_nodes(
        G, pos,
        nodelist=others,
        node_size=[node_sizes[list(G.nodes).index(n)] for n in others],
        node_color="lightgray",
        alpha=0.8,
    )

    # path nodes
    if path_nodes:
        nx.draw_networkx_nodes(
            G, pos,
            nodelist=path_nodes,
            node_size=[node_sizes[list(G.nodes).index(n)] for n in path_nodes],
            node_color="orange",
            alpha=0.95,
        )

    # labels on top N scoring nodes
    top_nodes = sorted(G.nodes, key=lambda n: scores[n], reverse=True)[:node_label_limit]
    labels = {n: n.replace("_", " ") for n in top_nodes}
    nx.draw_networkx_labels(G, pos, labels=labels, font_size=8)

    plt.title("Wikipedia Speed Runner – Search Graph", fontsize=14)
    plt.axis("off")

    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()

    print(f"[INFO] Graph saved to: {output_path}")
