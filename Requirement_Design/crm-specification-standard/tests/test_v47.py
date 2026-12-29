"""Offline test review contract. Uses synthetic data only."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import kit
import kit_test_review as review


class ReviewTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.source = '# Example\n\nOne result </script><script>alert(1)</script>'
        self.target = 'EPIC-EX-1'
        self.design = self.report(None)['template']
        self.check = dict(id='X', target='Child', obligationId='O')
        self.design.update(
            obligations=[dict(id='O', title='Child', sources=['L3'], expected='Empty', fault='Old value')],
            models=[dict(id='M', title='Table', kind='Decision table', why='Condition',
                         branches=[dict(id='B', condition='Changed')])],
            cases=[dict(id='C', title='Reset', setup='Old selection', action='Change', branch='B',
                        checks=[self.check])])
        self.evidence = self.root/'proof.txt'
        self.evidence.write_text('observed')
        self.result = dict(id='C', subChecks=[dict(self.check, note='Observed', verdict='PASS',
                           evidence='proof.txt', evidenceHash=review.digest('observed'))])
        self.live = dict(id='R', kind='LIVE_RUN', environment='QA', at='2026-01-01T00:00:00Z',
                         schema='run-1', target=self.target, designHash=self.report(self.design)['designHash'],
                         results=[self.result])

    def report(self, design):
        return review.prepare(self.target, self.source, design)

    def load(self, *runs):
        data = self.report(self.design)
        review.attach_runs(data, list(runs) or [self.live], lambda x: kit.relative(self.root, x))
        return data['cases']['C']['history']

    def test_empty_and_links(self):
        self.assertEqual(self.report(None)['cases'], {})
        d = self.report(self.design)
        self.assertEqual(d['cases']['C']['sources'], ['L3'])
        self.assertEqual(d['source']['L3']['obligations'], ['O'])
        self.assertEqual(d['obligations']['O']['cases'], ['C'])
        self.assertEqual(self.load()[0]['verdict'], 'PASS')

    def test_stale(self):
        with self.assertRaisesRegex(ValueError, 'STALE_SPEC'):
            review.prepare(self.target, self.source+'!', self.design)
        self.design['cases'][0]['title'] = 'Changed'
        with self.assertRaisesRegex(ValueError, 'STALE_RUN'):
            self.load()

    def test_unmapped_and_duplicate(self):
        for key, value in [('obligationId','unknown'),('id','bad id')]:
            bad = copy.deepcopy(self.design)
            bad['cases'][0]['checks'][0][key] = value
            with self.assertRaises(ValueError):
                self.report(bad)
        self.design['cases'].append(self.design['cases'][0])
        with self.assertRaises(ValueError):
            self.report(self.design)

    def test_wrong_evidence(self):
        for k,v in [('target','Other'),('obligationId','Other'),('note',' '),('evidence','../proof.txt'),
                    ('evidenceHash','0'*64), ('verdict','INVALID')]:
            run = copy.deepcopy(self.live)
            run['results'][0]['subChecks'][0][k] = v
            with self.assertRaises((ValueError,kit.KitError)):
                self.load(run)
        self.evidence.write_text('changed')
        with self.assertRaises(ValueError):
            self.load()

    def test_missing_check(self):
        self.result['subChecks'] = []
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            self.load()
        del self.result['subChecks']
        with self.assertRaises(ValueError):
            self.load()

    def test_reaudit(self):
        audit = copy.deepcopy(self.live)
        audit.update(kind='EVIDENCE_REAUDIT', id='A', baseRun='R', at='2026-01-02T00:00:00Z')
        audit['results'][0]['subChecks'][0]['verdict'] = 'BLOCKED'
        with self.assertRaises(ValueError):
            self.load(audit)
        self.assertEqual([h['verdict'] for h in self.load(audit,self.live)], ['PASS','BLOCKED'])

    def test_html_escaping(self):
        path = self.root/'source.md'
        path.write_text(self.source)
        args = SimpleNamespace(target=self.target, test_design=None, test_run=[], format='html')
        text = review.run(vars(kit), args, self.root, path)
        self.assertNotIn('</script><script>alert', text)
        self.assertIn(r'\u003c/script>', text)
        self.assertNotIn('/*REVIEW_DATA*/', text)

    def test_release_version(self):
        import release
        self.assertRegex(release.version(kit.KIT), r'^\d+\.\d+\.\d+(-beta\.\d+)?$')


    def test_hub_sections_and_binding(self):
        hub = kit.support('review_hub')
        data = self.report(self.design)
        model = hub.bind(data)
        self.assertEqual(model['tcs']['C']['directClauses'], ['L3'])
        self.assertEqual(model['clauses']['L3']['directTcs'], ['C'])
        self.assertEqual(model['obligations']['O']['tcLinks'][0]['subCheckIds'], ['X'])
        html = hub.render(data)
        self.assertIn('Review Hub v8', html)
        self.assertIn('function renderMaster()', html)
        self.assertNotIn('/*V8_DATA*/', html)
        self.assertNotIn('EPIC-CRM-026', html)

    def test_hub_rich_text_formatting_helpers_and_xss(self):
        hub = kit.support('review_hub')
        xss = '<script>alert(1)</script><img src=x onerror=alert(1)>'
        design = copy.deepcopy(self.design)
        design['cases'][0]['setup'] = f'Mo form {xss}'
        design['cases'][0]['action'] = f'1. Buoc mot {xss}\n2. Buoc hai'
        data = self.report(design)
        run = copy.deepcopy(self.live)
        run['designHash'] = data['designHash']
        run['results'][0]['subChecks'][0]['note'] = (
            f'[Màn hình] /pipelines/create | [Các bước] (1) Mo form {xss} → (2) Kiem tra | '
            '[Thực tế] Loi | [Căn cứ Spec] L3'
        )
        review.attach_runs(data, [run], lambda x: kit.relative(self.root, x))
        html = hub.render(data)
        for fn in ('function fmtInline(', 'function fmtStepSequence(', 'function fmtSteps(', 'function fmtRichText('):
            self.assertIn(fn, html)
        self.assertNotIn('<script>alert(1)</script>', html)
        self.assertNotIn('<img src=x onerror=alert(1)>', html)
        self.assertIn(r'\u003cscript>alert(1)\u003c/script>', html)
        self.assertIn(r'\u003cimg src=x onerror=alert(1)>', html)

    def test_unknown_snapshot(self):
        p = self.root/'snapshot.html'
        p.write_text('<script>alert(1)</script>')
        with self.assertRaisesRegex(ValueError, 'Unregistered'):
            kit.support('review_hub').snapshot(p, self.source, self.target, 'html')

    def test_partial_and_reaudit(self):
        second = dict(id='Y',target='Main',obligationId='O')
        self.design['cases'][0]['checks'].append(second)
        data = self.report(self.design)
        self.live['designHash'] = data['designHash']
        self.result['subChecks'].append(dict(second,note='No sample',verdict='BLOCKED'))
        self.assertEqual(self.load()[0]['verdict'],'PARTIAL')
        self.result['verdict'] = 'PASS'
        with self.assertRaisesRegex(ValueError,'Inconsistent'):
            self.load()

    def test_simulation_never_live(self):
        data = self.report(self.design)
        self.live['kind'] = 'SIMULATION'
        review.attach_runs(data, [self.live])
        r = kit.support('review_hub').bind(data)['tcRuns']['C']
        self.assertEqual(r['liveRunCount'], 0)
        self.assertIsNone(r['latestLiveOnly'])


    def test_changed_case_retains_history_without_invalidating_siblings(self):
        self.design['cases'].extend(dict(copy.deepcopy(self.design['cases'][0]), id=i) for i in ('D','E'))
        old = self.report(self.design)
        self.live.update(designHash=old['designHash'], results=[
            dict(copy.deepcopy(self.result), id=i, bugRef='BUG-1', screenshots=['proof.png'])
            for i in ('C','D','E')])
        self.design['cases'][1]['action'] = 'Changed'
        new = self.report(self.design)
        review.attach_runs(new, [self.live], lambda x: kit.relative(self.root,x), {old['designHash']:old})
        runs = kit.support('review_hub').bind(new)['tcRuns']
        for i in ('C','E'):
            self.assertEqual(runs[i]['latest']['verdict'], 'PASS')
        self.assertIsNone(runs['D']['latest'])
        self.assertTrue(runs['D']['requiresRetest'])
        previous = runs['D']['previousRuns'][0]
        self.assertEqual(previous['bugRef'], 'BUG-1')
        self.assertEqual(previous['screenshots'], ['proof.png'])

    def test_inventory_separates_mermaid_and_table_headers(self):
        source = review.inventory('# Demo\n## AC\n| A | B |\n| --- | --- |\n| a | b |\n```mermaid\ngraph TD\n```')
        self.assertEqual([x['kind'] for x in source.values()],
                         ['editorial']*4 + ['normative','editorial','diagram','editorial'])

    def test_order_by_instant(self):
        other = dict(self.live, id='earlier', at='2026-01-01T06:01:00+07:00')
        data = self.report(self.design)
        review.attach_runs(data, [self.live,other], lambda x: kit.relative(self.root,x))
        self.assertEqual([x['run'] for x in data['cases']['C']['history']], ['earlier','R'])

    def test_shared_template_for_all_model_types(self):
        hub = kit.support('review_hub')
        template = (kit.KIT/'scripts/review_hub_v8.html').read_text(encoding='utf-8')
        for shape in ['matrix_2d','decision_table','state_flow','timeline','entity_tree','boundary_set','set_cards']:
            with self.subTest(shape=shape):
                m = self.design['models'][0]
                m.update(category='Rules',technique='Equivalence',presentation=dict(type=shape,
                    columns=['A','B','C'],rows=[dict(cells=['one','two','three'],cases=['C'])]))
                data = hub.bind(self.report(self.design))
                self.assertEqual(data['models']['M']['visual']['type'],shape)
                self.assertEqual(data['models']['M']['category'],'Rules')
                html = hub.render_payload(data)
                prefix,suffix = template.split('/*V8_DATA*/')
                self.assertTrue(html.startswith(prefix) and html.endswith(suffix))
                self.assertIn('paintMapping(hl)', html)
                self.assertIn('data-focus="related"',html)

    def test_visual_invalid_links_and_dimensions(self):
        hub = kit.support('review_hub')
        for cells, ids in [(['a','b'],['Z']),(['a'],['C']),(['a','b'],[])]:
            self.design['models'][0]['presentation'] = dict(type='matrix_2d',
                columns=['a','b'],rows=[dict(cells=cells,cases=ids)])
            with self.assertRaisesRegex(ValueError,'Invalid presentation'):
                hub.bind(self.report(self.design))

    def test_visual_inference_without_epic_id(self):
        self.design['models'][0]['kind'] = 'Chuyển trạng thái'
        data = kit.support('review_hub').bind(self.report(self.design))
        self.assertEqual(data['models']['M']['visual']['type'],'state_flow')


    def test_portable_template_without_epic_specific_rules(self):
        folder = kit.KIT/'scripts'
        templates = {p.name for p in folder.glob('*review*.html')}
        self.assertEqual(templates, {'review_hub_v8.html'})
        source = (folder/'review_hub_v8.html').read_text(encoding='utf-8')
        self.assertNotRegex(source, r'EPIC-CRM-\d+|TC-\d{3}-\d+|/Users/')
        self.assertEqual(source.count('/*V8_DATA*/'), 1)
        self.assertIn('function acMap()',source)
        self.assertIn('function mappingBar(',source)

    def test_decisions_project_only_current_case_and_keep_question(self):
        self.design['questions'] = [
            dict(id=q,title=q,owner='BA',options=[
                dict(id='A',label='A',changes=[dict(id='C',expected=q+'-A')]),
                dict(id='B',label='B',gap='New check')]) for q in ['Q1','Q2']]
        self.design['cases'][0]['execProfile']={'mode':'read_ui_api'}
        data=kit.support('review_hub').bind(self.report(self.design))
        tc=data['tcs']['C']
        self.assertTrue(tc['pending'])
        self.assertEqual([(v['questionId'],v['id'],v['lockedExpected']) for v in tc['validBranches']],
            [('Q1','A','Q1-A'),('Q1','B',''),('Q2','A','Q2-A'),('Q2','B','')])
        self.assertEqual(tc['execProfile']['mode'],'read_ui_api')
        self.assertEqual(data['obligations']['O']['branch'],'B')
        self.assertEqual(tc['validBranches'][1]['newTcGap'],'New check')

    def test_external_design_and_baseline(self):
        repo = self.root/'docs'
        repo.mkdir()
        path=repo/'example.md'
        path.write_text(self.source)
        design=self.root/'design.json'
        design.write_text(json.dumps(self.design))
        args=SimpleNamespace(target=self.target,test_design=str(design),test_run=[],format='json')
        report=review.run(vars(kit),args,repo,path)
        previous=self.root/'previous.json'
        previous.write_text(json.dumps(report))
        args.test_baseline=[str(previous)]
        self.assertEqual(review.run(vars(kit),args,repo,path)['designHash'],report['designHash'])

    def test_inventory_and_ato_only(self):
        rows=review.inventory('*Truy vết* — X\n*Căn cứ* — Y')
        self.assertEqual([v['kind'] for v in rows.values()],['editorial','editorial'])
        self.design['cases']=[]
        data=kit.support('review_hub').bind(self.report(self.design))
        self.assertEqual(data['clauses']['L3']['obligationIds'],['O'])
        self.assertEqual(data['obligations']['O']['branch'],'Chưa có ca')
        self.assertEqual(data['clauses']['L3']['directTcs'],[])


    def add_question(self, relation):
        q = dict(id='Q', title='Which behavior?', owner='BA', sources=['L3'],
                 options=[dict(id='A',label='Reset'),dict(id='B',label='Retain')])
        if relation == 'changes':
            q['options'][1]['changes'] = [dict(id='C',expected='Retain')]
        if relation == 'linked':
            self.design['obligations'][0]['question']='Q'
        self.design['questions']=[q]
        self.live['designHash']=self.report(self.design)['designHash']

    def test_decision_blocks_case_pass_but_preserves_check_pass(self):
        self.add_question('changes')
        data = self.report(self.design)
        review.attach_runs(data,[self.live],lambda x: kit.relative(self.root,x))
        hub = kit.support('review_hub').bind(data)
        self.assertTrue(hub['tcs']['C']['pending'])
        self.assertEqual(hub['tcRuns']['C']['latest']['verdict'],'PENDING_E16')
        self.assertEqual(hub['tcRuns']['C']['latest']['subChecks'][0]['verdict'],'PASS')
        self.result['verdict']='PASS'
        with self.assertRaisesRegex(ValueError,'Inconsistent verdict'):
            self.load()

    def test_unresolved_link_and_reference_only(self):
        self.add_question('linked')
        self.assertEqual(self.load()[0]['verdict'],'PENDING')
        del self.design['obligations'][0]['question']
        self.add_question('reference')
        self.assertFalse(self.report(self.design)['cases']['C']['pending'])
        self.assertEqual(self.load()[0]['verdict'],'PASS')

    def test_fail_and_partial_take_precedence_over_decision(self):
        self.add_question('changes')
        second = dict(id='Y',target='Other',obligationId='O')
        self.design['cases'][0]['checks'].append(second)
        self.live['designHash']=self.report(self.design)['designHash']
        self.result['subChecks'].append(dict(second,note='Not checked',verdict='NOT_RUN'))
        self.assertEqual(self.load()[0]['verdict'],'PARTIAL')
        self.result['subChecks'][0]['verdict']='FAIL'
        self.assertEqual(self.load()[0]['verdict'],'FAIL')

    def test_pending_obligation_cannot_pass(self):
        self.design['obligations'][0]['pending']=True
        self.live['designHash']=self.report(self.design)['designHash']
        with self.assertRaisesRegex(ValueError,'pending obligation'):
            self.load()

    def test_resolved_question_does_not_upgrade_old_evidence(self):
        self.add_question('changes')
        old=self.report(self.design)
        self.design['questions']=[]
        data=self.report(self.design)
        current=dict(self.live,id='R2',designHash=data['designHash'],at='2026-01-02T00:00:00Z')
        review.attach_runs(data,[self.live,current],lambda x: kit.relative(self.root,x),{old['designHash']:old})
        self.assertEqual([(r['verdict'],r['stale']) for r in data['cases']['C']['history']],
                         [('PENDING',True),('PASS',False)])

    def test_boundary_labels_are_independent_of_tc_id(self):
        self.design['models'][0]['presentation']=dict(type='boundary_set',
            columns=['Limit','Effect'],rows=[dict(cells=['N+1','Review'],cases=['C'])])
        hub=kit.support('review_hub').bind(self.report(self.design))
        pin=hub['models']['M']['visual']['pages'][0]['pins'][0]
        self.assertEqual(pin,dict(n='N+1',tc='C'))

