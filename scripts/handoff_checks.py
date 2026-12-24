"""Generate A's numerical expectations without modifying the API contract."""
import json
from pathlib import Path
import pandas as pd
from clean_data import digest, dump
from build_profiles import salary_summary

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'data/processed/analysis-v1'
CLEAN = OUT.parent/'clean-v1'


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def regions(frame):
    for city, part in frame.groupby('city',sort=True):
        stats = salary_summary(part)
        n = stats.pop('valid_count')
        yield dict(city=city,total_records=len(part),company_count=int(part.company.nunique()),
                   salary_valid_count=n,small_sample=n<30,salary=stats if n else None)


def run():
    manifest = read(OUT/'analysis_manifest.json')
    src = CLEAN/'jobs_clean.parquet'
    sha = digest(src)
    for file in [OUT/'case_checks.json', OUT/'source_audit.json', CLEAN/'manifest.json', OUT/'analysis_manifest.json']:
        meta = read(file)
        if meta.get('source_parquet_sha256',meta.get('output_sha256'))!=sha:
            raise ValueError(file)
    for name, expected in manifest['file_sha256'].items():
        if digest(OUT/name)!=expected:
            raise ValueError(name)
    d = pd.read_parquet(src)
    matrix = read(OUT/'job_distance.json')
    similar = read(OUT/'region_similarity.json')
    titles = matrix['job_titles'][:2]
    results = {}
    for key, filters in [('AC-03',dict(city=['F047','P949'],company_type=['type_BLfSmG'])),
                         ('AC-06',dict(education=['Gi']))]:
        part = d
        for col,values in filters.items():
            part = part[part[col].isin(values)]
        results[key] = dict(filters=filters,items=list(regions(part)))
    results['AC-09'] = dict(job_titles=titles,matrix=[row[:2] for row in matrix['matrix'][:2]],
                           components=[p for p in matrix['components'] if [p['left'],p['right']]==titles],
                           method=matrix['method'],analysis_version=manifest['analysis_version'])
    results['AC-10'] = dict(city='F047',items=next(r['items'][:5] for r in similar['regions'] if r['city']=='F047'),
                           method=similar['method'],analysis_version=manifest['analysis_version'])
    sample = pd.read_csv(OUT/'manual_review_100.csv')
    ids = list(sample.groupby('salary_status').record_id.first())
    ids += [d.loc[d.is_extra_duplicate,'record_id'].iloc[0],d.loc[d.salary_mid.idxmax(),'record_id']]
    ids += sample.loc[~sample.record_id.isin(ids),'record_id'].head(10-len(ids)).tolist()
    results['h2_records'] = json.loads(d.set_index('record_id',drop=False).loc[ids].to_json(orient='records'))
    dump(OUT/'handoff_checks.json',dict(data_version=manifest['data_version'],source_parquet_sha256=sha,**results))
    files = [p for folder in [CLEAN,OUT] for p in folder.iterdir() if p.is_file() and
             p.name not in ('manual_review_100.csv','reviewed_100.csv','handoff_hashes.json')
             and p.suffix in ('.json','.parquet','.csv') and not p.name.startswith('reviewed_')]
    dump(OUT/'handoff_hashes.json',{p.relative_to(ROOT).as_posix():digest(p) for p in sorted(files)})


if __name__=='__main__':
    run()
