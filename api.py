# api.py
from __future__ import annotations

from typing import List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl

from config import (
    MAX_DEPTH,
    MAX_EXPANSIONS,
    MAX_NEIGHBORS_PER_NODE,
    EMBED_MODEL,
)
from wikipedia_helpers import normalize_wikipedia_title, make_wikipedia_url
from search import greedy_smart_search_with_trace


class SearchRequest(BaseModel):
    """Request body for a sea rch run . """
    start_url: HttpUrl
    target_url: HttpUrl


class PathNode(BaseModel):
    """Single node in the returned path."""
    title: str
    url: HttpUrl


class SearchMetrics(BaseModel):
    """Meta information about the search run."""
    path_length: int
    expansions: int
    elapsed_seconds: float


class SearchResponse(BaseModel):
    """Response containing the best path and search metrics."""
    nodes: List[PathNode]
    metrics: SearchMetrics


app = FastAPI(title="Wikipedia Speed Runner API")

# Allow local React dev server to talk to this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # for dev; tighten later if you want
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/search", response_model=SearchResponse)
def run_search(req: SearchRequest) -> SearchResponse:
    """
    Run the greedy smart search between two Wikipedia URLs and return
    the best path (titles + URLs) along with basic metrics.
    """
    start_title = normalize_wikipedia_title(str(req.start_url))
    target_title = normalize_wikipedia_title(str(req.target_url))

    result = greedy_smart_search_with_trace(
        start_title=start_title,
        target_title=target_title,
        max_depth=MAX_DEPTH,
        max_expansions=MAX_EXPANSIONS,
        max_neighbors_per_node=MAX_NEIGHBORS_PER_NODE,
        embed_model=EMBED_MODEL,
    )

    path = result.path or []

    nodes = [
        PathNode(title=title, url=make_wikipedia_url(title))
        for title in path
    ]

    metrics = SearchMetrics(
        path_length=len(path),
        expansions=result.expansions,
        elapsed_seconds=result.elapsed,
    )

    return SearchResponse(nodes=nodes, metrics=metrics)
