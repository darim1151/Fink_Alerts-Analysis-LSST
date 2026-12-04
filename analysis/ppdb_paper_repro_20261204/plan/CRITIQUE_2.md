# Critique of trial 2

1. **Stage D has no control, so it cannot fail.** "Quiet on other nights" also holds for anything seen once, and
   F1 is nearly automatic when u visits are sparse. The test needs a population predicted to behave differently,
   measured the same way. The paper gives one: the blue, high-R cloud in Figs. 10/11 that it attributes to
   supernovae. Supernovae should show flux sustained over weeks; flares should not. Apply identical PPDB measurements
   to both groups and freeze the criteria and the expected outcomes before any light-curve query.
2. **Forced photometry is patchy and that must be in the test definition.** It exists only from 2026-04-04, only for
   objects with at least two detections, and not from 2026-06-14 to 11-11 (Phase 1). Each object needs a
   "testable / untestable" status decided from coverage before its fluxes are read.
3. **Stage C must use the exact selection that gave N = 2,236.** count_colours.py has two variants ("before" and
   "bright", the latter adding m < 23). Reproduce the paper count from the Fink side first; if it does not come out
   at 2,236, stop and resolve before running the PPDB version.
4. **Unknown EDP2 status should be bracketed, not dropped.** For PPDB objects with no delivered detection, report
   the unmatched fraction twice: all unknown counted as matched, and all as unmatched. If the bracket is narrower
   than the Wilson interval, the conclusion is insensitive to it. A new RSP crossmatch is only worth it if the bracket
   is wide.
5. **Programme labels for undelivered visits.** If whole visits are missing from the delivery, those visits have no
   target name. Count the affected objects in Fig. 9c and Table 2 rather than guessing a label.
6. **Fig. 6a and 2b: say what the PPDB changes.** Two separate effects: re-association (same detections, different
   grouping) and added detections. Show them as two steps (Fink → PPDB association of delivered alerts only → plus
   PPDB-only rows), so a reader can see which one moves the curve.
7. **Fig. 3 and 2c add little but cost nothing.** Keep them as small residual panels; the substantive content is
   whether PPDB-only rows sit at the same S/N floor (they should, if they are ordinary detections).
8. **Fig. 7 / Table 3 sky boxes**: the COSMOS and M49 cells were done in Phase 2; do not redo them. The bulge and
   WFD boxes add little.
9. **Mutability.** Re-run the per-visit server COUNT at the end; any change is reported, not silently absorbed.
10. **Independent recount.** Headline numbers recomputed by a second script with a different code path (DuckDB on the
    saved parquet instead of the pandas analysis code), as in Phases 1-3.
11. **Deliverable.** Figures-only PDF and tables for Zeljko; the memo stays here. No paper edits; Mayank writes any
    message.
