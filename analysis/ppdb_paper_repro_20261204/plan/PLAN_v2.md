# Trial 2 plan (revised after CRITIQUE_1; superseded by PLAN_v3.md)

Principle: build each figure from PPDB rows only, with the paper's selection rules, then reconcile against the
delivered alerts by exact diaSourceId. Fink data are used only for the reconciliation and for EDP2 status.

## Stage A: sample foundation (Table 1, Fig. 1, Fig. 2a)
- A1 Snapshot of ppdb.DiaSource, midpointMjdTai in [61096, 61235), 17 columns, chunked by night; each chunk checked
  against the server-side per-visit COUNT; SHA256 and UTC times logged.
- A2 Read-only Arnor extract (streamed to stdout, nothing written on Arnor): the 7,101,947 alerts with the same
  columns, plus per-object EDP2 status and per-visit programme.
- A3 Reconcile by diaSourceId: in both / PPDB-only / Fink-only. Value identity over all shared columns. SSO cross-tab
  (is_sso vs null diaObjectId).
- A4 Explain PPDB-only rows: whole visits absent vs partial; processing delay; night, band, sky, S/N, reliability.
- Outputs: Table 1 rebuilt (month rows: Fink, PPDB, both, PPDB-only); Fig. 1 rebuilt plus a PPDB-only map.

## Stage B: direct rebuilds (Fig. 2a-c, Fig. 3, Fig. 6a)
- Fig. 2b and 6a with current PPDB association (in-window rows per diaObjectId). EDP2 status inherited through the
  delivered detections: pure, mixed, unknown. Wilson intervals.

## Stage C: Fig. 9c transient colours from PPDB
- Same rules as the paper (night = floor(MJD_TAI − 0.5); g, r, i; psfFlux > 0, S/N ≥ 5; inverse-variance nightly
  means; best night by highest weakest-band S/N; outside bulge/plane).
- Compare object sets and paired colours.

## Stage D: Fig. 12 flares
- Rebuild R_u, R_g from PPDB. For the 8 objects with R_u ≥ 10: PPDB detection history plus forced photometry.
- Criteria: F1 R ≥ 10 detections inside one night; F2 other nights' forced flux consistent with zero; F3 flare bluer
  than redder bands.

## Not rebuilt
2d, 4, 5, 7, 8, 10, 11, 13, 15 (EDP2/Fink-label/schematic). Covered by the value-identity check where inputs are
alert quantities.
