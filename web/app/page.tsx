"use client";
import { useEffect, useState, useRef } from "react";
import {
  Inbox,
  BrainCircuit,
  ChartNoAxesCombined,
  FileClock,
  ChevronRight,
  ChevronLeft,
  ArrowRight,
  ArrowDownWideNarrow,
  ListFilter,
  Search,
  X,
  Check,
  CircleCheck,
  TriangleAlert,
  KeyRound,
  ShieldAlert,
  Tags,
  Clock3,
  BookOpen,
  Database,
  ChevronDown,
  Building2,
} from "lucide-react";
import { api, Item, Queue, Kind } from "./api";
import { Review, MemoryList, Insights, AuditLog, Dialog } from "./views";

const pages = ["Review queue", "Memory", "Insights", "Audit log"];
const nav = [Inbox, BrainCircuit, ChartNoAxesCombined, FileClock];
const kinds: Record<Kind, typeof Inbox> = {
  Access: KeyRound,
  Violation: ShieldAlert,
  Classification: Tags,
  Exception: Clock3,
};
const levels = ["Critical", "High", "Medium", "Low"];
const types = Object.keys(kinds);
function Waves() {
  return (
    <svg
      className="wave"
      aria-hidden="true"
      viewBox="0 0 330 120"
      preserveAspectRatio="none"
    >
      <defs>
        <linearGradient id="ink">
          <stop stopColor="#856aff" stopOpacity="0" />
          <stop offset=".6" stopColor="#8973ff" />
          <stop offset="1" stopColor="#5939e1" />
        </linearGradient>
      </defs>
      {Array.from({ length: 42 }, (_, n) => (
        <path
          key={n}
          fill="none"
          stroke="url(#ink)"
          opacity=".56"
          strokeWidth=".88"
          d={`M-20 ${72 + n * 1.6} C80 ${125 - n * 2.05} 135 ${-32 + n * 4.7} 216 ${53 + n * 1.6} S316 ${111 - n * 4.8} 370 ${10 + n * 1.7}`}
        />
      ))}
    </svg>
  );
}
export default function Home() {
  const [page, setPage] = useState(0),
    [data, setData] = useState<Queue>(),
    [err, setErr] = useState(""),
    [ticket, setTicket] = useState(""),
    [guide, setGuide] = useState(false),
    [toast, setToast] = useState(""),
    [history, setHistory] = useState(false),
    [query, setQuery] = useState(""),
    [level, setLevel] = useState(""),
    [type, setType] = useState(""),
    [sort, setSort] = useState("Priority"),
    [index, setIndex] = useState(0),
    [filter, setFilter] = useState(false),
    [memoryQuery, setMemoryQuery] = useState("");
  const box = useRef<HTMLDivElement>(null);
  async function refresh() {
    setErr("");
    try {
      setData(await api<Queue>("/queue"));
    } catch {
      setErr(
        "The review service is unavailable. Check the server and try again.",
      );
    }
  }
  useEffect(() => {
    refresh();
    const click = (e: MouseEvent) => {
      if (!box.current?.contains(e.target as Node)) setFilter(false);
    };
    document.addEventListener("mousedown", click);
    return () => document.removeEventListener("mousedown", click);
  }, []);
  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(""), 4000);
      return () => clearTimeout(t);
    }
  }, [toast]);
  useEffect(() => setIndex(0), [query, level, type, history, sort]);
  const items = data?.items || [],
    pending = items.filter((i) => !i.decision),
    reviewed = items.length - pending.length;
  const filtered = items.filter(
    (i) =>
      !!i.decision === history &&
      (!level ||
        i.severity === level ||
        (level === "Urgent" && levels.indexOf(i.severity) < 2)) &&
      (!type || i.kind === type) &&
      [
        i.id,
        i.title,
        i.column,
        i.asset,
        i.regulation,
        i.policy,
        i.kind,
        i.decision?.outcome,
      ]
        .join(" ")
        .toLowerCase()
        .includes(query.toLowerCase().trim()),
  );
  if (sort === "Confidence")
    filtered.sort((a, b) => a.confidence - b.confidence);
  if (sort === "Memories") filtered.sort((a, b) => b.count - a.count);
  if (sort === "Ticket") filtered.sort((a, b) => a.id.localeCompare(b.id));
  const start = Math.min(
    index,
    Math.max(0, Math.floor((filtered.length - 1) / 8) * 8),
  );
  function clear() {
    setType("");
    setLevel("");
    setQuery("");
    setSort("Priority");
  }
  function go(j: number) {
    setPage(j);
    setMemoryQuery("");
    setFilter(false);
    window.scrollTo(0, 0);
  }
  function inspect(q: string) {
    setTicket("");
    go(1);
    setMemoryQuery(q);
  }
  const stats = [
    ["Pending", pending.length, Inbox],
    [
      "High & critical",
      pending.filter((i) => levels.indexOf(i.severity) < 2).length,
      TriangleAlert,
    ],
    ["Reviewed", reviewed, CircleCheck],
    ["Memories", data?.memories || 0, BrainCircuit],
  ] as const;
  return (
    <>
      <header>
        <div className="bar">
          <button className="brand" onClick={() => go(0)}>
            <svg viewBox="0 0 40 42" width="32" aria-hidden="true">
              <path
                fill="currentColor"
                d="M20 1 38 8v11q0 14-18 22Q2 33 2 19V8Z"
              />
              <path
                d="M20 7c1 9 4 12 13 13-9 1-12 4-13 13-1-9-4-12-13-13 9-1 12-4 13-13"
                fill="white"
              />
            </svg>
            GovernMind
          </button>
          <nav>
            {pages.map((p, j) => {
              const Icon = nav[j];
              return (
                <button
                  key={p}
                  aria-current={page === j ? "page" : undefined}
                  onClick={() => go(j)}
                >
                  <Icon />
                  {p}
                </button>
              );
            })}
          </nav>
          <div className="profile">
            <Building2 /> <span>Nimbus Health & Pay</span>
            <b title="Priya · Senior data steward">P</b>
          </div>
        </div>
      </header>
      <main>
        {err && (
          <p className="warn" role="alert">
            {err} <button onClick={refresh}>Retry</button>
          </p>
        )}
        {!data && !err && <p role="status">Loading workspace…</p>}
        {data && page === 0 && (
          <>
            <div className="heading">
              <div>
                <h1>Review queue</h1>
                <p>
                  Review governance findings and access requests for Nimbus
                  Health & Pay.
                </p>
              </div>
              <div className="actions">
                <button className="btn" onClick={() => setGuide(true)}>
                  <BookOpen />
                  Demo guide
                </button>
                <button
                  className="btn primary"
                  disabled={history || !filtered.length}
                  onClick={() => setTicket(filtered[start].id)}
                >
                  Start review <ArrowRight />
                </button>
              </div>
            </div>
            <div className="summary">
              {stats.map(([label, n, Icon], j) => (
                <button
                  key={label}
                  className={"stat s" + j}
                  onClick={() => {
                    if (j === 3) go(1);
                    else {
                      clear();
                      setHistory(j === 2);
                      if (j === 1) setLevel("Urgent");
                      setIndex(0);
                    }
                  }}
                >
                  <span>
                    <Icon />
                    {label}
                  </span>
                  <strong>{n}</strong>
                </button>
              ))}
              <Waves />
            </div>
            <section className="panel">
              <div className="toolbar">
                <div className="tabs">
                  {["Pending", "Reviewed"].map((t, j) => (
                    <button
                      key={t}
                      aria-pressed={history === !!j}
                      onClick={() => {
                        setHistory(!!j);
                        setIndex(0);
                      }}
                    >
                      {t} <b>{j ? reviewed : pending.length}</b>
                    </button>
                  ))}
                </div>
                <div className="tools">
                  <label className="search">
                    <Search />
                    <input
                      placeholder="Search queue…"
                      aria-label="Search queue"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                    />
                    {query && (
                      <button
                        aria-label="Clear search"
                        onClick={() => setQuery("")}
                      >
                        <X />
                      </button>
                    )}
                  </label>
                  <div
                    className="filter"
                    ref={box}
                    onKeyDown={(e) => {
                      if (e.key === "Escape") setFilter(false);
                    }}
                  >
                    <button
                      className={"btn " + (level || type ? "active" : "")}
                      aria-expanded={filter}
                      onClick={() => setFilter(!filter)}
                    >
                      <ListFilter />
                      Filters
                      {(level || type) &&
                        " · " + [level, type].filter(Boolean).length}
                    </button>
                    {filter && (
                      <div className="popover">
                        <label>
                          Severity
                          <select
                            value={level}
                            onChange={(e) => setLevel(e.target.value)}
                          >
                            <option value="">All severities</option>
                            <option value="Urgent">High & critical</option>
                            {levels.map((s) => (
                              <option key={s}>{s}</option>
                            ))}
                          </select>
                        </label>
                        <label>
                          Type
                          <select
                            value={type}
                            onChange={(e) => setType(e.target.value)}
                          >
                            <option value="">All types</option>
                            {types.map((s) => (
                              <option key={s}>{s}</option>
                            ))}
                          </select>
                        </label>
                        <div className="spread">
                          <button onClick={clear}>Reset</button>
                          <button
                            className="btn primary"
                            onClick={() => setFilter(false)}
                          >
                            Done
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                  <label className="btn sort">
                    <ArrowDownWideNarrow />
                    {sort}
                    <ChevronDown />
                    <select
                      aria-label="Sort queue by"
                      value={sort}
                      onChange={(e) => setSort(e.target.value)}
                    >
                      {["Priority", "Confidence", "Memories", "Ticket"].map(
                        (s) => (
                          <option key={s}>{s}</option>
                        ),
                      )}
                    </select>
                  </label>
                </div>
              </div>
              {(level || type) && (
                <div className="applied">
                  {level === "Urgent" ? "High & critical" : level} {type}
                  <button onClick={clear}>
                    Clear filters <X />
                  </button>
                </div>
              )}
              <div className="row labels">
                <span>Review item</span>
                <span>Type</span>
                <span>Severity</span>
                <span>Regulation</span>
                <span title="Rule-based estimate using local precedents">
                  {history ? "Decision" : "Confidence"}
                </span>
                <span>Memory</span>
              </div>
              {filtered.slice(start, start + 8).map((i) => (
                <Row key={i.id} item={i} open={() => setTicket(i.id)} />
              ))}
              {!filtered.length && (
                <div className="empty">
                  <Inbox />
                  <h3>
                    {query || level || type
                      ? "No matching items"
                      : history
                        ? "No reviews yet"
                        : "Queue complete"}
                  </h3>
                  {query || level || type ? (
                    <button className="btn" onClick={clear}>
                      Clear search and filters
                    </button>
                  ) : (
                    <button onClick={() => setHistory(!history)}>
                      View {history ? "pending items" : "reviewed items"}
                    </button>
                  )}
                </div>
              )}
              {filtered.length > 0 && (
                <div className="pager">
                  <span>
                    Showing {start + 1}–{Math.min(start + 8, filtered.length)}{" "}
                    of {filtered.length} items
                  </span>
                  <button
                    className="btn"
                    disabled={!start}
                    aria-label="Previous page"
                    onClick={() => setIndex(start - 8)}
                  >
                    <ChevronLeft />
                  </button>
                  <button
                    className="btn"
                    disabled={start + 8 >= filtered.length}
                    aria-label="Next page"
                    onClick={() => setIndex(start + 8)}
                  >
                    <ChevronRight />
                  </button>
                </div>
              )}
            </section>
          </>
        )}
        {page === 1 && (
          <MemoryList
            initial={memoryQuery}
            cloud={!!data?.cloud}
            onSync={refresh}
          />
        )}
        {page === 2 && <Insights />}
        {page === 3 && <AuditLog />}
        <footer>
          <span>
            <Database />
            {data?.cloud ? "Hindsight configured" : "Local demo"} · Synthetic
            data
          </span>
          <span>GovernMind / Steward workspace</span>
        </footer>
      </main>
      {guide && (
        <Dialog title="A one-minute tour" close={() => setGuide(false)}>
          <p>
            Try these synthetic cases to see how earlier decisions change a
            recommendation.
          </p>
          {[
            ["GOV-301", "Compare card access with and without memory."],
            ["GOV-303", "Check why a campaign code is non-personal."],
            ["GOV-308", "Resolve two conflicting finance decisions."],
          ].map(([id, s]) => (
            <button
              className="guide"
              key={id}
              onClick={() => {
                setGuide(false);
                setTicket(id);
              }}
            >
              <strong>{id}</strong>
              {s}
              <ChevronRight />
            </button>
          ))}
          <p>
            Approve or change a recommendation, then find the ticket in Memory.
            Insights compares 60 cases in an isolated replay.
          </p>
        </Dialog>
      )}
      {ticket && (
        <Review
          ticket={ticket}
          close={() => setTicket("")}
          inspect={inspect}
          saved={(message) => {
            setTicket("");
            refresh();
            setToast(message);
          }}
        />
      )}
      {toast && (
        <div className="toast" role="status">
          <Check />
          {toast}
        </div>
      )}
    </>
  );
}
function Row({ item: i, open }: { item: Item; open: () => void }) {
  const Icon = kinds[i.kind],
    pct = Math.round(100 * i.confidence);
  return (
    <button
      className={"row entry" + (i.decision ? " reviewed" : "")}
      onClick={open}
    >
      <span className="subject">
        <i className={i.kind}>
          <Icon />
        </i>
        <span>
          <strong>{i.title}</strong>
          <small>
            {i.asset}.{i.column}
          </small>
        </span>
      </span>
      <span>
        {i.kind === "Access"
          ? "Access request"
          : i.kind === "Violation"
            ? "Policy violation"
            : i.kind}
      </span>
      <span>
        <b className={"risk " + i.severity}>{i.severity}</b>
      </span>
      <span>{i.regulation}</span>
      <span className="confidence">
        {i.decision ? (
          i.decision.outcome
        ) : (
          <>
            <em>
              <i style={{ width: pct + "%" }} />
            </em>
            {pct}%
          </>
        )}
      </span>
      <span className={"memory " + (i.conflict ? "caution" : "")}>
        {i.decision ? (
          <>
            <BrainCircuit />
            {i.decision.cited.length} cited
          </>
        ) : i.conflict ? (
          <>
            <TriangleAlert />
            Conflict
          </>
        ) : i.count ? (
          <>
            <BrainCircuit />
            {i.count} {i.count === 1 ? "match" : "matches"}
          </>
        ) : (
          <small>None</small>
        )}
      </span>
      <ChevronRight />
    </button>
  );
}
