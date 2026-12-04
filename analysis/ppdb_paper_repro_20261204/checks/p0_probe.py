"""P0: probe live PPDB schema and server capabilities (read-only)."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import warnings; warnings.filterwarnings("ignore")
from ppdb_tap import query, to_df
out = Path(__file__).resolve().parents[1] / "ppdb" / "p0"
q = {
 "cols": "SELECT table_name, column_name, datatype FROM TAP_SCHEMA.columns WHERE schema_name='ppdb' AND table_name IN ('ppdb.DiaSource','ppdb.DiaObject','ppdb.DiaForcedSource') ",
 "tables": "SELECT table_name, description FROM TAP_SCHEMA.tables WHERE schema_name='ppdb'",
 "count_window": "SELECT COUNT(*) AS n FROM ppdb.DiaSource WHERE midpointMjdTai >= 61096.0 AND midpointMjdTai < 61235.0",
}
for k, a in q.items():
    try:
        t = query(k, a, out)
        df = to_df(t)
        print(k, len(df))
        if k == "cols":
            for tn, g in df.groupby("table_name"):
                print(tn, len(g), " ".join(c for c in g.column_name if not c[:2] in ("u_","g_","r_","i_","z_","y_") and "pixelFlags" not in c))
        else:
            print(df.to_string()[:3000])
    except Exception as e:
        print(k, "ERR", str(e)[:600])
