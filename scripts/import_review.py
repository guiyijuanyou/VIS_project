"""Import a completed review into a NEW CSV, preserving the original sample."""
import argparse
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]/'data/processed/analysis-v1'


def merge(sample, sheet):
    keys = ['source_row','salary_raw','salary_raw','salary_status','salary_lower',
            'salary_upper','salary_mid','pay_months','record_id']
    cols = ['原表行号','原表报价','清洗原文','解析状态','下界 K','上界 K','中点 K','几薪','记录编号']
    if len(sample)!=100 or not sample.record_id.is_unique or not sheet['记录编号'].is_unique or set(sheet['记录编号'])!=set(sample.record_id):
        raise ValueError('记录编号重复、缺失或版本不一致')
    sheet = sheet.set_index('记录编号',drop=False).loc[sample.record_id].reset_index(drop=True)
    for field,col in zip(keys,cols):
        a,b = sample[field],sheet[col]
        ok = (a.isna() & b.isna()) | a.eq(b).fillna(False)
        if not ok.all():
            raise ValueError(f'{col} 与原样本不符，原表行号 {sample.source_row[~ok].tolist()}')
    result = sample.copy()
    for name,col in [('human_decision','人工判断'),('review_notes','复核理由')]:
        values = sheet[col].fillna('').astype(str).str.strip()
        if values.eq('').any() or values.str.startswith(('=','+','-','@')).any():
            raise ValueError(f'{col} 需填写完整的纯文本')
        if name=='human_decision' and not values.isin(['通过','需修正','待确认']).all():
            raise ValueError('判断值超出选项')
        result[name] = values
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('workbook',type=Path)
    parser.add_argument('--output',type=Path,default=BASE/'reviewed_100.csv')
    args = parser.parse_args()
    sample = pd.read_csv(BASE/'manual_review_100.csv')
    result = merge(sample,pd.read_excel(args.workbook,sheet_name='薪资复核'))
    result.to_csv(args.output,mode='x',encoding='utf-8-sig',index=False)
    print(result.human_decision.value_counts())
