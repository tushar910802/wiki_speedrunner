"""
Embedding utilities and SQLite-backed embedding cache for the project.

This module wraps Ollama embeddings with:
- A simple SQLite store (`embeddings.db` by default)
- An in-memory cache for fast repeated lookups
- Vectorised cosine similarity utilities
"""

from __future__ import annotations

import json
import sqlite3
from typing import Dict, List, Optional

import numpy as np
import ollama


class SqliteEmbeddingStore:
    """
    Simple SQLite + in-memory cache for embeddings.

    Key: text (string you embed, e.g. "Title. Summary")
    Value: JSON-encoded list[float] embedding
    """

    def __init__(self, path: str = "embeddings.db") -> None:
        """
        Initialise the SQLite-backed embedding store.

        Parameters
        ----------
        path : str, optional
            Path to the SQLite database file, by default "embeddings.db".
        """
        self.path = path
        self.conn = sqlite3.connect(self.path)
        self._create_table()
        self.mem_cache: Dict[str, List[float]] = {}

    def _create_table(self) -> None:
        """
        Create the embeddings table if it does not already exist.
        """
        cur = self.conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS embeddings (
                text TEXT PRIMARY KEY,
                vec  TEXT NOT NULL
            )
            """
        )
        self.conn.commit()

    def get(self, text: str) -> Optional[List[float]]:
        """
        Retrieve an embedding for the given text from cache (memory or SQLite).

        Parameters
        ----------
        text : str
            Text whose embedding is requested.

        Returns
        -------
        Optional[List[float]]
            Embedding vector if present, otherwise None.
        """
        if text in self.mem_cache:
            return self.mem_cache[text]

        cur = self.conn.cursor()
        cur.execute("SELECT vec FROM embeddings WHERE text = ?", (text,))
        row = cur.fetchone()
        if row is None:
            return None

        vec = json.loads(row[0])
        self.mem_cache[text] = vec
        return vec

    def put(self, text: str, vec: List[float]) -> None:
        """
        Store an embedding vector for the given text in cache and SQLite.

        Parameters
        ----------
        text : str
            Text whose embedding is stored.
        vec : List[float]
            Embedding vector.
        """
        self.mem_cache[text] = vec
        cur = self.conn.cursor()
        cur.execute(
            "INSERT OR REPLACE INTO embeddings (text, vec) VALUES (?, ?)",
            (text, json.dumps(vec)),
        )
        self.conn.commit()


def batch_get_embeddings(
    texts: List[str],
    model: str,
    store: SqliteEmbeddingStore,
) -> Dict[str, Optional[List[float]]]:
    """
    Get embeddings for many texts using a SQLite-backed cache.

    - Checks cache (memory + disk) first.
    - Only calls Ollama for texts that aren't cached yet.
    - Returns a dict: text -> embedding (or None if it failed).

    This is sequential; if needed, you can parallelise later.
    """
    results: Dict[str, Optional[List[float]]] = {}

    missing: List[str] = []
    for text in texts:
        emb = store.get(text)
        if emb is None:
            missing.append(text)
        else:
            results[text] = emb

    for text in missing:
        try:
            res = ollama.embeddings(model=model, prompt=text)
            emb = res.get("embedding")
            if isinstance(emb, list):
                store.put(text, emb)
                results[text] = emb
            else:
                print(f"[WARN] Invalid embedding format for '{text[:60]}'")
                results[text] = None
        except Exception as exc:  # pragma: no cover - network error logging
            print(f"[WARN] Failed to get embedding for '{text}': {exc}")
            results[text] = None

    return results


def batch_cosine_similarity(
    target_emb: List[float],
    neighbor_embs: List[List[float]],
) -> np.ndarray:
    """
    Vectorised cosine similarity between a target embedding and many neighbors.

    Parameters
    ----------
    target_emb : List[float]
        Embedding vector of the target.
    neighbor_embs : List[List[float]]
        Embedding vectors of neighbour nodes.

    Returns
    -------
    numpy.ndarray
        Array of cosine similarities of shape (n_neighbors,).
    """
    if not neighbor_embs:
        return np.array([])

    mat = np.array(neighbor_embs, dtype=np.float32)    # (n, d)
    target = np.array(target_emb, dtype=np.float32)    # (d,)

    dot = mat @ target                                 # (n,)
    mat_norm = np.linalg.norm(mat, axis=1)             # (n,)
    target_norm = np.linalg.norm(target)               # scalar

    denom = mat_norm * target_norm
    denom[denom == 0] = 1e-8

    return dot / denom


def build_embedding_text(
    title: str,
    summary: str,
    max_chars: int = 512,
) -> str:
    """
    Build the text to embed: 'Title. Summary...' (truncated to max_chars).

    This gives the model more semantic context than the title alone.

    Parameters
    ----------
    title : str
        Wikipedia article title.
    summary : str
        Plain-text summary of the article.
    max_chars : int, optional
        Maximum number of characters from the summary to include, by default 512.

    Returns
    -------
    str
        Text string to be embedded.
    """
    title_text = title.replace("_", " ")
    summary = summary.strip()
    if summary:
        summary = summary[:max_chars]
        return f"{title_text}. {summary}"
    else:
        return title_text
