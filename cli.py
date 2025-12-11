"""
Command-line entry point for the Wikipedia Speed Runner.

This module wires together:
- Config defaults
- Title normalisation
- Greedy search
- Output formatting
"""

from __future__ import annotations

import argparse
from typing import List

from config import (
    DEFAULT_START_WIKIPEDIA_URL,
    DEFAULT_TARGET_WIKIPEDIA_URL,
    MAX_DEPTH,
    MAX_EXPANSIONS,
    MAX_NEIGHBORS_PER_NODE,
    EMBED_MODEL,
)
from search import greedy_smart_search
from wikipedia_helpers import normalize_wikipedia_title, make_wikipedia_url


def _print_path(path: List[str]) -> None:
    """
    Print the full path and intermediate pages with URLs.

    Parameters
    ----------
    path : List[str]
        Path of article titles from start to target.
    """
    print("Full path found (titles):")
    for i, title in enumerate(path):
        print(f"{i}: {title}")

    print("\n--- Intermediate pages ---")
    if len(path) <= 2:
        print("No intermediate pages (start links directly to target).")
        return

    intermediates = path[1:-1]
    for title in intermediates:
        url = make_wikipedia_url(title)
        print(f"{title} -> {url}")


def main() -> None:
    """
    Main CLI entry point.

    - Parses command line arguments.
    - Normalises start/target Wikipedia URLs or titles.
    - Runs greedy best-first search with smart heuristic.
    - Prints the resulting path and intermediates.
    """
    parser = argparse.ArgumentParser(
        description="Wikipedia Speed Runner using Ollama-based smart heuristic.",
    )
    parser.add_argument(
        "--start",
        type=str,
        default=DEFAULT_START_WIKIPEDIA_URL,
        help=(
            "Start article (full Wikipedia URL or title). "
            f"Default: {DEFAULT_START_WIKIPEDIA_URL}"
        ),
    )
    parser.add_argument(
        "--target",
        type=str,
        default=DEFAULT_TARGET_WIKIPEDIA_URL,
        help=(
            "Target article (full Wikipedia URL or title). "
            f"Default: {DEFAULT_TARGET_WIKIPEDIA_URL}"
        ),
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=MAX_DEPTH,
        help=f"Maximum search depth (hops). Default: {MAX_DEPTH}",
    )
    parser.add_argument(
        "--max-expansions",
        type=int,
        default=MAX_EXPANSIONS,
        help=f"Maximum number of node expansions. Default: {MAX_EXPANSIONS}",
    )
    parser.add_argument(
        "--max-neighbors",
        type=int,
        default=MAX_NEIGHBORS_PER_NODE,
        help=f"Maximum neighbours per node to consider. Default: {MAX_NEIGHBORS_PER_NODE}",
    )
    parser.add_argument(
        "--embed-model",
        type=str,
        default=EMBED_MODEL,
        help=f"Ollama embedding model to use. Default: {EMBED_MODEL}",
    )

    args = parser.parse_args()

    start_title = normalize_wikipedia_title(args.start)
    target_title = normalize_wikipedia_title(args.target)

    print(f"[INFO] Start title : {start_title}")
    print(f"[INFO] Target title: {target_title}\n")

    path = greedy_smart_search(
        start_title=start_title,
        target_title=target_title,
        max_depth=args.max_depth,
        max_expansions=args.max_expansions,
        max_neighbors_per_node=args.max_neighbors,
        embed_model=args.embed_model,
    )

    if path is None:
        print("No path found within the search limits.")
        return

    _print_path(path)


if __name__ == "__main__":
    main()
