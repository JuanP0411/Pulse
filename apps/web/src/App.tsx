import { FormEvent, useEffect, useMemo, useState } from "react";
import { api, Check, Summary, Target } from "./api";
import "./App.css";

type Filter = "all" | "up" | "down" | "unknown";

function statusLabel(status: string | null): string {
  if (status === "up" || status === "down") return status;
  return "unknown";
}

function formatLatency(ms: number | null): string {
  if (ms == null) return "—";
  if (ms < 1000) return `${Math.round(ms)} ms`;
  return `${(ms / 1000).toFixed(2)} s`;
}

function Sparkline({ checks }: { checks: Check[] }) {
  const points = useMemo(() => {
    const ordered = [...checks].reverse();
    if (ordered.length === 0) return "";
    const values = ordered.map((c) => c.latency_ms ?? 0);
    const max = Math.max(...values, 1);
    const w = 280;
    const h = 64;
    return ordered
      .map((c, i) => {
        const x = (i / Math.max(ordered.length - 1, 1)) * w;
        const y = h - ((c.latency_ms ?? 0) / max) * (h - 4) - 2;
        return `${x},${y}`;
      })
      .join(" ");
  }, [checks]);

  if (!checks.length) {
    return <p className="muted">No checks yet — workers will fill this in.</p>;
  }

  return (
    <svg className="sparkline" viewBox="0 0 280 64" role="img" aria-label="Latency history">
      <polyline fill="none" stroke="currentColor" strokeWidth="2" points={points} />
      {checks
        .slice()
        .reverse()
        .map((c, i, arr) => {
          const values = arr.map((x) => x.latency_ms ?? 0);
          const max = Math.max(...values, 1);
          const x = (i / Math.max(arr.length - 1, 1)) * 280;
          const y = 64 - ((c.latency_ms ?? 0) / max) * 60 - 2;
          return (
            <circle
              key={c.id}
              cx={x}
              cy={y}
              r="2.5"
              className={c.ok ? "dot-up" : "dot-down"}
            />
          );
        })}
    </svg>
  );
}

export default function App() {
  const [targets, setTargets] = useState<Target[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [filter, setFilter] = useState<Filter>("all");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [checks, setChecks] = useState<Check[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [url, setUrl] = useState("");
  const [name, setName] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const selected = targets.find((t) => t.id === selectedId) ?? null;

  async function refresh() {
    try {
      const [s, t] = await Promise.all([api.summary(), api.targets()]);
      setSummary(s);
      setTargets(t);
      setError(null);
      setSelectedId((prev) => prev ?? t[0]?.id ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load");
    }
  }

  useEffect(() => {
    void refresh();
    const id = window.setInterval(() => void refresh(), 15000);
    return () => window.clearInterval(id);
  }, []);

  useEffect(() => {
    if (selectedId == null) return;
    let cancelled = false;
    api
      .checks(selectedId)
      .then((data) => {
        if (!cancelled) setChecks(data);
      })
      .catch(() => {
        if (!cancelled) setChecks([]);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedId, targets]);

  const filtered = targets.filter((t) => {
    if (filter === "all") return true;
    return statusLabel(t.last_status) === filter;
  });

  async function onSuggest(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const created = await api.suggest(url, name || new URL(url).hostname);
      setUrl("");
      setName("");
      await refresh();
      setSelectedId(created.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Suggest failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page">
      <header className="hero">
        <div className="hero-copy">
          <p className="eyebrow">Open internet health</p>
          <h1 className="brand">Pulse</h1>
          <p className="lede">
            Live latency and uptime for public endpoints — no accounts, just the signal.
          </p>
          <div className="hero-actions">
            <a className="cta" href="#board">
              View board
            </a>
            <a className="cta ghost" href="#suggest">
              Suggest a URL
            </a>
          </div>
        </div>
        <div className="hero-pulse" aria-hidden="true">
          <span className="ring ring-1" />
          <span className="ring ring-2" />
          <span className="ring ring-3" />
          <span className="core" />
        </div>
      </header>

      <section className="strip" aria-live="polite">
        {summary ? (
          <>
            <div>
              <strong>{summary.up}</strong>
              <span>up</span>
            </div>
            <div>
              <strong className="down">{summary.down}</strong>
              <span>down</span>
            </div>
            <div>
              <strong>{summary.p50_latency_ms != null ? `${Math.round(summary.p50_latency_ms)}ms` : "—"}</strong>
              <span>p50</span>
            </div>
            <div>
              <strong>{summary.checks_last_hour}</strong>
              <span>checks / hr</span>
            </div>
          </>
        ) : (
          <p className="muted">Connecting to API…</p>
        )}
      </section>

      {error && <p className="banner">{error}</p>}

      <section id="board" className="board">
        <div className="board-head">
          <h2>Status board</h2>
          <div className="filters" role="tablist" aria-label="Filter by status">
            {(["all", "up", "down", "unknown"] as Filter[]).map((f) => (
              <button
                key={f}
                type="button"
                role="tab"
                aria-selected={filter === f}
                className={filter === f ? "active" : ""}
                onClick={() => setFilter(f)}
              >
                {f}
              </button>
            ))}
          </div>
        </div>

        <div className="layout">
          <ul className="target-list">
            {filtered.map((t) => {
              const st = statusLabel(t.last_status);
              return (
                <li key={t.id}>
                  <button
                    type="button"
                    className={`target-row ${selectedId === t.id ? "selected" : ""}`}
                    onClick={() => setSelectedId(t.id)}
                  >
                    <span className={`dot ${st}`} />
                    <span className="target-name">{t.name}</span>
                    <span className="target-meta">{formatLatency(t.last_latency_ms)}</span>
                  </button>
                </li>
              );
            })}
            {!filtered.length && <li className="muted empty">No targets match this filter.</li>}
          </ul>

          <aside className="detail">
            {selected ? (
              <>
                <h3>{selected.name}</h3>
                <a className="url" href={selected.url} target="_blank" rel="noreferrer">
                  {selected.url}
                </a>
                <dl className="meta">
                  <div>
                    <dt>Status</dt>
                    <dd className={statusLabel(selected.last_status)}>
                      {statusLabel(selected.last_status)}
                    </dd>
                  </div>
                  <div>
                    <dt>Latency</dt>
                    <dd>{formatLatency(selected.last_latency_ms)}</dd>
                  </div>
                  <div>
                    <dt>HTTP</dt>
                    <dd>{selected.last_status_code ?? "—"}</dd>
                  </div>
                </dl>
                <h4>Recent latency</h4>
                <Sparkline checks={checks} />
                <ul className="check-log">
                  {checks.slice(0, 8).map((c) => (
                    <li key={c.id}>
                      <span className={`dot ${c.ok ? "up" : "down"}`} />
                      <span>{new Date(c.checked_at).toLocaleTimeString()}</span>
                      <span>{formatLatency(c.latency_ms)}</span>
                      <span>{c.status_code ?? c.error?.slice(0, 24) ?? "err"}</span>
                    </li>
                  ))}
                </ul>
              </>
            ) : (
              <p className="muted">Select a target to inspect history.</p>
            )}
          </aside>
        </div>
      </section>

      <section id="suggest" className="suggest">
        <h2>Suggest a public URL</h2>
        <p className="lede-sm">Rate-limited, no signup. Workers pick it up on the next enqueue.</p>
        <form onSubmit={onSuggest}>
          <label>
            URL
            <input
              required
              type="url"
              placeholder="https://example.com"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
          </label>
          <label>
            Display name
            <input
              type="text"
              placeholder="Optional"
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={255}
            />
          </label>
          <button type="submit" disabled={submitting}>
            {submitting ? "Submitting…" : "Add to Pulse"}
          </button>
        </form>
      </section>

      <footer>
        <span>Pulse</span>
        <span>React · FastAPI · Postgres · Redis · AKS</span>
      </footer>
    </div>
  );
}
