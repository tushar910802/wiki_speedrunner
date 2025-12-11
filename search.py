# """
# Greedy Best-First Search over the Wikipedia link graph using the smart heuristic.
# """

# from __future__ import annotations

# import heapq
# import time
# from typing import Dict, List, Optional, Set, Tuple

# import requests

# from embeddings import SqliteEmbeddingStore
# from scoring import compute_node_score, tokenize_title
# from wikipedia_helpers import extract_article_links_api, get_summary_and_degree
# from config import EMBED_MODEL


# def reconstruct_path(parent: Dict[str, str], start_title: str, target_title: str) -> List[str]:
#     """
#     Reconstruct the path from start_title to target_title using a parent map.

#     Parameters
#     ----------
#     parent : Dict[str, str]
#         Mapping from node title to its parent title in the search tree.
#     start_title : str
#         Start article title.
#     target_title : str
#         Target article title.

#     Returns
#     -------
#     List[str]
#         Ordered list of titles from start to target.
#     """
#     path: List[str] = [target_title]
#     current = target_title

#     while current != start_title:
#         current = parent[current]
#         path.append(current)

#     path.reverse()
#     return path


# def greedy_smart_search(
#     start_title: str,
#     target_title: str,
#     max_depth: int,
#     max_expansions: int,
#     max_neighbors_per_node: int,
#     embed_model: str = EMBED_MODEL,
# ) -> Optional[List[str]]:
#     """
#     Perform a Greedy Best-First Search on Wikipedia article links to find a path
#     from start_title to target_title, using an improved heuristic that combines:
#       - embedding similarity (title + summary)
#       - lexical overlap
#       - degree penalty

#     Priority = highest heuristic score.

#     Parameters
#     ----------
#     start_title : str
#         Normalised Wikipedia title of the start article.
#     target_title : str
#         Normalised Wikipedia title of the target article.
#     max_depth : int
#         Maximum depth (number of hops) allowed.
#     max_expansions : int
#         Maximum number of nodes to expand before terminating.
#     max_neighbors_per_node : int
#         Maximum number of outgoing links to consider per expanded node.
#     embed_model : str, optional
#         Ollama embedding model name, by default taken from config.

#     Returns
#     -------
#     Optional[List[str]]
#         List of titles representing the path, or None if no path is found
#         within the given constraints.
#     """
#     if start_title == target_title:
#         return [start_title]

#     session = requests.Session()
#     store = SqliteEmbeddingStore(path="embeddings.db")

#     # Caches for summaries & degree estimates
#     summary_cache: Dict[str, str] = {}
#     degree_cache: Dict[str, int] = {}

#     # Precompute target embedding & tokens
#     print("[INFO] Computing target embedding + summary...")
#     t0 = time.time()
#     target_summary, _ = get_summary_and_degree(
#         target_title,
#         session=session,
#         summary_cache=summary_cache,
#         degree_cache=degree_cache,
#     )
#     from embeddings import build_embedding_text, batch_get_embeddings  # local import to avoid cycle

#     target_text = build_embedding_text(target_title, target_summary)
#     target_emb_map = batch_get_embeddings([target_text], embed_model, store)
#     target_emb = target_emb_map[target_text]
#     t1 = time.time()
#     print(f"[INFO] Target embedding computed in {t1 - t0:.2f}s.")

#     if target_emb is None:
#         print("[WARN] Could not compute target embedding. Aborting search.")
#         return None

#     target_tokens = tokenize_title(target_title)

#     # Priority queue entries: (-score, depth, counter, title)
#     frontier: List[Tuple[float, int, int, str]] = []
#     parent: Dict[str, str] = {}
#     visited: Set[str] = set()

#     # Helper to compute score for any node
#     def node_score(title: str) -> float:
#         return compute_node_score(
#             title=title,
#             target_emb=target_emb,
#             target_tokens=target_tokens,
#             embed_model=embed_model,
#             store=store,
#             session=session,
#             summary_cache=summary_cache,
#             degree_cache=degree_cache,
#         )

#     # Seed frontier with start node
#     start_score = node_score(start_title)
#     counter = 0
#     heapq.heappush(frontier, (-start_score, 0, counter, start_title))
#     visited.add(start_title)

#     print(
#         f"[INFO] Starting greedy search from '{start_title}' "
#         f"(score={start_score:.3f}) towards '{target_title}'."
#     )
#     print(f"[INFO] max_depth={max_depth}, max_expansions={max_expansions}\n")

#     expansions = 0
#     overall_start = time.time()

#     while frontier and expansions < max_expansions:
#         neg_score, depth, _, current = heapq.heappop(frontier)
#         current_score = -neg_score
#         expansions += 1

#         print(
#             f"[STEP] Expand #{expansions}: '{current}' "
#             f"(depth={depth}, score={current_score:.3f})"
#         )

#         if current == target_title:
#             total_time = time.time() - overall_start
#             print("\n[INFO] Target reached!")
#             print(f"[INFO] Total expansions : {expansions}")
#             print(f"[INFO] Total search time: {total_time:.2f}s\n")
#             return reconstruct_path(parent, start_title, target_title)

#         if depth >= max_depth:
#             continue

#         # Fetch neighbors via Wikipedia API
#         t_fetch_start = time.time()
#         neighbors = extract_article_links_api(
#             current,
#             session=session,
#             max_links=max_neighbors_per_node,
#         )
#         t_fetch_end = time.time()

#         print(
#             f"       Neighbors fetched: {len(neighbors)} "
#             f"in {t_fetch_end - t_fetch_start:.2f}s"
#         )

#         if not neighbors:
#             continue

#         # Compute scores for neighbors
#         neighbor_scores: List[Tuple[str, float]] = []
#         t_score_start = time.time()
#         for nb in neighbors:
#             if nb in visited:
#                 continue
#             visited.add(nb)
#             s = node_score(nb)
#             neighbor_scores.append((nb, s))
#         t_score_end = time.time()
#         print(
#             f"       Scored {len(neighbor_scores)} neighbors in "
#             f"{t_score_end - t_score_start:.2f}s"
#         )

#         # Push neighbors into frontier
#         for nb, s in neighbor_scores:
#             parent[nb] = current
#             counter += 1
#             heapq.heappush(frontier, (-s, depth + 1, counter, nb))

#     total_time = time.time() - overall_start
#     print("\n[INFO] Search terminated without reaching target.")
#     print(f"[INFO] Total expansions : {expansions}")
#     print(f"[INFO] Total search time: {total_time:.2f}s\n")
#     return None


"""
Search logic for the Wikipedia Speed Runner.

This module implements a Greedy Best-First Search over the Wikipedia
article graph using a smart heuristic that combines:

- Embedding similarity between (title + summary) and target
- Lexical overlap between titles
- Degree penalty (pages with many outgoing links get penalised)

It also exposes a traced variant of the search which records the full
exploration graph (nodes, edges, scores, depths) for visualisation.
"""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

import requests

from config import EMBED_MODEL
from embeddings import SqliteEmbeddingStore, batch_get_embeddings, build_embedding_text
from scoring import compute_node_score, tokenize_title
from wikipedia_helpers import extract_article_links_api, get_summary_and_degree


@dataclass
class SearchResult:
    """
    Container for the full search trace.

    Attributes
    ----------
    path : Optional[List[str]]
        Final path from start to target (titles), or None if target not found.
    parents : Dict[str, str]
        Mapping from node title to its parent in the search tree.
    scores : Dict[str, float]
        Heuristic score for each visited node.
    depths : Dict[str, int]
        Depth (number of hops from start) for each visited node.
    edges : List[Tuple[str, str]]
        Directed edges representing all expansions (parent -> child).
    expansions : int
        Number of expanded nodes.
    elapsed : float
        Total search time in seconds.
    """
    path: Optional[List[str]]
    parents: Dict[str, str]
    scores: Dict[str, float]
    depths: Dict[str, int]
    edges: List[Tuple[str, str]]
    expansions: int
    elapsed: float


def reconstruct_path(parent: Dict[str, str], start_title: str, target_title: str) -> List[str]:
    """
    Reconstruct the path from start_title to target_title using a parent map.

    Parameters
    ----------
    parent : Dict[str, str]
        Mapping from node title to its parent title in the search tree.
    start_title : str
        Start article title.
    target_title : str
        Target article title.

    Returns
    -------
    List[str]
        Ordered list of titles from start to target.
    """
    path: List[str] = [target_title]
    current = target_title

    # Walk backwards from target to start using the parent mapping
    while current != start_title:
        current = parent[current]
        path.append(current)

    path.reverse()
    return path


def greedy_smart_search_with_trace(
    start_title: str,
    target_title: str,
    max_depth: int,
    max_expansions: int,
    max_neighbors_per_node: int,
    embed_model: str = EMBED_MODEL,
) -> SearchResult:
    """
    Greedy Best-First Search with full trace of explored graph.

    This is identical in behaviour to a plain greedy search, but it also
    returns all explored nodes, edges, scores, and depths so you can build
    visualisations or perform analysis of the search behaviour.

    Parameters
    ----------
    start_title : str
        Normalised Wikipedia title of the start article.
    target_title : str
        Normalised Wikipedia title of the target article.
    max_depth : int
        Maximum depth (number of hops) allowed.
    max_expansions : int
        Maximum number of nodes to expand before terminating.
    max_neighbors_per_node : int
        Maximum number of outgoing links to consider per expanded node.
    embed_model : str, optional
        Ollama embedding model name, by default taken from config.

    Returns
    -------
    SearchResult
        Search trace, including final path (if found) and the explored graph.
    """
    # Trivial case: start equals target
    if start_title == target_title:
        path = [start_title]
        return SearchResult(
            path=path,
            parents={},
            scores={start_title: 0.0},
            depths={start_title: 0},
            edges=[],
            expansions=0,
            elapsed=0.0,
        )

    # Shared HTTP session and embedding store
    session = requests.Session()
    store = SqliteEmbeddingStore(path="embeddings.db")

    # Caches for summaries & degree estimates
    summary_cache: Dict[str, str] = {}
    degree_cache: Dict[str, int] = {}

    # -------------------------------------------------------------------------
    # Precompute target embedding & tokens
    # -------------------------------------------------------------------------
    print("[INFO] Computing target embedding + summary...")
    t0 = time.time()
    target_summary, _ = get_summary_and_degree(
        target_title,
        session=session,
        summary_cache=summary_cache,
        degree_cache=degree_cache,
    )

    target_text = build_embedding_text(target_title, target_summary)
    target_emb_map = batch_get_embeddings([target_text], embed_model, store)
    target_emb = target_emb_map[target_text]
    t1 = time.time()
    print(f"[INFO] Target embedding computed in {t1 - t0:.2f}s.")

    if target_emb is None:
        print("[WARN] Could not compute target embedding. Aborting search.")
        return SearchResult(
            path=None,
            parents={},
            scores={},
            depths={},
            edges=[],
            expansions=0,
            elapsed=t1 - t0,
        )

    target_tokens = tokenize_title(target_title)

    # -------------------------------------------------------------------------
    # Priority queue entries: (-score, depth, counter, title)
    #   - score is negated so that heapq (min-heap) behaves like max-heap
    # -------------------------------------------------------------------------
    frontier: List[Tuple[float, int, int, str]] = []
    parents: Dict[str, str] = {}
    visited: Set[str] = set()
    scores: Dict[str, float] = {}
    depths: Dict[str, int] = {}
    edges: List[Tuple[str, str]] = []

    # Helper to compute score for any node
    def node_score(title: str) -> float:
        """
        Compute the heuristic score for a given node (title) using:

            score = w_emb * emb_sim + w_lex * lex_overlap - w_deg * log(1 + degree)

        where all components are provided by `compute_node_score`.
        """
        return compute_node_score(
            title=title,
            target_emb=target_emb,
            target_tokens=target_tokens,
            embed_model=embed_model,
            store=store,
            session=session,
            summary_cache=summary_cache,
            degree_cache=degree_cache,
        )

    # -------------------------------------------------------------------------
    # Seed frontier with start node
    # -------------------------------------------------------------------------
    start_score = node_score(start_title)
    counter = 0
    heapq.heappush(frontier, (-start_score, 0, counter, start_title))
    visited.add(start_title)
    scores[start_title] = start_score
    depths[start_title] = 0

    print(
        f"[INFO] Starting greedy search from '{start_title}' "
        f"(score={start_score:.3f}) towards '{target_title}'."
    )
    print(f"[INFO] max_depth={max_depth}, max_expansions={max_expansions}\n")

    expansions = 0
    overall_start = time.time()
    final_path: Optional[List[str]] = None

    # -------------------------------------------------------------------------
    # Main search loop
    # -------------------------------------------------------------------------
    while frontier and expansions < max_expansions:
        neg_score, depth, _, current = heapq.heappop(frontier)
        current_score = -neg_score
        expansions += 1

        print(
            f"[STEP] Expand #{expansions}: '{current}' "
            f"(depth={depth}, score={current_score:.3f})"
        )

        # If we reached the target, reconstruct the path and stop
        if current == target_title:
            total_time = time.time() - overall_start
            print("\n[INFO] Target reached!")
            print(f"[INFO] Total expansions : {expansions}")
            print(f"[INFO] Total search time: {total_time:.2f}s\n")
            final_path = reconstruct_path(parents, start_title, target_title)
            elapsed = total_time
            break

        # Respect maximum depth
        if depth >= max_depth:
            continue

        # Fetch neighbors via Wikipedia API
        t_fetch_start = time.time()
        neighbors = extract_article_links_api(
            current,
            session=session,
            max_links=max_neighbors_per_node,
        )
        t_fetch_end = time.time()

        print(
            f"       Neighbors fetched: {len(neighbors)} "
            f"in {t_fetch_end - t_fetch_start:.2f}s"
        )

        if not neighbors:
            continue

        # Compute scores for neighbors and push them into the frontier
        t_score_start = time.time()
        for nb in neighbors:
            if nb in visited:
                continue
            visited.add(nb)

            s = node_score(nb)
            scores[nb] = s
            depths[nb] = depth + 1
            parents[nb] = current
            edges.append((current, nb))

            counter += 1
            heapq.heappush(frontier, (-s, depth + 1, counter, nb))
        t_score_end = time.time()
        print(
            f"       Scored new neighbors in "
            f"{t_score_end - t_score_start:.2f}s"
        )

    else:
        # We exhausted the frontier or hit max_expansions without reaching target
        elapsed = time.time() - overall_start
        print("\n[INFO] Search terminated without reaching target.")
        print(f"[INFO] Total expansions : {expansions}")
        print(f"[INFO] Total search time: {elapsed:.2f}s\n")

    # If we broke out of the loop when target was found, `elapsed` is already set
    # in that branch; otherwise it is set in the `else` block.
    return SearchResult(
        path=final_path,
        parents=parents,
        scores=scores,
        depths=depths,
        edges=edges,
        expansions=expansions,
        elapsed=locals().get("elapsed", time.time() - overall_start),
    )


def greedy_smart_search(
    start_title: str,
    target_title: str,
    max_depth: int,
    max_expansions: int,
    max_neighbors_per_node: int,
    embed_model: str = EMBED_MODEL,
) -> Optional[List[str]]:
    """
    Backwards-compatible wrapper for greedy search.

    This function only returns the final path (or None), mimicking the
    original API. Internally it delegates to `greedy_smart_search_with_trace`.

    Parameters
    ----------
    start_title : str
        Normalised Wikipedia title of the start article.
    target_title : str
        Normalised Wikipedia title of the target article.
    max_depth : int
        Maximum depth (number of hops) allowed.
    max_expansions : int
        Maximum number of nodes to expand before terminating.
    max_neighbors_per_node : int
        Maximum number of outgoing links to consider per expanded node.
    embed_model : str, optional
        Ollama embedding model name, by default taken from config.

    Returns
    -------
    Optional[List[str]]
        Path from start to target (list of titles) if found,
        otherwise None.
    """
    result = greedy_smart_search_with_trace(
        start_title=start_title,
        target_title=target_title,
        max_depth=max_depth,
        max_expansions=max_expansions,
        max_neighbors_per_node=max_neighbors_per_node,
        embed_model=embed_model,
    )
    return result.path
