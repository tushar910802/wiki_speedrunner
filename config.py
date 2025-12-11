"""
Configuration for the Wikipedia Speed Runner project.

Edit these values to change default behaviour, or override them via
CLI arguments in `cli.py`.
"""

from __future__ import annotations

# -----------------------------------------------------------------------------
# Default start / target Wikipedia URLs
# -----------------------------------------------------------------------------
DEFAULT_START_WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/Python_(programming_language)"
DEFAULT_TARGET_WIKIPEDIA_URL = "https://en.wikipedia.org/wiki/Deep_learning"

# -----------------------------------------------------------------------------
# Search controls
# -----------------------------------------------------------------------------
MAX_DEPTH = 6            # maximum depth (clicks) allowed
MAX_EXPANSIONS = 3000    # maximum number of nodes to expand before giving up

# -----------------------------------------------------------------------------
# Embedding model (Ollama)
# -----------------------------------------------------------------------------
# Make sure you have: `ollama pull nomic-embed-text`
EMBED_MODEL = "nomic-embed-text"

# Limit outgoing links considered per expanded node for performance
MAX_NEIGHBORS_PER_NODE = 40

# For degree estimate (we only fetch up to this many links when estimating degree)
DEGREE_ESTIMATE_MAX_LINKS = 50

# -----------------------------------------------------------------------------
# Heuristic weights
# -----------------------------------------------------------------------------
W_EMB = 0.7   # weight for embedding similarity
W_LEX = 0.2   # weight for lexical overlap
W_DEG = 0.1   # weight for degree penalty (applied as w_deg * log(1 + degree))

# -----------------------------------------------------------------------------
# Wikipedia API base configuration
# -----------------------------------------------------------------------------
WIKIPEDIA_BASE = "https://en.wikipedia.org"
WIKIPEDIA_API_ENDPOINT = "https://en.wikipedia.org/w/api.php"

HEADERS = {
    "User-Agent": (
        "WikipediaSpeedRunner/0.1 (https://example.com; your_email@example.com) "
        "Python requests"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}
