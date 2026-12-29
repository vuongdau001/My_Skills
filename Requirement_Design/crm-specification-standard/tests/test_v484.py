"""Regression checks for evidence isolation across checks, runs and environments."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import kit_test_review as review
import kit_review_hub as hub


class EvidenceBindingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'observations.json'
        self.text = '# Example\n## Scope\nNo duplicate submission'
        self.design = dict(schema='review-2', target='T', basisHash='pin', contract='book',
            sourceHash=review.digest(self.text), questions=[],
            models=[dict(id='M',title='Compare',kind='Table',why='Compare',
                         branches=[dict(id='B',condition='Open')])],
            obligations=[dict(id='O',sources=['L3'],title='Command',expected='No POST',fault='Write')],
            cases=[dict(id='A',branch='B',title='Test',setup='Ready',action='Submit',checks=[
                dict(id='X',target='Command',obligationId='O',proof=dict(
                    layers=['API'],inputs={'missing':'Type'},expected={'posts':0}))])])
        self.proof = self.design['cases'][0]['checks'][0]['proof']
        record = dict(missing='Type', posts=0)
        self.doc = dict(runId='R',environment='qa',
                        checks={'A':{'X':record,'Y':dict(record)},'B':{'X':dict(record)}})
        self.check = dict(id='X',target='Command',obligationId='O',verdict='PASS',
            note='[Màn hình] Create | [Các bước] Submit | [Thực tế] No POST | [Căn cứ Spec] L3',
            basis=['L3'],reason='No command sent',nextStep='Keep trace',
            locator='checks.A.X',evidence=self.path.name,
            actual=dict(layers=['API'],steps='Submit',data='Missing type',observed='No POST',
                        inputs={'missing':'Type'},outputs={'posts':0}))
        self.run = dict(schema='run-3',kind='LIVE_RUN',id='R',target='T',environment='qa',
                        at='2026-01-01T00:00:00Z',results=[dict(id='A',subChecks=[self.check])])

    def verify(self, audit=False, text=None):
        report = review.prepare('T',self.text,self.design)
        report['audit'] = dict(runSchema='run-3')
        self.run['designHash'] = report['designHash']
        raw = text if text is not None else json.dumps(self.doc)
        self.path.write_text(raw,encoding='utf-8')
        self.check['evidenceHash'] = review.digest(raw)
        runs = [self.run]
        if audit:
            other = copy.deepcopy(self.run)
            other.update(id='RECHECK',kind='EVIDENCE_REAUDIT',baseRun='R',
                         baseDesignHash=report['designHash'],baseDigest=review.canonical(self.run),
                         at='2026-01-02T00:00:00Z')
            other['results'][0]['subChecks'][0].update(excerpt='No POST',reviewReason='Recheck')
            runs.append(other)
        review.attach_runs(report,runs,lambda name:self.path)
        return report['cases']['A']['history'][-1]['checks']['X']['verification']

    def test_control_and_reaudit_use_live_identity(self):
        self.assertEqual(self.verify()['mode'],'structured_pinned')
        self.assertEqual(self.verify(audit=True)['mode'],'structured_pinned')

    def test_same_values_sibling_and_other_case(self):
        for loc in ('checks.A.Y','checks.B.X'):
            self.check['locator']=loc
            with self.assertRaisesRegex(ValueError,'A/X: locator'):
                self.verify()

    def test_conflicting_locator(self):
        self.check['actual']['locator']='checks.A.Y'
        with self.assertRaisesRegex(ValueError,'conflicting locators'):
            self.verify()

    def test_wrong_run_and_environment(self):
        for name in ('runId','environment'):
            before = self.doc[name]
            self.doc[name]='different'
            with self.assertRaisesRegex(ValueError,'evidence mismatch for '+name):
                self.verify()
            del self.doc[name]
            with self.assertRaisesRegex(ValueError,'requires runId and environment'):
                self.verify()
            self.doc[name]=before

    def test_output_cannot_overwrite_input(self):
        self.check['actual']['outputs']['missing']='Other'
        self.doc['checks']['A']['X']['missing']='Other'
        with self.assertRaisesRegex(ValueError,'overlapping inputs and outputs'):
            self.verify()

    def test_collision_in_design(self):
        self.proof['expected']['missing']='Type'
        with self.assertRaisesRegex(ValueError,'overlapping proof'):
            self.verify()

    def test_input_and_output_compared_separately(self):
        for key in ('missing','posts'):
            with self.assertRaisesRegex(ValueError,'evidence mismatch for '+key):
                self.verify(text=json.dumps(self.doc).replace('"'+key+'":','"removed":'))

    def test_duplicate_json_property(self):
        with self.assertRaisesRegex(ValueError,'Duplicate JSON property'):
            self.verify(text='{"runId":"wrong",'+json.dumps(self.doc)[1:])

    def test_custom_format_requires_design_mapping(self):
        self.doc['rows']=[self.doc.pop('checks')['A']['X']]
        self.check['locator']='rows.0'
        with self.assertRaisesRegex(ValueError,'not pinned'):
            self.verify()
        self.proof['locator']='rows.0'
        self.assertTrue(self.verify()['structuredMatched'])
        self.check['locator']='rows.1'
        with self.assertRaisesRegex(ValueError,'not pinned'):
            self.verify()

    def test_unconfirmed_observation_still_checks_inputs(self):
        self.check.update(verdict='INSUFFICIENT_EVIDENCE')
        self.check['actual'].pop('outputs')
        self.doc['checks']['A']['X']['missing']='Other'
        with self.assertRaisesRegex(ValueError,'evidence mismatch for missing'):
            self.verify()


    def test_text_locator_scoped_to_one_section(self):
        self.path = self.path.with_suffix('.md')
        self.check['locator']='no submission'
        def section(sid, text):
            header = dict(runId='R',environment='qa',caseId='A',checkId=sid)
            return '@evidence '+json.dumps(header)+'\n'+text+'\n'
        self.assertTrue(self.verify(text=section('X','no submission'))['needsHumanReview'])
        with self.assertRaisesRegex(ValueError,'locator'):
            self.verify(text=section('X','unknown')+section('Y','no submission'))
        with self.assertRaisesRegex(ValueError,'matching @evidence'):
            self.verify(text=section('Y','no submission'))

    def test_duplicate_custom_mapping(self):
        self.proof['locator']='rows.0'
        other=copy.deepcopy(self.design['cases'][0])
        other['id']='B'
        self.design['cases'].append(other)
        with self.assertRaisesRegex(ValueError,'duplicate custom locator'):
            self.verify()

    def test_conflicting_live_reference(self):
        self.check['fromCheck']='Y'
        with self.assertRaisesRegex(ValueError,'invalid live check reference'):
            self.verify()

    def test_html_renders_multilayer_bylayer_and_markdown_evidence(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        json_path = Path(tmp.name) / 'checks.json'
        md_path = Path(tmp.name) / 'audit.md'
        design = dict(
            schema='review-2', target='T', basisHash='pin', contract='book',
            sourceHash=review.digest(self.text), questions=[],
            models=[dict(id='M', title='Compare', kind='decision_table', why='Compare',
                         branches=[dict(id='B', condition='Open')])],
            obligations=[
                dict(id='O1', sources=['L3'], title='UI and API check', expected='Saved once', fault='Duplicate'),
                dict(id='O2', sources=['L3'], title='Audit actor check', expected='Actor recorded', fault='Missing actor'),
            ],
            cases=[dict(
                id='A', branch='B', title='Multi-layer case', setup='Ready', action='Submit',
                checks=[
                    dict(id='X1', target='UI and API check', obligationId='O1',
                         proof=dict(layers=['UI', 'API'], screen='/create',
                                    inputs={'missing': 'Type'}, expected={'posts': 0})),
                    dict(id='X2', target='Audit actor check', obligationId='O2',
                         proof=dict(layers=['AUDIT'])),
                ]
            )]
        )
        json_raw = json.dumps(dict(runId='R', environment='qa',
                                   checks={'A': {'X1': {'missing': 'Type', 'posts': 0}}}))
        md_raw = ('@evidence {"runId":"R","environment":"qa","caseId":"A","checkId":"X2"}\n'
                  'Recorded actor txdat2 in audit trail.\n')
        json_path.write_text(json_raw, encoding='utf-8')
        md_path.write_text(md_raw, encoding='utf-8')
        report = review.prepare('T', self.text, design)
        report['audit'] = dict(runSchema='run-3')
        run = dict(
            schema='run-3', kind='LIVE_RUN', id='R', target='T', environment='qa',
            designHash=report['designHash'], at='2026-01-01T00:00:00Z',
            results=[dict(id='A', subChecks=[
                dict(id='X1', target='UI and API check', obligationId='O1', verdict='PASS',
                     note='[Màn hình] /create | [Các bước] Submit | [Thực tế] No POST | [Căn cứ Spec] L3',
                     basis=['L3'], reason='Both UI and API verified', nextStep='Keep trace',
                     locator='checks.A.X1', evidence=json_path.name, evidenceHash=review.digest(json_raw),
                     actual=dict(layers=['UI', 'API'], screen='/create', steps='Submit',
                                 data='Missing type', observed='No POST',
                                 byLayer={'UI': 'Button disabled on form', 'API': 'Zero POST requests sent'},
                                 inputs={'missing': 'Type'}, outputs={'posts': 0})),
                dict(id='X2', target='Audit actor check', obligationId='O2', verdict='PASS',
                     note='[Màn hình] /audit | [Các bước] Inspect audit | [Thực tế] Actor txdat2 | [Căn cứ Spec] L3',
                     basis=['L3'], reason='Audit log matched', nextStep='Keep trace',
                     locator='Recorded actor txdat2', evidence=md_path.name, evidenceHash=review.digest(md_raw),
                     actual=dict(layers=['AUDIT'], steps='Inspect audit', data='Audit log',
                                 observed='Actor txdat2 recorded')),
            ])]
        )
        files = {json_path.name: json_path, md_path.name: md_path}
        review.attach_runs(report, [run], lambda name: files[name])
        html = hub.render(report)
        self.assertNotIn('/*V8_DATA*/', html)
        self.assertIn('Button disabled on form', html)
        self.assertIn('Zero POST requests sent', html)
        self.assertIn('checks.A.X1', html)
        self.assertIn('Recorded actor txdat2', html)
        self.assertIn('Chờ xác minh độc lập', html)
        self.assertNotIn('<script>alert', html)
        # Parse embedded payload back cleanly
        payload = json.JSONDecoder().raw_decode(html.split('const DATA = ', 1)[1])[0]
        subs = {s['id']: s for s in payload['tcRuns']['A']['latest']['subChecks']}
        self.assertEqual(subs['X1']['actual']['byLayer']['UI'], 'Button disabled on form')
        self.assertEqual(subs['X1']['actual']['byLayer']['API'], 'Zero POST requests sent')
        self.assertEqual(subs['X1']['verification']['mode'], 'human_required')
        self.assertEqual(subs['X2']['verification']['mode'], 'human_required')

