import json
from pathlib import Path
import sys
import unittest
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from audit_source import expected
from import_review import merge
from clean_data import digest

OUT = ROOT/'data/processed/analysis-v1'


def read(name):
    return json.loads((OUT/name).read_text(encoding='utf8'))


class AuditTests(unittest.TestCase):
    def test_decimal(self):
        self.assertEqual(expected('3.1-5.5K·13薪'),('valid_range','K',3.1,5.5,4.3,13))
        with self.assertRaises(ValueError):
            expected('7-3K')

    def test_exclusions(self):
        for s in ['面议','6K以上','30-50元/时','30-50元/单','50-100元/周']:
            self.assertIsNone(expected(s)[4])


@unittest.skipUnless((OUT/'handoff_checks.json').exists(),'Run handoff_checks first')
class HandoffTests(unittest.TestCase):
    def test_checksums(self):
        for path,sha in read('handoff_hashes.json').items():
            self.assertEqual(digest(ROOT/path),sha,path)

    def test_records(self):
        records=read('handoff_checks.json')['h2_records']
        self.assertEqual(len(set(x['record_id'] for x in records)),10)
        self.assertTrue(any(x['is_extra_duplicate'] for x in records))
        self.assertEqual(len(set(x['salary_status'] for x in records)),4)

    def test_regional(self):
        obj=read('handoff_checks.json')
        self.assertEqual([r['total_records'] for r in obj['AC-03']['items']],[2638,1662])
        items=obj['AC-06']['items']
        self.assertEqual(sum(r['total_records'] for r in items),13)
        self.assertTrue(all(r['salary'] is None and r['small_sample'] for r in items))
        self.assertEqual(obj['AC-09']['components'][0]['total'],obj['AC-09']['matrix'][1][0])
        self.assertEqual(obj['AC-10']['items'][0]['city'],'K115')

    def test_review_import(self):
        sample=pd.read_csv(OUT/'manual_review_100.csv')
        sheet=pd.DataFrame(read('source_sample.json')).rename(columns=dict(
            source_row='原表行号',source_salary='原表报价',salary_raw='清洗原文',salary_status='解析状态',
            salary_lower='下界 K',salary_upper='上界 K',salary_mid='中点 K',pay_months='几薪',record_id='记录编号'))
        sheet['人工判断']='待确认'
        sheet['复核理由']='测试'
        sheet.loc[0,'复核理由']='首条测试'
        self.assertEqual(merge(sample,sheet.iloc[::-1]).review_notes.iloc[0],'首条测试')
        for col,val in [('人工判断',''),('记录编号','x'),('中点 K',0),('复核理由','  ')]:
            bad=sheet.copy()
            bad.loc[0,col]=val
            with self.assertRaises(ValueError):
                merge(sample,bad)
