"""Objective design, capture binding and backwards compatibility."""
from pathlib import Path
from copy import deepcopy
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import kit_capture as cap
import kit_test_review as review
import test_capture_runner as fixtures


class Pilot(unittest.TestCase):
    def setUp(self):
        f=fixtures.RunnerTests()
        f.setUp()
        self.addCleanup(f.doCleanups)
        self.f=f
        self.c=c=f.view['cases']['TC1']
        c.update(objective='Confirm',riskDetected='Bad request',testSurface='API_BLACKBOX',
                 boundary=dict(entry='List',exit='Response',inScope=['Read'],outOfScope=[]),
                 migration=dict(kind='E',reason='Observe',fromChecks=dict(X1=['old'])))
        c['checks'][0]['minEvidence']=dict(observe='Status',where=['API'],sufficientWhen='One response')
        f.obs.update(cap.stamp(cap.begin_execution(),1))
        f.doc['at']=cap.datetime.now().astimezone().isoformat()

    def validate(self):
        review.validate_objective(self.c,self.f.view['obligations'])

    def test_capture(self):
        self.validate()
        self.assertEqual(self.f.verify(self.f.pack()),'PASS')

    def test_surface(self):
        self.c['testSurface']='FE_BLACKBOX'
        with self.assertRaises(ValueError): self.validate()

    def test_mapping(self):
        self.c['migration']['fromChecks']={}
        with self.assertRaises(ValueError): self.validate()

    def test_duplicate_inheritance(self):
        self.c['checks'].append(dict(self.c['checks'][0],id='X2'))
        self.c['migration']['fromChecks']['X2']=['old']
        with self.assertRaisesRegex(ValueError,'shared inherited'): self.validate()
        self.c['checks'][1]['expected']='Specific'
        self.validate()

    def test_variables(self):
        self.c['objective']='Test <P_1>'
        with self.assertRaisesRegex(ValueError,'UNDECLARED'): self.validate()

    def test_role(self):
        self.c.update(setup='<User_Creator>',execProfile=dict(account='any_reader'))
        with self.assertRaisesRegex(ValueError,'ACCOUNT_PROFILE'): self.validate()

    def test_no_id(self):
        self.f.obs.pop('executionId')
        with self.assertRaises(ValueError): self.f.pack()

    def test_changed_execution(self):
        run=self.f.pack()
        run['results'][0]['subChecks'][0]['executionId']='forged'
        with self.assertRaisesRegex(ValueError,'changed executionId'): self.f.verify(run)

    def test_sequence(self):
        self.f.pack()
        rows=self.f.doc['checks']['TC1']
        rows['X2']=dict(rows['X1'],sequence=2)
        cap.verify_execution(self.f.doc,'TC1')
        for key,value in [('sequence',1),('executionId','different'),('actorRole','Other'),
                          ('observedAt','2001-01-01T10:00:00+00:00')]:
            with self.subTest(key=key):
                rows['X2']=dict(rows['X1'],sequence=2)
                rows['X2'][key]=value
                with self.assertRaises(ValueError): cap.verify_execution(self.f.doc,'TC1')

    def test_objective_lives_in_case_detail(self):
        page=(Path(__file__).resolve().parents[1]/'scripts/review_hub_v8.html').read_text()
        model,case=page.split('function renderTcDetail()')
        self.assertNotIn('tc.testSurface',model)
        self.assertIn('tc.testSurface',case)
        self.assertIn('rsc.minEvidence',case)
