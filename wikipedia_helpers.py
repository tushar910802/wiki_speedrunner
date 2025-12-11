"""
Helper utilities for interacting with Wikipedia via the MediaWiki API.

This module contains:
- Title/URL normalisation helpers
- Functions to extract outgoing links
- Functions to fetch summaries and degree estimates
"""

from __future__ import annotations

import json
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse, unquote, urljoin

import requests

from config import (
    WIKIPEDIA_BASE,
    WIKIPEDIA_API_ENDPOINT,
    HEADERS,
    DEGREE_ESTIMATE_MAX_LINKS,
)


def normalize_wikipedia_title(url_or_title: str) -> str:
    """
    Normalize a Wikipedia URL or raw title to a canonical page title.

    Parameters
    ----------
    url_or_title : str
        Either a full Wikipedia URL
        (e.g. "https://en.wikipedia.org/wiki/Python_(programming_language)")
        or a bare title (e.g. "Python_(programming_language)").

    Returns
    -------
    str
        The normalized Wikipedia page title (URL-decoded, without '/wiki/' prefix).

    Raises
    ------
    ValueError
        If the provided URL is not a standard Wikipedia article URL.
    """
    text = url_or_title.strip()

    if text.startswith("http://") or text.startswith("https://"):
        parsed = urlparse(text)
        path = parsed.path  # e.g. "/wiki/Python_(programming_language)"
        if not path.startswith("/wiki/"):
            raise ValueError(f"URL does not look like a standard Wikipedia article: {text}")
        title = path[len("/wiki/") :]
    else:
        title = text

    title = unquote(title)
    return title


def make_wikipedia_url(title: str) -> str:
    """
    Build a full Wikipedia URL from a page title.

    Parameters
    ----------
    title : str
        Wikipedia article title (e.g. "Python_(programming_language)").

    Returns
    -------
    str
        Full URL to the article.
    """
    return urljoin(WIKIPEDIA_BASE, f"/wiki/{title}")


def extract_article_links_api(
    title: str,
    session: Optional[requests.Session] = None,
    max_links: Optional[int] = None,
) -> List[str]:
    """
    Extract outgoing article links from a given Wikipedia article using
    the official Wikipedia API.

    Parameters
    ----------
    title : str
        Wikipedia article title to crawl (e.g. "Python_(programming_language)").
    session : Optional[requests.Session], optional
        Optional `requests.Session` for connection reuse.
    max_links : Optional[int], optional
        Optional upper bound on number of links to return (truncates the list),
        by default None (no truncation).

    Returns
    -------
    List[str]
        A list of Wikipedia article titles (underscored) linked from the page,
        restricted to the main article namespace.

    Notes
    -----
    - Uses `action=query&prop=links` on the MediaWiki API.
    - Restricts to main namespace (plnamespace=0) to avoid categories, files, etc.
    - Handles pagination via 'continue' and 'plcontinue' keys.
    """
    if session is None:
        session = requests.Session()

    params = {
        "action": "query",
        "format": "json",
        "prop": "links",
        "titles": title,
        "plnamespace": 0,   # main/article namespace only
        "pllimit": "max",   # as many as allowed per request
    }

    links: List[str] = []

    while True:
        try:
            response = session.get(
                WIKIPEDIA_API_ENDPOINT,
                params=params,
                headers=HEADERS,
                timeout=10,
            )
            response.raise_for_status()
        except Exception as exc:  # pragma: no cover - network error logging
            print(f"[WARN] API request failed for '{title}': {exc}")
            break

        data = response.json()
        pages = data.get("query", {}).get("pages", {})
        if not pages:
            break

        page = next(iter(pages.values()))
        for link in page.get("links", []):
            linked_title = link.get("title")
            if not linked_title:
                continue
            normalized = linked_title.replace(" ", "_")
            if normalized != title:
                links.append(normalized)

            if max_links is not None and len(links) >= max_links:
                return links

        cont = data.get("continue")
        if cont and "plcontinue" in cont:
            params["plcontinue"] = cont["plcontinue"]
        else:
            break

    return links


def get_summary_and_degree(
    title: str,
    session: requests.Session,
    summary_cache: Dict[str, str],
    degree_cache: Dict[str, int],
    degree_max_links: int = DEGREE_ESTIMATE_MAX_LINKS,
) -> Tuple[str, int]:
    """
    Fetch the intro summary (plain text) and an approximate degree (number of
    outgoing links) for a Wikipedia article, using a single API call.

    Both summary and degree are cached in memory.

    Parameters
    ----------
    title : str
        Wikipedia article title.
    session : requests.Session
        Shared session for HTTP.
    summary_cache : Dict[str, str]
        Cache mapping title -> summary text.
    degree_cache : Dict[str, int]
        Cache mapping title -> degree (approx outgoing link count).
    degree_max_links : int
        Maximum number of links to fetch when estimating degree.

    Returns
    -------
    Tuple[str, int]
        (summary_text, degree_estimate)
    """
    cached_summary = summary_cache.get(title)
    cached_degree = degree_cache.get(title)

    if cached_summary is not None and cached_degree is not None:
        return cached_summary, cached_degree

    params = {
        "action": "query",
        "format": "json",
        "prop": "extracts|links",
        "titles": title,
        "exintro": 1,
        "explaintext": 1,
        "plnamespace": 0,
        "pllimit": degree_max_links,
    }

    summary = ""
    degree = 0

    try:
        response = session.get(
            WIKIPEDIA_API_ENDPOINT,
            params=params,
            headers=HEADERS,
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()

        pages = data.get("query", {}).get("pages", {})
        if pages:
            page = next(iter(pages.values()))
            summary = page.get("extract", "") or ""
            links = page.get("links", []) or []
            degree = len(links)
    except Exception as exc:  # pragma: no cover - network error logging
        print(f"[WARN] Summary/degree request failed for '{title}': {exc}")

    # cache results
    summary_cache[title] = summary
    degree_cache[title] = degree

    return summary, degree
