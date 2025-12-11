from config import (
    DEFAULT_START_WIKIPEDIA_URL,
    DEFAULT_TARGET_WIKIPEDIA_URL,
    MAX_DEPTH,
    MAX_EXPANSIONS,
    MAX_NEIGHBORS_PER_NODE,
    EMBED_MODEL,
)
from wikipedia_helpers import normalize_wikipedia_title, make_wikipedia_url
from search import greedy_smart_search_with_trace
from visualization import build_search_graph, plot_search_graph


def print_path(path):
    print("\n==== PATH FOUND ====\n")
    for i, title in enumerate(path):
        print(f"{i}: {title}")
    print("\nIntermediate pages:\n")
    for t in path[1:-1]:
        print(f"{t} -> {make_wikipedia_url(t)}")
    print("\n====================\n")


def main():

    start_title = normalize_wikipedia_title(DEFAULT_START_WIKIPEDIA_URL)
    target_title = normalize_wikipedia_title(DEFAULT_TARGET_WIKIPEDIA_URL)

    print(f"[INFO] Start:  {start_title}")
    print(f"[INFO] Target: {target_title}")

    result = greedy_smart_search_with_trace(
        start_title=start_title,
        target_title=target_title,
        max_depth=MAX_DEPTH,
        max_expansions=MAX_EXPANSIONS,
        max_neighbors_per_node=MAX_NEIGHBORS_PER_NODE,
        embed_model=EMBED_MODEL,
    )

    # Print path if found
    if result.path:
        print_path(result.path)
    else:
        print("\nNo path found.\n")

    # Build visual graph of all explored nodes
    G = build_search_graph(
        edges=result.edges,
        scores=result.scores,
        depths=result.depths,
        path=result.path,
    )

    # Show plot window
    plot_search_graph(G)


if __name__ == "__main__":
    main()
