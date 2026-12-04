"""P0c: per-visit/band aggregate in the window (read-only)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import warnings; warnings.filterwarnings("ignore")
from ppdb_tap import query, to_df
out = Path(__file__).resolve().parents[1] / "ppdb" / "p0"
W = "midpointMjdTai >= 61096.0 AND midpointMjdTai < 61235.0"
a = f"""SELECT visit, band, COUNT(*) AS n, COUNT(diaObjectId) AS n_obj, MIN(midpointMjdTai) AS t, MAX(timeProcessedMjdTai) AS tp_max,
 MIN(timeProcessedMjdTai) AS tp_min, COUNT(timeWithdrawnMjdTai) AS n_withdrawn, MIN(reliability) AS rmin
 FROM ppdb.DiaSource WHERE {W} GROUP BY visit, band"""
import time; t0=time.time()
d = to_df(query("visit_band_counts", a, out, mode="async"))
print(len(d), time.time()-t0); print(d.n.astype(int).sum(), d.n_obj.astype(int).sum(), d.n_withdrawn.astype(int).sum())
print(d.head().to_string()); print(d.rmin.describe())
