import { useState } from "react";
import PathGraph from "./PathGraph";
import "./App.css";

const API_URL = "http://localhost:8000/api/search";

function App() {
  const [startUrl, setStartUrl] = useState(
    "https://en.wikipedia.org/wiki/Python_(programming_language)"
  );
  const [targetUrl, setTargetUrl] = useState(
    "https://en.wikipedia.org/wiki/Deep_learning"
  );

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setResult(null);
    setLoading(true);

    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ start_url: startUrl, target_url: targetUrl }),
      });

      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `HTTP ${res.status}`);
      }

      const data = await res.json();
      setResult(data);
    } catch (err) {
      console.error(err);
      setError(err.message || "Something went wrong");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-root">
      <div className="app-shell">
        <header className="app-header">
          <h1>Wikipedia Speed Runner</h1>
          <p className="app-subtitle">
            Find a smart path between two Wikipedia articles using embeddings.
          </p>
        </header>

        <section className="card">
          <form className="form" onSubmit={handleSubmit}>
            <div className="form-field">
              <label>Start article URL</label>
              <input
                type="url"
                value={startUrl}
                onChange={(e) => setStartUrl(e.target.value)}
                required
                placeholder="https://en.wikipedia.org/wiki/..."
              />
            </div>

            <div className="form-field">
              <label>Target article URL</label>
              <input
                type="url"
                value={targetUrl}
                onChange={(e) => setTargetUrl(e.target.value)}
                required
                placeholder="https://en.wikipedia.org/wiki/..."
              />
            </div>

            <button className="primary-btn" type="submit" disabled={loading}>
              {loading ? "Searching..." : "Run Search"}
            </button>
          </form>

          {loading && (
            <div className="status-block">
              <div className="spinner" />
              <div>
                <p className="status-title">Running search…</p>
                <p className="status-subtitle">
                  Computing embeddings and expanding nodes. This may take a bit.
                </p>
                <div className="progress-bar">
                  <div className="progress-bar-inner" />
                </div>
              </div>
            </div>
          )}

          {error && (
            <div className="error-block">
              <p>⚠️ {error}</p>
            </div>
          )}
        </section>

        {result && (
          <>
            <section className="card">
              <h2>Result</h2>
              <div className="metrics">
                <div>
                  <span className="metric-label">Path length</span>
                  <span className="metric-value">
                    {result.metrics.path_length}
                  </span>
                </div>
                <div>
                  <span className="metric-label">Expansions</span>
                  <span className="metric-value">
                    {result.metrics.expansions}
                  </span>
                </div>
                <div>
                  <span className="metric-label">Elapsed</span>
                  <span className="metric-value">
                    {result.metrics.elapsed_seconds.toFixed(2)}s
                  </span>
                </div>
              </div>

              <ol className="path-list">
                {result.nodes.map((node, idx) => (
                  <li key={idx}>
                    <span className="path-index">{idx}</span>
                    <a
                      href={node.url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      {node.title.replace(/_/g, " ")}
                    </a>
                  </li>
                ))}
              </ol>
            </section>

            <section className="card">
              <h2>Path visualisation</h2>
              <p className="app-subtitle">
                Only the best path is shown here to keep the graph clean.
              </p>
              <PathGraph nodes={result.nodes} />
            </section>
          </>
        )}
      </div>
    </div>
  );
}

export default App;
