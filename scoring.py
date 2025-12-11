"""
Heuristic scoring functions for Wikipedia nodes.

This module defines:
- Tokenisation + lexical overlap
- Combined heuristic score using:
  - Embedding similarity
  - Lexical overlap
  - Degree penalty
"""

from __future__ import annotations

import math
import re
from typing import Dict, List, Set

import requests

from config import W_EMB, W_LEX, W_DEG
from embeddings import (
    SqliteEmbeddingStore,
    batch_get_embeddings,
    batch_cosine_similarity,
    build_embedding_text,
)
from wikipedia_helpers import get_summary_and_degree


def tokenize_title(title: str) -> Set[str]:
    """
    Tokenize a Wikipedia title into a set of lowercase word tokens.

    Parameters
    ----------
    title : str
        Wikipedia article title.

    Returns
    -------
    Set[str]
        Set of lowercase word tokens.
    """
    text = title.replace("_", " ").lower()
    # Simple split on non-alphanumeric
    tokens = re.split(r"[^a-z0-9]+", text)
    return {t for t in tokens if t}


def lexical_overlap_score(
    title: str,
    target_tokens: Set[str],
) -> float:
    """
    Compute a simple Jaccard overlap between tokens in the title and target title.

    Parameters
    ----------
    title : str
        Article title to score.
    target_tokens : Set[str]
        Token set of the target article title.

    Returns
    -------
    float
        Jaccard similarity between title tokens and target tokens.
    """
    tokens = tokenize_title(title)
    if not tokens or not target_tokens:
        return 0.0
    inter = tokens & target_tokens
    union = tokens | target_tokens
    return len(inter) / len(union)


def compute_node_score(
    title: str,
    target_emb: List[float],
    target_tokens: Set[str],
    embed_model: str,
    store: SqliteEmbeddingStore,
    session: requests.Session,
    summary_cache: Dict[str, str],
    degree_cache: Dict[str, int],
) -> float:
    """
    Compute the combined heuristic score for a node:

        score = w_emb * emb_sim + w_lex * lex_overlap - w_deg * log(1 + degree)

    - emb_sim: cosine similarity between (title + summary) embedding and target embedding
    - lex_overlap: Jaccard overlap between title tokens and target title tokens
    - degree: approximate outgoing link count from Wikipedia API (cached)

    Parameters
    ----------
    title : str
        Wikipedia article title.
    target_emb : List[float]
        Embedding of the target (title + summary).
    target_tokens : Set[str]
        Token set of the target title.
    embed_model : str
        Ollama embedding model name.
    store : SqliteEmbeddingStore
        Embedding cache.
    session : requests.Session
        HTTP session for Wikipedia API.
    summary_cache : Dict[str, str]
        In-memory cache of summaries.
    degree_cache : Dict[str, int]
        In-memory cache of degree estimates.

    Returns
    -------
    float
        Heuristic score for the node.
    """
    # 1) Summary + degree
    summary, degree = get_summary_and_degree(
        title,
        session=session,
        summary_cache=summary_cache,
        degree_cache=degree_cache,
    )

    # 2) Embedding similarity
    text_to_embed = build_embedding_text(title, summary)
    emb_map = batch_get_embeddings([text_to_embed], embed_model, store)
    emb = emb_map[text_to_embed]
    if emb is None:
        emb_sim = 0.0
    else:
        emb_sim = float(batch_cosine_similarity(target_emb, [emb])[0])

    # 3) Lexical overlap
    lex = lexical_overlap_score(title, target_tokens)

    # 4) Degree penalty (use log to soften extreme hubs)
    deg_penalty = math.log(1.0 + max(degree, 0))

    score = W_EMB * emb_sim + W_LEX * lex - W_DEG * deg_penalty
    return score
