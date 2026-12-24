"""Evidence and offline charts for the fixed clean-v1 workbook."""
from pathlib import Path
import json
import pandas as pd
from clean_data import digest, dump

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'data/processed/analysis-v1'
DOC = ROOT/'docs/analysis'
JOB = '6be068c4e74275ca8ed9975805e2f763Em'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def chart(name, title, rows, unit):
    width = 760
    height = 76 + 42*len(rows)
    scale = 410 / max(max(v for _, v in rows), 0.0001)
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="#f6f9fc"/>',
             '<g font-family="Microsoft YaHei, sans-serif" font-size="15" fill="#173354">',
             f'<text x="22" y="32" font-weight="bold" font-size="18">{title}</text>']
    for i, (label, value) in enumerate(rows):
        y = 55 + i*42
        w = value*scale
        color = ['#256598', '#118476'][i % 2]
        lines += [f'<text x="22" y="{y+17}">{label}</text>',
                  f'<rect x="195" y="{y}" rx="4" width="{w}" height="23" fill="{color}"/>',
                  f'<text x="{205+w}" y="{y+17}">{value:.3f} {unit}</text>']
    (DOC/f'{name}.svg').write_text('\n'.join(lines+['</g></svg>']), encoding='utf8')


def case(i, title, body, frames):
    key = f'case_{i:02d}'
    rows = '\n'.join(f'|{label}|{len(x):,}|'+ '、'.join(map(str,x.source_row.head(3)))+'|'
                     for label,x in frames.items())
    (DOC/f'{key}.md').write_text(f"""# {title}

{body}

![{title}]({key}.svg)

## 来源与复现

clean-v1 / analysis-v1，保留全部发布记录。表中行号对应 JobWanted.xlsx 的 second_data，包含表头。示例行用于定位，统计使用整组数据。

|样本|行数|示例行号|
|---|---:|---|
{rows}

在项目根目录执行 `python scripts/analyze_cases.py`。筛选条件见上文，未舍入结果见 `data/processed/analysis-v1/case_checks.json`。
""", encoding='utf8')


def standardize(a,b):
    stats = [x.groupby('company_type').salary_mid.agg(['size','mean']) for x in (a,b)]
    keys = stats[0].index.intersection(stats[1].index)
    keys = keys[(stats[0].loc[keys,'size'] >= 30) & (stats[1].loc[keys,'size'] >= 30)]
    if not len(keys):
        raise ValueError('No comparable industries')
    pooled = sum(t.loc[keys,'size'] for t in stats)
    weights = pooled / pooled.sum()
    return keys, [float(t.loc[keys,'mean'].dot(weights)) for t in stats]


def run():
    source = OUT.parent/'clean-v1/jobs_clean.parquet'
    m = read(OUT/'analysis_manifest.json')
    assert digest(source) == m['source_parquet_sha256'] == read(source.parent/'manifest.json')['output_sha256']
    for name, sha in m['file_sha256'].items():
        assert digest(OUT/name) == sha
    d = pd.read_parquet(source)
    valid = d.salary_status.eq('valid_range') & d.salary_unit.eq('K')
    assert valid.equals(d.salary_mid.notna())
    checks = dict(data_version=m['data_version'], analysis_version=m['analysis_version'],
                  source_parquet_sha256=digest(source))
    jobs = d.groupby('job_title').agg(records=('record_id','size'), cities=('city','nunique'),
                companies=('company','nunique'), valid=('salary_mid','count'), median=('salary_mid','median'))
    jobs['valid_rate'] = jobs.valid/jobs.records
    jobs['label'] = [f'J{i:06d}' for i in range(1,len(jobs)+1)]
    jobs.to_csv(OUT/'job_index.csv',encoding='utf-8-sig')
    high = d[d.salary_mid > d.salary_mid.quantile(.99)]
    high[['record_id','salary_raw','salary_mid']].to_csv(OUT/'high_salary_review.csv', index=False)
    checks['p99'] = float(d.salary_mid.quantile(.99))
    checks['high_count'] = len(high)
    checks['sensitivity'] = [dict(records=len(x),valid=int(x.salary_mid.count()),median=float(x.salary_mid.median()),
                                 mean=float(x.salary_mid.mean())) for x in (d,d[~d.is_extra_duplicate])]

    cities = ['F047','P949']
    groups = [d[valid & d.city.eq(c)] for c in cities]
    keys, adj = standardize(*groups)
    common = [x[x.company_type.isin(keys)] for x in groups]
    raw = [float(x.salary_mid.mean()) for x in groups]
    before = [float(x.salary_mid.mean()) for x in common]
    gap = before[0]-before[1]
    after = adj[0]-adj[1]
    checks['industry'] = dict(cities=cities, industries=keys.tolist(), all_means=raw,
                              common_n=list(map(len,common)), common_means=before, adjusted=adj)
    chart('case_01','两地有效报价均值  ·  共同样本按行业重新加权',
          [(c+'  '+name,v) for name,values in [('全部',raw),('共同行业',before),('统一权重',adj)]
           for c,v in zip(cities,values)],'K')
    case(1,'统一行业占比后，两地报价还差多少？',f"""选择发布量最高的 F047 和 P949，按前者减后者计算差额。全部有效 K 报价中点的均值分别为 {raw[0]:.3f}K 和 {raw[1]:.3f}K。均值便于按行业分解，不能与页面中位数直接对比。

仅保留两地各有至少 30 条有效报价的 {len(keys)} 个行业，覆盖率分别为 {len(common[0])/len(groups[0]):.1%} 和 {len(common[1])/len(groups[1]):.1%}。先在这个共同样本中计算均值差，再以两地合计的行业记录占比为权重，对各地行业内均值加权。

差额由 {gap:+.3f}K 变为 {after:+.3f}K，绝对差距{'缩小' if abs(after)<abs(gap) else '扩大'}了 {abs(abs(gap)-abs(after)):.3f}K。该比较只调整行业构成。职位组合、极端报价及未纳入的行业都可能影响结果，不能推断地区因果效应。""",
         dict(zip(['F047 有效','P949 有效','F047 共同','P949 共同'],groups+common)))

    job = d[d.job_title.eq(JOB)]
    rows, frames, bars = [], {}, []
    checks['strata'] = []
    for city in ['S959','B170']:
        x = job[job.city.eq(city)]
        y = x[x.education.eq('GI') & x.experience.eq('Eas') & x.salary_mid.notna()]
        assert len(y)>=30
        q = y.salary_mid.quantile([.25,.5,.75]).tolist()
        gi = float(x.education.eq('GI').mean())
        eas = float(x.experience.eq('Eas').mean())
        frames[city] = x
        frames[city+' 分层有效'] = y
        bars.append((city+'  GI / Eas',q[1]))
        rows.append(f'|{city}|{len(x)}|{gi:.2%}|{eas:.2%}|{len(y)}|{q[0]:g}|{q[1]:g}|{q[2]:g}|')
        checks['strata'].append(dict(job_title=JOB,city=city,education='GI',experience='Eas',
                                     total=len(x),gi=gi,eas=eas,valid=len(y),quartiles=q))
    chart('case_02','固定职位、学历和经验后的报价中位数',bars,'K')
    chart('profile','同一职位在两地的类别占比',[(s['city']+'  '+k,100*s[k]) for k in ['gi','eas']
          for s in checks['strata']],'%')
    case(2,'同一职位在两地的学历、经验与报价有何差异？',f"""职位 `{JOB}`（{jobs.loc[JOB,'label']}）共 {len(job):,} 条，覆盖 {job.city.nunique()} 地、{job.company.nunique()} 家企业。主要行业为 {job.company_type.mode()[0]}，有效报价率 {job.salary_mid.notna().mean():.2%}。选取该职位发布最多的两个地区。

![类别占比](profile.svg)

|地区|全部|GI 占比|Eas 占比|分层有效数|Q1 (K)|中位数 (K)|Q3 (K)|
|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

两个占比分别以本地该职位的全部记录为分母，可以重叠。报价进一步固定 education=GI 且 experience=Eas，只保留有效 K 区间。S959 中位数减 B170 为 {bars[0][1]-bars[1][1]:g}K。四分位数按线性插值计算。行业与企业构成仍可能不同，类别代码没有高低含义。""",frames)

    top = m['distance_candidates'][:2]
    frames, rows, bars = {}, [], []
    checks['concentration'] = []
    for code in top:
        x = d[d.job_title.eq(code)]
        counts = x.company.value_counts()
        label = jobs.loc[code,'label']
        share = float(counts.head(10).sum()/len(x))
        frames[label] = x
        rows.append(f'|{label}|{len(x)}|{len(counts)}|{counts.iloc[0]}|{counts.head(10).sum()}|{share:.3%}|')
        bars.append((label,100*share))
        checks['concentration'].append(dict(job_title=code,n=len(x),companies=len(counts),top10_share=share))
    chart('case_03','各职位发布量前十家企业的合计份额',bars,'%')
    case(3,'发布最多的两个职位是否依赖少数企业？',f"""按全样本发布量选前两名。对每个职位单独按企业汇总，前十家发布量之和除以该职位总记录数。同频企业互换不影响合计。

|职位|发布数|企业数|单家最大|前十合计|前十占比|
|---|---:|---:|---:|---:|---:|
{chr(10).join(rows)}

{bars[0][0]} 对应 `{top[0]}`，{bars[1][0]} 对应 `{top[1]}`。

两者前十家合计占比均低于 1%。按企业代码观察，发布来源分散。企业代码可能无法识别关联公司，也没有实际招聘人数、应聘者或成交数据，不能由此判断人才短缺。""",frames)
    pair = read(OUT/'job_distance.json')['components'][0]
    sim = next(x['items'][0] for x in read(OUT/'region_similarity.json')['regions'] if x['city']=='F047')
    checks.update(distance=pair,similar_to_F047=sim)
    chart('distance','发布量前两位职位的五项距离',[(k,pair[v]) for k,v in zip(
        ['行业','地区','学历','经验','报价'],['industry','region','education','experience','salary'])],'')
    for name, filters in [('or_and',dict(city=cities,company_type=['type_BLfSmG'])),
                          ('upper',dict(education=['GI'])),('mixed',dict(education=['Gi'])),
                          ('no_salary',dict(job_title=[jobs[jobs.valid.eq(0)].index[0]]))]:
        x = d
        for col, values in filters.items():
            x = x[x[col].isin(values)]
        checks[name] = dict(filters=filters,total_records=len(x),salary_valid_count=int(x.salary_mid.count()),
                            salary_median=float(x.salary_mid.median()) if x.salary_mid.count() else None)
    dump(OUT/'case_checks.json', checks)
    for city in ['F047',sim['city']]:
        x=d[d.city.eq(city)]
        print(city,len(x),x.company.nunique(),x.company_type.value_counts().head(2),x.job_title.mode()[0],x.salary_mid.median())

if __name__ == '__main__':
    run()
