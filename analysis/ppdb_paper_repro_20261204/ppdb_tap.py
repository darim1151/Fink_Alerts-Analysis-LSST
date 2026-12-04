"""Shared read-only PPDB TAP helper for Phases 2 and 3 (sync for small queries, async for large ones).

Token: ~/.lsst/rsp_token (chmod 600), only ever sent as the Authorization header to data.lsst.cloud; requests drops
the header on any redirect to another host. Every response is saved byte for byte with its ADQL, UTC times, HTTP
status and SHA256 in <outdir>/queries.json.
"""
import datetime as dt
import hashlib
import io
import json
import stat
import sys
import time
from pathlib import Path
from xml.etree import ElementTree as ET

import requests
from astropy.table import Table

TAP = "https://data.lsst.cloud/api/ppdbtap"


def _session():
    p = Path.home() / ".lsst" / "rsp_token"
    if stat.S_IMODE(p.stat().st_mode) & 0o077:
        sys.exit(f"{p} must be chmod 600")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {p.read_text().strip()}"
    return s


S = _session()


def _log(outdir, name, entry):
    f = outdir / "queries.json"
    log = json.loads(f.read_text()) if f.exists() else {}
    log[name] = entry
    f.write_text(json.dumps(log, indent=1))


def query(name, adql, outdir, mode="sync", maxrec=5_000_000, tries=4):
    """Run ADQL with retries on transient server errors (5xx); see _query."""
    for k in range(tries):
        try:
            return _query(name, adql, outdir, mode, maxrec)
        except RuntimeError as e:
            if k == tries - 1 or "HTTP 4" in str(e):
                raise
            time.sleep(10 * (k + 1))


def _query(name, adql, outdir, mode="sync", maxrec=5_000_000):
    """Run ADQL, save <outdir>/<name>.xml, return an astropy Table (names, not col_N IDs)."""
    outdir.mkdir(parents=True, exist_ok=True)
    t0 = dt.datetime.now(dt.timezone.utc)
    if mode == "sync":
        r = S.post(f"{TAP}/sync", data={"LANG": "ADQL", "REQUEST": "doQuery", "QUERY": adql, "MAXREC": maxrec},
                   timeout=900)
        status, content = r.status_code, r.content
    else:
        r = S.post(f"{TAP}/async", data={"LANG": "ADQL", "REQUEST": "doQuery", "QUERY": adql, "MAXREC": maxrec},
                   allow_redirects=False, timeout=120)
        job = r.headers.get("Location") or r.url
        if not job.startswith("http"):
            job = TAP + "/async/" + job.rstrip("/").split("/")[-1]
        S.post(f"{job}/phase", data={"PHASE": "RUN"}, timeout=120)
        phase = ""
        for _ in range(720):
            phase = S.get(f"{job}/phase", timeout=60).text.strip()
            if phase in ("COMPLETED", "ERROR", "ABORTED"):
                break
            time.sleep(5)
        if phase != "COMPLETED":
            err = S.get(f"{job}/error", timeout=60)
            _log(outdir, name, {"adql": adql, "utc_start": t0.isoformat(), "phase": phase, "error": err.text[:1500]})
            raise RuntimeError(f"{name}: {phase} {err.text[:500]}")
        r = S.get(f"{job}/results/result", timeout=900)
        status, content = r.status_code, r.content
    t1 = dt.datetime.now(dt.timezone.utc)
    entry = {"adql": adql, "mode": mode, "utc_start": t0.isoformat(), "utc_end": t1.isoformat(), "http": status}
    if status != 200:
        entry["error"] = content[:1500].decode(errors="replace")
        _log(outdir, name, entry)
        raise RuntimeError(f"{name}: HTTP {status} {entry['error'][:400]}")
    (outdir / f"{name}.xml").write_bytes(content)
    entry["sha256"] = hashlib.sha256(content).hexdigest()
    entry["overflow"] = b'value="OVERFLOW"' in content
    t = Table.read(io.BytesIO(content), format="votable", use_names_over_ids=True)
    entry["rows"] = len(t)
    _log(outdir, name, entry)
    if entry["overflow"]:
        raise RuntimeError(f"{name}: result truncated (OVERFLOW)")
    return t


def to_df(t):
    """astropy Table -> pandas with 64-bit integers as exact strings and masked values as None/NaN."""
    import numpy as np
    import pandas as pd
    df = pd.DataFrame()
    for c0 in t.colnames:
        col = t[c0]
        c = c0.strip('"')  # delimited identifiers (e.g. "primary") come back with their quotes
        mask = np.asarray(col.mask) if hasattr(col, "mask") else np.zeros(len(col), bool)
        if col.dtype.kind in "iu":
            df[c] = [None if m else str(int(v)) for v, m in zip(np.asarray(col.data), mask)]
        elif col.dtype.kind == "f":
            v = np.asarray(col.data, float).copy()
            v[mask] = np.nan
            df[c] = v
        elif col.dtype.kind == "b":
            df[c] = [None if m else bool(v) for v, m in zip(np.asarray(col.data), mask)]
        else:
            df[c] = [None if m else (v.decode() if isinstance(v, bytes) else str(v)) for v, m in zip(col.data, mask)]
    return df
