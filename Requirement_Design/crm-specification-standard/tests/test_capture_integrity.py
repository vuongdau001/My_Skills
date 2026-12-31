"""Regression tests for independent evidence and misleading API-only DB notes."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import kit_test_review as kit


class CaptureIntegrity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root/'report.json').write_text('{}')
        self.run = dict(kind='LIVE_RUN', id='LIVE', target='E', environment='DEV')
        self.facts = dict(inputs=dict(actorRole='FC'), outputs=dict(createdCount=0))
        self.doc = dict(target='E', runId='LIVE', environment='DEV', checks={'TC': {'X': self.facts}})
        self.proof = dict(layers=['API'], inputs=dict(actorRole='FC'), expected=dict(createdCount=0),
                          rawScope=dict(source='log.json', inputs=['actorRole'], outputs=['createdCount']))
        self.s = dict(id='X', verdict='PASS', actual=json.loads(json.dumps(self.facts)), evidence='report.json')
        self.capture()

    def capture(self):
        data = json.dumps(self.doc).encode()
        (self.root/'log.json').write_bytes(data)
        self.s['rawHash'] = hashlib.sha256(data).hexdigest()

    def check(self):
        kit.check_proof_schema(self.proof,'TC/X')
        kit.verify_raw_scope(self.s,dict(proof=self.proof),'TC',self.run,self.root.joinpath,{})

    def test_mismatched_result_even_after_rehash(self):
        self.check()
        self.facts['outputs']['createdCount'] = 1
        self.capture()
        with self.assertRaisesRegex(ValueError,'raw mismatch outputs'):
            self.check()

    def test_role_is_checked_for_fail(self):
        self.s['verdict']='FAIL'
        self.facts['inputs']['actorRole']='AMS'
        self.capture()
        with self.assertRaisesRegex(ValueError,'raw mismatch inputs'):
            self.check()

    def test_stale_and_self_reference(self):
        self.s['rawHash']='changed'
        with self.assertRaisesRegex(ValueError,'changed raw'):
            self.check()
        self.s['evidence']='log.json'
        with self.assertRaisesRegex(ValueError,'independent capture'):
            self.check()

    def test_reaudit_identity(self):
        self.run.update(kind='EVIDENCE_REAUDIT',id='R',baseRun='LIVE')
        self.check()
        self.doc['runId']='R'
        self.capture()
        with self.assertRaisesRegex(ValueError,'identity'):
            self.check()

    def test_storage_requires_structure(self):
        self.proof['layers']=['DB']
        with self.assertRaisesRegex(ValueError,'independent storage'):
            self.check()
        self.facts['db']=dict(method='SQL',queryId='Q',recordKey='K',rowCount=0)
        self.capture()
        self.check()

    def test_missing_binding(self):
        self.proof['rawScope']['outputs']=[]
        with self.assertRaisesRegex(ValueError,'bind all'):
            self.check()

    def test_row_or_sql_in_text_does_not_prove_storage(self):
        for message in ['GET /api/v1/items HTTP 200 with 1 row','HTTP 200, chưa đối soát SQL']:
            sub=dict(id='X',verdict='PASS',note='[Màn hình] API | [Các bước] GET | [Thực tế] OK | [Căn cứ Spec] L7',
                     basis=['L7'],actual=dict(layers=['DB'],data='data',steps='GET',observed=message))
            warnings=kit.check_observation(sub,dict(proof={'layers':['DB']}),dict(sources=['L7']),'TC',[],None,modern=True)
            self.assertTrue(any('tầng DB' in w for w in warnings))
