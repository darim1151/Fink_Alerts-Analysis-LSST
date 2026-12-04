"""F1: independent recount of the headline numbers with DuckDB SQL directly on the saved parquet files.

It does not import common.py or any stage script. It reads the A1 snapshot (not a3_merged), the A2 Fink extract,
the A2 object table, and compares with checks/*_results.json. Prints mismatches; writes checks/f1_recount.json.
"""
import json
from pathlib import Path
import duckdb

H = Path(__file__).resolve().parents[1]
db = duckdb.connect()
db.execute("SET TimeZone = 'UTC'")  # strftime on timestamps must not use the Mac's local zone
db.execute(f"CREATE VIEW p AS SELECT * FROM read_parquet('{H}/ppdb/a1_diasource_window.parquet')")
db.execute(f"CREATE VIEW f AS SELECT * FROM read_parquet('{H}/arnor/a2_sources.parquet')")
db.execute(f"CREATE VIEW o AS SELECT * FROM read_parquet('{H}/arnor/a2_objects.parquet')")
q = lambda s: db.execute(s).fetchall()
one = lambda s: q(s)[0][0]
A = json.loads((H / "checks/a3_results.json").read_text())
B = json.loads((H / "checks/b1_results.json").read_text())
C = json.loads((H / "checks/c1_results.json").read_text())
D = json.loads((H / "checks/d1a_results.json").read_text())
got, want = {}, {}

def chk(k, g, w):
    got[k], want[k] = g, w

chk("ppdb_rows", one("SELECT count(*) FROM p"), A["ppdb_rows"])
chk("both", one("SELECT count(*) FROM p JOIN f ON p.diaSourceId = f.source_id"), A["set_counts"]["both"])
chk("ppdb_only", one("SELECT count(*) FROM p ANTI JOIN f ON p.diaSourceId = f.source_id"), A["set_counts"]["ppdb_only"])
chk("fink_only", one("SELECT count(*) FROM f ANTI JOIN p ON p.diaSourceId = f.source_id"), A["set_counts"].get("fink_only", 0))
chk("psfFlux_exact", one("SELECT count_if(p.psfFlux = f.psf_flux) FROM p JOIN f ON p.diaSourceId = f.source_id"),
    A["value_identity"]["psfFlux"]["exactly_equal"])
chk("dia_object_different", one("""SELECT count(*) FROM p JOIN f ON p.diaSourceId = f.source_id
    WHERE f.population='DIA' AND NOT p.diaObjectId_null AND p.diaObjectId <> f.dia_object_id"""), A["dia_object_different"])
db.execute("""CREATE TEMP TABLE v AS SELECT visit, count(*) n, count(f.source_id) nf FROM p LEFT JOIN f
    ON p.diaSourceId = f.source_id GROUP BY visit""")
for s, cond in [("visit_absent", "nf = 0"), ("partial", "nf > 0 AND nf < n"), ("complete", "nf = n")]:
    chk(f"visits_{s}", one(f"SELECT count(*) FROM v WHERE {cond}"), A["visits"].get(s, {}).get("visits", 0))
    chk(f"rows_{s}", int(one(f"SELECT coalesce(sum(n),0) FROM v WHERE {cond}")), A["visits"].get(s, {}).get("rows", 0))
# month table from TAI -> UTC by subtracting 37 s
for m, r in A["table1"].items():
    if m == "total":
        continue
    g = q(f"""SELECT count(*), count(f.source_id) FROM p LEFT JOIN f ON p.diaSourceId = f.source_id
        WHERE strftime(to_timestamp((p.midpointMjdTai - 40587) * 86400 - 37), '%Y-%m') = '{m}'""")[0]
    chk(f"t1_{m}_ppdb", g[0], r["ppdb"]); chk(f"t1_{m}_both", g[1], r["both"])
# Fig. 6a step 3: objects, and pure-unmatched objects with SQL inheritance
db.execute("""CREATE TEMP TABLE inh AS SELECT p.diaObjectId, count(DISTINCT o.matched_1arcsec) k,
    bool_and(NOT o.matched_1arcsec) allun FROM p JOIN f ON p.diaSourceId = f.source_id AND f.population = 'DIA'
    JOIN o ON o.dia_object_id = f.dia_object_id WHERE NOT p.diaObjectId_null GROUP BY 1""")
chk("step3_objects", one("SELECT count(DISTINCT diaObjectId) FROM p WHERE NOT diaObjectId_null"), B["3_ppdb_all_rows"]["objects"])
chk("step3_unmatched_pure", one("SELECT count_if(k = 1 AND allun) FROM inh"), B["3_ppdb_all_rows"]["unmatched_lo"])
chk("step2_objects", one("""SELECT count(DISTINCT p.diaObjectId) FROM p JOIN f ON p.diaSourceId = f.source_id
    WHERE f.population='DIA' AND NOT p.diaObjectId_null"""), B["2_ppdb_assoc_delivered"]["objects"])
# Fig. 9c: SQL version of the same-night rule on PPDB rows (all objects, before field/inheritance split)
cut = "" if C["variant_matching_paper"][0] == "no_mag_cut" else "AND psfFlux > pow(10, (31.4 - 23) / 2.5)"
chk("fig9c_ppdb_selected_all", one(f"""WITH g AS (SELECT diaObjectId, floor(midpointMjdTai - 0.5) night, band,
      sum(psfFlux / psfFluxErr^2) / sum(1 / psfFluxErr^2) fl, 1 / sqrt(sum(1 / psfFluxErr^2)) er
      FROM p WHERE NOT diaObjectId_null AND band IN ('g','r','i') AND psfFlux > 0 AND psfFluxErr > 0
      AND psfFlux / psfFluxErr >= 5 {cut} GROUP BY ALL),
    n AS (SELECT diaObjectId, night FROM g GROUP BY ALL HAVING count(*) = 3)
    SELECT count(DISTINCT diaObjectId) FROM n"""), C["ppdb_all_selected"])
db.execute("""CREATE TEMP TABLE inh2 AS SELECT p.diaObjectId, count(DISTINCT coalesce(o.morph, -9)) km,
    count(DISTINCT coalesce(o.m_g - o.m_i, -99)) kg, any_value(o.morph) morph, any_value(o.m_g - o.m_i) gi
    FROM p JOIN f ON p.diaSourceId = f.source_id AND f.population = 'DIA'
    JOIN o ON o.dia_object_id = f.dia_object_id WHERE NOT p.diaObjectId_null GROUP BY 1""")
for b in "ug":
    r = q(f"""SELECT count(*), count(DISTINCT p.diaObjectId), count_if(1 + psfFlux / templateFlux >= 10)
        FROM p JOIN inh2 USING (diaObjectId) WHERE band = '{b}' AND km = 1 AND kg = 1 AND morph = 0 AND gi > 2
        AND templateFlux > 0 AND templateFluxErr > 0 AND templateFlux / templateFluxErr >= 5""")[0]
    chk(f"fig12_{b}_red_alerts", r[0], D[f"ppdb_{b}"]["red_alerts"])
    chk(f"fig12_{b}_red_objects", r[1], D[f"ppdb_{b}"]["red_objects"])
    chk(f"fig12_{b}_R10_alerts", r[2], D[f"ppdb_{b}"]["R10_alerts"])
# Stage D persistence from the saved forced photometry, in SQL
Dr = json.loads((H / "checks/d1b_results.json").read_text())
db.execute(f"CREATE VIEW fs AS SELECT * FROM read_parquet('{H}/ppdb/d1/forced_flux.parquet')")
db.execute(f"CREATE VIEW g AS SELECT * FROM read_csv('{H}/tables/t_d_groups_amended.csv', types={{'diaObjectId': 'BIGINT'}})")
per = q("""WITH nb AS (SELECT diaObjectId, floor(midpointMjdTai - 0.5) night, band,
      sum(psfFlux / psfFluxErr^2) / sqrt(sum(1 / psfFluxErr^2)) snr FROM fs
      WHERE isfinite(psfFlux) AND isfinite(psfFluxErr) AND psfFluxErr > 0 GROUP BY ALL),
    nn AS (SELECT diaObjectId, night, max(snr) s FROM nb GROUP BY ALL),
    x AS (SELECT g.diaObjectId, g."group" grp, count(*) n, avg((s >= 3)::INT) pers FROM g JOIN nn USING (diaObjectId)
      WHERE abs(night - g.peak_night) BETWEEN 1 AND 30 AND g.testable GROUP BY ALL)
    SELECT grp, count(*), median(pers) FROM x GROUP BY grp ORDER BY grp""")
for grp, n, med in per:
    chk(f"persistence_{grp}_n", n, Dr["by_group"][grp]["testable"])
    chk(f"persistence_{grp}_median", round(med, 9), round(Dr["by_group"][grp]["median_persistence"], 9))
bad = {k: (got[k], want[k]) for k in got if got[k] != want[k]}
(H / "checks/f1_recount.json").write_text(json.dumps({"checked": len(got), "mismatches": bad,
                                                       "values": {k: [got[k], want[k]] for k in got}}, indent=1, default=str))
print(len(got), "checked;", len(bad), "mismatches", bad)
