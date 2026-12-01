import copy
import tempfile
import unittest
from pathlib import Path
from generate_report import number, import_workbook, calculate, audit, generate

SOURCE=Path(__file__).resolve().parents[1]/'data/raw_surveys/2025 Yala/COC 2025 Yala.xlsx'

class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=import_workbook(SOURCE,'2025 Yala')
        cls.records={r['id']:r for r in cls.data['records']}

    def test_numeric_source_annotations(self):
        self.assertEqual(number('(6,425)'),6425)
        self.assertEqual(number('- 73,979'),-73979)
        self.assertIsNone(number(''))
        self.assertIsNone(number('2\n8'))
        self.assertEqual(number(0),0)

    def test_import_coverage_and_input_retention(self):
        self.assertEqual(len(self.data['records']),38)
        r=self.records['1.1']
        seed=next(x for x in r['input_grid'] if x['row']==23)
        self.assertEqual(seed['cells'][3:5],['74','162'])
        self.assertEqual(r['reference']['incl_total'],152810)

    def test_main_practice_with_parenthesized_name_is_included(self):
        r=self.records['1.2']
        row=next(o for o in r['operations'] if o['source_row']==4)
        self.assertTrue(row['included'])
        self.assertEqual(calculate(r,2.471)['incl_total'],140232)

    def test_shifted_columns(self):
        r=self.records['2.11']
        self.assertEqual(r['operations'][0]['reported_pct'],69)
        self.assertEqual(r['operations'][0]['components']['labour'],4792)
        self.assertEqual(self.records['2.9']['operations'][0]['components']['machinery'],11768)

    def test_recalculate_after_edit_and_source_unchanged(self):
        r=copy.deepcopy(self.records['1.1'])
        before=calculate(r,2.471)
        r['price_rs_kg']=110
        after=calculate(r,2.471)
        self.assertEqual(after['returns']['gross']-before['returns']['gross'],2623*5)
        self.assertEqual(r['reference']['returns']['gross']['acre'],275415)
        r['operations'][0]['components']['labour']+=100
        cost_change=calculate(r,2.471)
        self.assertEqual(cost_change['incl_total']-after['incl_total'],100)
        self.assertEqual(cost_change['returns']['profit_incl']-after['returns']['profit_incl'],-100)

    def test_alternative_selection_changes_budget(self):
        r=copy.deepcopy(self.records['1.2'])
        alt=next(o for o in r['operations'] if not o['included'])
        before=calculate(r,2.471)['incl_total']
        alt['included']=True
        self.assertEqual(calculate(r,2.471)['incl_total']-before,sum(v or 0 for v in alt['components'].values()))

    def test_zero_and_missing_are_distinct(self):
        r=copy.deepcopy(self.records['1.1'])
        r['yield_kg_ac']=0
        c=calculate(r,2.471)
        self.assertEqual(c['returns']['gross'],0)
        self.assertIsNone(c['returns']['unit_incl'])
        r['cash_components']['labour']=None
        self.assertIsNone(calculate(r,2.471)['cash_total'])
        r['cash_components']['labour']=0
        self.assertIsNotNone(calculate(r,2.471)['cash_total'])
        r['operations'][0]['components']={k:None for k in ('labour','machinery','material')}
        self.assertIsNone(calculate(r,2.471)['incl_total'])

    def test_known_source_discrepancies_are_flagged(self):
        r=self.records['1.1']
        issues=audit(r,calculate(r,2.471),2.471)
        flag=next(i for i in issues if i['field']=='Sheet3-r10.total')
        self.assertEqual(flag['difference'],-72)
        r=self.records['1.3']
        self.assertTrue(any(i['field']=='yield_ha' for i in audit(r,calculate(r,2.471),2.471)))

    def test_generate_deterministic_and_printable(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as d:
            out=Path(d)
            summary=generate(self.data,out)
            first=(out/'report.html').read_bytes()
            generate(self.data,out)
            self.assertEqual(first,(out/'report.html').read_bytes())
            self.assertEqual(summary['tables'],38)
            self.assertEqual(first.count(b'<article '),38)
            self.assertIn(b'@media print',first)
            self.assertTrue((out/'review.csv').exists())

if __name__=='__main__':
    unittest.main()
