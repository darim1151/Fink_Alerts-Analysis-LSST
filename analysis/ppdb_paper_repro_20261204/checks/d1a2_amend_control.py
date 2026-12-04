"""D1a2: amendment frozen BEFORE any flux query. Only 17 of the 300 sampled supernova-cloud objects were testable
(>= 2 forced-photometry nights within 1-30 d of the peak), so the control is extended to all 850 cloud objects.
Same selection, metric and thresholds; testability again from timestamps only. The original 300-object
sample stays the primary pre-registered control and is reported alongside.
"""
import datetime as dt, hashlib, json, sys, warnings
import numpy as np, pandas as pd
from common import HERE, load, inherit
sys.path.insert(0, str(HERE))
warnings.filterwarnings("ignore")
from ppdb_tap import query

assert not (HERE / "ppdb/d1/forced_flux.parquet").exists(), "fluxes already fetched; amendment not allowed"
P, O = load()
O["gi"] = O.m_g - O.m_i
inh = inherit(P, O, ["morph", "gi"])
r = P[~P.diaObjectId_null & (P.band == "i")].copy()
t, te = r.templateFlux.astype(float), r.templateFluxErr.astype(float)
r = r[np.isfinite(t) & np.isfinite(te) & (t > 0) & (te > 0) & (t / te >= 5)].copy()
r["R"] = 1 + r.psfFlux / r.templateFlux
r = r.join(inh, on="diaObjectId")
r = r[(r.inherit == "pure") & (r.morph == 1) & (r.gi > 0) & (r.gi < 1.5)]
pk = r.sort_values("R", ascending=False).drop_duplicates("diaObjectId")
pk = pk[pk.R >= 10]
G = pd.read_csv(HERE / "tables/t_d_groups.csv")
assert len(pk) == 850 and G[G.group == "sn_cloud"].diaObjectId.isin(pk.diaObjectId).all()
ext = pk[~pk.diaObjectId.isin(G.diaObjectId)].assign(group="sn_cloud_ext")
ext = ext[["diaObjectId", "group", "diaSourceId", "band", "midpointMjdTai", "R", "gi"]].copy()
ext["peak_night"] = np.floor(ext.midpointMjdTai - 0.5).astype(int)
ids = ext.diaObjectId.astype("int64").tolist()
parts = []
for k in range(0, len(ids), 60):
    t = query(f"forced_times_ext_{k:04d}", "SELECT diaForcedSourceId, diaObjectId, midpointMjdTai, band FROM "
              f"ppdb.DiaForcedSource WHERE diaObjectId IN ({','.join(map(str, ids[k:k + 60]))})", HERE / "ppdb/d1")
    parts.append(t.to_pandas())
FT = pd.concat(parts, ignore_index=True)
FT["night"] = np.floor(FT.midpointMjdTai - 0.5).astype(int)
FT.to_parquet(HERE / "ppdb/d1/forced_times_ext.parquet")
cov = ext[["diaObjectId", "peak_night"]].merge(FT[["diaObjectId", "night"]].drop_duplicates(), on="diaObjectId")
cov["dn"] = (cov.night - cov.peak_night).abs()
n_n = cov[(cov.dn >= 1) & (cov.dn <= 30)].groupby("diaObjectId").night.nunique()
ext["coverage_nights"] = ext.diaObjectId.map(n_n).fillna(0).astype(int)
ext["has_any_forced"] = ext.diaObjectId.isin(FT.diaObjectId)
ext["testable"] = ext.coverage_nights >= 2
GA = pd.concat([G, ext], ignore_index=True)
GA.to_csv(HERE / "tables/t_d_groups_amended.csv", index=False)
amend = {"frozen_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
         "reason": "17/300 sampled control objects testable; extend control to all 850 supernova-cloud objects",
         "P2_amended": "sn_cloud + sn_cloud_ext (all 850): median persistence > 0.5",
         "P3_amended": "flare_R10 vs all 850 cloud objects: one-sided Mann-Whitney p < 0.01 (flare lower)",
         "unchanged": "metric, testability rule, thresholds, flare groups",
         "original_predictions_sha256": json.loads((HERE / "checks/d1a_results.json").read_text())["predictions_sha256"],
         "ext_objects": len(ext), "ext_testable": int(ext.testable.sum()),
         "groups_ext": ext[["diaObjectId", "peak_night", "coverage_nights", "testable"]].astype(str).values.tolist()}
blob = json.dumps(amend, indent=1).encode()
(HERE / "checks/d_predictions_amendment.json").write_bytes(blob)
print(len(ext), int(ext.testable.sum()), int(ext.has_any_forced.sum()), hashlib.sha256(blob).hexdigest())
