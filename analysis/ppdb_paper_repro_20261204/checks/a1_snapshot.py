"""A1: snapshot of ppdb.DiaSource in the paper window, one query per UTC day with data (read-only).

Each day's row count must equal the server-side per-visit COUNT from p0c (ppdb/p0/visit_band_counts.xml).
Saved: ppdb/a1/<day>.xml (byte for byte, hashed in queries.json) and a combined parquet ppdb/a1_diasource_window.parquet.
"""
import io, sys, json, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from ppdb_tap import query
from astropy.table import Table

COLS = ("diaSourceId, diaObjectId, visit, detector, band, midpointMjdTai, ra, dec, psfFlux, psfFluxErr, snr, "
        "scienceFlux, scienceFluxErr, templateFlux, templateFluxErr, reliability, timeProcessedMjdTai")
vb = Table.read(HERE / "ppdb/p0/visit_band_counts.xml", format="votable", use_names_over_ids=True).to_pandas()
vb["day"] = np.floor(vb.t).astype(int)
expect = vb.groupby("day").n.sum()
out = HERE / "ppdb/a1"
frames = []
for day, n_exp in expect.items():
    f = out / f"d{day}.parquet"
    if f.exists():
        frames.append(pd.read_parquet(f)); continue
    adql = f"SELECT {COLS} FROM ppdb.DiaSource WHERE midpointMjdTai >= {day}.0 AND midpointMjdTai < {day + 1}.0"
    t = query(f"d{day}", adql, out, mode="async")
    df = pd.DataFrame({c: (t[c].filled(-1) if hasattr(t[c], 'filled') and t[c].dtype.kind in 'iu' else
                          (t[c].filled(np.nan) if hasattr(t[c], 'filled') and t[c].dtype.kind == 'f' else t[c]))
                       for c in t.colnames})
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].map(lambda v: v.decode() if isinstance(v, bytes) else v)
    df["diaObjectId_null"] = np.asarray(t["diaObjectId"].mask) if hasattr(t["diaObjectId"], "mask") else False
    assert len(df) == n_exp, (day, len(df), n_exp)
    assert df.diaSourceId.is_unique
    df.to_parquet(f)
    print(day, len(df), flush=True)
    frames.append(df)
all_ = pd.concat(frames, ignore_index=True)
assert len(all_) == int(expect.sum()) == 7374232, len(all_)
assert all_.diaSourceId.is_unique
all_.to_parquet(HERE / "ppdb/a1_diasource_window.parquet")
print("total", len(all_), "null obj", int(all_.diaObjectId_null.sum()))
