"""Regression tests for independent test inventories and conditional scenarios."""
import copy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import kit_test_review as review


class ContractTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'domain.md'
        self.path.write_text('Original')
        self.book = dict(schema='review-contract-1', sources={'domain.md':review.digest('Original')},
                         targets={}, shared={})
        self.peers = {}
        for name in ('First','Second'):
            qid = name + '#policy'
            opts = [dict(id=x,label=x,changes=[dict(id='C',expected='Result '+x,mode=mode)])
                    for x,mode in [('A','skip'),('B','add')]]
            d = dict(target=name,schema='review-2',contract='inventory.json',
                     cases=[dict(id='C',checks=[dict(obligationId='O')])],
                     obligations=[dict(id='O',question=qid,pending=True,sources=['L1'])],
                     questions=[dict(id=qid,title='Policy',options=opts)])
            self.peers[name]=d
            self.book['targets'][name]=dict(file=name,decisionText=review.decision_text(d),**review.trace(d))
        self.book['shared']['R']=dict(members={k:k+'#policy' for k in self.peers},reason='Check origin',
                                     sources=['domain.md'],state='conflict',options={'A':'A','B':'B'})
        for name,d in self.peers.items():
            d['basisHash']=review.canonical(review.basis(self.book,name))
        self.d=self.peers['First']

    def check(self, selections=None):
        return review.validate_contract(self.d,self.book,lambda name:self.path,self.peers.__getitem__,selections)

    def test_deleted_question_and_checks(self):
        self.d.update(cases=[],obligations=[],questions=[])
        with self.assertRaisesRegex(ValueError,'COVERAGE_DRIFT decisions'):
            self.check()

    def test_dropped_obligation(self):
        self.d['cases'][0]['checks']=[]
        with self.assertRaisesRegex(ValueError,'COVERAGE_DRIFT cases'):
            self.check()

    def test_source_only_change(self):
        self.path.write_text('New source')
        with self.assertRaisesRegex(ValueError,'STALE_DEPENDENCY'):
            self.check()

    def test_changed_expectation_in_other_epic(self):
        self.peers['Second']['questions'][0]['options'][0]['changes'][0]['expected']='silent change'
        with self.assertRaisesRegex(ValueError,'DECISION_DRIFT'):
            self.check()

    def test_inconsistent_shared_choices(self):
        with self.assertRaisesRegex(ValueError,'CONFLICTING_CHOICES'):
            self.check({'First#policy':'A','Second#policy':'B'})

    def test_skip_add_and_propagation(self):
        before=copy.deepcopy(self.d)
        for choice, mode in [('A','skip'),('B','add')]:
            report=self.check({'First#policy':choice})
            self.assertEqual(report['obligationStates']['O'],'conflict')
            self.assertEqual(report['preview']['Second']['C'][0]['mode'],mode)
        self.assertEqual(before,self.d)

    def test_missing_impact_even_in_new_inventory(self):
        self.d['questions'][0]['options'][1]['changes']=[]
        spec=dict(**review.trace(self.d),decisionText=review.decision_text(self.d))
        with self.assertRaisesRegex(ValueError,'Missing decision impact'):
            review.compare_trace(spec,self.d)

    def test_bad_option(self):
        with self.assertRaisesRegex(ValueError,'Unknown option'):
            self.check({'First#policy':'Z'})

    def test_peer_at_wrong_revision(self):
        self.peers['Second']['basisHash']='old'
        with self.assertRaisesRegex(ValueError,'STALE_BASIS'):
            self.check()

    def test_invalid_combination_warns_only_when_active(self):
        self.book['targets']['First']['incompatible']=[dict(when={'First#policy':'B'},message='review')]
        self.d['basisHash']=review.canonical(review.basis(self.book,'First'))
        self.assertEqual(self.check()['warnings'],[])
        self.assertEqual(self.check({'First#policy':'B'})['warnings'],['review'])

