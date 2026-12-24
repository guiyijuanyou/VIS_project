import sys
from pathlib import Path
import unittest
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from build_profiles import tv,distribution,salary_summary

class ProfileTests(unittest.TestCase):
    def test_identical(self):
        self.assertEqual(tv({'a':.3,'b':.7},{'a':.3,'b':.7}),0)
    def test_disjoint(self):
        self.assertEqual(tv({'a':1},{'b':1}),1)
    def test_partial(self):
        self.assertAlmostEqual(tv({'a':.2,'b':.8},{'a':.6,'b':.4}),.4)
    def test_missing_denominator(self):
        self.assertEqual(distribution(pd.Series(['A',None])),{'A':.5,'__NULL__':.5})
    def test_salary_scope(self):
        f=pd.DataFrame({'salary_status':['valid_range','unsupported_unit','valid_range'],
                        'salary_unit':['K','other','K'],'salary_mid':[5,1000,15]})
        self.assertEqual(salary_summary(f),{'valid_count':2,'min':5.,'q1':7.5,'median':10.,'q3':12.5,'max':15.})
    def test_empty(self):
        f=pd.DataFrame(columns=['salary_status','salary_unit','salary_mid'])
        self.assertIsNone(salary_summary(f)['median'])

if __name__=='__main__':
    unittest.main()
