# Paper-6 figures reproduced from the Rubin PPDB

Run 2026-12-04 (UTC). Read-only throughout: PPDB TAP, read-only DuckDB on Arnor (streamed to stdout), local files.
Plan and its two critiques: `plan/` (PLAN_v1 → CRITIQUE_1 → PLAN_v2 → CRITIQUE_2 → PLAN_v3, the plan followed).
Deliverables for Zeljko: `figures/PPDB_paper6_reproductions.pdf` (7 figures with captions) and
`tables/PPDB_paper6_tables.xlsx` (12 sheets). Paper: `~/Downloads/paper-6.pdf` (sha1 5ae61bf1, identical to the upload).

## Integrity checks
- **Independent recount:** `checks/f1_independent_recount.py` uses DuckDB SQL directly on the saved parquet files. It
  does not touch the analysis code. 42 quantities, **0 mismatches** (`checks/f1_recount.json`).
- **The PPDB did not change during the run.** Per-visit server counts at start and end are identical: 3,517
  visit-band groups, 7,374,232 rows (`checks/f2_stability.json`).
- **Each A1 day matched the server count** before it was saved. Responses are hashed in `ppdb/*/queries.json`.
- **Bug found and fixed before any result was used.** The Fink object IDs were being read as float64 (SSO rows have
  a null ID), which corrupts 18-digit IDs. The first Stage-A run therefore reported 6.1M re-associated alerts; the
  correct figure is 131,869. All readers now use exact nullable Int64 (`common.load_fink`), and the recount confirms
  the corrected numbers.
- **SQL time zone.** The recount's month table first disagreed. Cause: DuckDB formatted timestamps in the Mac's local
  time zone. Fixed with `SET TimeZone='UTC'`; the analysis numbers were right.

## Results

### A. Sample (Table 1, Fig. 1, Fig. 2a) → R1, R2
- **Every delivered alert is in the PPDB with identical values.** All 7,101,947 alerts were found by diaSourceId, and
  all 12 shared columns are exactly equal (0 differences).
- **The DIA/SSO split agrees one to one.** Fink's is_sso ↔ null PPDB diaObjectId.
- **Table 1 month counts are reproduced exactly** from the PPDB rows that match delivered alerts.
- **The PPDB has 272,285 more in-window detections (+3.8%).**
  - 215,876 are in **114 visits from which no alert was delivered**. These were processed late: median 1,670 h after
    exposure, against ≤ 0.33 h for any delivered alert.
  - 56,409 are in 507 partially delivered visits.
  - In total, 223,914 PPDB-only detections were processed later than any delivered alert. The other 48,371 were
    processed promptly but still never arrived.
  - All PPDB-only detections share the S/N ≥ 5 floor.
  - By month, the PPDB-only share is 2.2% (Feb), 1.5% (Mar), 5.7% (Apr), 16.3% (May), 5.8% (Jun), 0.7% (Jul).
  - The PPDB cannot tell whether Rubin issued alerts for these detections.
- **Same 68 UTC dates in both.** No rows lie within 37 s of a window edge.

### B. Alerts per DIAObject, unmatched fraction (Figs. 2b, 2c, 3, 6a) → R3, R4
- **The paper's numbers rebuild exactly from the extract:** 3,487,175 objects, 722,024 unmatched, 8,371 with ≥ 20
  alerts, 3,348 with > 60.
- **131,869 delivered DIA alerts (2.1%) now sit under a different PPDB DIAObject.** With PPDB association there are
  3,477,007 objects. Adding the PPDB-only rows gives 3,589,672 objects, of which 112,665 have no delivered detection.
- **Fig. 6a keeps its shape, but the tail rises.**
  - The paper's ≥ 10 bin is 5.3% unmatched (95% CI 4.9–5.6%). With PPDB association it is 8.8% (8.3–9.2%), and
    8.5% with all rows.
  - 8 and 9 detections show the same pattern: 14.7% → 19.7% and 7.2% → 15.2%.
  - So regrouping by the PPDB raises the unmatched share of well-sampled objects. The likely cause is unmatched
    fragments merging, but this is not established.
  - Bins 1–4 move by at most 1.8 percentage points. With all rows, bins 5 and 6 drop by 3.8 and 2.4 points; bin 7
    moves by less than 1.
  - The bracket for unknown-status objects (all-undelivered) is widest at 1 detection: 21.4–25.7%.
- **Note on the paper text.** It says the unmatched fraction "stabilizes at about 10% once the number of alerts per
  DIAObject exceeds 10". The same extract gives 5.3% for ≥ 10. Worth checking against the plotted Fig. 6a.

### C. Fig. 9c transient colours → R5
- **The paper's rule reproduces N = 2,236 exactly** (2,173 with and 63 without an EDP2 counterpart), with no
  magnitude cut. The m < 23 variant gives 1,068.
- **The PPDB gives 2,261 objects**, plus 14 with mixed status that are left out.
  - 2,182 objects are paired, all on the same night. The median colour difference is 0.000; 3 (g−r) and 9 (r−i)
    differences exceed 0.2 mag.
  - 69 PPDB-only objects qualify only through detections that were never delivered.
- **The science statement holds in both versions.** 4.7% (delivered) and 5.0% (PPDB) of the objects fall inside the
  stellar locus. The median (g−r)diff is 0.068, against 1.04 for the static EDP2 counterparts.

### D. Fig. 12 and the pre-registered flare vs supernova test → R6, R7
- **The paper's Fig. 12 counts rebuild exactly:** 12,809 u-band alerts, of which 169 alerts from 53 objects have
  (g−i) > 2, and 26 alerts from 8 objects reach R_u ≥ 10.
- **The PPDB gives 194 / 56 and 28 / 8.** 25 of the rows are PPDB-only.
- **Fig. 12b issue.** A delivered g-band alert has R = 1,351 (DIAObject 170054927941369865); the next largest is 66.
  The paper text says the largest g-band increase is "about a factor of 70", so this point is either off the plotted
  range or was excluded. Needs a look.
- **Predictions** were frozen before any flux query: `checks/d_predictions_frozen.json`, sha256 993ebe5a….
  - P1 holds: the 8 flare candidates have median persistence 0.09.
  - P2 holds: 17 of the 300 sampled supernova-cloud objects are testable, median 1.00.
  - P3 holds: one-sided Mann–Whitney p = 0.0085.
- **Amendment.** Because only 17 of the 300 were testable, an amendment extended the control to all 850 cloud
  objects. It was frozen before any flux query (sha256 b9f319ef…); testability came from timestamps only.
  - That gives 49 testable objects with median 1.00, and p = 0.014. That **misses the pre-set 0.01 threshold**.
  - 14 of the 49 have persistence 0, so the blue cloud is not uniformly supernova-like.
- **The other 35 testable red u-band objects (R_u < 10) are not flare-like.** Their median persistence is 0.57, so
  the secondary prediction P4 fails. They show persistent difference flux; the cause was not investigated.
- **Light curves.** All 8 flare candidates show single-night u/g excursions. 7 of the 8 are at most 0.24 persistent.
  The eighth (313932595852738641) is at 0.59.

## Not reproducible from the PPDB
- Figs. 2d, 4, 13 and 15, and Table 2 (EDP2-only, schematic, CATS labels, visit target names).
- Figs. 5, 8, 10 and 11 were not redrawn. Their alert inputs are identical in the PPDB, so a redraw would be circular;
  the value-identity check covers them.
- Fig. 14 and the Fig. 7 cells were already done in earlier phases.

## Provenance
| Step | Script | Output |
|---|---|---|
| Probes | `checks/p0*_probe.py` | `ppdb/p0/` |
| A1 snapshot | `checks/a1_snapshot.py` | `ppdb/a1/`, `ppdb/a1_diasource_window.parquet` |
| A2 Fink extract | `checks/a2_arnor_extract.py`, `a2_run_arnor.sh` | `arnor/a2_*.parquet` |
| A3 reconcile | `checks/a3_reconcile.py` | `checks/a3_results.json`, `tables/t_a_*` |
| B | `checks/b1_alerts_per_object.py` | `checks/b1_results.json`, `tables/t_b_*` |
| C | `checks/c1_transient_colours.py` | `checks/c1_results.json`, `tables/t_c_*` |
| D | `checks/d1a_select_and_freeze.py`, `d1a2_amend_control.py`, `d1b_test.py` | `checks/d*`, `tables/t_d_*`, `ppdb/d1/` |
| Figures / package | `checks/e1_figures.py`, `g1_package.py` | `figures/`, `tables/PPDB_paper6_tables.xlsx` |
| Checks | `checks/f1_independent_recount.py`, `f2_stability.py` | `checks/f1_recount.json`, `f2_stability.json` |

Python environments:
- `.venv` (Python 3.9, pandas 2.3) for A–C, the figures and F2.
- A scratch venv (Python 3.14 with scipy, duckdb and openpyxl) for D1b, F1 and G1. The project `.venv` has none of
  these, and I did not modify it.
