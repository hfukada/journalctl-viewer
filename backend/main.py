"""Backend for the journalctl viewer.

Shells out to `journalctl --output=json`, parses the output, and serves it as
JSON over HTTP. Kept intentionally small; features get bolted on later.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="journalctl-viewer")

# Frontend runs on a separate origin (Bun dev server), so allow it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

# journalctl priority number -> human label.
PRIORITY_LABELS = {
    "0": "emerg",
    "1": "alert",
    "2": "crit",
    "3": "err",
    "4": "warning",
    "5": "notice",
    "6": "info",
    "7": "debug",
}


def _decode_field(value) -> Optional[str]:
    """journalctl JSON fields are usually strings, but blobs come back as a
    list of byte values. Normalize both to a string."""
    if value is None:
        return None
    if isinstance(value, list):
        try:
            return bytes(value).decode("utf-8", errors="replace")
        except (ValueError, TypeError):
            return str(value)
    return str(value)


def _parse_entry(entry: dict) -> dict:
    """Map a raw journalctl JSON entry to the fields the frontend renders."""
    realtime = entry.get("__REALTIME_TIMESTAMP")
    timestamp = None
    if realtime is not None:
        # __REALTIME_TIMESTAMP is microseconds since the epoch.
        try:
            timestamp = int(realtime) / 1_000_000
        except (ValueError, TypeError):
            timestamp = None

    priority = _decode_field(entry.get("PRIORITY"))

    return {
        "timestamp": timestamp,
        "priority": priority,
        "priority_label": PRIORITY_LABELS.get(priority) if priority else None,
        "unit": _decode_field(entry.get("_SYSTEMD_UNIT")),
        "hostname": _decode_field(entry.get("_HOSTNAME")),
        "message": _decode_field(entry.get("MESSAGE")),
    }


@app.get("/logs")
def get_logs(
    lines: int = Query(100, ge=1, le=10000, description="Number of recent entries"),
    since: Optional[str] = Query(None, description="journalctl --since value"),
    unit: Optional[str] = Query(None, description="Filter by systemd unit"),
):
    if shutil.which("journalctl") is None:
        raise HTTPException(status_code=500, detail="journalctl not found on this host")

    cmd = ["journalctl", "--output=json", "--no-pager", "-n", str(lines)]
    if since:
        cmd += ["--since", since]
    if unit:
        cmd += ["-u", unit]

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30, check=False
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="journalctl timed out")

    if result.returncode != 0:
        raise HTTPException(
            status_code=500,
            detail=f"journalctl failed: {result.stderr.strip() or 'unknown error'}",
        )

    logs = []
    for raw_line in result.stdout.splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        try:
            entry = json.loads(raw_line)
        except json.JSONDecodeError:
            # Don't silently drop malformed lines; surface them as an error row.
            logs.append(
                {
                    "timestamp": None,
                    "priority": None,
                    "priority_label": None,
                    "unit": None,
                    "hostname": None,
                    "message": f"[unparseable journal line] {raw_line}",
                }
            )
            continue
        logs.append(_parse_entry(entry))

    return {"logs": logs, "count": len(logs)}


@app.get("/health")
def health():
    return {"ok": True, "journalctl": shutil.which("journalctl") is not None}
