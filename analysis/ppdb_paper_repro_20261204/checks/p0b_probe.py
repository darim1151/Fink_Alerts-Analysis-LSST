"""P0b: live column list and server-side GROUP BY capability (read-only)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import warnings; warnings.filterwarnings("ignore")
from ppdb_tap import query, to_df
out = Path(__file__).resolve().parents[1] / "ppdb" / "p0"
t = to_df(query("cols", "SELECT table_name, column_name, datatype FROM TAP_SCHEMA.columns WHERE table_name IN ('ppdb.DiaSource','ppdb.DiaObject','ppdb.DiaForcedSource')", out))
for tn, g in t.groupby("table_name"):
    print(tn, len(g), " ".join(c for c in g.column_name if c[:2] not in ("u_","g_","r_","i_","z_","y_") and "pixelFlags" not in c and not c.startswith(("trail","dipole","shape","ixx","iyy","ixy","ap"))))
W = "midpointMjdTai >= 61096.0 AND midpointMjdTai < 61235.0"
for name, a in {
 "grp_day_band": f"SELECT FLOOR(midpointMjdTai) AS d, band, COUNT(*) AS n FROM ppdb.DiaSource WHERE {W} GROUP BY FLOOR(midpointMjdTai), band",
 "null_obj": f"SELECT COUNT(*) AS n_all, COUNT(diaObjectId) AS n_obj FROM ppdb.DiaSource WHERE {W}",
}.items():
    try:
        d = to_df(query(name, a, out)); print(name, len(d)); print(d.head(12).to_string())
    except Exception as e:
        print(name, "ERR", str(e)[:500])
