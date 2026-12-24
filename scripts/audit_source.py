"""Independent check of the observed clean-v1 formats against the workbook."""
from decimal import Decimal
from pathlib import Path
import json
import pandas as pd
from clean_data import digest, dump

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ['salary_status','salary_unit','salary_lower','salary_upper','salary_mid','pay_months']


def expected(text):
    if text == '面议':
        return ('unparsed',None,None,None,None,None)
    if text == '6K以上':
        return ('one_sided','K',None,None,None,None)
    if text.endswith(('元/天','元/周','元/时','元/月','元/单')):
        return ('unsupported_unit','other',None,None,None,None)
    interval, sep, bonus = text.partition('·')
    if not interval.endswith('K') or (sep and not bonus.endswith('薪')):
        raise ValueError(text)
    lo, hi = map(Decimal, interval[:-1].split('-'))
    months = int(bonus[:-1]) if sep else None
    if not 0 < lo <= hi or (sep and months <= 0):
        raise ValueError(text)
    return ('valid_range','K',float(lo),float(hi),float((lo+hi)/2),months)


def run(root):
    src = root/'data/JobWanted.xlsx'
    clean = root/'data/processed/clean-v1'
    out = clean.parent/'analysis-v1'
    m = json.loads((clean/'manifest.json').read_text())
    path = clean/'jobs_clean.parquet'
    if digest(src) != m['source_sha256'] or digest(path) != m['output_sha256']:
        raise ValueError('Unexpected input hash')
    raw = pd.read_excel(src, sheet_name=m['source_sheet'], dtype=str, keep_default_na=False)
    raw.rename(columns={'salary':'salary_raw'},inplace=True)
    d = pd.read_parquet(path)
    if len(d) != len(raw) or len(raw) != m['raw_count']:
        raise ValueError('Row count changed')
    for col in raw:
        pd.testing.assert_series_equal(raw[col],d[col],check_dtype=False)
    rows = pd.Series(range(2,len(d)+2))
    ids = m['source_sha256'][:12]+':'+m['source_sheet']+':'+rows.astype(str)
    for col, values in [('source_row',rows),('record_id',ids),('is_extra_duplicate',raw.duplicated())]:
        pd.testing.assert_series_equal(values,d[col],check_names=False,check_dtype=False)
    mapping = {s:expected(s) for s in raw.salary_raw.unique()}
    for i,col in enumerate(FIELDS):
        values = raw.salary_raw.map({k:v[i] for k,v in mapping.items()})
        if i>=2:
            values = values.astype(float)
            actual = d[col].astype(float)
        else:
            actual = d[col]
        pd.testing.assert_series_equal(values,actual,check_names=False,check_dtype=False,
                                       check_exact=False,rtol=0,atol=1e-8)
    review = pd.read_csv(out/'manual_review_100.csv')
    if len(review)!=100 or review.record_id.nunique()!=100:
        raise ValueError('Review selection changed')
    x = d.set_index('record_id',drop=False).loc[review.record_id].reset_index(drop=True)
    pd.testing.assert_frame_equal(x,review[list(d)],check_dtype=False)
    check = x[['source_row','salary_raw',*FIELDS,'record_id']].copy()
    check['source_salary'] = raw.salary_raw.iloc[x.source_row-2].to_numpy()
    check['auto_check'] = '一致'
    dump(out/'source_sample.json',json.loads(check.to_json(orient='records')))
    other = raw.salary_raw[raw.salary_raw.str.contains('元/')]
    high = d.salary_mid.quantile(.99)
    result = dict(source_sha256=m['source_sha256'],output_sha256=m['output_sha256'],
        records=len(d),patterns=len(mapping),verified_columns=d.columns.tolist(),
        status=d.salary_status.value_counts().to_dict(),other_units=other.str.split('元/').str[-1].value_counts().to_dict(),
        review_selection=x.salary_status.value_counts().to_dict(),bonus_count=int(d.pay_months.count()),
        above_p99=int((d.salary_mid>high).sum()),max_mid=float(d.salary_mid.max()),
        max_rows=d.loc[d.salary_mid.eq(d.salary_mid.max()),'source_row'].tolist())
    dump(out/'source_audit.json',result)
    print(result)


if __name__=='__main__':
    run(ROOT)
