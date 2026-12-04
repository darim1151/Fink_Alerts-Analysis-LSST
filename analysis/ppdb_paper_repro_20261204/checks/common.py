"""Shared helpers for stages B-D. Pure functions over the saved parquet files; no network."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
ZP = 31.4  # nJy -> AB
DUST = ("Galactic bulge", "Galactic plane")


def load_fink(columns=None):
    """Fink extract with dia_object_id as exact nullable Int64. SSO rows have a null dia_object_id, so a plain
    read_parquet converts the column to float64 and corrupts 18-digit IDs."""
    F = pd.read_parquet(HERE / "arnor/a2_sources.parquet", columns=columns)
    if columns is None or "dia_object_id" in columns:
        F["dia_object_id"] = pd.read_parquet(HERE / "arnor/a2_sources.parquet", columns=["dia_object_id"],
                                             dtype_backend="numpy_nullable")["dia_object_id"].astype("Int64")
    return F


def load():
    """PPDB window rows (with Fink columns where delivered) and the Fink per-object EDP2 table."""
    P = pd.read_parquet(HERE / "ppdb/a3_merged.parquet")
    assert str(P.fink_dia_object_id.dtype) == "Int64", P.fink_dia_object_id.dtype
    O = pd.read_parquet(HERE / "arnor/a2_objects.parquet")
    O["dia_object_id"] = O.dia_object_id.astype("int64")
    return P, O


def inherit(P, O, cols):
    """Per PPDB diaObjectId, inherit Fink object attributes through its delivered DIA detections.

    Returns a frame indexed by PPDB diaObjectId with, for each col, the value when every contributing Fink object
    agrees, plus 'inherit' in {'pure', 'mixed', 'unknown'} and 'n_fink_objects'.
    """
    rows = P[~P.diaObjectId_null]
    d = rows[rows.in_fink & (rows.fink_population == "DIA")][["diaObjectId", "fink_dia_object_id"]].drop_duplicates()
    d = d.assign(fink_dia_object_id=d.fink_dia_object_id.astype("int64")).merge(
        O[["dia_object_id", *cols]], left_on="fink_dia_object_id", right_on="dia_object_id", how="left")
    g = d.groupby("diaObjectId")
    out = pd.DataFrame({"n_fink_objects": g.fink_dia_object_id.nunique()})
    agree = pd.Series(True, index=out.index)
    for c in cols:
        nun = g[c].nunique(dropna=False)
        agree &= nun == 1
        out[c] = g[c].first()
    out["inherit"] = np.where(agree, "pure", "mixed")
    for c in cols:
        out.loc[out.inherit == "mixed", c] = np.nan if out[c].dtype.kind == "f" else None
    allobj = pd.Index(rows.diaObjectId.unique(), name="diaObjectId")
    out = out.reindex(allobj)
    out["inherit"] = out.inherit.fillna("unknown")
    out["n_fink_objects"] = out.n_fink_objects.fillna(0).astype(int)
    return out


def wilson(k, n, z=1.96):
    k, n = np.asarray(k, float), np.asarray(n, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        p = k / n
        den = 1 + z * z / n
        c = (p + z * z / (2 * n)) / den
        h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, c - h, c + h


def same_night_colours(rows, obj_col, mag_cut=None):
    """Paper Fig. 9c rule (scripts/paper_revision_phase2/count_colours.py): night = floor(MJD_TAI - 0.5); g, r, i
    with psfFlux > 0 and S/N >= 5 (optionally m < mag_cut); inverse-variance nightly means per band; object-nights
    with all three bands; best night = highest weakest-band S/N, ties to the earlier night."""
    r = rows[rows.band.isin(["g", "r", "i"])].copy()
    f, e = r.psfFlux.astype(float), r.psfFluxErr.astype(float)
    ok = np.isfinite(f) & np.isfinite(e) & (f > 0) & (e > 0) & (f / e >= 5)
    if mag_cut is not None:
        ok &= f > 10 ** ((ZP - mag_cut) / 2.5)
    r = r[ok].copy()
    r["night"] = np.floor(r.midpointMjdTai - 0.5).astype(int)
    r["w"] = 1 / r.psfFluxErr.astype(float) ** 2
    r["wf"] = r.w * r.psfFlux.astype(float)
    agg = r.groupby([obj_col, "night", "band"]).agg(sw=("w", "sum"), wf=("wf", "sum"), n=("w", "size"),
                                                    t0=("midpointMjdTai", "min"), t1=("midpointMjdTai", "max"))
    agg["flux"] = agg.wf / agg.sw
    agg["err"] = 1 / np.sqrt(agg.sw)
    wide = agg.unstack("band").dropna(subset=[("flux", b) for b in "gri"])
    res = pd.DataFrame(index=wide.index)
    for b in "gri":
        res["flux_" + b] = wide["flux", b]
        res["err_" + b] = wide["err", b]
        res["n_" + b] = wide["n", b]
    res["min_snr"] = (wide["flux"] / wide["err"]).min(axis=1)
    res["span_h"] = (wide["t1"].max(axis=1) - wide["t0"].min(axis=1)) * 24
    res = res.reset_index()
    best = res.sort_values([obj_col, "min_snr", "night"], ascending=[True, False, True]).drop_duplicates(obj_col)
    best["gr"] = -2.5 * np.log10(best.flux_g / best.flux_r)
    best["ri"] = -2.5 * np.log10(best.flux_r / best.flux_i)
    used = r.merge(best[[obj_col, "night"]], on=[obj_col, "night"])
    return best.reset_index(drop=True), used


def load_locus(path=HERE / "arnor/RubinStellarLocus_COSMOS.txt"):
    names = ["gi", "N", "ug", "ugSig", "gr", "grSig", "ri", "riSig", "iz", "izSig", "zy", "zySig"]
    return pd.read_csv(path, comment="#", sep=r"\s+", names=names)


def in_locus(gr, ri, sl=None, nsig=2.0, oversample=4):
    """Inside the union of 2-sigma ellipses along the locus in (g-r, r-i), as in the paper's red band."""
    sl = load_locus() if sl is None else sl
    t = np.linspace(0, len(sl) - 1, (len(sl) - 1) * oversample + 1)
    idx = np.arange(len(sl))
    x, y = np.interp(t, idx, sl.gr), np.interp(t, idx, sl.ri)
    sx, sy = np.interp(t, idx, sl.grSig), np.interp(t, idx, sl.riSig)
    gr, ri = np.asarray(gr, float)[:, None], np.asarray(ri, float)[:, None]
    out = np.zeros(gr.shape[0], bool)
    for s in range(0, gr.shape[0], 20000):
        d = ((gr[s:s + 20000] - x) / (nsig * sx)) ** 2 + ((ri[s:s + 20000] - y) / (nsig * sy)) ** 2
        out[s:s + 20000] = (d <= 1).any(axis=1)
    return out
