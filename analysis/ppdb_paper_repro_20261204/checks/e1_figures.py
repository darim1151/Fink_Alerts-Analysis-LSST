"""E1: figures from the saved stage outputs only (tables/*.csv, ppdb/*.parquet, checks/*.json). No network."""
import json
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from common import HERE, load_locus, in_locus, ZP

FIG = HERE / "figures"
plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "savefig.dpi": 200, "figure.dpi": 100})
C_F, C_P, C_O = "#1f77b4", "#d62728", "#7f7f7f"   # delivered (Fink), PPDB, other
A = json.loads((HERE / "checks/a3_results.json").read_text())
B = json.loads((HERE / "checks/b1_results.json").read_text())


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def sky(ax, ra, dec, title, vmax=None):
    ra = np.asarray(ra, float); dec = np.asarray(dec, float)
    h, xe, ye = np.histogram2d(ra, dec, bins=[np.arange(0, 361), np.arange(-90, 91)])
    area = (np.radians(1.0) * (np.sin(np.radians(ye[1:])) - np.sin(np.radians(ye[:-1]))))[None, :] * (180 / np.pi) ** 2
    dens = np.where(h > 0, h / area, np.nan)
    # RA = 0 at the centre, increasing to the left: plot x = -RA_wrapped, RA_wrapped in [-180, 180)
    X, Y = np.meshgrid(-np.radians(np.arange(-180, 181)), np.radians(ye))
    shifted = np.roll(dens, 180, axis=0)  # column 0 -> RA 180..181 i.e. -180
    m = ax.pcolormesh(X, Y, shifted.T, norm=LogNorm(vmin=10, vmax=vmax), cmap="viridis", shading="flat")
    ax.grid(True, lw=0.3); ax.set_xticklabels([]); ax.set_title(title, pad=22)
    return m


def fig_sample():
    M = pd.read_parquet(HERE / "ppdb/a3_merged.parquet", columns=["ra", "dec", "in_fink", "diaObjectId_null",
                                                                   "visit_status", "delay_h", "midpointMjdTai"])
    day = pd.read_csv(HERE / "tables/t_a_by_utc_date.csv", parse_dates=["utc_date"])
    fig = plt.figure(figsize=(11, 7.5))
    ax = fig.add_subplot(2, 2, 1)
    ax.bar(day.utc_date, day.ppdb, width=1, color=C_O, label="PPDB detections")
    ax.bar(day.utc_date, day.both, width=1, color=C_F, label="delivered alerts (in PPDB)")
    ax.set_yscale("log"); ax.set_ylabel("rows per UTC date"); ax.legend(fontsize=8); ax.set_title("(a) per UTC date")
    ax.tick_params(axis="x", rotation=30)
    ax = fig.add_subplot(2, 2, 2)
    frac = day.ppdb_only / day.ppdb
    ax.bar(day.utc_date, frac, width=1, color=C_P, label="PPDB-only share")
    ax.bar(day.utc_date, day.ppdb_only_in_absent_visits / day.ppdb, width=1, color="k", alpha=.6,
           label="… of which in visits with no delivered alert")
    ax.set_ylabel("PPDB-only / PPDB"); ax.legend(fontsize=8); ax.set_title("(b) PPDB detections not in the delivery")
    ax.tick_params(axis="x", rotation=30)
    ax = fig.add_subplot(2, 2, 3)
    bins = np.logspace(-2.5, 3.5, 80)
    for lab, sel, c in [("delivered", M.in_fink, C_F),
                        ("PPDB-only, partial visit", (~M.in_fink) & (M.visit_status == "partial"), C_P),
                        ("PPDB-only, visit absent", (~M.in_fink) & (M.visit_status == "visit_absent"), "k")]:
        d = M.delay_h[sel].clip(lower=10 ** -2.5)
        ax.hist(d, bins, histtype="step", color=c, label=f"{lab} ({sel.sum():,})", density=False)
    ax.axvline(A["max_delay_delivered_h"], ls=":", c=C_F)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("timeProcessed − midpoint (h)")
    ax.set_ylabel("detections"); ax.legend(fontsize=7); ax.set_title("(c) PPDB processing delay")
    ax = fig.add_subplot(2, 2, 4, projection="aitoff")
    po = M[~M.in_fink]
    m = sky(ax, po.ra, po.dec, f"(d) PPDB-only detections ({len(po):,})")
    fig.colorbar(m, ax=ax, orientation="horizontal", fraction=.05, pad=.04, label="per deg²")
    fig.tight_layout(); save(fig, "R1_sample_reconciliation")

    fig = plt.figure(figsize=(11, 4))
    for k, (sel, t) in enumerate([(~M.diaObjectId_null, "(a) PPDB rows with a diaObjectId"),
                                  (M.diaObjectId_null, "(b) PPDB rows without a diaObjectId")]):
        ax = fig.add_subplot(1, 2, k + 1, projection="aitoff")
        m = sky(ax, M.ra[sel], M.dec[sel], f"{t}, N = {sel.sum():,}")
        fig.colorbar(m, ax=ax, orientation="horizontal", fraction=.05, pad=.04, label="per deg²")
    fig.tight_layout(); save(fig, "R2_fig1_rebuilt")


def fig2_and_6():
    fig, axs = plt.subplots(2, 2, figsize=(11, 7.5))
    ax = axs[0, 0]
    bands = list("ugrizy"); x = np.arange(6)
    fb = B["fig2a_band"]
    for off, key, lab, c, hatch in [(-.3, "fink_dia", "delivered DIA", C_F, None), (-.1, "ppdb_with_object", "PPDB with diaObjectId", C_P, None),
                                    (.1, "fink_sso", "delivered SSO", C_F, "//"), (.3, "ppdb_null_object", "PPDB without diaObjectId", C_P, "//")]:
        ax.bar(x + off, [fb[key].get(b, 0) for b in bands], .2, color="w" if hatch else c, edgecolor=c, hatch=hatch, label=lab)
    ax.set_xticks(x, bands); ax.set_yscale("log"); ax.set_ylabel("rows"); ax.legend(fontsize=7); ax.set_title("(a) Fig. 2a: per band")
    ax = axs[0, 1]
    for k, ls, lab in [("1_fink", "-", "paper: Fink association"), ("2_ppdb_assoc_delivered", "--", "delivered, PPDB association"),
                       ("3_ppdb_all_rows", ":", "all PPDB rows, PPDB association")]:
        h = pd.read_csv(HERE / f"tables/t_b_hist_{k}.csv")
        h = h[(h.alerts >= 1) & (h.alerts <= 60)]
        ax.step(h.alerts, h.objects, where="mid", color="k", ls=ls, label=lab)
        ax.step(h.alerts, h.unmatched_pure, where="mid", color="C1", ls=ls)
    ax.plot([], [], color="C1", label="orange: no EDP2 match (same line styles)")
    ax.set_yscale("log"); ax.set_xlabel("in-window rows per DIAObject"); ax.set_ylabel("objects")
    ax.legend(fontsize=6, ncol=2); ax.set_title("(b) Fig. 2b")
    ax = axs[1, 0]
    H = pd.read_csv(HERE / "tables/t_b_fig2c_mag_hist.csv")
    for i, b in enumerate("ugrizy"):
        h = H[H.band == b]
        ax.step(h.mag_lo + .1, h.fink, where="mid", color=f"C{i}", lw=1, label=b)
        ax.step(h.mag_lo + .1, h.ppdb, where="mid", color=f"C{i}", lw=1, ls=":")
    ax.set_xlabel("difference-flux magnitude (psfFlux > 0)"); ax.set_ylabel("per 0.2 mag")
    ax.set_title("(c) Fig. 2c: solid delivered, dotted PPDB"); ax.legend(fontsize=7, ncol=2)
    ax.set_xlim(14, 27)
    ax = axs[1, 1]
    t = H.groupby("mag_lo")[["fink", "ppdb"]].sum().reset_index()
    t = t[t.fink > 100]
    r = t.ppdb / t.fink
    ax.errorbar(t.mag_lo + .1, r, yerr=np.sqrt((t.ppdb - t.fink).clip(lower=0)) / t.fink, fmt=".", color="k")
    ax.axhline(1, c=C_O, lw=.5); ax.set_xlabel("difference-flux magnitude"); ax.set_ylabel("PPDB / delivered")
    ax.set_title("(d) Fig. 2c ratio, all bands (bins with > 100 alerts)")
    fig.tight_layout(); save(fig, "R3_fig2_rebuilt")

    T = pd.read_csv(HERE / "tables/t_b_fig6a_unmatched_by_alerts.csv")
    fig, ax = plt.subplots(figsize=(6, 4))
    for j, (k, c, lab) in enumerate([("1_fink", C_F, "paper (Fink association)"), ("2_ppdb_assoc_delivered", "C2", "delivered, PPDB association"),
                                     ("3_ppdb_all_rows", C_P, "all PPDB rows")]):
        s = T[T.step == k]; xx = np.arange(len(s)) + (j - 1) * .18
        ax.errorbar(xx, s.frac_pure, yerr=[s.frac_pure - s.wilson_lo, s.wilson_hi - s.frac_pure], fmt="o", ms=3, color=c, label=lab)
        ax.vlines(xx, s.frac_bracket_lo, s.frac_bracket_hi, color=c, lw=4, alpha=.25)
    ax.set_xticks(np.arange(len(s)), s.alerts_bin); ax.set_xlabel("rows per DIAObject in the window")
    ax.set_ylabel("fraction with no EDP2 match"); ax.legend(fontsize=8); ax.set_title("Fig. 6a rebuilt")
    save(fig, "R4_fig6a_rebuilt")


def fig9c():
    Cr = json.loads((HERE / "checks/c1_results.json").read_text())
    f = pd.read_csv(HERE / "tables/t_c_fig9c_fink.csv"); p = pd.read_csv(HERE / "tables/t_c_fig9c_ppdb.csv")
    pr = pd.read_csv(HERE / "tables/t_c_fig9c_pairs.csv")
    gx, gy = np.meshgrid(np.linspace(-1.25, 2.25, 351), np.linspace(-1.25, 2.75, 401))
    inl = in_locus(gx.ravel(), gy.ravel()).reshape(gx.shape).astype(float)
    fig, axs = plt.subplots(1, 3, figsize=(12, 4))
    for ax, d, t, c in [(axs[0], f, "(a) delivered alerts (paper rule)", C_F), (axs[1], p, "(b) PPDB rows", C_P)]:
        ax.contourf(gx, gy, inl, levels=[.5, 1.5], colors=["r"], alpha=.2)
        ax.scatter(d.gr, d.ri, s=2, color=c, alpha=.5)
        ax.set_xlim(-1.25, 2.25); ax.set_ylim(-1.25, 2.75); ax.set_xlabel("(g − r)diff"); ax.set_ylabel("(r − i)diff")
        ax.set_title(f"{t}\nN = {len(d):,}")
    ax = axs[2]
    bins = np.linspace(-.2, .2, 81)
    ax.hist(pr.d_gr.clip(-.2, .2), bins, histtype="step", label="Δ(g − r)")
    ax.hist(pr.d_ri.clip(-.2, .2), bins, histtype="step", label="Δ(r − i)")
    ax.set_yscale("log"); ax.set_xlabel("PPDB − delivered (mag), paired objects"); ax.legend(fontsize=8)
    ax.set_title(f"(c) {len(pr):,} paired objects; {int(pr.identical_inputs.sum()):,} identical inputs")
    fig.tight_layout(); save(fig, "R5_fig9c_rebuilt")


def fig12():
    pts = pd.read_csv(HERE / "tables/t_d_fig12_points.csv")
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for ax, b in zip(axs, "ug"):
        s = pts[(pts.band == b) & (pts.R > 0)]
        for sel, mk, lab in [(s.in_fink, "o", "delivered"), (~s.in_fink, "x", "PPDB-only")]:
            ax.scatter(s.gi[sel], s.R[sel], marker=mk, s=10, label=f"{lab} ({sel.sum()})")
        ax.set_yscale("log"); ax.axhline(1, c=C_O, lw=.5); ax.axhline(10, c=C_O, lw=.5, ls=":")
        ax.set_xlabel("(g − i)EDP2"); ax.set_title(f"({'ab'['ug'.index(b)]}) {b} band, (g − i) > 2"); ax.legend(fontsize=7)
    axs[0].set_ylabel("R = 1 + fdiff/ftmpl")
    fig.tight_layout(); save(fig, "R6_fig12_rebuilt")


def flare_test():
    D = json.loads((HERE / "checks/d1b_results.json").read_text())
    S = pd.read_csv(HERE / "tables/t_d_scores.csv")
    FS = pd.read_parquet(HERE / "ppdb/d1/forced_flux.parquet")
    DS = pd.read_parquet(HERE / "ppdb/d1/flare_detections_full_history.parquet")
    fig = plt.figure(figsize=(12, 10))
    ax = fig.add_axes([0.08, 0.64, 0.55, 0.30])
    order = [("flare_R10", "flare candidates, R_u ≥ 10"), ("red_u_other", "other red u-band objects"),
             ("sn_cloud", "SN cloud, pre-registered 300"), ("sn_cloud_ext", "SN cloud, amendment (other 550)")]
    for k, (g, lab) in enumerate(order):
        s = S[(S.group == g) & S.testable & S.persistence.notna()].persistence
        ax.scatter(np.full(len(s), k) + np.random.default_rng(k).uniform(-.15, .15, len(s)), s, s=12, alpha=.7)
        ax.hlines(s.median(), k - .3, k + .3, color="k")
        ax.text(k, 1.08, f"n = {len(s)}", ha="center", fontsize=8)
    ax.axhline(.2, ls=":", c=C_O); ax.axhline(.5, ls=":", c=C_O)
    ax.set_xticks(range(4), [o[1] for o in order], rotation=15, fontsize=8); ax.set_ylim(-.05, 1.15)
    ax.set_ylabel("persistence (share of nights 1–30 d from peak\nwith forced flux ≥ 3σ)")
    ax.set_title(f"(a) pre-registered test: P1 {'pass' if D['P1_flare_median_lt_0p2'] else 'fail'}, "
                 f"P2 {'pass' if D['P2_sn_median_gt_0p5'] else 'fail'}, P3 p = {D['P3_mannwhitney_p']:.4f}; "
                 f"amended P3 p = {D['P3_amended_mannwhitney_p']:.3f}", fontsize=8)
    fl = S[S.group == "flare_R10"].sort_values("R", ascending=False)
    cols = dict(zip("ugrizy", ["#56b4e9", "#009e73", "#e69f00", "#d55e00", "#cc79a7", "#000000"]))
    for j, (_, o) in enumerate(fl.iterrows()):
        ax = fig.add_axes([0.06 + (j % 4) * 0.235, 0.33 - (j // 4) * 0.27, 0.2, 0.19])
        t0 = o.midpointMjdTai
        win = FS[(FS.diaObjectId == o.diaObjectId) & ((FS.midpointMjdTai - t0).abs() < 35)]
        dwin = DS[(DS.diaObjectId == o.diaObjectId) & ((DS.midpointMjdTai - t0).abs() < 35)]
        good = win[win.psfFluxErr < 3 * win.psfFluxErr.median()]
        lo = min(-5, (good.psfFlux - good.psfFluxErr).min() / 1e3 if len(good) else -5)
        hi = max(5, (good.psfFlux + good.psfFluxErr).max() / 1e3 if len(good) else 5,
                 (dwin.psfFlux + dwin.psfFluxErr).max() / 1e3 if len(dwin) else 5)
        n_cut = int(((win.psfFlux / 1e3 < lo) | (win.psfFlux / 1e3 > hi * 1.1)).sum())
        for b in "ugrizy":
            f = FS[(FS.diaObjectId == o.diaObjectId) & (FS.band == b)]
            d = DS[(DS.diaObjectId == o.diaObjectId) & (DS.band == b)]
            ax.errorbar(f.midpointMjdTai - t0, f.psfFlux / 1e3, f.psfFluxErr / 1e3, fmt="d", ms=2, lw=.5, color=cols[b], alpha=.6)
            ax.errorbar(d.midpointMjdTai - t0, d.psfFlux / 1e3, d.psfFluxErr / 1e3, fmt="o", ms=3, lw=.6, color=cols[b], label=b if len(d) else None)
        ax.axhline(0, c=C_O, lw=.5); ax.set_xlim(-35, 35); ax.set_ylim(lo * 1.1, hi * 1.1)
        ax.set_title(f"{o.diaObjectId}\nR_u = {o.R:.0f}; persistence {o.persistence:.2f} over {int(o.nights)} nights"
                     + (f"; {n_cut} off-scale" if n_cut else ""), fontsize=7)
        ax.tick_params(labelsize=7); ax.legend(fontsize=5, ncol=3, loc="upper right")
        if j in (0, 4): ax.set_ylabel("difference flux (µJy)", fontsize=7)
        ax.set_xlabel("days from the R_u peak", fontsize=7)
    fig.text(.06, .555, "(b) the 8 flare candidates: PPDB detections (circles) and forced photometry (diamonds), "
             "±35 d; forced points with errors > 3× the median are allowed off-scale", fontsize=8)
    save(fig, "R7_flare_vs_sn_test")


if __name__ == "__main__":
    import sys
    for name in (sys.argv[1:] or ["sample", "fig2", "fig9c", "fig12", "flare"]):
        {"sample": fig_sample, "fig2": fig2_and_6, "fig9c": fig9c, "fig12": fig12, "flare": flare_test}[name]()
        print("done", name)
