"""Global analysis-v1 artifacts. No real-world code interpretation."""
from pathlib import Path
import argparse
import json
from math import fsum
import numpy as np
import pandas as pd
from clean_data import dump, digest

DIMENSIONS={'industry':'company_type','region':'city','education':'education','experience':'experience'}

def tv(left,right):
    keys=set(left)|set(right)
    return fsum(abs(left.get(k,0)-right.get(k,0)) for k in keys)/2

def distribution(series):
    values=series.fillna('__NULL__').value_counts()
    return {str(k):float(v/len(series)) for k,v in values.items()} if len(series) else {}

def salary_summary(frame):
    values=frame.loc[frame.salary_status.eq('valid_range') & frame.salary_unit.eq('K'),'salary_mid'].dropna()
    result={'valid_count':len(values)}
    for key,q in [('min',0),('q1',.25),('median',.5),('q3',.75),('max',1)]:
        result[key]=float(values.quantile(q,interpolation='linear')) if len(values) else None
    return result

def profile(code,frame,key):
    return {key:code,'total_records':len(frame),'company_count':int(frame.company.nunique()),
            'salary':salary_summary(frame),
            'city_count':int(frame.city.nunique()),
            'salary_valid_rate':float((frame.salary_status.eq('valid_range') & frame.salary_unit.eq('K')).mean()),
            'distributions':{col:{'denominator':len(frame),'items':[
                {'value':None if k=='__NULL__' else k,'count':int(v),'share':float(v/len(frame))}
                for k,v in frame[col].fillna('__NULL__').value_counts().items()]}
                for col in DIMENSIONS.values() if col!=key}}

def run(root):
    source=root/'data/processed/clean-v1/jobs_clean.parquet'
    parent=json.loads((source.parent/'manifest.json').read_text(encoding='utf-8'))
    if digest(source)!=parent['output_sha256']:
        raise ValueError('Parquet hash differs from clean manifest')
    df=pd.read_parquet(source)
    out=root/'data/processed/analysis-v1'
    docs=root/'docs/analysis'
    docs.mkdir(parents=True,exist_ok=True)
    counts=df.job_title.value_counts().rename_axis('job_title').reset_index(name='total_records')
    counts=counts.sort_values(['total_records','job_title'],ascending=[False,True])
    valid=df[df.salary_status.eq('valid_range') & df.salary_unit.eq('K')]
    vc=valid.job_title.value_counts()
    counts['salary_valid_count']=counts.job_title.map(vc).fillna(0).astype(int)
    candidates=counts.loc[counts.salary_valid_count.ge(30),'job_title'].head(20).tolist()
    lower,upper=valid.salary_mid.quantile([.05,.95],interpolation='linear').tolist()
    if not np.isfinite(upper-lower) or upper<=lower:
        raise ValueError('Invalid fixed global salary reference')
    frames={code:df[df.job_title.eq(code)] for code in candidates}
    profiles=[profile(code,frames[code],'job_title') for code in candidates]
    maps={code:{name:distribution(frames[code][col]) for name,col in DIMENSIONS.items()} for code in candidates}
    medians={item['job_title']:item['salary']['median'] for item in profiles}
    matrix=np.zeros((len(candidates),len(candidates)))
    components=[]
    for i,left in enumerate(candidates):
        for j in range(i+1,len(candidates)):
            right=candidates[j]
            parts={name:tv(maps[left][name],maps[right][name]) for name in DIMENSIONS}
            parts['salary']=min(abs(medians[left]-medians[right])/(upper-lower),1.0)
            total=sum(parts.values())/5
            matrix[i,j]=matrix[j,i]=total
            components.append(dict(left=left,right=right,**parts,total=total))
    method={'name':'mean_total_variation_and_salary','version':'1.0','dimensions':list(DIMENSIONS)+['salary'],
            'weights':{k:.2 for k in list(DIMENSIONS)+['salary']},
            'salary_reference':{'lower':lower,'upper':upper},'reference_scope':'global','min_salary_samples':30}
    dump(out/'job_distance.json',{'data_version':parent['data_version'],'analysis_version':'analysis-v1',
        'job_titles':candidates,'matrix':matrix.tolist(),'components':components,'method':method})
    dump(out/'job_profiles.json',{'scope':'global','data_version':parent['data_version'],'items':profiles})
    region_frames={str(code):frame for code,frame in df.groupby('city',sort=True,dropna=True)}
    regions=sorted(region_frames)
    rmaps={code:distribution(region_frames[code].company_type) for code in regions}
    results=[]
    for code in regions:
        items=[{'city':other,'similarity':max(0.,min(1.,1-tv(rmaps[code],rmaps[other]))),
                'total_records':len(region_frames[other])} for other in regions if other!=code]
        items.sort(key=lambda item:(-item['similarity'],item['city']))
        results.append({'city':code,'items':items[:10]})
    dump(out/'region_similarity.json',{'scope':'global','data_version':parent['data_version'],
         'analysis_version':'analysis-v1','method':'1-TV，基于全局行业发布结构，不含薪资，不随筛选重算',
         'regions':results})
    dump(out/'region_profiles.json',{'scope':'global','data_version':parent['data_version'],
         'items':[profile(code,region_frames[code],'city') for code in regions]})
    assert np.allclose(matrix,matrix.T) and np.allclose(np.diag(matrix),0)
    assert matrix.min()>=0 and matrix.max()<=1
    for result in results:
        assert all(item['city']!=result['city'] for item in result['items'])
        assert all(0<=item['similarity']<=1 for item in result['items'])
    files=['job_distance.json','job_profiles.json','region_similarity.json','region_profiles.json']
    dump(out/'analysis_manifest.json',{'analysis_version':'analysis-v1','schema_version':'1.0',
        'data_version':parent['data_version'],'source_parquet_sha256':digest(source),'scope':'global',
        'duplicate_policy':'keep_all','distance_candidates':candidates,'candidate_rule':'top20 by record count, >=30 valid K salaries; ties by code',
        'salary_unit':'K','salary_reference':method['salary_reference'],'min_salary_samples':30,
        'file_sha256':{f:digest(out/f) for f in files}})
    # Review every distinct unsupported/unparsed format, plus deterministic row sample.
    special=df[~df.salary_status.eq('valid_range')].groupby('salary_raw',dropna=False).agg(
        count=('record_id','size'),status=('salary_status','first')).reset_index()
    special.sort_values(['status','count'],ascending=[True,False]).to_csv(out/'salary_review_queue.csv',index=False,encoding='utf-8-sig')
    review=pd.concat([df.groupby('salary_status').head(5),df.sample(100,random_state=20261118)]).drop_duplicates('record_id').head(100).copy()
    review['human_decision']=''
    review['review_notes']=''
    target = out/'manual_review_100.csv'
    if not target.exists():
        review.to_csv(target,index=False,encoding='utf-8-sig')
    elif pd.read_csv(target).record_id.tolist() != review.record_id.tolist():
        raise ValueError('Archive previous review sheet before replacing sample')
    (docs/'analysis_handoff.md').write_text('\n'.join([
        '# analysis-v1 算法交接','',f'输入 {len(df):,} 条记录；候选职位 {len(candidates)} 个；地区 {len(regions)} 个。',
        f'报价归一化参考 P05={lower:g}K，P95={upper:g}K。','',
        '## 周士博如何接入','',
        '- 先核对 analysis_manifest 的 data_version 与输入 Parquet 哈希。',
        '- 距离候选只限 distance_candidates；matrix 行列严格按 job_titles 顺序。',
        '- 选择 2～4 个候选职位时从矩阵截取对应子矩阵，同时返回对应 components。',
        '- region_similarity 为每地区前 10 个候选，接口按 limit 截取；不存在目标与空结果分别处理。',
        '- 所有产物均为全局基线，不可冒充过滤后的实时画像。job_profiles 只含20个基线候选；普通画像API仍需实时查询全量数据。',
        '- JSON 为算法数据结构，不是完整 HTTP 响应；请按协作契约包装 meta 和 data。','',
        '## 方法','',
        '职位类别距离为行业、地区、学历、经验各自总变差；薪资项为中位数差除以全局P95-P05并截断到1，五项等权。',
        '地区相似度仅采用行业占比的1-TV，和地理距离无关。缺失类别计入分母。',
        '样本较少的地区相似度不一定稳定，页面须显示记录量；候选频次筛选不代表现实职业重要性。','',
        '## 验证与未完成项','',
        '已自动检查矩阵对称、对角为0、数值范围、相似列表不含自己及源文件哈希。',
        'manual_review_100.csv 为待人工标注样本，尚未完成人工审核。salary_review_queue.csv 保留全部非主口径格式。',
        '不自动把元/月转K，因为主数据K的支付周期尚未确认；13条未解析格式也不臆造数值。',
        '五题案例见 question_mapping.md。尚需同伴复算与真实页面验证。没有由结构统计推断新兴、紧缺或增长。',
        '', '复现：python scripts/build_profiles.py 后执行 python scripts/analyze_cases.py。'
    ])+'\n',encoding='utf-8')
    print(json.dumps({'records':len(df),'jobs':len(candidates),'regions':len(regions),
                      'salary_reference':[lower,upper],'review_formats':len(special)},ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    run(p.parse_args().root)
