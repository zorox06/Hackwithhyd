export type Memory = {
  id: string;
  kind: string;
  asset: string;
  column: string;
  policy: string;
  outcome: string;
  reason: string;
  created: string;
  steward: string;
  action: string;
  expires?: string;
  cited: string[];
  uses: number;
  synced: boolean;
  conditions?: string[];
  proposed?: string;
};
export type Kind = "Access" | "Classification" | "Violation" | "Exception";
export type Item = {
  id: string;
  asset: string;
  column: string;
  summary: string;
  kind: Kind;
  title: string;
  severity: string;
  policy: string;
  regulation: string;
  confidence: number;
  count: number;
  decision: Memory | null;
  conflict: boolean;
  expires?: string;
};
export type Queue = {
  items: Item[];
  memories: number;
  cloud: boolean;
  groq: boolean;
};
export type Proposal = {
  recommendation: string;
  rationale: string;
  confidence: number;
  source: string;
  conditions: string[];
  memory_citations: Memory[];
  conflicts_with_precedent: boolean;
  options: string[];
  expired: boolean;
};
export type Detail = {
  item: Item;
  asset: { owner: string; zone: string };
  policy: { name: string; rule: string; regulation: string };
  on: Proposal;
  off: Proposal;
  version: string;
  status: string;
  decision: Memory | null;
};
export type Run = {
  accuracy: number;
  falsePositive: number;
  consistency: number;
  citation: number;
  edit: number;
  steps: number;
  count: number;
  curve: number[];
  errors: string[];
};
export type Audit = { records: Memory[]; source: string; summary: string };
export async function api<T>(path: string, body?: object): Promise<T> {
  const r = await fetch(
    path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : { cache: "no-store" },
  );
  if (!r.ok) {
    const data = await r.json().catch(() => ({}));
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : "Request failed. Check your input and retry.",
    );
  }
  return r.json();
}
