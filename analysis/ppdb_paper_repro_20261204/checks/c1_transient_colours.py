"""C1: Fig. 9c same-night transient colours, first from the delivered alerts (must give the paper's N = 2,236), then
from PPDB rows grouped by PPDB diaObjectId. Field (bulge/plane exclusion) and EDP2 match are inherited per object.
"""
import json
import numpy as np, pandas as pd
from common import HERE, load, load_fink, inherit, same_night_colours, in_locus, wilson, DUST

P, O = load()
R = {}
F = load_fink()
F = F[F.population == "DIA"].rename(columns={"source_id": "diaSourceId", "observation_mjd_tai": "midpointMjdTai",
                                              "psf_flux": "psfFlux", "psf_flux_err": "psfFluxErr"})
F = F[F.dia_object_id.notna()].copy(); F["dia_object_id"] = F.dia_object_id.astype("int64")
Ofield = O.set_index("dia_object_id")

# --- Fink side: find the variant that reproduces the paper -----------------------------------------------------
variants = {}
for name, cut in [("no_mag_cut", None), ("mag_lt_23", 23.0)]:
    best, used = same_night_colours(F, "dia_object_id", cut)
    best = best.join(Ofield[["field", "matched_1arcsec"]], on="dia_object_id")
    out = best[~best.field.isin(DUST)]
    variants[name] = {"all": len(best), "outside": len(out), "outside_matched": int(out.matched_1arcsec.sum()),
                      "outside_unmatched": int((~out.matched_1arcsec.astype(bool)).sum())}
    if name == "no_mag_cut":
        fink_best, fink_used = out, used
    if name == "mag_lt_23":
        fink_best23, fink_used23 = out, used
R["fink_variants"] = variants
paper = {"outside": 2236, "outside_matched": 2173, "outside_unmatched": 63}
chosen = [k for k, v in variants.items() if all(v[x] == paper[x] for x in paper)]
R["variant_matching_paper"] = chosen
assert chosen, "no variant reproduces N = 2,236; stop and resolve"
cut = None if chosen[0] == "no_mag_cut" else 23.0
if cut is not None:
    fink_best, fink_used = fink_best23, fink_used23

# --- PPDB side ------------------------------------------------------------------------------------------------
inh = inherit(P, O, ["field", "matched_1arcsec"])
rows = P[~P.diaObjectId_null]
pbest, pused = same_night_colours(rows, "diaObjectId", cut)
pbest = pbest.join(inh, on="diaObjectId")
R["ppdb_all_selected"] = len(pbest)
R["ppdb_inherit_status_of_selected"] = pbest.inherit.value_counts().astype(int).to_dict()
pout = pbest[(pbest.inherit == "pure") & ~pbest.field.isin(DUST)]
punk = pbest[pbest.inherit != "pure"]
R["ppdb_outside_pure"] = len(pout)
R["ppdb_not_pure_bracket"] = len(punk)
R["ppdb_outside_matched"] = int(pout.matched_1arcsec.astype(bool).sum())

# --- pair objects via the detections used on the selected night ---------------------------------------------------
fu = fink_used[["dia_object_id", "diaSourceId"]].merge(fink_best[["dia_object_id"]], on="dia_object_id")
pu = pused[["diaObjectId", "diaSourceId", "in_fink"]].merge(pout[["diaObjectId"]], on="diaObjectId")
link = fu.merge(pu, on="diaSourceId")
pairs = link.groupby(["dia_object_id", "diaObjectId"]).size().rename("shared").reset_index()
pairs = pairs.sort_values("shared", ascending=False).drop_duplicates("dia_object_id").drop_duplicates("diaObjectId")
nf = fu.groupby("dia_object_id").size().rename("n_fink_used")
npp = pu.groupby("diaObjectId").size().rename("n_ppdb_used")
pairs = pairs.join(nf, on="dia_object_id").join(npp, on="diaObjectId")
pairs["identical_inputs"] = (pairs.shared == pairs.n_fink_used) & (pairs.shared == pairs.n_ppdb_used)
pairs = pairs.merge(fink_best[["dia_object_id", "night", "gr", "ri"]], on="dia_object_id").merge(
    pout[["diaObjectId", "night", "gr", "ri"]], on="diaObjectId", suffixes=("_fink", "_ppdb"))
pairs["same_night"] = pairs.night_fink == pairs.night_ppdb
for c in ("gr", "ri"):
    pairs["d_" + c] = pairs[c + "_ppdb"] - pairs[c + "_fink"]
R["paired"] = {"pairs": len(pairs), "identical_inputs": int(pairs.identical_inputs.sum()),
               "same_night": int(pairs.same_night.sum()),
               "fink_only_objects": int(len(fink_best) - len(pairs)), "ppdb_only_objects": int(len(pout) - len(pairs))}
for c in ("gr", "ri"):
    d = pairs["d_" + c]
    R["paired"]["d_" + c] = {"median": float(d.median()), "mad": float((d - d.median()).abs().median()),
                             "max_abs": float(d.abs().max()), "n_abs_gt_0p05": int((d.abs() > 0.05).sum()),
                             "n_exact_zero": int((d == 0).sum())}
pairs.to_csv(HERE / "tables/t_c_fig9c_pairs.csv", index=False)

# why do PPDB-only objects enter? (inputs that were never delivered, or regrouping)
po_ids = set(pout.diaObjectId) - set(pairs.diaObjectId)
pu_new = pused[pused.diaObjectId.isin(po_ids)]
R["ppdb_only_objects_using_undelivered_rows"] = int(pu_new.groupby("diaObjectId").in_fink.apply(lambda s: (~s).any()).sum())
fo_ids = set(fink_best.dia_object_id) - set(pairs.dia_object_id)
R["fink_only_objects"] = len(fo_ids)

# --- the science statement: transient light is blue relative to the stellar locus ----------------------------
for name, b in [("fink", fink_best), ("ppdb", pout)]:
    inl = in_locus(b.gr, b.ri)
    p, lo, hi = wilson(inl.sum(), len(b))
    R["locus_" + name] = {"n": len(b), "median_gr": float(b.gr.median()), "median_ri": float(b.ri.median()),
                          "in_locus": int(inl.sum()), "frac_in_locus": p, "wilson": [lo, hi],
                          "frac_gr_lt_0p4": float((b.gr < 0.4).mean())}
bg = O[(O.matched_1arcsec.astype(bool)) & ~O.field.isin(DUST) & O.m_g.notna() & O.m_r.notna() & O.m_i.notna()]
R["background_edp2"] = {"n": len(bg), "median_gr": float((bg.m_g - bg.m_r).median()),
                        "median_ri": float((bg.m_r - bg.m_i).median())}
assert len(bg) == 1534231, len(bg)
fink_best.to_csv(HERE / "tables/t_c_fig9c_fink.csv", index=False)
pout.to_csv(HERE / "tables/t_c_fig9c_ppdb.csv", index=False)
(HERE / "checks/c1_results.json").write_text(json.dumps(R, indent=1, default=str))
print(json.dumps(R, indent=1, default=str))
