# Critique of trial 1

1. **"Alert" and "PPDB DiaSource row" are different things, and trial 1 treats them as the same.** A live probe
   (p0, 2026-12-04 02:2x UTC) gives 7,374,232 DiaSource rows in [61096, 61235) MJD TAI against 7,101,947 delivered
   alerts: +272,285 (+3.8%). 6,571,267 rows have a diaObjectId (Fink DIA: 6,311,364, +259,903) and 802,965 do not
   (Fink SSO: 790,583, +12,382). Phase 1 showed that some in-window detections never reached the delivery (late
   processing explains some, not all). A PPDB rebuild therefore answers a different question (all prompt detections)
   than the paper (delivered alerts). Every rebuilt figure must keep the three sets apart: in both, PPDB-only, and
   Fink-only. Each difference needs a category, not just an overplot.
2. **Rebuilding EDP2 figures (5, 8, 10, 11) adds nothing independent.** Phase 1 found psfFlux and band bit-identical
   and templateFlux, snr and time equal to float precision for AT 2026fcc. If that holds for every alert, a PPDB
   version of these figures differs only through sample membership and DIAObject association. The real test is (a) a
   value-identity check over all 7.1M alerts and (b) the membership and association differences. Redrawing them
   would look like independent confirmation while being circular.
3. **Joining PPDB diaObjectId to the EDP2 match table is wrong for about 5% of alerts.** That table is keyed by Fink
   DIAObject ID, and Phases 1-2 found ~5% of alerts under a different PPDB DIAObject. Fig. 6/Table 3 need an explicit
   rule for PPDB objects that merge several Fink objects, or that hold only undelivered detections.
4. **Programme labels (Table 2, the bulge/plane exclusion in Fig. 9) are not in the PPDB.** They come from visit
   target names in the alert packets. A visit-level map is legitimate (it describes the visit, not Fink processing)
   but visits with no delivered alert have no label. That must be counted.
5. **The SSO split is defined differently.** The paper uses Fink's is_sso. The PPDB has no ssObjectId on DiaSource; a
   null diaObjectId is the nearest equivalent. Needs a cross-tabulation on matched IDs before Fig. 1b or 2a are
   called reproduced.
6. **No pre-registered tests.** "Overplot" is not agreement. Counts need exact differences; distributions need
   per-bin ratios with Poisson errors; object-level quantities (colours, R) need paired differences; fractions need
   Wilson intervals.
7. **Volume and mutability.** The PPDB changes (re-association, late rows). One timestamped snapshot, hashed, with a
   count re-check at the end. The PPDB docs say a time-only constraint does not cut cost, so chunk by night and
   check each chunk against a server-side per-visit COUNT (p0c: 3,517 visit-band groups, sum 7,374,232).
8. **It ignores the paper's interpretive claims, which is where the PPDB adds real information.** The PPDB has what
   the alerts lack: complete detection histories and forced photometry (from 2026-04-04). The M-dwarf flare claim
   (Fig. 12) predicts short excursions with quiescence elsewhere; the PPDB can test that directly. Fig. 14 is done.
9. **Window boundary.** Fink selected UTC dates; PPDB time is TAI (37 s ahead). Count rows within 37 s of each
   boundary.
