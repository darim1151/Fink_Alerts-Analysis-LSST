"""G1: figures PDF (figures with captions) and the xlsx of tables, from saved outputs only."""
import json, textwrap
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from pathlib import Path

H = Path(__file__).resolve().parents[1]
J = lambda n: json.loads((H / "checks" / n).read_text())
A, B, C, D, Da, F1, F2 = (J("a3_results.json"), J("b1_results.json"), J("c1_results.json"), J("d1b_results.json"),
                          J("d1a_results.json"), J("f1_recount.json"), J("f2_stability.json"))
pr = pd.read_csv(H / "tables/t_c_fig9c_pairs.csv")
SN = D["by_group"]
CAP = {
 "R1_sample_reconciliation": f"""Reconciliation of the delivered alert sample with the Rubin Prompt Products Database (PPDB; ppdb.DiaSource queried 2026-12-04 02:23-02:35 UTC, midpointMjdTai in [61096, 61235), i.e. UTC dates 2026-02-25 to 07-13). All 7,101,947 delivered alerts are in the PPDB under the same diaSourceId, with identical band, time, position, psf/science/template fluxes and errors, S/N and reliability (0 differing values). The PPDB holds {A['set_counts']['ppdb_only']:,} further detections (+3.8%). (a) Detections per UTC date: PPDB (grey) and delivered (blue). (b) Share of each date's PPDB detections missing from the delivery; dark: detections in the {A['visits']['visit_absent']['visits']} visits from which no alert was delivered ({A['visits']['visit_absent']['rows']:,} detections). (c) Time from exposure midpoint to PPDB processing; the dotted line is the longest delay of any delivered alert ({A['max_delay_delivered_h']:.2f} h). {A['ppdb_only_later_than_any_delivered']:,} of the PPDB-only detections were processed later than that; {A['set_counts']['ppdb_only'] - A['ppdb_only_later_than_any_delivered']:,} were processed promptly but are still not in the delivery. (d) Sky density of the PPDB-only detections (1 deg cells, Aitoff, RA = 0 at centre increasing to the left). PPDB-only detections are not "missing alerts": whether Rubin issued alerts for them cannot be told from the PPDB.""",
 "R2_fig1_rebuilt": """Figure 1 rebuilt from PPDB rows alone (same window, 1 deg cells divided by solid angle). (a) 6,571,267 detections with a diaObjectId (paper: 6,311,364 non-SSO alerts); (b) 802,965 detections without a diaObjectId (paper: 790,583 SSO alerts). The paper splits by Fink's is_sso flag; for the delivered alerts the two definitions agree one to one (all 790,583 is_sso alerts have no PPDB diaObjectId, all 6,311,364 others have one).""",
 "R3_fig2_rebuilt": f"""Figure 2 rebuilt. (a) Detections per band: delivered (blue) vs PPDB (red); hatched: SSO (delivered) / no diaObjectId (PPDB). (b) Detections per DIAObject in the window in three steps: the paper (Fink association, solid), the same delivered alerts grouped by the current PPDB diaObjectId (dashed; {A['dia_object_different']:,} alerts, 2.1%, now sit under a different object) and all PPDB rows (dotted). Orange: objects with no EDP2 counterpart within 1", status inherited from the paper's crossmatch through each object's delivered alerts; objects with mixed or unknown status are left out of the orange curves. Objects: {B['1_fink']['objects']:,} / {B['2_ppdb_assoc_delivered']['objects']:,} / {B['3_ppdb_all_rows']['objects']:,}; >60 detections: {B['1_fink']['gt60']:,} / {B['2_ppdb_assoc_delivered']['gt60']:,} / {B['3_ppdb_all_rows']['gt60']:,}. (c) Magnitudes from positive difference flux (ZP 31.4) per band: {B['fig2c_positive']['fink']:,} delivered (solid) and {B['fig2c_positive']['ppdb']:,} PPDB (dotted). (d) PPDB/delivered ratio summed over bands, error bars Poisson on the added detections. Every PPDB-only detection has |S/N| >= 5 (minimum {B['snr_floor']['ppdb_only_min_abs']:.3f}), the same floor as the alerts.""",
 "R4_fig6a_rebuilt": """Figure 6a rebuilt: fraction of DIAObjects with no EDP2 counterpart within 1", by number of detections in the window (last bin: 10 or more). Blue: paper (Fink association). Green: delivered alerts grouped by PPDB diaObjectId. Red: all PPDB rows. Points use objects whose EDP2 status is defined (all contributing Fink objects agree), with Wilson 95% intervals; shaded bars bracket the 1,252 mixed-status objects and the 112,665 PPDB objects with no delivered detection by counting them all as matched or all as unmatched. The EDP2 status itself is the paper's crossmatch, not an independent one.""",
 "R5_fig9c_rebuilt": f"""Figure 9c rebuilt. Rule as in the paper: night = floor(MJD_TAI - 0.5); g, r, i detections with psfFlux > 0 and S/N >= 5; inverse-variance nightly means; per object the night whose weakest band has the highest S/N; outside the bulge and plane fields. (a) Delivered alerts: N = 2,236 (2,173 with and 63 without an EDP2 counterpart), the paper's numbers exactly. (b) PPDB rows grouped by PPDB diaObjectId: N = {C['ppdb_outside_pure']:,} ({C['ppdb_outside_matched']:,} with EDP2 counterpart), plus {C['ppdb_not_pure_bracket']} objects whose contributing Fink objects disagree and are left out. {C['ppdb_only_objects_using_undelivered_rows']} PPDB-only objects qualify only through detections that were never delivered. (c) Colour differences for the {C['paired']['pairs']:,} objects selected in both, all on the same night; {C['paired']['identical_inputs']} use identical detections, the rest gain undelivered same-night detections. Median difference 0.000 mag in both colours; {int((pr.d_gr.abs() > 0.2).sum())} (g-r) and {int((pr.d_ri.abs() > 0.2).sum())} (r-i) differences exceed 0.2 mag and are drawn at the edge. Red: stellar locus +/-2 sigma in both colours (COSMOS locus table). Inside the locus: {C['locus_fink']['frac_in_locus']*100:.1f}% (delivered) and {C['locus_ppdb']['frac_in_locus']*100:.1f}% (PPDB); median (g-r)diff 0.068 in both, against 1.04 for the EDP2 colours of the 1,534,231 static counterparts.""",
 "R6_fig12_rebuilt": f"""Figure 12 rebuilt from PPDB rows: R = 1 + psfFlux/templateFlux for unresolved EDP2 counterparts with (g-i)EDP2 > 2, template S/N >= 5. Circles: delivered; crosses: PPDB-only. (a) u band: {Da['ppdb_u']['red_alerts']} detections of {Da['ppdb_u']['red_objects']} objects (paper: 169 / 53); R_u >= 10: {Da['ppdb_u']['R10_alerts']} detections of {Da['ppdb_u']['R10_objects']} objects (paper: 26 / 8). (b) g band: {Da['ppdb_g']['red_alerts']:,} detections. One delivered g-band alert has R = 1,351 (DIAObject 170054927941369865), above the "factor of about 70" quoted in the paper text; the next largest is 66. It is also in the paper's own alert sample.""",
 "R7_flare_vs_sn_test": f"""Pre-registered light-curve test of the paper's two interpretations (predictions frozen before any flux query, SHA256 {D['predictions_sha256'][:12]}). Persistence: share of nights 1-30 days from an object's peak alert that have PPDB forced photometry, on which the inverse-variance nightly mean forced difference flux in at least one band is >= +3 sigma. Only objects with >= 2 such nights are testable (decided from timestamps). (a) Flare candidates (unresolved, (g-i) > 2, R_u >= 10): median {SN['flare_R10']['median_persistence']:.2f} over 8 testable objects (P1: < 0.2, pass). Supernova-cloud control (resolved, 0 < (g-i) < 1.5, R_i >= 10; random 300 of 850): median {SN['sn_cloud']['median_persistence']:.2f} over 17 testable (P2: > 0.5, pass); one-sided Mann-Whitney p = {D['P3_mannwhitney_p']:.4f} (P3: < 0.01, pass). An amendment frozen before any flux query extended the control to all 850 (49 testable, median {D['sn_all_median_persistence']:.2f}); p = {D['P3_amended_mannwhitney_p']:.3f}, which misses the 0.01 threshold. 14 of the 49 control objects have persistence 0, so the cloud is not uniformly supernova-like. The other 35 testable red u-band objects (R_u < 10) have median {SN['red_u_other']['median_persistence']:.2f}: they show persistent difference flux and do not behave like flares (secondary prediction P4 fails). (b) The 8 flare candidates, +/-35 days around the R_u peak.""",
}
figs = list(CAP)
with PdfPages(H / "figures/PPDB_paper6_reproductions.pdf") as pdf:
    for n in figs:
        img = plt.imread(H / f"figures/{n}.png")
        h, w = img.shape[:2]
        fig = plt.figure(figsize=(8.5, 11))
        top = 0.97; avail_h = 0.62
        fw = 0.94; fh = fw * (h / w) * 8.5 / 11
        if fh > avail_h: fw, fh = fw * avail_h / fh, avail_h
        fig.add_axes([(1 - fw) / 2, top - fh, fw, fh]).imshow(img); fig.axes[0].axis("off")
        txt = "\n".join(textwrap.fill(p, 118) for p in [f"Figure {n.split('_')[0]}. " + CAP[n]])
        fig.text(0.05, top - fh - 0.02, txt, va="top", fontsize=7.4, family="serif")
        pdf.savefig(fig); plt.close(fig)

T = {}
T["triage"] = pd.DataFrame([
    ["Table 1, Fig. 1, Fig. 2a", "Rebuilt (R1, R2, R3a)", "Counts and positions; PPDB tests completeness of the delivered sample"],
    ["Fig. 2b, Fig. 6a", "Rebuilt (R3b, R4)", "Depends on DIAObject association, which the PPDB has changed for 2.1% of alerts"],
    ["Fig. 2c, Fig. 3", "Rebuilt (R3c-d); S/N floor checked", "Values identical for delivered alerts; PPDB-only rows share the S/N >= 5 floor"],
    ["Fig. 9c", "Rebuilt (R5)", "N = 2,236 reproduced exactly from alerts; PPDB version 2,261"],
    ["Fig. 12", "Rebuilt (R6) and tested (R7)", "Counts reproduced; flare interpretation tested with forced photometry"],
    ["Figs. 5, 8, 10, 11", "Value identity only", "Inputs are alert fluxes (identical in PPDB) plus EDP2; redraw would be circular"],
    ["Fig. 14", "Done earlier (Phase 1, Figure A)", "AT 2026fcc light curve with PPDB detections and forced photometry"],
    ["Fig. 7 / Table 3 cells", "Done earlier (Phase 2)", "COSMOS and M49 moving-object fractions"],
    ["Figs. 2d, 4, 13, 15; Table 2", "Not reproducible", "EDP2-only, schematic, Fink CATS labels, visit target names"]],
    columns=["paper item", "status", "why"])
t1 = pd.read_csv(H / "tables/t_a_table1_by_month.csv")
paper = {"2026-02": 1629933, "2026-03": 28709, "2026-04": 83371, "2026-05": 486941, "2026-06": 1838643, "2026-07": 3034350, "total": 7101947}
t1["paper_table1"] = t1.month.map(paper)
t1["ppdb_only_pct"] = (100 * t1.ppdb_only / t1.ppdb).round(2)
T["table1_by_month"] = t1
T["by_utc_date"] = pd.read_csv(H / "tables/t_a_by_utc_date.csv")
T["by_band"] = pd.read_csv(H / "tables/t_a_by_band.csv")
T["visits_summary"] = pd.DataFrame(A["visits"]).T.reset_index().rename(columns={"index": "visit status"})
T["value_identity"] = pd.DataFrame(A["value_identity"]).T.reset_index().rename(columns={"index": "PPDB column"})
T["fig6a_unmatched"] = pd.read_csv(H / "tables/t_b_fig6a_unmatched_by_alerts.csv")
T["fig9c_summary"] = pd.DataFrame({"delivered (paper rule)": C["locus_fink"], "PPDB": C["locus_ppdb"]}).T.reset_index()
T["fig12_counts"] = pd.DataFrame({"paper / Fink rebuild": Da["fink_check"], "PPDB u": Da["ppdb_u"], "PPDB g": Da["ppdb_g"]}).T.reset_index()
sc = pd.read_csv(H / "tables/t_d_scores.csv")
T["flare_sn_test"] = sc[["diaObjectId", "group", "R", "gi", "peak_night", "coverage_nights", "testable", "nights", "present", "persistence"]]
T["flare_sn_summary"] = pd.DataFrame(SN).T.reset_index()
T["recount_and_stability"] = pd.DataFrame([["independent recount: quantities checked", F1["checked"]],
                                           ["independent recount: mismatches", len(F1["mismatches"])],
                                           ["PPDB per-visit counts changed between start and end", F2["changed_groups"]],
                                           ["PPDB window rows at start / end", f"{F2['rows_start']:,} / {F2['rows_end']:,}"]],
                                          columns=["check", "result"])
with pd.ExcelWriter(H / "tables/PPDB_paper6_tables.xlsx") as x:
    for k, v in T.items():
        v.astype({c: str for c in v.columns if "Id" in c}).to_excel(x, sheet_name=k[:31], index=False)
print("ok", len(figs), "figures;", len(T), "sheets")
