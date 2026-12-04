"""D1b: after the predictions are frozen, fetch forced-photometry fluxes and full detection histories, then score.

Refuses to run if checks/d_predictions_frozen.json is missing or its hash differs from d1a_results.json.
"""
import hashlib, json, sys, warnings
import numpy as np, pandas as pd
from scipy.stats import mannwhitneyu
from common import HERE, wilson
sys.path.insert(0, str(HERE))
warnings.filterwarnings("ignore")
from ppdb_tap import query

blob = (HERE / "checks/d_predictions_frozen.json").read_bytes()
a = json.loads((HERE / "checks/d1a_results.json").read_text())
assert hashlib.sha256(blob).hexdigest() == a["predictions_sha256"], "predictions changed after freezing"
G = pd.read_csv(HERE / "tables/t_d_groups_amended.csv")
amend = (HERE / "checks/d_predictions_amendment.json").read_bytes()
out = HERE / "ppdb/d1"
R = {"predictions_sha256": a["predictions_sha256"], "amendment_sha256": hashlib.sha256(amend).hexdigest()}


def fetch(prefix, table, cols, ids):
    parts = []
    for k in range(0, len(ids), 60):
        chunk = ",".join(str(i) for i in ids[k:k + 60])
        t = query(f"{prefix}_{k:04d}", f"SELECT {cols} FROM ppdb.{table} WHERE diaObjectId IN ({chunk})", out)
        parts.append(t.to_pandas())
    return pd.concat(parts, ignore_index=True)


ids = G.diaObjectId.astype("int64").unique().tolist()
FS = fetch("forced_flux", "DiaForcedSource", "diaForcedSourceId, diaObjectId, visit, detector, midpointMjdTai, band, "
           "psfFlux, psfFluxErr, scienceFlux, scienceFluxErr", ids)
FS.to_parquet(out / "forced_flux.parquet")
fl_ids = G[G.group != "sn_cloud"].diaObjectId.astype("int64").unique().tolist()
DS = fetch("det_hist", "DiaSource", "diaSourceId, diaObjectId, visit, midpointMjdTai, band, psfFlux, psfFluxErr, "
           "snr, templateFlux, templateFluxErr, reliability", fl_ids)
DS.to_parquet(out / "flare_detections_full_history.parquet")

FS["night"] = np.floor(FS.midpointMjdTai - 0.5).astype(int)
ok = np.isfinite(FS.psfFlux) & np.isfinite(FS.psfFluxErr) & (FS.psfFluxErr > 0)
FS = FS[ok].copy()
FS["w"] = 1 / FS.psfFluxErr ** 2
FS["wf"] = FS.w * FS.psfFlux
nb = FS.groupby(["diaObjectId", "night", "band"]).agg(sw=("w", "sum"), wf=("wf", "sum"), n=("w", "size")).reset_index()
nb["snr"] = (nb.wf / nb.sw) * np.sqrt(nb.sw)
nn = nb.groupby(["diaObjectId", "night"]).snr.max().rename("max_band_snr").reset_index()
X = G[["diaObjectId", "group", "peak_night", "testable"]].merge(nn, on="diaObjectId", how="left")
X["dn"] = (X.night - X.peak_night).abs()
X = X[(X.dn >= 1) & (X.dn <= 30)]
X["present"] = X.max_band_snr >= 3
per = X.groupby("diaObjectId").agg(nights=("night", "nunique"), present=("present", "sum")).reset_index()
per["persistence"] = per.present / per.nights
G = G.merge(per, on="diaObjectId", how="left")
G["nights"] = G.nights.fillna(0).astype(int)
# Testability stays as frozen (timestamps); objects whose usable (finite-flux) nights drop below 2 are reported.
R["frozen_testable_but_lt2_usable_nights"] = int((G.testable & (G.nights < 2)).sum())
R["untestable_but_ge2_usable_nights"] = int((~G.testable & (G.nights >= 2)).sum())
T = G[G.testable & G.persistence.notna()]
res = {}
for g, s in T.groupby("group"):
    res[g] = {"testable": len(s), "median_persistence": float(s.persistence.median()),
              "q25": float(s.persistence.quantile(.25)), "q75": float(s.persistence.quantile(.75)),
              "objects_persistence_0": int((s.persistence == 0).sum()), "objects_ge_0p5": int((s.persistence >= .5).sum())}
R["by_group"] = res
f, sn = T[T.group == "flare_R10"].persistence, T[T.group == "sn_cloud"].persistence
R["P1_flare_median_lt_0p2"] = bool(len(f) and f.median() < 0.2) if len(f) else "untestable"
R["P2_sn_median_gt_0p5"] = bool(sn.median() > 0.5) if len(sn) else "untestable"
if len(f) and len(sn):
    p = mannwhitneyu(f, sn, alternative="less").pvalue
    R["P3_mannwhitney_p"] = float(p)
    R["P3_pass"] = bool(p < 0.01)
else:
    R["P3_pass"] = "untestable"
sa = T[T.group.isin(["sn_cloud", "sn_cloud_ext"])].persistence
R["amended_sn_all_testable"] = len(sa)
R["P2_amended_sn_all_median_gt_0p5"] = bool(sa.median() > 0.5) if len(sa) else "untestable"
R["sn_all_median_persistence"] = float(sa.median()) if len(sa) else None
if len(f) and len(sa):
    R["P3_amended_mannwhitney_p"] = float(mannwhitneyu(f, sa, alternative="less").pvalue)
    R["P3_amended_pass"] = R["P3_amended_mannwhitney_p"] < 0.01
w = T[T.group == "red_u_other"].persistence
R["P4_red_u_other_median_lt_0p2"] = bool(w.median() < 0.2) if len(w) else "untestable"
G.to_csv(HERE / "tables/t_d_scores.csv", index=False)
X.to_csv(HERE / "tables/t_d_nights_scored.csv", index=False)
(HERE / "checks/d1b_results.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps(R, indent=1, default=str))
