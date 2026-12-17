import { useState, useEffect, useRef, ReactNode } from "react";
import { api, Memory, Detail, Proposal, Run, Audit } from "./api";
import {
  X,
  Check,
  Pencil,
  BrainCircuit,
  Scale,
  ShieldCheck,
  ChevronRight,
  Search,
  ArrowRightLeft,
  FileDown,
  RefreshCw,
  Sparkles,
} from "lucide-react";
function useData<T>(path: string, post = false) {
  const [data, set] = useState<T>(),
    [error, fail] = useState(""),
    [n, retry] = useState(0);
  useEffect(() => {
    let active = true;
    fail("");
    set(undefined);
    api<T>(path, post ? {} : undefined)
      .then((d) => {
        if (active) set(d);
      })
      .catch(() => {
        if (active) fail("Could not load this view.");
      });
    return () => {
      active = false;
    };
  }, [path, post, n]);
  return {
    data,
    loading: error ? (
      <p role="alert">
        {error}{" "}
        <button className="btn" onClick={() => retry(n + 1)}>
          Retry
        </button>
      </p>
    ) : (
      <p role="status">Checking the evidence…</p>
    ),
    reload: () => retry(n + 1),
  };
}
export function Dialog({
  title,
  close,
  children,
}: {
  title: string;
  close: () => void;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current!;
    el.showModal();
    return () => el.close();
  }, []);
  return (
    <dialog
      aria-label={title}
      ref={ref}
      onCancel={(event) => {
        event.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div className="dialog">
        <div className="spread">
          <h2>{title}</h2>
          <button aria-label="Close" className="close" onClick={close}>
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
function Recommendation({ p, label }: { p: Proposal; label: string }) {
  return (
    <div className="answer">
      <div className="spread">
        <b>
          <Sparkles />
          {label}
        </b>
        <span>{Math.round(p.confidence * 100)}% confidence</span>
      </div>
      <h2>{p.recommendation}</h2>
      <p>{p.rationale}</p>
      {p.conditions.map((c) => (
        <div key={c} className="condition">
          <Check />
          {c}
        </div>
      ))}
      <small>{p.source}</small>
    </div>
  );
}
export function Review({
  ticket,
  close,
  saved,
  inspect,
}: {
  ticket: string;
  close: () => void;
  saved: (msg: string) => void;
  inspect: (q: string) => void;
}) {
  const { data: d, loading } = useData<Detail>("/items/" + ticket);
  const [compare, show] = useState(false),
    [mode, change] = useState(""),
    [reason, note] = useState(""),
    [outcome, select] = useState(""),
    [error, fail] = useState(""),
    [busy, setBusy] = useState(false),
    [confirm, ack] = useState(false);
  if (!d)
    return (
      <Dialog title={ticket} close={close}>
        {loading}
      </Dialog>
    );
  const { item: i, on, off, policy, decision } = d,
    conflict = on.conflicts_with_precedent;
  const differs =
    conflict ||
    on.memory_citations.some(
      (m) =>
        m.outcome !==
        (mode === "Reject" ? "Rejected" : outcome || on.recommendation),
    );
  async function submit(action: string) {
    setBusy(true);
    fail("");
    try {
      const result = await api<{ status: string }>(
        "/items/" + ticket + "/decision",
        { action, reason, outcome, confirm, version: d!.version },
      );
      saved(ticket + " saved · " + result.status);
    } catch (e) {
      fail((e as Error).message);
      setBusy(false);
    }
  }
  return (
    <Dialog title={i.title} close={busy ? () => {} : close}>
      <div className="meta">
        <b className={"risk " + i.severity}>{i.severity}</b>
        {ticket} · {i.kind} · {d.asset.owner}
      </div>
      <code>
        {i.asset}.{i.column}
      </code>
      <p>{i.summary}</p>
      <details>
        <summary>
          <Scale />
          {policy.name} · {i.policy}
          <ChevronRight />
        </summary>
        <p>
          {policy.rule} {policy.regulation} · {d.asset.zone} zone{" "}
          {i.expires && "· Expires " + i.expires}
        </p>
      </details>
      {decision ? (
        <>
          <h3>Recorded decision</h3>
          <Record row={decision} />
          <button className="btn" onClick={() => inspect(ticket)}>
            View in memory <ChevronRight />
          </button>
        </>
      ) : (
        <>
          <div className="spread">
            <h3>Recommendation</h3>
            <button
              className="link"
              aria-pressed={compare}
              onClick={() => show(!compare)}
            >
              <ArrowRightLeft />
              {compare ? "Hide comparison" : "Compare memory"}
            </button>
          </div>
          {on.expired && (
            <p className="warn">
              Exception expired on {i.expires}. Standard policy applies.
            </p>
          )}
          <div className={compare ? "compare" : ""}>
            {compare && <Recommendation label="Memory off" p={off} />}
            <Recommendation
              label={compare ? "Memory on" : "With memory"}
              p={on}
            />
          </div>
          <div className="spread">
            <h3>Prior decisions ({on.memory_citations.length})</h3>
            <small>{d.status}</small>
          </div>
          {on.memory_citations.length === 0 ? (
            <p>No applicable precedent. Review the policy above.</p>
          ) : (
            on.memory_citations.map((m) => (
              <details key={m.id}>
                <summary>
                  <BrainCircuit />
                  {m.id} · {m.outcome}
                  <ChevronRight />
                </summary>
                <Record row={m} />
                {!mode && (
                  <button
                    disabled={busy}
                    className="link"
                    onClick={() => inspect(m.id)}
                  >
                    Inspect memory
                  </button>
                )}
              </details>
            ))
          )}
          {conflict && (
            <p className="warn">
              This case needs a decision. Edit the outcome to resolve the
              conflict or reject the proposal.
            </p>
          )}
          {mode && (
            <div className="editor">
              {mode === "Edit" && (
                <label>
                  Final outcome
                  <select
                    autoFocus
                    value={outcome}
                    onChange={(e) => {
                      select(e.target.value);
                      ack(false);
                    }}
                  >
                    <option value="">Choose an outcome</option>
                    {on.options
                      .filter((o) => !conflict || o !== "Ask for details")
                      .map((o) => (
                        <option key={o}>{o}</option>
                      ))}
                  </select>
                </label>
              )}
              <label>
                Reason for {mode === "Edit" ? "change" : "rejection"}
                <textarea
                  autoFocus={mode === "Reject"}
                  maxLength={260}
                  placeholder="Explain using policy or metadata only. Omit personal information."
                  value={reason}
                  onChange={(e) => note(e.target.value)}
                />
              </label>
              {differs && (
                <label className="agree">
                  <input
                    type="checkbox"
                    checked={confirm}
                    onChange={(e) => ack(e.target.checked)}
                  />
                  I’ve reviewed the conflicting precedent.
                </label>
              )}
            </div>
          )}
          {error && (
            <p className="warn" role="alert">
              {error}
            </p>
          )}
          <div className="decision">
            {mode ? (
              <>
                <button
                  className="btn"
                  disabled={busy}
                  onClick={() => {
                    change("");
                    fail("");
                    note("");
                    select("");
                    ack(false);
                  }}
                >
                  Cancel
                </button>
                <button
                  className="btn primary"
                  disabled={
                    busy ||
                    !reason.trim() ||
                    (mode === "Edit" && !outcome) ||
                    (differs && !confirm)
                  }
                  onClick={() => submit(mode)}
                >
                  {busy ? "Saving…" : "Save decision"}
                </button>
              </>
            ) : (
              <>
                <button
                  className="btn danger"
                  disabled={busy}
                  onClick={() => change("Reject")}
                >
                  <X />
                  Reject
                </button>
                <button
                  className="btn"
                  disabled={busy}
                  onClick={() => change("Edit")}
                >
                  <Pencil />
                  Edit
                </button>
                <button
                  className="btn primary"
                  disabled={busy || conflict}
                  onClick={() => submit("Approve")}
                >
                  <Check />
                  {busy ? "Saving…" : "Approve"}
                </button>
              </>
            )}
          </div>
        </>
      )}
    </Dialog>
  );
}
function Record({ row: m }: { row: Memory }) {
  return (
    <article>
      <div className="spread">
        <strong>
          {m.id} · {m.outcome}
        </strong>
        <small>
          {m.created.slice(0, 10)} · {m.steward} · {m.action}
        </small>
      </div>
      <code>
        {m.asset}.{m.column}
      </code>
      <p>{m.reason}</p>
      {m.conditions?.map((c) => (
        <p key={c}>{c}</p>
      ))}
      <small>
        {m.kind} · {m.policy}
        {m.expires && " · Expires " + m.expires}
        {m.cited.length > 0 && " · Cites " + m.cited.join(", ")}
        {m.uses !== undefined && " · Used in " + m.uses + " decisions"}
      </small>
    </article>
  );
}
export function MemoryList({
  initial,
  cloud,
  onSync,
}: {
  initial: string;
  cloud: boolean;
  onSync: () => void;
}) {
  const { data, loading, reload } = useData<Memory[]>("/memory/search");
  const [q, query] = useState(initial),
    [type, kind] = useState(""),
    [status, set] = useState("");
  async function sync() {
    set("Syncing…");
    try {
      await api("/memory/sync", {});
      set("Synced");
      reload();
      onSync();
    } catch (e) {
      set((e as Error).message);
    }
  }
  const rows = data?.filter(
    (r) =>
      (!type || type === r.kind) &&
      [r.asset, r.column, r.id, r.reason, r.steward, r.policy, r.outcome]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  return (
    <>
      <div className="heading">
        <div>
          <h1>Memory inspector</h1>
          <p>Search precedents and see where stewards used them.</p>
        </div>
        {cloud && (
          <button
            className="btn"
            disabled={status === "Syncing…"}
            onClick={sync}
          >
            <RefreshCw />
            Sync to Hindsight
          </button>
        )}
      </div>
      {status && <p role="status">{status}</p>}
      <section className="panel sheet">
        <div className="tools">
          <label className="search">
            <Search />
            <input
              aria-label="Search memory"
              value={q}
              placeholder="Search by asset, ticket or steward"
              onChange={(e) => query(e.target.value)}
            />
            {q && (
              <button aria-label="Clear" onClick={() => query("")}>
                <X />
              </button>
            )}
          </label>
          <select
            aria-label="Memory type"
            value={type}
            onChange={(e) => kind(e.target.value)}
          >
            <option value="">All types</option>
            {["Access", "Classification", "Violation", "Exception"].map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </div>
        {!rows ? (
          loading
        ) : rows.length ? (
          rows.map((m) => <Record key={m.id} row={m} />)
        ) : (
          <p>No matching memories.</p>
        )}
      </section>
    </>
  );
}
export function Insights() {
  const { data, loading } = useData<{ on: Run; off: Run }>(
    "/insights/learning-curve",
  );
  if (!data) return loading;
  const { on, off } = data;
  return (
    <>
      <div className="heading">
        <div>
          <h1>Insights</h1>
          <p>
            Local benchmark using 60 synthetic cases and simulated steward
            feedback.
          </p>
        </div>
      </div>
      <div className="panel sheet">
        <div className="spread">
          <h2>Decision accuracy</h2>
          <b className="link">
            {(on.accuracy - off.accuracy).toFixed(1)} percentage points gained
          </b>
        </div>
        <p>Agreement with the expected decision over the previous 10 cases.</p>
        <div className="legend">
          <b>Memory on · {on.accuracy}% overall</b>
          <span>Memory off · {off.accuracy}% overall</span>
        </div>
        <svg
          className="chart"
          viewBox="0 0 840 250"
          role="img"
          aria-label="Rolling agreement comparing memory on and off"
        >
          {[0, 25, 50, 75, 100].map((v) => (
            <g key={v}>
              <text x={0} y={215 - 1.95 * v}>
                {v}%
              </text>
              <path stroke="#e5e7f0" d={"M55 " + (210 - 1.95 * v) + " h760"} />
            </g>
          ))}
          {[10, 20, 30, 40, 50, 60].map((x, j) => (
            <text key={x} x={50 + j * 152} y={240}>
              {x}
            </text>
          ))}
          {[off, on].map((r, j) => (
            <polyline
              key={j}
              fill="none"
              stroke={j ? "#6243d9" : "#8792a7"}
              strokeWidth="3"
              strokeLinejoin="round"
              points={r.curve
                .map((y, x) => 55 + x * 15.2 + "," + (210 - 1.95 * y))
                .join(" ")}
            />
          ))}
        </svg>
        <table>
          <thead>
            <tr>
              <th>Metric</th>
              <th>Memory off</th>
              <th>Memory on</th>
            </tr>
          </thead>
          <tbody>
            {(
              [
                ["accuracy", "Decision accuracy"],
                ["falsePositive", "False positives on benign fields"],
                ["citation", "Precedent citation rate"],
                ["edit", "Steward edit rate"],
                ["consistency", "Consistency across similar cases"],
                ["steps", "Simulated review steps"],
              ] as const
            ).map(([k, title]) => (
              <tr key={k}>
                <td>{title}</td>
                <td>
                  {off[k]}
                  {k !== "steps" && "%"}
                </td>
                <td>
                  {on[k]}
                  {k !== "steps" && "%"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p>
          Each run starts empty. Only the memory run learns from earlier
          corrections. The same mistake repeated consistently scores well on
          consistency, so learning a correction can lower that score. Steps
          count reviews plus edits.
        </p>
        <p>Misses with memory on · {on.errors.join(", ")}</p>
      </div>
    </>
  );
}
export function AuditLog() {
  const { data, loading } = useData<Audit>("/audit/brief", true);
  function download() {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
    );
    link.download = "governmind-audit.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }
  return (
    <>
      <div className="heading">
        <div>
          <h1>Audit log</h1>
          <p>
            Steward decisions and their supporting evidence. Example memories
            are excluded.
          </p>
        </div>
        <button disabled={!data} className="btn" onClick={download}>
          <FileDown />
          Export JSON
        </button>
      </div>
      <section className="panel sheet">
        {!data ? (
          loading
        ) : (
          <>
            <h2>
              <ShieldCheck /> Audit brief
            </h2>
            <p>{data.summary}</p>
            <small>{data.source}</small>
            {data.records.map((m) => (
              <Record key={m.id} row={m} />
            ))}
          </>
        )}
      </section>
    </>
  );
}
