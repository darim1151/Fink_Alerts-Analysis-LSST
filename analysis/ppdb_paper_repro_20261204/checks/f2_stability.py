"""F2: re-run the server-side per-visit/band COUNT at the end and compare with the p0c snapshot (read-only)."""
import json, sys, warnings
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE)); warnings.filterwarnings("ignore")
from ppdb_tap import query
from astropy.table import Table
W = "midpointMjdTai >= 61096.0 AND midpointMjdTai < 61235.0"
a = f"SELECT visit, band, COUNT(*) AS n, COUNT(diaObjectId) AS n_obj FROM ppdb.DiaSource WHERE {W} GROUP BY visit, band"
new = query("visit_band_counts_end", a, HERE / "ppdb/f2", mode="async").to_pandas()
old = Table.read(HERE / "ppdb/p0/visit_band_counts.xml", format="votable", use_names_over_ids=True).to_pandas()
m = old.merge(new, on=["visit", "band"], how="outer", suffixes=("_start", "_end"), indicator=True)
diff = m[(m._merge != "both") | (m.n_start != m.n_end) | (m.n_obj_start != m.n_obj_end)]
R = {"groups_start": len(old), "groups_end": len(new), "rows_start": int(old.n.sum()), "rows_end": int(new.n.sum()),
     "with_object_start": int(old.n_obj.sum()), "with_object_end": int(new.n_obj.sum()), "changed_groups": len(diff)}
(HERE / "checks/f2_stability.json").write_text(json.dumps(R, indent=1))
print(R)
