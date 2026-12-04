# Final plan (trial 3, after two critiques): paper-6 figures from Rubin PPDB

Paper: ~/Downloads/paper-6.pdf (draft 2026-11-24, sha1 5ae61bf1). Run folder: outputs/ppdb_paper_repro_20261204/.
Code also committed on branch claude/project-thread-i8iapy (separate worktree). Read-only everywhere: PPDB TAP,
Arnor (DuckDB READ_ONLY, results streamed to stdout), saved Fink data. No paper edits, no messages.

**Principle.** Build each figure from PPDB rows alone with the paper's own selection rules. Then reconcile with the
delivered alerts by exact diaSourceId, so every difference has a named cause. A PPDB DiaSource row is called a
"detection", never an "alert".

**Live facts this plan rests on (p0 probes, 2026-12-04 UTC):** 7,374,232 DiaSource rows with midpointMjdTai in
[61096, 61235), against 7,101,947 delivered alerts (+3.8%). 6,571,267 have a diaObjectId (Fink DIA 6,311,364) and
802,965 do not (Fink SSO 790,583). 0 withdrawn. Minimum reliability 0.500. Server-side GROUP BY works (3,517
visit-band groups).

## Triage: what the PPDB can reproduce
| Paper item | Verdict | Why |
|---|---|---|
| Table 1, Fig. 1, Fig. 2a | **Rebuild (Stage A)** | Pure counts and positions; the PPDB tests whether the delivered sample is all of Rubin's in-window detections |
| Fig. 2b, Fig. 6a | **Rebuild (Stage B)** | Alerts per DIAObject depends on association, which the PPDB has re-done for ~5% of alerts |
| Fig. 2c, Fig. 3 | **Rebuild (Stage B), minor** | Same values; the point is whether PPDB-only rows share the S/N ≥ 5 floor |
| Fig. 9c | **Rebuild (Stage C)** | Key science claim (transient light is blue); depends on which same-night detections exist |
| Fig. 12 | **Rebuild and test (Stage D)** | The flare interpretation makes a light-curve prediction only the PPDB can check |
| Figs. 5, 8, 10, 11 | Value-identity check only | Inputs are alert fluxes plus EDP2; if PPDB values are identical, a redraw is circular |
| Fig. 14 | Done (Phase 1, Figure A) | Reuse |
| Fig. 7 / Table 3 cells | Done for COSMOS and M49 (Phase 2) | Not repeated |
| Figs. 2d, 4, 13, 15; Table 2 | Not reproducible | EDP2-only, schematic, Fink CATS labels, visit target names |

## Stage A: snapshot and sample reconciliation
1. **Snapshot** ppdb.DiaSource in the window, one query per UTC day that has data, 17 columns (IDs, visit, detector,
   band, time, position, psf/science/template fluxes and errors, snr, reliability, timeProcessedMjdTai). Each day's
   rows must equal the server per-visit COUNT. Saved responses hashed; UTC times logged.
2. **Fink extract** (read-only DuckDB on Arnor, streamed): the 7,101,947 alerts with the same columns, plus per
   object the EDP2 status (matched_1arcsec, r_extendedness, g/i cModel) and programme field.
3. **Reconcile** by diaSourceId: both / PPDB-only / Fink-only. Value identity for every shared column (max abs and
   relative difference). Cross-tab Fink is_sso against null PPDB diaObjectId.
4. **Explain PPDB-only rows**: whole visits absent vs partial visits; processing delay (timeProcessed − midpoint);
   night, band, sky position, S/N and reliability compared with delivered rows. Rows within 37 s of a window edge
   counted (TAI vs UTC).
5. **Outputs**: Table 1 rebuilt by month (Fink, PPDB, both, PPDB-only); Fig. 1 rebuilt from PPDB plus a map of
   PPDB-only rows; Fig. 2a rebuilt.

## Stage B: alerts per DIAObject and the unmatched fraction (Figs. 2b, 6a), plus 2c and 3
- Three steps, so each effect is visible: (i) paper (Fink association); (ii) delivered alerts regrouped by current
  PPDB diaObjectId; (iii) all PPDB in-window rows by PPDB diaObjectId.
- EDP2 status of a PPDB object is inherited from the Fink objects of its delivered detections: pure (one status),
  mixed, or unknown (no delivered detection). Unknown is bracketed (all matched / all unmatched). Wilson 95%
  intervals. A new RSP crossmatch only if the bracket is wider than the interval.
- Count raw rows, never DiaObject.nDiaSources (653 vs 654 problem, Phase 1).

## Stage C: Fig. 9c same-night transient colours
- First reproduce N = 2,236 on the Fink side from the paper's rules (count_colours.py variant that gives 2,236);
  stop if it does not match.
- Then the same rules on PPDB rows grouped by PPDB diaObjectId: night = floor(MJD_TAI − 0.5); g, r, i with
  psfFlux > 0 and S/N ≥ 5; inverse-variance nightly means; best night = highest weakest-band S/N; outside bulge and
  plane (field inherited; unknown counted).
- Report: N, object overlap, same-night agreement, paired colour differences (median, MAD, max), and the share of
  objects blueward of the stellar-locus band in each version with Wilson intervals.

## Stage D: Fig. 12 and a pre-registered flare vs supernova test
- Rebuild Fig. 12 (R_u, R_g for unresolved, (g − i)_EDP2 > 2, template S/N ≥ 5) from PPDB rows.
- **Groups.** Flare candidates: the objects with R_u ≥ 10 (paper: 8) and, as a wider set, all 53 red unresolved
  u-alert objects. Control: the Fig. 10 blue cloud (resolved, 0 < (g − i)_EDP2 < 1.5, R_i ≥ 10); a fixed-seed
  random 300 if larger.
- **Measurement (identical for both).** Peak = highest-R alert in the selection band. Using PPDB detections (full
  history) and DiaForcedSource, for nights 1 to 30 days from the peak (either side): persistence = share of those
  nights with difference flux ≥ 3σ in any band.
- **Coverage first.** An object is testable only if it has at least two such nights with a measurement; decided from
  timestamps before fluxes are read. Untestable objects stay in the tally.
- **Frozen predictions** (written to predictions.json before the light-curve query): flare candidates median
  persistence < 0.2; supernova cloud median > 0.5; the two distributions differ (Mann–Whitney p < 0.01). Each
  object also gets the flare-night colour check: on the peak night, R in redder bands < R_u when measured.
- Outcome is reported as found, including failure. No new classifications.

## Agreement standards
Counts: exact differences and percentages. Distributions: per-bin ratio with Poisson errors. Object quantities:
paired differences. Fractions: Wilson 95% intervals. Every PPDB quantity whose definition differs from the alert
quantity is labelled in tables and captions.

## Checks before release
- Server per-visit COUNT re-run at the end; any drift reported.
- Independent recount of every headline number by a second script (DuckDB on the saved files, not the analysis
  code).
- Every plotted point traces to a saved row.

## Deliverables
Figures-only PDF and an xlsx of tables for Zeljko; MEMO.md with numbers and draft captions; plan and critiques in
plan/. Mayank sends anything himself.
