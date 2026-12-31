"""Golden and mutant designs. Run against the previous kit as a negative control."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts'))
import kit_test_review as review


def codes(check, ob=None):
    return {k for k, _ in review.design_constraints(check, ob or {}, {'pending'})}


class Counterexamples(unittest.TestCase):
    def test_observation_pairs(self):
        for kind, good, bad in [('exact_set','A','A,D'), ('content','A/B','A/A'),
                                ('readback',60,50), ('side_effect',0,1),
                                ('boundary',True,False), ('identity','KT1','KT2')]:
            with self.subTest(kind=kind):
                check = dict(proof=dict(layers=['API'], expected={'accepted': True}),
                             probes=[dict(kind=kind, field='result', wrong=bad)])
                self.assertIn('UNTESTED_OBSERVATION', codes(check))
                check['proof']['expected']['result'] = good
                self.assertEqual(set(), codes(check))
                check['probes'][0]['wrong'] = good
                self.assertIn('INDISTINGUISHABLE_FAULT', codes(check))

    def test_layer(self):
        c = dict(proof=dict(layers=['UI']), claimLayers=['UI','API'])
        self.assertIn('CLAIM_EXCEEDS_EVIDENCE', codes(c))
        c['proof']['layers'].append('API')
        self.assertFalse(codes(c))

    def test_formula(self):
        rule = dict(kind='formula_oracle',mode='absolute',designedSamples=dict(family='rounding_order'))
        self.assertIn('ORACLE_DOMAIN_MISMATCH',codes(dict(proof=dict(rule=rule))))
        rule['kind']='design_only'
        self.assertFalse(codes(dict(proof=dict(rule=rule))))

    def test_pending(self):
        c=dict(proof={},decisionRef='pending')
        self.assertIn('DECISION_SCOPE_MISMATCH',codes(c))
        self.assertFalse(codes(c,dict(question='pending',pending=True)))

    def test_invalid_pair(self):
        for bad in [[],None,[{}],[1],[dict(kind='identity',field='x',wrong=1)]]:
            self.assertIn('INVALID_PROBE',codes(dict(proof={'expected':{'x':True}},probes=bad)))
