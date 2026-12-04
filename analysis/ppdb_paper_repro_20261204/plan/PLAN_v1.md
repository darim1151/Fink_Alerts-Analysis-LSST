# Trial 1 plan (draft, superseded by PLAN_v3.md)

Goal: reproduce paper-6 figures from Rubin PPDB alone and quantify agreement.

## Figure triage
| Figure | PPDB can rebuild it? | Plan |
|---|---|---|
| 1 sky maps | yes (DiaSource ra/dec; null diaObjectId = SSO) | rebuild both maps |
| 2a-c band counts, alerts/object, diff mags | yes | rebuild |
| 2d EDP2 mags | no (EDP2) | skip |
| 3 S/N vs mag | yes | rebuild |
| 4 schematic | n/a | skip |
| 5, 8, 10, 11 | need EDP2 | rebuild with EDP2 values joined by diaObjectId |
| 6, 7, Table 3 | need EDP2 match | rebuild by joining PPDB diaObjectId to the EDP2 match table |
| 9c transient colours | yes | rebuild |
| 12 M-dwarf flares | yes | rebuild |
| 13 CATS | no (Fink labels) | skip |
| 14 AT 2026fcc | done (Phase 1) | reuse |
| 15 EDP2 neighbourhood | no | skip |

## Steps
1. Download all PPDB DiaSource rows with midpointMjdTai in [61096, 61235).
2. Rebuild every reproducible figure with the paper's code paths, swapping the input table.
3. Overplot paper and PPDB versions.
