"""Build compact clean-v1 aggregates. Run from the frontend directory with data dependencies."""
import hashlib
import json
from pathlib import Path

import pandas as pd

root = Path(__file__).resolve().parents[1]
data = root.parent / 'data/processed'
source = data / 'clean-v1/jobs_clean.parquet'
cases = json.loads((data / 'analysis-v1/case_checks.json').read_text(encoding='utf8'))
if hashlib.sha256(source.read_bytes()).hexdigest() != cases['source_parquet_sha256']:
    raise ValueError("Case results do not match the cleaning output")
df = pd.read_parquet(source)
valid = df.salary_status.eq('valid_range') & df.salary_unit.eq('K')
bins = [0, 3, 6, 9, 12, 15, 18, 21, 24, float('inf')]


def histogram(frame):
    return pd.cut(frame.salary_mid, bins, right=False).value_counts(sort=False).tolist()


industries = df.company_type.value_counts().index.tolist()
by_city = pd.crosstab(df.city, df.company_type).reindex(columns=industries)
labels = pd.read_csv(data / 'analysis-v1/job_index.csv').set_index('job_title').label
candidates = json.loads((data / 'analysis-v1/analysis_manifest.json').read_text())['distance_candidates']
sample = df[valid]
totals = df.groupby('job_title').company.nunique()
groups = sample.groupby('city').groups
out = {
    'version': cases['data_version'],
    'industries': industries,
    'cities': {city: {'industry': row.tolist(), 'hist': histogram(sample.loc[groups.get(city, [])])}
               for city, row in by_city.iterrows()},
    'jobs': {job: {'label': labels[job], 'companies': int(totals[job]),
                   'hist': histogram(sample[sample.job_title == job])} for job in candidates},
}
assert len(out['cities']) == df.city.nunique()
assert sum(sum(x['hist']) for x in out['cities'].values()) == valid.sum()
assert sum(sum(x['industry']) for x in out['cities'].values()) == len(df)
(root / 'src/snapshot.json').write_text(json.dumps(out, separators=(',', ':')), encoding='utf8')
