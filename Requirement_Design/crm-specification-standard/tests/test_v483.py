"""Run-3 regression coverage for scoped validity and traceable decisions."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import kit_test_review as k
import kit_review_hub as hub


class RunTests(unittest.TestCase):
    def setUp(self):
        self.text = '# Epic\n## Scope\nLocked field\nMore context'
        self.design = dict(schema='review-2',target='T',basisHash='pin',contract='book',
            sourceHash=k.digest(self.text),questions=[],
            models=[dict(id='M',title='Model',kind='Table',why='Compare',
                         branches=[dict(id='B',condition='Open')])],
            obligations=[dict(id='O',sources=['L3'],title='Field',expected='Locked',fault='Write')],
            cases=[dict(id=cid,branch='B',title='Test',setup='Ready',action='Open',checks=[
                dict(id='X',target='Field',obligationId='O',proof=dict(layers=['UI']))]) for cid in ('A','B')])
        self.s = dict(id='X',target='Field',obligationId='O',note='Read only',reason='Cannot edit',
                      nextStep='Archive',verdict='PASS',basis=['L3'],evidence='example',
                      actual=dict(layers=['UI'],data='A',steps='Open',observed='Read only',screen='form'))
        self.run = dict(schema='run-3',kind='SIMULATION',id='R',target='T',environment='demo',
                        at='2026-01-01T00:00:00Z',designHash=self.report()['designHash'],
                        results=[dict(id='A',subChecks=[self.s])])

    def report(self):
        r=k.prepare('T',self.text,self.design)
        r['audit']=dict(runSchema='run-3')
        return r

    def test_isolation(self):
        before=self.report()
        self.design['basisHash']='other'
        self.design['cases'][1]['checks'][0]['proof']['layers'].append('API')
        after=self.report()
        self.assertEqual(before['cases']['A']['caseHash'],after['cases']['A']['caseHash'])
        self.assertNotEqual(before['cases']['B']['caseHash'],after['cases']['B']['caseHash'])

    def test_latest_live_readable(self):
        old=self.report()
        self.design['cases'][0]['action']='Changed'
        r=self.report()
        path=Path(__file__)
        self.s['evidenceHash']=k.digest(path.read_text())
        self.run['kind']='LIVE_RUN'
        k.attach_runs(r,[self.run],lambda _:path,{old['designHash']:old})
        data={}
        hub.history(data,r)
        self.assertTrue(data['tcRuns']['A']['latestLiveOnly']['stale'])
        self.assertIsNone(data['tcRuns']['A']['latest'])

    def test_inventory(self):
        with self.assertRaisesRegex(ValueError,'UNCLASSIFIED'):
            k.check_inventory(self.report(),{})
        r=self.report()
        k.check_inventory(r,dict(lineReview={'L4':dict(state='open',reason='Discuss',hash=r['source']['L4']['hash'])}))

    def test_inconclusive(self):
        self.assertEqual(k.aggregate({'PENDING','BLOCKED'}),'PENDING')
        self.assertEqual(k.aggregate({'BLOCKED','NOT_RUN'}),'BLOCKED')
        self.assertEqual(k.aggregate({'PASS',k.INSUFFICIENT}),'PARTIAL')
        self.assertEqual(k.aggregate({'FAIL','PASS'}),'FAIL')

    def test_drift(self):
        self.s.update(verdict=k.INSUFFICIENT,drift=dict(expected='Locked',observed='Read only'))
        r=self.report()
        k.attach_runs(r,[self.run])
        self.assertEqual(r['cases']['A']['history'][0]['verdict'],k.INSUFFICIENT)
        self.s['drift']['observed']='Unrelated'
        with self.assertRaisesRegex(ValueError,'drift'):
            k.attach_runs(self.report(),[self.run])
        self.s['verdict']='DRIFT'
        with self.assertRaisesRegex(ValueError,'flag'):
            k.attach_runs(self.report(),[self.run])

    def test_reason_and_blocker(self):
        self.s.update(verdict='BLOCKED')
        with self.assertRaisesRegex(ValueError,'blocker'):
            k.attach_runs(self.report(),[self.run])
        self.s.update(verdict='NOT_RUN',reason='')
        with self.assertRaisesRegex(ValueError,'reason'):
            k.attach_runs(self.report(),[self.run])

    def test_layers(self):
        need=dict(proof=dict(layers=['API','UI']))
        with self.assertRaises(ValueError):
            k.validate_explanation(self.s,need,'C')
        self.s['actual']['byLayer']=dict(UI='Disabled',API='HTTP 403')
        k.validate_explanation(self.s,need,'C')

    def test_no_downgrade(self):
        self.run['schema']='run-2'
        with self.assertRaisesRegex(ValueError,'requires run-3'):
            k.attach_runs(self.report(),[self.run])

    def test_rejects_placeholders_and_reports_missing_bylayer_id(self):
        # 1. Placeholder in reason / nextStep / actual.observed / 4-tag note
        for key, bad in [('reason', '?'), ('nextStep', 'TBD'),
                         ('note', '[Màn hình] ? | [Các bước] ? | [Thực tế] ? | [Căn cứ Spec] ?')]:
            r = copy.deepcopy(self.run)
            r['results'][0]['subChecks'][0][key] = bad
            with self.assertRaisesRegex(ValueError, 'placeholder'):
                k.attach_runs(self.report(), [r])
        r_obs = copy.deepcopy(self.run)
        r_obs['results'][0]['subChecks'][0]['actual']['observed'] = '???'
        with self.assertRaisesRegex(ValueError, 'placeholder'):
            k.attach_runs(self.report(), [r_obs])
        # 2. Missing byLayer error names exact caseId/checkId and layer
        need = dict(proof=dict(layers=['API', 'UI']))
        s_miss = copy.deepcopy(self.s)
        s_miss['actual']['byLayer'] = {'API': 'HTTP 403'}
        with self.assertRaisesRegex(ValueError, r'TC-1/X: missing byLayer\.UI'):
            k.validate_explanation(s_miss, need, 'TC-1')

    def test_structured_json_locator_and_verification_badges(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            good_ev = td / 'good.json'
            good_ev.write_text(json.dumps({'runId': 'R1', 'environment': 'qa', 'checks': {'A': {'X': {'editable': False}}}}), encoding='utf-8')
            bad_ev = td / 'other.json'
            bad_ev.write_text(json.dumps({'runId': 'R1', 'environment': 'qa', 'checks': {'other': {'items': []}}}), encoding='utf-8')
            # UI check with JSON locator -> matched, still needsHumanReview=True
            d_ui = copy.deepcopy(self.design)
            d_ui['cases'][0]['checks'][0]['proof'] = dict(layers=['UI'], expected={'editable': False})
            r_ui = k.prepare('T', self.text, d_ui)
            r_ui['audit'] = dict(runSchema='run-3')
            run_ui = dict(
                schema='run-3', kind='LIVE_RUN', id='R1', target='T', environment='qa',
                at='2026-01-01T00:00:00Z', designHash=r_ui['designHash'],
                results=[dict(id='A', subChecks=[dict(
                    id='X', target='Field', obligationId='O', verdict='PASS',
                    note='[Màn hình] form | [Các bước] Open form | [Thực tế] Locked | [Căn cứ Spec] L3',
                    reason='Confirmed locked on form', nextStep='Archive result',
                    basis=['L3'], evidence='good.json', evidenceHash=k.digest(good_ev.read_text()),
                    locator='checks.A.X',
                    actual=dict(layers=['UI'], data='A', steps='Open form', observed='Field is locked',
                                screen='form', outputs={'editable': False}))])])
            k.attach_runs(r_ui, [run_ui], lambda p: td / p)
            ver_ui = r_ui['cases']['A']['history'][0]['checks']['X']['verification']
            self.assertTrue(ver_ui['structuredMatched'])
            self.assertTrue(ver_ui['needsHumanReview'])
            # Swapping to unrelated JSON must fail even with valid SHA-256
            run_swap = copy.deepcopy(run_ui)
            run_swap['results'][0]['subChecks'][0]['evidence'] = 'other.json'
            run_swap['results'][0]['subChecks'][0]['evidenceHash'] = k.digest(bad_ev.read_text())
            with self.assertRaisesRegex(ValueError, 'not found'):
                k.attach_runs(k.prepare('T', self.text, d_ui) | {'audit': {'runSchema': 'run-3'}},
                              [run_swap], lambda p: td / p)
            # Mismatched output value must fail
            run_mismatch = copy.deepcopy(run_ui)
            good_ev2 = td / 'mismatch.json'
            good_ev2.write_text(json.dumps({'runId': 'R1', 'environment': 'qa', 'checks': {'A': {'X': {'editable': True}}}}), encoding='utf-8')
            run_mismatch['results'][0]['subChecks'][0]['evidence'] = 'mismatch.json'
            run_mismatch['results'][0]['subChecks'][0]['evidenceHash'] = k.digest(good_ev2.read_text())
            with self.assertRaisesRegex(ValueError, 'evidence mismatch'):
                k.attach_runs(k.prepare('T', self.text, d_ui) | {'audit': {'runSchema': 'run-3'}},
                              [run_mismatch], lambda p: td / p)
            # Pure API check with pinned expected + JSON locator -> needsHumanReview=False
            d_api = copy.deepcopy(self.design)
            d_api['cases'][0]['checks'][0]['proof'] = dict(layers=['API'], expected={'status': 201})
            api_ev = td / 'api.json'
            api_ev.write_text(json.dumps({'runId': 'R1', 'environment': 'qa', 'checks': {'A': {'X': {'status': 201}}}}), encoding='utf-8')
            r_api = k.prepare('T', self.text, d_api)
            r_api['audit'] = dict(runSchema='run-3')
            run_api = copy.deepcopy(run_ui)
            run_api['designHash'] = r_api['designHash']
            sc_api = run_api['results'][0]['subChecks'][0]
            sc_api['evidence'] = 'api.json'
            sc_api['evidenceHash'] = k.digest(api_ev.read_text())
            sc_api['actual'] = dict(layers=['API'], data='A', steps='Call POST', observed='HTTP 201 returned',
                                    outputs={'status': 201})
            k.attach_runs(r_api, [run_api], lambda p: td / p)
            ver_api = r_api['cases']['A']['history'][0]['checks']['X']['verification']
            self.assertTrue(ver_api['structuredMatched'])
            self.assertFalse(ver_api['needsHumanReview'])

