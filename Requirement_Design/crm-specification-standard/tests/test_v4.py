"""Black-box tests for the package and isolated projects. No production writes."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / 'scripts/kit.py'
EPIC = 'EPIC-CRM-027'
CAP = 'CAP-CRM-004'


def cli(repo, *args, code=0):
    r = subprocess.run([sys.executable, '-B', str(KIT), *args, '--repo', str(repo)],
                       text=True, capture_output=True)
    if r.returncode != code:
        raise AssertionError((r.returncode, args, r.stderr[:500], r.stdout[:500]))
    return json.loads(r.stderr if code == 2 else r.stdout)


class Project(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.spec = self.root / 'spec'
        self.spec.mkdir()
        (self.root / '.agents').mkdir()
        self.ws = dict(id='p3', spec_root='spec', sources=[], read_only=[])
        self.config()
        self.epic = dict(artifact_id=EPIC, kind='Epic', epic_policy='use-case-v1',
                         use_case=dict(level='user-goal',locator='#e03-use-case'))
        self.body = ('## E03 Use Case\nCustomer Active B01 OUT02\n## E08 UI\n'
                     '## E14 AC\n### AC-CRM-310\nB01 BR-CRM-001\n'
                     '## E16 Decisions\n### PIP27-Q06 WO\n')
        self.doc('epic', self.epic, self.body)

    def config(self):
        (self.root / '.agents/crm-spec-kit.json').write_text(json.dumps(
            dict(schema_version=1, kit_id='crm-specification-standard',
                 id_namespace='CRM', workstreams=[self.ws])))

    def doc(self, name, meta, body=''):
        (self.spec / (name+'.md')).write_text('# Example\n'+body+'\n```crm-spec-kit\n'+
            json.dumps(dict(schema_version=1,revision='r1') | meta)+'\n```\n')

    def context(self, *args, code=0):
        return cli(self.root, 'context', *args, '--format','json',code=code)

    def test_revision_identity_and_no_writes(self):
        before = {p:p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        d = self.context('crm-specify-epic','--target', EPIC)
        self.assertEqual(d['input_revision'],'r1')
        self.assertLess(d['characters'], int(123140 * .20))
        self.assertFalse(any('commit-message' in f['path'] for f in d['files']))
        self.assertIn('revision_mismatch', self.context('--target', EPIC,'--revision','x',code=1)['missing_context'])
        self.assertIn('target_missing', self.context('--target','EPIC-CRM-999',code=1)['missing_context'])
        self.assertEqual(before,{p:p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_ambiguous_missing_revision_and_wrong_kind(self):
        self.doc('copy',self.epic)
        self.assertIn('target_ambiguous',self.context('--target',EPIC,code=1)['missing_context'])
        self.doc('copy',dict(artifact_id=CAP,kind='Capability',revision=''))
        self.assertIn('revision_unknown',self.context('--target',CAP,code=1)['missing_context'])
        self.assertIn('kind_mismatch',self.context('--target',EPIC,'--target-kind','Capability',code=1)['missing_context'])

    def test_graph_handles_cycle_and_reverse_relation(self):
        self.doc('cap',dict(artifact_id=CAP,kind='Capability',
                 trace_links=[dict(id=EPIC,relation='supports'),dict(id=EPIC,relation='depends-on')]))
        self.doc('other',dict(artifact_id='EPIC-CRM-028',kind='Epic'),EPIC+' Revenue')
        d = self.context('--target', EPIC,'--purpose','impact','--focus','Revenue')['project']
        self.assertEqual([CAP],[x['id'] for x in d['dependencies']])
        self.assertEqual([CAP],[x['id'] for x in d['consumers']])
        self.assertTrue(any(c['path']=='spec/other.md' for c in d['candidates']))

    def test_oracle_navigation_is_not_a_verdict(self):
        d=self.context('--target',EPIC,'--purpose','test','--focus','Active')['project']
        self.assertEqual(d['matches_total'],1)
        self.assertEqual(d['decision_headings'][0]['line'],9)
        self.assertEqual(d['check_for_missing_e14_refs'],['OUT02'])
        self.assertEqual(d['verification_refs'][-1]['ids'],['B01','BR-CRM-001'])
        self.assertNotIn('verdict',d)

    def test_depth_reference_and_focus(self):
        a=self.context('--target',EPIC,'--purpose','implement','--focus','backend')
        b=self.context('--target',EPIC,'--purpose','implement','--depth','minimal')
        c=self.context('--target',EPIC,'--purpose','implement','--full','--reference','D05')
        self.assertNotIn('E08 UI',[x['title'] for x in a['project']['sections']])
        self.assertLess(b['characters'],a['characters'])
        self.assertLess(a['characters'],c['characters'])
        self.assertIn('E08 UI',c['project']['target_text'])
        self.assertNotIn('target_text',a['project'])
        self.assertTrue(any('permissions-and-data-access' in x['path'] for x in c['files']))

    def test_epic_delivery(self):
        for f in ['crm-check-readiness','crm-check-handoff']:
            self.assertTrue(self.context(f,'--target',EPIC)['valid'])

    def test_config_boundaries(self):
        self.ws['implementation_paths']={'web':'spec'}
        self.config()
        self.assertTrue(self.context()['implementation_paths']['web']['exists'])
        self.ws['implementation_paths']={'web':'../outside'}
        self.config()
        self.context(code=2)
        del self.ws['implementation_paths']
        self.ws['delivery_mode']='unexpected'
        self.config()
        self.context(code=2)

    def test_stale_evidence_does_not_pass(self):
        self.epic['evidence']=[dict(path='source.md',sha256='0'*64)]
        self.doc('epic',self.epic)
        (self.spec/'source.md').write_text('v2')
        d=self.context('--target',EPIC)['project']
        self.assertFalse(d['evidence_paths'][0]['pin_matches'])
        self.ws['prototype_gate']=True
        self.config()
        audit=cli(self.root,'lint','--target',EPIC,'--gate','readiness',code=1)
        self.assertIn('prototype-gate',{i['code'] for i in audit['issues']})

    def test_conditional_e15(self):
        opts=['score','--target',EPIC,'--item','E15']
        d=cli(self.root,*opts,'--init','--artifact','spec/epic.md','--kind','Epic',
              '--revision','r1','--scope','create')
        t=d['targets'][0]
        self.assertEqual(len(t['items']),1)
        ref=dict(path=t['path'],revision=t['revision'],sha256=t['sha256'],locator='#e03-use-case')
        t['items'][0].update(applicability='na',rationale='one delivery',
                              na_confirmation=dict(reviewer='QA',evidence=[ref]))
        (self.root/'score.json').write_text(json.dumps(d))
        cli(self.root,*opts,'--assessment','score.json',code=0)
        cli(self.root,'score','--assessment','score.json',code=2)

    def test_table_decisions_and_declared_locators(self):
        self.epic['trace_links']=[dict(id=CAP,relation='parent',path='cap.md#c05')]
        self.doc('epic',self.epic,self.body+'| Chờ xác nhận | BL-001 |\n')
        d=self.context('--target',EPIC)['project']
        self.assertEqual([10],d['decision_review_lines'])
        self.assertEqual(d['dependencies'][0]['links'][0]['ref'],'cap.md#c05')
        self.assertEqual(d['dependencies'][0]['status'],'missing')

    def test_author_routes_and_design_stays_authorized(self):
        self.doc('cap',dict(artifact_id=CAP,kind='Capability'))
        self.assertEqual(self.context('--purpose','refine','--target',CAP)['function'],'crm-define-capability')
        self.assertEqual(self.context('crm-design-solution','--target',EPIC)['purpose'],'author')
        self.assertIn('delivery_target',self.context('crm-check-readiness',code=1)['missing_context'])

    def test_install_and_doctor(self):
        with tempfile.TemporaryDirectory() as directory:
            repo=Path(directory)
            args=['install','--agent','codex','--workstream','p3','--spec-root','spec']
            cli(repo,*args)
            self.assertFalse((repo/'.agents/crm-spec-kit.json').exists())
            cli(repo,*args,'--apply')
            self.assertTrue(cli(repo,'doctor','--agent','codex')['healthy'])
            self.assertNotIn('delivery_mode',cli(repo,'context','--format','json'))
            for old in ('03-stories','04-tasks'):
                self.assertFalse((repo/'spec'/old).exists())
            retired = subprocess.run([sys.executable, str(KIT), *args, '--repo', str(repo),
                                      '--delivery-mode', 'story_based'], capture_output=True, text=True)
            self.assertEqual(retired.returncode, 2)
            self.assertIn('unrecognized arguments', retired.stderr)
