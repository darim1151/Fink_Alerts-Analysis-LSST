"""B1: Figs. 2b and 6a (alerts per DIAObject; unmatched fraction) in three steps, plus Figs. 2a, 2c and the S/N floor.

Step 1 (paper): delivered DIA alerts grouped by Fink DIAObject, Fink EDP2 match.
Step 2: the same delivered DIA alerts grouped by current PPDB diaObjectId.
Step 3: every PPDB in-window row with a diaObjectId, grouped by PPDB diaObjectId.
EDP2 status of a PPDB object is inherited from the Fink objects of its delivered detections (common.inherit);
unknown or mixed status is bracketed (counted as matched / as unmatched).
"""
import json
import numpy as np, pandas as pd
from common import HERE, load, inherit, wilson, ZP

P, O = load()
R = {}
dia_fink = P[P.in_fink & (P.fink_population == "DIA")]
F = pd.read_parquet(HERE / "arnor/a2_sources.parquet", columns=["source_id", "dia_object_id", "population", "band",
                                                                 "psf_flux", "psf_flux_err", "snr"])
Fd = F[F.population == "DIA"]
R["fink_dia_alerts"], R["fink_objects"] = len(Fd), int(Fd.dia_object_id.nunique())
assert R["fink_dia_alerts"] == 6311364 and R["fink_objects"] == 3487175

# step counts per object ---------------------------------------------------------------------------------------
n1 = Fd.groupby("dia_object_id").size().rename("n").reset_index()
n1["dia_object_id"] = n1.dia_object_id.astype("int64")
n1 = n1.merge(O[["dia_object_id", "matched_1arcsec"]], on="dia_object_id", validate="one_to_one")
n1["unmatched_lo"] = n1["unmatched_hi"] = ~n1.matched_1arcsec.astype(bool)
n1["status"] = "pure"
R["paper_check"] = {"unmatched": int(n1.unmatched_lo.sum()), "ge20": int((n1.n >= 20).sum()), "gt60": int((n1.n > 60).sum())}
assert R["paper_check"] == {"unmatched": 722024, "ge20": 8371, "gt60": 3348}, R["paper_check"]

R["delivered_dia_without_ppdb_object"] = int(dia_fink.diaObjectId_null.sum())
inh = inherit(P, O, ["matched_1arcsec"])


def step(rows):
    n = rows.groupby("diaObjectId").size().rename("n").reset_index()
    n = n.merge(inh[["matched_1arcsec", "inherit"]], left_on="diaObjectId", right_index=True, how="left")
    pure = n.inherit == "pure"
    um = pure & ~n.matched_1arcsec.astype("boolean").fillna(True).astype(bool)
    n["unmatched_lo"] = um
    n["unmatched_hi"] = um | ~pure
    n["status"] = n.inherit
    return n


n2 = step(dia_fink[~dia_fink.diaObjectId_null])
n3 = step(P[~P.diaObjectId_null])
steps = {"1_fink": n1, "2_ppdb_assoc_delivered": n2, "3_ppdb_all_rows": n3}
bins = list(range(1, 10)) + [10]
tab = []
for k, n in steps.items():
    R[k] = {"objects": len(n), "rows": int(n.n.sum()), "ge20": int((n.n >= 20).sum()), "gt60": int((n.n > 60).sum()),
            "status": n.status.value_counts().astype(int).to_dict(),
            "unmatched_lo": int(n.unmatched_lo.sum()), "unmatched_hi": int(n.unmatched_hi.sum())}
    nb = np.minimum(n.n, 10)
    for b in bins:
        s = n[nb == b]
        pure = s[s.status == "pure"]
        p, lo, hi = wilson(pure.unmatched_lo.sum(), len(pure))
        tab.append({"step": k, "alerts_bin": f"{b}+" if b == 10 else str(b), "objects": len(s),
                    "pure": len(pure), "unmatched_pure": int(pure.unmatched_lo.sum()),
                    "frac_pure": p, "wilson_lo": lo, "wilson_hi": hi,
                    "frac_bracket_lo": s.unmatched_lo.sum() / len(s), "frac_bracket_hi": s.unmatched_hi.sum() / len(s)})
    hist = np.bincount(np.minimum(n.n, 61), minlength=62)
    histu = np.bincount(np.minimum(n.n[n.unmatched_lo], 61), minlength=62)
    pd.DataFrame({"alerts": range(62), "objects": hist, "unmatched_pure": histu}).to_csv(
        HERE / f"tables/t_b_hist_{k}.csv", index=False)
T = pd.DataFrame(tab)
T.to_csv(HERE / "tables/t_b_fig6a_unmatched_by_alerts.csv", index=False)

# Fig. 2a per band, Fig. 2c magnitudes of positive difference flux, S/N floor ---------------------------------
R["fig2a_band"] = {
    "fink_dia": Fd.band.value_counts().sort_index().astype(int).to_dict(),
    "fink_sso": F[F.population == "SSO"].band.value_counts().sort_index().astype(int).to_dict(),
    "ppdb_with_object": P[~P.diaObjectId_null].band.value_counts().sort_index().astype(int).to_dict(),
    "ppdb_null_object": P[P.diaObjectId_null].band.value_counts().sort_index().astype(int).to_dict()}
fpos = Fd[Fd.psf_flux > 0]
ppos = P[~P.diaObjectId_null & (P.psfFlux > 0)]
R["fig2c_positive"] = {"fink": len(fpos), "ppdb": len(ppos), "ppdb_only": int((~ppos.in_fink).sum())}
edges = np.arange(12, 27.01, 0.2)
rows = []
for b in "ugrizy":
    hf = np.histogram(ZP - 2.5 * np.log10(fpos.psf_flux[fpos.band == b].astype(float)), edges)[0]
    hp = np.histogram(ZP - 2.5 * np.log10(ppos.psfFlux[ppos.band == b].astype(float)), edges)[0]
    for i in range(len(hf)):
        rows.append({"band": b, "mag_lo": round(edges[i], 2), "fink": hf[i], "ppdb": hp[i]})
pd.DataFrame(rows).to_csv(HERE / "tables/t_b_fig2c_mag_hist.csv", index=False)
po = P[~P.in_fink]
R["snr_floor"] = {"delivered_min_abs": float(P.loc[P.in_fink, "snr"].abs().min()),
                  "ppdb_only_min_abs": float(po.snr.abs().min()),
                  "ppdb_only_below5": int((po.snr.abs() < 5).sum()),
                  "ppdb_only_negative_flux_share": float((po.psfFlux < 0).mean()),
                  "delivered_negative_flux_share": float((P.loc[P.in_fink, "psfFlux"] < 0).mean())}
(HERE / "checks/b1_results.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps(R, indent=1, default=str))
print(T.round(4).to_string())
