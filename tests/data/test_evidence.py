import json
from pathlib import Path
import unittest
import pandas as pd
import numpy as np
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'data/processed/analysis-v1'


def read(name):
    return json.loads((OUT/name).read_text(encoding='utf8'))


@unittest.skipUnless((OUT/'case_checks.json').exists(), 'Run the offline pipeline first')
class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = pd.read_parquet(OUT.parent/'clean-v1/jobs_clean.parquet')
        cls.checks = read('case_checks.json')

    def test_reference(self):
        for item in read('../clean-v1/reference_checks.json') + [self.checks[k] for k in ['upper','mixed','no_salary','or_and']]:
            x = self.df
            for k,v in item['filters'].items():
                x = x[x[k].isin(v)]
            self.assertEqual(len(x),item['total_records'])
            self.assertEqual(x.salary_mid.count(),item['salary_valid_count'])
            self.assertEqual(x.salary_mid.median() if x.salary_mid.count() else None,item['salary_median'])
            if 'company_count' in item:
                self.assertEqual(x.company.nunique(),item['company_count'])
                self.assertEqual(x.job_title.nunique(),item['job_count'])

    def test_distances(self):
        obj = read('job_distance.json')
        codes = obj['job_titles']
        x = self.df[self.df.job_title.isin(codes)]
        matrix = np.array(obj['matrix'])
        self.assertEqual(len(obj['components']),190)
        self.assertTrue(np.array_equal(matrix,matrix.T))
        self.assertFalse(matrix.diagonal().any())
        parts = {}
        for key,col in [('industry','company_type'),('education','education'),('experience','experience'),('region','city')]:
            a = pd.crosstab(x.job_title,x[col],normalize='index').loc[codes].to_numpy()
            parts[key] = np.array([1-np.minimum(a,row).sum(axis=1) for row in a])
        med = x.groupby('job_title').salary_mid.median().loc[codes].to_numpy()
        parts['salary'] = np.minimum(1,abs(med[:,None]-med)/19)
        np.testing.assert_allclose(matrix,sum(parts.values())/5,rtol=0,atol=1e-8)
        for pair in obj['components']:
            i,j = codes.index(pair['left']),codes.index(pair['right'])
            self.assertLess(i,j)
            for k,values in parts.items():
                self.assertAlmostEqual(pair[k],values[i,j],delta=1e-8)
            self.assertEqual(pair['total'],matrix[i,j])

    def test_regions(self):
        a = pd.crosstab(self.df.city,self.df.company_type,normalize='index').sort_index()
        self.assertEqual(len(a),371)
        groups = read('region_similarity.json')['regions']
        self.assertEqual(list(a.index),[g['city'] for g in groups])
        for i,g in enumerate(groups):
            scores = np.minimum(a.to_numpy(),a.iloc[i].to_numpy()).sum(axis=1)
            scores[i] = -1
            expected = np.sort(scores)[::-1][:10]
            items = g['items']
            np.testing.assert_allclose([r['similarity'] for r in items],expected,rtol=0,atol=1e-8)
            self.assertEqual(len(set(r['city'] for r in items)),10)
            for r in items:
                self.assertAlmostEqual(r['similarity'], scores[a.index.get_loc(r['city'])],delta=1e-8)

    def test_cases(self):
        for s in self.checks['strata']:
            x = self.df
            for key in ('job_title','education','experience','city'):
                x = x[x[key].eq(s[key])]
            self.assertEqual(x.salary_mid.count(),s['valid'])
            np.testing.assert_allclose(np.nanpercentile(x.salary_mid,[25,50,75]),s['quartiles'])
        for c in self.checks['concentration']:
            x = self.df[self.df.job_title.eq(c['job_title'])]
            self.assertAlmostEqual(x.groupby('company').size().nlargest(10).sum()/len(x),c['top10_share'])
        s = self.checks['industry']
        x = self.df[self.df.city.isin(s['cities']) & self.df.company_type.isin(s['industries'])].dropna(subset=['salary_mid'])
        weights = x.company_type.value_counts(normalize=True)
        for city,expected in zip(s['cities'],s['adjusted']):
            y = x[x.city.eq(city)]
            w = y.company_type.map(weights/y.company_type.value_counts())
            self.assertAlmostEqual(np.average(y.salary_mid,weights=w),expected,delta=1e-8)
        for svg in (ROOT/'docs/analysis').glob('*.svg'):
            ET.parse(svg)

    def test_review(self):
        sample = pd.read_csv(OUT/'manual_review_100.csv')
        self.assertEqual(sample.record_id.nunique(),100)
        self.assertEqual(set(sample.salary_status),set(self.df.salary_status))
        self.assertEqual(len(pd.read_csv(OUT/'salary_review_queue.csv')),805)
        self.assertEqual(len(pd.read_csv(OUT/'job_index.csv')),169540)
