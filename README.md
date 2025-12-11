# Wikipedia Speed Runner (Ollama + Smart Heuristic)

This project finds a path between two Wikipedia articles using a **Greedy Best-First Search** with a **smart heuristic** that combines:

- Embedding similarity between `(title + summary)` and target
- Lexical overlap between titles
- Degree penalty (pages with many outgoing links are penalised)

Heuristic:

\[
\text{score(node)} = w_\text{emb} \cdot \text{emb\_sim} + w_\text{lex} \cdot \text{lex\_overlap} - w_\text{deg} \cdot \log(1 + \text{degree})
\]

Search strategy:

- Greedy Best-First Search over the Wikipedia article graph
- Frontier node with highest heuristic score is expanded first

Data sources:

- Wikipedia API (no HTML scraping)
- Ollama embeddings (local model, e.g. `nomic-embed-text`)

Caching:

- Embeddings cached in **SQLite** (`embeddings.db`) + in-memory
- Page summaries and degree estimates cached in memory

---

## Requirements

Install dependencies:

```bash
pip install -r requirements.txt
