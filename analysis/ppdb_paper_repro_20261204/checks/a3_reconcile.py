"""A3/A4: reconcile the PPDB window snapshot with the delivered alerts by exact diaSourceId; explain PPDB-only rows.

Inputs: ppdb/a1_diasource_window.parquet (A1), arnor/a2_sources.parquet (A2).
Outputs: checks/a3_results.json, tables/*.csv, ppdb/a3_merged.parquet (PPDB rows + Fink columns for later stages).
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
from common import load_fink

HERE = Path(__file__).resolve().parents[1]
R = {}
P = pd.read_parquet(HERE / "ppdb/a1_diasource_window.parquet")
F = load_fink()
R["ppdb_rows"], R["fink_rows"] = len(P), len(F)
assert P.diaSourceId.is_unique and F.source_id.is_unique
F = F.rename(columns={"source_id": "diaSourceId"})
F["diaSourceId"] = F.diaSourceId.astype("int64")
# nullable Int64: a plain outer merge would turn 18-digit IDs into float64 and lose precision
M = P.merge(F, on="diaSourceId", how="outer", indicator=True, validate="one_to_one")
R["set_counts"] = M["_merge"].value_counts().rename(index={"left_only": "ppdb_only", "right_only": "fink_only"}).astype(int).to_dict()

# --- value identity on rows in both -------------------------------------------------------------------------
B = M[M["_merge"] == "both"]
pairs = [("band_x", "band_y"), ("midpointMjdTai", "observation_mjd_tai"), ("ra", "ra_deg"), ("dec", "dec_deg"),
         ("psfFlux", "psf_flux"), ("psfFluxErr", "psf_flux_err"), ("snr_x", "snr_y"), ("scienceFlux", "science_flux"),
         ("scienceFluxErr", "science_flux_err"), ("templateFlux", "template_flux"),
         ("templateFluxErr", "template_flux_err"), ("reliability_x", "reliability_y")]
ident = {}
for a, b in pairs:
    if a not in B: a, b = a.replace("_x", ""), b.replace("_y", "")
    x, y = B[a], B[b]
    if x.dtype == object or str(x.dtype).startswith("string"):
        ident[a] = {"n": len(x), "equal": int((x.astype(str) == y.astype(str)).sum())}
        continue
    x, y = x.astype(float).to_numpy(), y.astype(float).to_numpy()
    both_nan = np.isnan(x) & np.isnan(y)
    eq = (x == y) | both_nan
    d = np.abs(x - y)
    rel = d / np.maximum(np.abs(x), 1e-300)
    ident[a] = {"n": int(len(x)), "exactly_equal": int(eq.sum()), "nan_mismatch": int((np.isnan(x) ^ np.isnan(y)).sum()),
                "max_abs_diff": float(np.nanmax(d)) if (~eq).any() else 0.0,
                "max_rel_diff": float(np.nanmax(rel[~both_nan])) if (~eq).any() else 0.0}
R["value_identity"] = ident

# --- association and SSO split -----------------------------------------------------------------------------
pnull = B.diaObjectId_null.astype(bool)
R["sso_crosstab"] = pd.crosstab(B.population, pnull.map({True: "ppdb_null_object", False: "ppdb_object"})).to_dict()
dia = B[(B.population == "DIA") & ~pnull]
assert str(dia.dia_object_id.dtype) == "Int64" and str(dia.diaObjectId.dtype) == "int64"
R["dia_object_same"] = int((dia.diaObjectId == dia.dia_object_id).sum())
R["dia_object_different"] = int(len(dia) - R["dia_object_same"])
R["dia_alerts_in_both_with_ppdb_object"] = int(len(dia))

# --- PPDB-only rows ----------------------------------------------------------------------------------------
M["in_fink"] = M["_merge"] == "both"
Pm = M[M["_merge"] != "right_only"].copy()
Pm["delay_h"] = (Pm.timeProcessedMjdTai - Pm.midpointMjdTai) * 24
Pm["utc_date"] = pd.to_datetime((Pm.midpointMjdTai - 37 / 86400 - 40587) * 86400, unit="s").dt.strftime("%Y-%m-%d")
Pm["has_obj"] = ~Pm.diaObjectId_null.astype(bool)
vis = Pm.groupby("visit").agg(n=("diaSourceId", "size"), n_fink=("in_fink", "sum"), date=("utc_date", "first"),
                              band=("band_x", "first"))
vis["status"] = np.where(vis.n_fink == 0, "visit_absent", np.where(vis.n_fink == vis.n, "complete", "partial"))
R["visits"] = vis.groupby("status").agg(visits=("n", "size"), rows=("n", "sum"), fink=("n_fink", "sum")).astype(int).to_dict("index")
Pm = Pm.merge(vis[["status"]], left_on="visit", right_index=True)
po = Pm[~Pm.in_fink]
R["ppdb_only_by_visit_status"] = po.status.value_counts().astype(int).to_dict()
R["ppdb_only_by_has_object"] = po.has_obj.value_counts().astype(int).rename(index=str).to_dict()
q = [0.01, 0.5, 0.99]
R["delay_h_quantiles"] = {
    "delivered": Pm.loc[Pm.in_fink, "delay_h"].quantile(q).round(4).tolist(),
    "ppdb_only_partial_visit": po.loc[po.status == "partial", "delay_h"].quantile(q).round(4).tolist(),
    "ppdb_only_absent_visit": po.loc[po.status == "visit_absent", "delay_h"].quantile(q).round(4).tolist()}
R["max_delay_delivered_h"] = float(Pm.loc[Pm.in_fink, "delay_h"].max())
lim = R["max_delay_delivered_h"]
R["ppdb_only_later_than_any_delivered"] = int((po.delay_h > lim).sum())
R["ppdb_only_partial_late"] = int(((po.status == "partial") & (po.delay_h > lim)).sum())
R["snr_min"] = {"delivered": float(Pm.loc[Pm.in_fink, "snr_x"].abs().min()), "ppdb_only": float(po.snr_x.abs().min())}
R["reliability_median"] = {"delivered": float(Pm.loc[Pm.in_fink, "reliability_x"].median()),
                           "ppdb_only": float(po.reliability_x.median())}
R["edge_rows_within_37s"] = int(((Pm.midpointMjdTai - 61096).abs() * 86400 < 37).sum()
                                + ((Pm.midpointMjdTai - 61235).abs() * 86400 < 37).sum())
R["utc_dates_with_rows"] = {"ppdb": int(Pm.utc_date.nunique()), "fink": int(Pm.loc[Pm.in_fink, "utc_date"].nunique())}

# --- tables ------------------------------------------------------------------------------------------------
day = Pm.groupby("utc_date").agg(ppdb=("diaSourceId", "size"), both=("in_fink", "sum"),
                                 ppdb_with_object=("has_obj", "sum"), visits=("visit", "nunique"))
day["ppdb_only"] = day.ppdb - day.both
day["absent_visits"] = vis[vis.status == "visit_absent"].groupby("date").size().reindex(day.index).fillna(0).astype(int)
day["ppdb_only_in_absent_visits"] = po[po.status == "visit_absent"].groupby("utc_date").size().reindex(day.index).fillna(0).astype(int)
day.to_csv(HERE / "tables/t_a_by_utc_date.csv")
mon = day.copy(); mon["month"] = mon.index.str[:7]
t1 = mon.groupby("month")[["ppdb", "both", "ppdb_only"]].sum()
t1["dates_ppdb"] = mon.groupby("month").size()
t1.loc["total"] = t1.sum()
t1.to_csv(HERE / "tables/t_a_table1_by_month.csv")
band = Pm.groupby(["band_x", "has_obj"]).agg(ppdb=("diaSourceId", "size"), both=("in_fink", "sum")).reset_index()
band.to_csv(HERE / "tables/t_a_by_band.csv", index=False)
vis.to_csv(HERE / "tables/t_a_by_visit.csv")
R["table1"] = t1.astype(int).to_dict("index")
(HERE / "checks/a3_results.json").write_text(json.dumps(R, indent=1, default=str))
keep = ["diaSourceId", "diaObjectId", "diaObjectId_null", "visit", "detector", "band_x", "midpointMjdTai", "ra", "dec",
        "psfFlux", "psfFluxErr", "snr_x", "templateFlux", "templateFluxErr", "reliability_x", "timeProcessedMjdTai",
        "in_fink", "dia_object_id", "population", "status", "delay_h"]
Pm[keep].rename(columns={"band_x": "band", "snr_x": "snr", "reliability_x": "reliability",
                         "dia_object_id": "fink_dia_object_id", "population": "fink_population",
                         "status": "visit_status"}).to_parquet(HERE / "ppdb/a3_merged.parquet")
print(json.dumps({k: R[k] for k in ["set_counts", "sso_crosstab", "dia_object_different", "visits",
                                     "ppdb_only_by_visit_status", "delay_h_quantiles", "max_delay_delivered_h",
                                     "ppdb_only_later_than_any_delivered", "utc_dates_with_rows", "edge_rows_within_37s"]},
                 indent=1, default=str))
