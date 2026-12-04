"""D1a: rebuild Fig. 12 from PPDB rows, select the flare candidates and the supernova-cloud control, fetch forced
photometry TIMESTAMPS only (no fluxes), decide testability, and freeze the predictions before any flux is read.

Fig. 12 rule (paper captions of Figs. 10-12): EDP2 counterpart within 1", unflagged r_extendedness (0 = unresolved),
usable g and i cModel (S/N >= 5); template S/N >= 5; R = 1 + psfFlux/templateFlux; (g - i)_EDP2 > 2; u band.
Control (Fig. 10 blue cloud): resolved, 0 < (g - i)_EDP2 < 1.5, i band, R_i >= 10.
"""
import datetime as dt, hashlib, json, sys, warnings
import numpy as np, pandas as pd
from common import HERE, load, load_fink, inherit
sys.path.insert(0, str(HERE))
warnings.filterwarnings("ignore")
from ppdb_tap import query

P, O = load()
R = {}
O["gi"] = O.m_g - O.m_i


def rvals(rows, band):
    r = rows[(rows.band == band)].copy()
    t, te = r.templateFlux.astype(float), r.templateFluxErr.astype(float)
    r = r[np.isfinite(t) & np.isfinite(te) & (t > 0) & (te > 0) & (t / te >= 5)].copy()
    r["R"] = 1 + r.psfFlux.astype(float) / r.templateFlux.astype(float)
    return r


# --- Fink-side check of the paper numbers (12,809 u alerts; 169 alerts / 53 objects; 26 / 8) -----------------
F = load_fink()
F = F[F.population == "DIA"].rename(columns={"psf_flux": "psfFlux", "template_flux": "templateFlux",
                                              "template_flux_err": "templateFluxErr", "source_id": "diaSourceId"})
F = F[F.dia_object_id.notna()].copy(); F["dia_object_id"] = F.dia_object_id.astype("int64")
fu = rvals(F, "u").merge(O[["dia_object_id", "morph", "gi"]], on="dia_object_id")
fu = fu[(fu.morph == 0) & fu.gi.notna()]
red = fu[fu.gi > 2]
R["fink_check"] = {"u_unresolved": len(fu), "u_unresolved_Rpos": int((fu.R > 0).sum()),
                   "red_alerts": len(red), "red_objects": int(red.dia_object_id.nunique()),
                   "red_R10_alerts": int((red.R >= 10).sum()), "red_R10_objects": int(red[red.R >= 10].dia_object_id.nunique())}
print(R["fink_check"])

# --- PPDB rebuild of Fig. 12 ------------------------------------------------------------------------------------
inh = inherit(P, O, ["morph", "gi"])
rows = P[~P.diaObjectId_null]
res = {}
for b in "ug":
    r = rvals(rows, b).join(inh, on="diaObjectId")
    r = r[(r.inherit == "pure") & (r.morph == 0) & r.gi.notna()]
    rr = r[r.gi > 2]
    res[b] = rr
    R[f"ppdb_{b}"] = {"unresolved": len(r), "red_alerts": len(rr), "red_objects": int(rr.diaObjectId.nunique()),
                      "red_ppdb_only_rows": int((~rr.in_fink).sum()), "R10_alerts": int((rr.R >= 10).sum()),
                      "R10_objects": int(rr[rr.R >= 10].diaObjectId.nunique()), "max_R": float(rr.R.max())}
pd.concat([res["u"], res["g"]])[["diaSourceId", "diaObjectId", "band", "midpointMjdTai", "psfFlux", "psfFluxErr",
                                  "templateFlux", "templateFluxErr", "R", "gi", "in_fink"]].to_csv(
    HERE / "tables/t_d_fig12_points.csv", index=False)

# --- groups ---------------------------------------------------------------------------------------------------
u = res["u"]
peak_u = u.sort_values("R", ascending=False).drop_duplicates("diaObjectId")
flare = peak_u[peak_u.R >= 10].assign(group="flare_R10")
flare_wide = peak_u[peak_u.R < 10].assign(group="red_u_other")
ri = rvals(rows, "i").join(inh, on="diaObjectId")
ri = ri[(ri.inherit == "pure") & (ri.morph == 1) & (ri.gi > 0) & (ri.gi < 1.5)]
peak_i = ri.sort_values("R", ascending=False).drop_duplicates("diaObjectId")
sn_all = peak_i[peak_i.R >= 10]
R["sn_cloud_objects"] = len(sn_all)
sn = sn_all.sample(n=min(300, len(sn_all)), random_state=20261204).assign(group="sn_cloud")
G = pd.concat([flare, flare_wide, sn])[["diaObjectId", "group", "diaSourceId", "band", "midpointMjdTai", "R", "gi"]]
G["peak_night"] = np.floor(G.midpointMjdTai - 0.5).astype(int)
R["groups"] = G.group.value_counts().astype(int).to_dict()

# --- forced-photometry timestamps only ------------------------------------------------------------------------
ids = G.diaObjectId.astype("int64").unique().tolist()
out = HERE / "ppdb/d1"
parts = []
for k in range(0, len(ids), 60):
    chunk = ",".join(str(i) for i in ids[k:k + 60])
    t = query(f"forced_times_{k:04d}", f"SELECT diaForcedSourceId, diaObjectId, midpointMjdTai, band FROM "
              f"ppdb.DiaForcedSource WHERE diaObjectId IN ({chunk})", out)
    parts.append(t.to_pandas())
FT = pd.concat(parts, ignore_index=True)
FT["night"] = np.floor(FT.midpointMjdTai - 0.5).astype(int)
FT.to_parquet(out / "forced_times.parquet")
cov = G[["diaObjectId", "peak_night"]].merge(FT[["diaObjectId", "night"]].drop_duplicates(), on="diaObjectId", how="left")
cov["dn"] = (cov.night - cov.peak_night).abs()
n_n = cov[(cov.dn >= 1) & (cov.dn <= 30)].groupby("diaObjectId").night.nunique()
G["coverage_nights"] = G.diaObjectId.map(n_n).fillna(0).astype(int)
G["has_any_forced"] = G.diaObjectId.isin(FT.diaObjectId)
G["testable"] = G.coverage_nights >= 2
R["testable"] = G.groupby("group").agg(n=("testable", "size"), testable=("testable", "sum"),
                                       any_forced=("has_any_forced", "sum")).astype(int).to_dict("index")
G.to_csv(HERE / "tables/t_d_groups.csv", index=False)

pred = {
    "frozen_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    "metric": "persistence = share of nights with 1 <= |night - peak_night| <= 30 (night = floor(MJD_TAI - 0.5)) "
              "that have PPDB forced photometry, on which the inverse-variance nightly mean forced psfFlux in at "
              "least one band is >= +3 sigma. Forced photometry only; detections are not used (they are flux-selected).",
    "testable": "at least 2 such nights with forced photometry (decided from timestamps only)",
    "P1": "flare_R10: median persistence < 0.2",
    "P2": "sn_cloud: median persistence > 0.5",
    "P3": "flare_R10 vs sn_cloud persistence distributions differ, one-sided Mann-Whitney p < 0.01 (flare lower)",
    "P4 (secondary)": "red_u_other behaves like flare_R10 (median < 0.2)",
    "groups": G[["diaObjectId", "group", "peak_night", "coverage_nights", "testable"]].astype(str).values.tolist(),
}
blob = json.dumps(pred, indent=1).encode()
(HERE / "checks/d_predictions_frozen.json").write_bytes(blob)
R["predictions_sha256"] = hashlib.sha256(blob).hexdigest()
(HERE / "checks/d1a_results.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps(R, indent=1, default=str))
