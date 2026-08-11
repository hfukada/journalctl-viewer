// Frontend entrypoint: fetch logs from the backend and render them into a table.

const BACKEND = (import.meta.env?.BACKEND_URL as string) ?? "http://localhost:8000";

interface LogEntry {
  timestamp: number | null;
  priority: string | null;
  priority_label: string | null;
  unit: string | null;
  hostname: string | null;
  message: string | null;
}

interface LogsResponse {
  logs: LogEntry[];
  count: number;
}

const rowsEl = document.getElementById("rows") as HTMLTableSectionElement;
const statusEl = document.getElementById("status") as HTMLSpanElement;
const linesEl = document.getElementById("lines") as HTMLInputElement;
const unitEl = document.getElementById("unit") as HTMLInputElement;
const refreshEl = document.getElementById("refresh") as HTMLButtonElement;

function formatTime(ts: number | null): string {
  if (ts === null) return "";
  const d = new Date(ts * 1000);
  return d.toLocaleString(undefined, { hour12: false }) +
    "." + String(d.getMilliseconds()).padStart(3, "0");
}

function render(logs: LogEntry[]): void {
  rowsEl.replaceChildren();
  for (const log of logs) {
    const tr = document.createElement("tr");

    const time = document.createElement("td");
    time.textContent = formatTime(log.timestamp);

    const prio = document.createElement("td");
    prio.textContent = log.priority_label ?? log.priority ?? "";
    if (log.priority_label) prio.className = `prio-${log.priority_label}`;

    const unit = document.createElement("td");
    unit.textContent = log.unit ?? "";

    const msg = document.createElement("td");
    msg.className = "message";
    msg.textContent = log.message ?? "";

    tr.append(time, prio, unit, msg);
    rowsEl.append(tr);
  }
}

async function load(): Promise<void> {
  statusEl.textContent = "loading…";
  const params = new URLSearchParams();
  params.set("lines", linesEl.value || "100");
  if (unitEl.value.trim()) params.set("unit", unitEl.value.trim());

  try {
    const res = await fetch(`${BACKEND}/logs?${params.toString()}`);
    if (!res.ok) {
      let detail = res.statusText;
      try {
        detail = (await res.json()).detail ?? detail;
      } catch {
        // response body wasn't JSON; keep statusText
      }
      throw new Error(`${res.status}: ${detail}`);
    }
    const data: LogsResponse = await res.json();
    render(data.logs);
    statusEl.textContent = `${data.count} entries`;
  } catch (err) {
    statusEl.textContent = `error: ${err instanceof Error ? err.message : String(err)}`;
  }
}

refreshEl.addEventListener("click", load);
load();
