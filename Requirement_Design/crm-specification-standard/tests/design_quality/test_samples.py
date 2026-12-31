"""Regression pairs for design evidence, independent of any running system."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
import kit_design_quality as quality
import kit_test_review as review


def strings(values):
    return dict(family='string_match', needle='Ab', rows=[
        dict(value=s,expected='ab' in s.casefold()) for s in values])


class MutationTests(unittest.TestCase):
    def test_prefix_survives_weak_examples(self):
        result=quality.mutations(strings(['Ab','Abc','X']))
        self.assertIn('startsWith', result['survived'])
        self.assertEqual(result['witnesses']['equals'],2)

    def test_strong_and_case_mix(self):
        result=quality.mutations(strings(['Ab','Abc','xaBy','X']))
        self.assertEqual(result['survived'],[])
        self.assertEqual(result['killed'],5)

    def test_bad_oracle_never_gets_a_score(self):
        sample=strings(['apple'])
        sample['rows'][0]['expected']=True
        with self.assertRaises(ValueError):
            quality.mutations(sample)

    def test_false_not_zero(self):
        sample=strings(['apple'])
        sample['rows'][0]['expected']=0
        with self.assertRaises(ValueError):
            quality.mutations(sample)

    def test_logic_and(self):
        rows=[dict(values=v,expected=all(v)) for v in ([True,True],[True,False],[False,True])]
        self.assertEqual(quality.mutations(dict(family='filter_boolean',operator='AND',rows=rows))['survived'],[])

    def test_logic_or_weak(self):
        self.assertIn('swapOperator',quality.mutations(dict(family='filter_boolean',operator='OR',
            rows=[dict(values=[False,False],expected=False)]))['survived'])

    def test_page_scope(self):
        rows=[dict(id=i,page=p,amount=a,include=b) for i,p,a,b in
              [('A',1,'0.1',True),('A',1,'0.1',True),('B',2,'0.2',True),('C',1,'30',False)]]
        data=dict(family='page_aggregation',rows=rows,expected={'count':2,'total':'0.30'})
        self.assertEqual(quality.mutations(data)['survived'],[])
        rows[0]['amount']='0.2'
        with self.assertRaises(ValueError):
            quality.mutations(data)

    def test_rounding(self):
        for order,want in [('product','3.71'),('rate','3.72')]:
            m=quality.mutations(dict(family='rounding_order',order=order,scale=2,
                rows=[dict(quantity='3',rate='1.235',expected=want)]))
            self.assertIn('swapOrder',m['witnesses'])

    def test_invalid_decimal(self):
        for rate in ('NaN','1e200','Infinity',True,1.235):
            with self.assertRaises(ValueError):
                quality.mutations(dict(family='rounding_order',order='rate',scale=2,
                    rows=[dict(quantity='3',rate=rate,expected='3.72')]))

    def test_pending_not_converted_to_pass(self):
        rule=dict(kind='design_only',domainStatus='open',questionRef='Q1',designedSamples=strings(['Ab','Abc']))
        with self.assertRaisesRegex(ValueError,'cannot PASS'):
            review.enforce_check_rule(dict(id='X',verdict='PASS'),dict(proof=dict(rule=rule)),{},'C')

    def test_design_cannot_replace_runtime_evidence(self):
        with self.assertRaises(ValueError):
            review.check_proof_schema(dict(layers=['UI'],rule=dict(kind='design_only',designedSamples=strings(['Ab']))),'X')

    def test_invalid_domain(self):
        with self.assertRaises(ValueError):
            quality.mutations(dict(family='filter_boolean',operator='OR',rows=[]))


class CoverageTests(unittest.TestCase):
    def test_bva_decimal(self):
        d=dict(kind='boundary',bounds=['0','1'],step='0.1',samples=['-0.1','0','0.1','0.9','1'])
        self.assertEqual(quality.coverage(d)['missing'],['1.1'])

    def test_pairwise_vs_table(self):
        d=dict(kind='pairwise',dimensions=[['0','1']]*3,samples=[list(x) for x in ('000','011','101','110')])
        self.assertEqual(quality.coverage(d)['missing'],[])
        d['kind']='decision_table'
        self.assertEqual(len(quality.coverage(d)['missing']),4)

    def test_exclusions(self):
        d=dict(kind='decision_table',dimensions=[['A','B'],['x','y']],samples=[['B','x']],
               exclude=[dict(row=['A','x'],reason='Impossible')])
        self.assertEqual(quality.coverage(d)['required'],3)
        d['exclude'][0]['reason']=''
        with self.assertRaises(ValueError):
            quality.coverage(d)

    def test_partition(self):
        self.assertEqual(quality.coverage(dict(kind='partition',required=['valid','invalid'],samples=['valid']))['missing'],['invalid'])

    def test_forbidden_transition(self):
        edges=[['A','B','allow'],['B','A','deny']]
        self.assertEqual(quality.coverage(dict(kind='transition',required=edges,samples=edges[:1]))['missing'],edges[1:])

    def test_bad_matrix(self):
        for dim in ([['A','A'],['x']], [['a','b']]*21):
            with self.assertRaises(ValueError):
                quality.coverage(dict(kind='pairwise',dimensions=dim,samples=[]))

    def test_draft_gaps_visible(self):
        rule=dict(kind='design_only',designedSamples=strings(['Ab']),techniqueCoverage=dict(kind='partition',required=['A','B'],samples=['A']))
        d=dict(cases=[dict(id='C',checks=[dict(id='X',proof=dict(layers=['API'],rule=rule))])])
        self.assertEqual({f['code'] for f in review.audit_design_checks(d)},
                         {'NON_DISCRIMINATING_TEST_DATA','TECHNIQUE_COVERAGE_GAP'})

    def test_existing_runtime_rule_preserved(self):
        rule=dict(kind='required_matrix',dimensions={'actor':['reader','editor']},
                  designedSamples=strings(['Ab','Abc','xaBy','x']))
        review.validate_proof_rule_schema(rule,'check')
        with self.assertRaisesRegex(ValueError,'matrix'):
            review.enforce_check_rule(dict(id='X',verdict='PASS'),dict(proof=dict(rule=rule)),{},'C')

    def test_sample_extension_keeps_prior_rule(self):
        from copy import deepcopy
        before=dict(id='C',checks=[dict(id='X',obligationId='O',proof=dict(layers=['API'],
                    rule=dict(kind='set_relation',mode='confirmed_empty')))])
        after=deepcopy(before)
        after['migration']=dict(kind='E',fromChecks={'X':['X']})
        rule=after['checks'][0]['proof']['rule']
        rule['designedSamples']=strings(['Ab','Abc','xaBy','X'])
        review.check_migration(after,before)
        rule['mode']='stale_response_guard'
        with self.assertRaises(ValueError):
            review.check_migration(after,before)

    def test_invalid_sample_context(self):
        bad=dict(kind='design_only',designedSamples=dict(family='unknown',rows=[{}]))
        with self.assertRaisesRegex(ValueError,'C/X'):
            review.validate_proof_rule_schema(bad,'C/X')

    def test_weak_page_and_identical_rounding(self):
        one=quality.mutations(dict(family='page_aggregation',rows=[
            dict(id='a',page=1,amount='2',include=True)],expected=dict(count=1,total='2')))
        self.assertEqual(one['killed'],0)
        exact=quality.mutations(dict(family='rounding_order',order='product',scale=2,
            rows=[dict(quantity='3',rate='1.20',expected='3.60')]))
        self.assertEqual(exact['killed'],0)
