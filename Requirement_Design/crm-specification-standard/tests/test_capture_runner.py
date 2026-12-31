"""End-to-end, offline fixtures for the capture-1 producer and consumer."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import kit_capture as cap
import kit_test_review as rules


class RunnerTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        (self.root/'ev').mkdir()
        self.path=self.root/'ev/R1.capture.json'
        self.policy=dict(schema='capture-1',directory='ev',legacy={})
        self.setup=dict(actorRole='FC',fixtureId='P1',stage='KT2',scope=True)
        self.obs=dict(actorRole='FC',fixtureId='P1',observedSetup=deepcopy(self.setup),
                      layers=['API'],inputs=dict(actorRole='FC',stage='KT2'),outputs=dict(created=0),
                      source='fixture.log/record/1',steps='Send invalid file',observed='Read result')
        self.proof=dict(layers=['API'],inputs=dict(actorRole='FC',stage='KT2'),expected=dict(created=0))
        c=dict(id='TC1',caseHash='case1',setup='FC at KT2',pending=False,decisionIds=[],title='Example',
               checks=[dict(id='X1',target='Reject',obligationId='O1',proof=self.proof)],history=[])
        self.view=dict(runs=[],target='EPIC-EX-001',designHash='D',sourceHash='S',cases={'TC1':c},
                       obligations={'O1':dict(id='O1',sources=['L8'],expected='No new record')},
                       audit=dict(runSchema='run-3',capturePolicy=self.policy),source={'L8':dict(text='Reject')})
        self.doc=cap.new_capture(self.view,'R1','dev','2026-12-30T12:00:00+07:00')

    def pack(self):
        cap.record(self.doc,self.view,'TC1','X1',self.setup,self.obs)
        pin=cap.save_capture(self.path,self.doc)
        run,ev=cap.assemble(self.view,self.path,pin,'ev/R1.json',rules)
        (self.root/'ev/R1.json').write_bytes(ev)
        return run

    def verify(self,run):
        view=deepcopy(self.view)
        rules.attach_runs(view,[run],self.root.joinpath)
        return view['cases']['TC1']['history'][-1]['verdict']

    def test_valid(self):
        self.assertEqual(self.verify(self.pack()),'PASS')

    def test_actual_failure(self):
        self.obs.update(bugRef='BUG-001',outputs=dict(created=1))
        self.assertEqual(self.verify(self.pack()),'FAIL')

    def test_changed_actor(self):
        self.obs['observedSetup']['actorRole']='AMS'
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)

    def test_wrong_fixture(self):
        self.obs['fixtureId']='P2'
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)

    def test_number_is_not_bool(self):
        self.obs['outputs']['created']=False
        self.obs['bugRef']='B1'
        self.assertEqual(self.verify(self.pack()),'FAIL')

    def test_missing_expectation(self):
        self.proof.pop('expected')
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)

    def test_duplicate_and_collision(self):
        self.pack()
        with self.assertRaises(ValueError):
            cap.record(self.doc,self.view,'TC1','X1',self.setup,self.obs)
        with self.assertRaises(FileExistsError):
            cap.save_capture(self.path,self.doc)

    def test_raw_tampering(self):
        run=self.pack()
        self.path.write_bytes(self.path.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'changed raw'):
            self.verify(run)

    def test_no_self_attested_verdict(self):
        self.obs['verdict']='PASS'
        with self.assertRaises(ValueError):
            self.pack()

    def test_no_secrets(self):
        self.obs['outputs']['authorization']='hidden'
        with self.assertRaises(ValueError):
            self.pack()
        self.assertFalse(self.path.exists())

    def test_historical_pin(self):
        run=self.pack()
        self.policy['legacy']['R1']=rules.canonical(run)
        self.path.unlink()
        self.assertEqual(self.verify(deepcopy(run)),'PASS')
        run['at']='2026-12-30T12:01:00+07:00'
        with self.assertRaisesRegex(ValueError,'Historical run changed'):
            self.verify(run)

    def test_rehash_cannot_mask_new_data(self):
        run=self.pack()
        row=self.doc['checks']['TC1']['X1']
        row['outputs']['created']=1
        self.path.write_bytes(cap.encode(self.doc))
        run['results'][0]['subChecks'][0]['rawHash']=cap.sha(self.path.read_bytes())
        with self.assertRaisesRegex(ValueError,'raw mismatch'):
            self.verify(run)

    def test_http_is_not_storage(self):
        self.obs['layers']=self.proof['layers']=['DB']
        self.obs['observed']='GET /api/item HTTP 200 with 1 row'
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)

    def test_evidence_reaudit(self):
        live=self.pack()
        later=deepcopy(live)
        later.update(id='R2',kind='EVIDENCE_REAUDIT',baseRun='R1',baseDesignHash='D',
                     baseDigest=rules.canonical(live),at='2026-12-30T12:01:00+07:00')
        sub=later['results'][0]['subChecks'][0]
        sub.update(fromCheck='X1',excerpt=sub['note'],reviewReason='Verified')
        rules.attach_runs(self.view,[later,live],self.root.joinpath)
        self.assertEqual(len(self.view['cases']['TC1']['history']),2)

    def test_time_binding(self):
        run=self.pack()
        run['at']='2026-12-30T12:01:00+07:00'
        with self.assertRaisesRegex(ValueError,'altered measurement time'):
            self.verify(run)

    def test_bug_binding(self):
        self.obs.update(bugRef='BUG-001',outputs=dict(created=1))
        run=self.pack()
        run['results'][0]['bugRef']='BUG-002'
        with self.assertRaisesRegex(ValueError,'altered bug reference'):
            self.verify(run)

    def test_no_rewriting_partial_live_observations(self):
        self.proof.pop('expected')
        run=self.pack()
        run['results'][0]['subChecks'][0]['actual']['observed']='Edited measurement'
        with self.assertRaisesRegex(ValueError,'altered observation'):
            self.verify(run)

    def _make_shot(self, name='proof.png', screen='/pipelines', annotated=False, sha=None):
        shot_dir=self.root/'shots'
        shot_dir.mkdir(exist_ok=True)
        path=shot_dir/name
        data=b'\x89PNG\r\n\x1a\nfake'
        path.write_bytes(data)
        return dict(name=name,file='shots/'+name,sha256=cap.sha(data) if sha is None else sha,
                    screen=screen,annotated=annotated)

    def test_ui_pass_requires_annotated_image(self):
        self.obs['layers']=self.proof['layers']=['UI']
        self.obs['screen']='/pipelines'
        self.proof['screen']='/pipelines'
        # Missing image -> INSUFFICIENT_EVIDENCE
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)
        # Unannotated image -> INSUFFICIENT_EVIDENCE
        self.path.unlink()
        self.doc=cap.new_capture(self.view,'R1','dev','2026-12-30T12:00:00+07:00')
        self.obs['image']=self._make_shot(annotated=False)
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)

    def test_ui_pass_accepts_annotated_valid_image(self):
        self.obs['layers']=self.proof['layers']=['UI']
        self.obs['screen']='/pipelines'
        self.proof['screen']='/pipelines'
        self.obs['image']=self._make_shot(annotated=True)
        self.assertEqual(self.verify(self.pack()),'PASS')

    def test_ui_pass_rejects_wrong_screen_or_missing_sha(self):
        self.obs['layers']=self.proof['layers']=['UI']
        self.obs['screen']='/pipelines'
        self.proof['screen']='/pipelines'
        self.obs['image']=self._make_shot(screen='/other',annotated=True)
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)
        self.path.unlink()
        self.doc=cap.new_capture(self.view,'R1','dev','2026-12-30T12:00:00+07:00')
        self.obs['image']=self._make_shot(annotated=True,sha='')
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)

    def test_cross_case_reused_screenshot_rejected(self):
        shot=self._make_shot(name='shared.png',screen='/pipelines',annotated=True)
        doc=dict(schema='capture-1',runId='R1',checks={
            'TC1':{'X1':{'image':shot}},
            'TC2':{'X2':{'image':dict(shot)}},
        })
        with self.assertRaisesRegex(ValueError,'reused screenshot'):
            cap.verify_unique_case_images(doc)
        doc['checks']['TC2']['X2']['image']['name']='other.png'
        with self.assertRaisesRegex(ValueError,'reused screenshot digest'):
            cap.verify_unique_case_images(doc)
        doc['checks']['TC2']={'X2':{'image':shot}}
        doc['checks']['TC1']['X2']={'image':dict(shot)}
        del doc['checks']['TC2']
        cap.verify_unique_case_images(doc)  # Same case sharing is allowed

    def test_ui_fail_still_requires_annotated_image(self):
        self.obs['layers']=self.proof['layers']=['UI']
        self.obs['screen']='/pipelines'
        self.proof['screen']='/pipelines'
        self.obs.update(bugRef='BUG-001',outputs=dict(created=1),image=self._make_shot(annotated=False))
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)
        self.path.unlink()
        self.doc=cap.new_capture(self.view,'R1','dev','2026-12-30T12:00:00+07:00')
        self.obs['image']=self._make_shot(name='bug.png',annotated=True)
        self.assertEqual(self.verify(self.pack()),'FAIL')

    def _report_case(self, kind):
        self.view['cases']['TC1']['checks'][0]['supportingReports']=[kind]
        self.obs['layers']=self.proof['layers']=['AUDIT']

    def test_required_db_report_replayed(self):
        self._report_case('DB')
        self.obs['db']=dict(method='SQL',queryId='read-1',recordKey='record-1',rowCount=0)
        self.assertEqual(self.verify(self.pack()),'PASS')

    def test_missing_report_never_passes(self):
        self._report_case('DB')
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)

    def test_missing_report_never_proves_defect(self):
        self._report_case('CONFIG')
        self.obs.update(bugRef='BUG-1',outputs=dict(created=1))
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)

    def test_performance_requires_real_sample_count(self):
        self._report_case('PERFORMANCE')
        self.obs['outputs'].update(reportId='R',metric='p95',window='1h',loadProfile='reader',sampleCount=True)
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)

    def test_check_specific_fixture(self):
        self.view['cases']['TC1']['checks'][0]['comparison']=dict(fixtureRef='other',afterOutput='created')
        self.assertEqual(self.verify(self.pack()),cap.INSUFFICIENT)
