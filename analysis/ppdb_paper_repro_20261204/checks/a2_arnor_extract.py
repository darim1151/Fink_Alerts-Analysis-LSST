"""A2 (read-only on Arnor; pipe with `python -B - MODE`): stream a parquet of the delivered alerts or of the
per-object EDP2 status to stdout. Nothing is written on Arnor. One JSON line of counts goes to stderr.

MODE=sources: the 7,101,947 delivered alerts (DIA and SSO), the columns the PPDB also has.
MODE=objects: per Fink DIAObject, EDP2 match status, r_extendedness, g/r/i cModel magnitudes (paper rules:
unflagged, flux > 0, S/N >= 5, ZP 31.4) and the programme field label.
"""
import json, sys
import duckdb, pyarrow.parquet as pq
mode = sys.argv[1]
root = '/astro/store/shire/FINK'
db = duckdb.connect(':memory:', config={'threads': 16, 'memory_limit': '48GB', 'temp_directory': ''})
db.execute(f"ATTACH '{root}/data/processed/final-five-window-analytics-20261006-v1/analytics.duckdb' AS f (READ_ONLY)")
S = {'mode': mode, 'duckdb': duckdb.__version__}
if mode == 'sources':
    S['columns'] = [r[0] for r in db.execute("DESCRIBE f.sources").fetchall()]
    t = db.execute("""SELECT source_id, dia_object_id, population, is_sso, band, observation_mjd_tai, ra_deg, dec_deg,
        psf_flux, psf_flux_err, snr, science_flux, science_flux_err, template_flux, template_flux_err, reliability
        FROM f.sources ORDER BY source_id""").fetch_arrow_table()
    S['rows'] = t.num_rows
    S['by_population'] = db.execute("SELECT population, is_sso, count(*), count(DISTINCT dia_object_id) FROM f.sources GROUP BY ALL ORDER BY ALL").fetchall()
else:
    cross = f'{root}/outputs/edp2-crossmatch-20261116-v1'
    phot = f'{root}/outputs/notebooks-paper-20261015-v2/01_template_colours/tables/dia_object_template_photometry.parquet'
    cols = []
    for b in 'gri':
        fl, e = f'cm.{b}_cModelFlux::DOUBLE', f'cm.{b}_cModelFluxErr::DOUBLE'
        cols.append(f"""CASE WHEN cm.{b}_cModel_flag=false AND isfinite({fl}) AND isfinite({e}) AND {fl}>0 AND {e}>0
            AND {fl}/{e}>=5 THEN 31.4-2.5*log10({fl}) END AS m_{b}""")
    t = db.execute(f"""SELECT m.dia_object_id, m.ra, m.dec, m.matched_1arcsec, m.inside_edp2, m.sep_arcsec,
        CASE WHEN m.matched_1arcsec AND m.r_extendedness_flag=false AND m.r_extendedness IN (0,1)
             THEN m.r_extendedness::INT END AS morph, p.field, {','.join(cols)}
        FROM read_parquet('{cross}/edp2_match_one_per_object.parquet') m
        JOIN read_parquet('{phot}') p USING (dia_object_id)
        LEFT JOIN read_parquet('{cross}/edp2_cmodel_1arcsec.parquet') cm USING (dia_object_id)
        ORDER BY m.dia_object_id""").fetch_arrow_table()
    S['rows'] = t.num_rows
pq.write_table(t, sys.stdout.buffer, compression='zstd')
print(json.dumps(S, default=str), file=sys.stderr)
