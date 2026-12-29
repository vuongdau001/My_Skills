"""Capability-first authoring, Epic delivery and migration safeguards."""
from pathlib import Path
import json
import re
import subprocess
import sys
import unittest
import test_v4 as base

KIT = base.KIT


class TwoLevels(unittest.TestCase):
    setUp = base.Project.setUp
    doc = base.Project.doc
    config = base.Project.config
    context = base.Project.context

    def migrate(self, *args, code=0):
        run = subprocess.run([sys.executable, '-B', str(KIT.with_name('upgrade_41.py')),
                              '--repo', str(self.root), *args], text=True, capture_output=True)
        self.assertEqual(code, run.returncode, run.stderr + run.stdout)
        return json.loads(run.stdout)

    def test_upgrade_preview_apply_and_repeat(self):
        self.ws.update(delivery_mode='epic_direct', layout='numbered', prototype_gate=True)
        self.config()
        folder = self.spec/'03-stories'
        folder.mkdir()
        (folder/'.crm-spec-kit-keep').write_text('CRM scaffold marker. This is not a requirement or approval.\n')
        self.assertFalse(self.migrate()['applied'])
        self.assertTrue(folder.exists())
        self.assertTrue(self.migrate('--apply')['applied'])
        self.assertFalse(folder.exists())
        del self.ws['delivery_mode']
        ws = json.loads((self.root/'.agents/crm-spec-kit.json').read_text())['workstreams'][0]
        self.assertEqual(self.ws, ws)
        self.assertEqual(self.migrate()['changed_workstreams'], [])

    def test_stop_before_modifying_real_work(self):
        self.ws['delivery_mode']='story_based'
        self.config()
        old = self.spec/'04-tasks'
        old.mkdir()
        (old/'work.md').write_text('keep this')
        self.doc('legacy', dict(kind='Story',artifact_id='STORY-CRM-001'))
        before = {p:p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        report = self.migrate('--apply', code=1)
        self.assertEqual(len(report['blockers']), 2)
        self.assertEqual(before, {p:p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_symlink_marker_not_deleted(self):
        folder = self.spec/'03-stories'
        folder.mkdir()
        (folder/'.crm-spec-kit-keep').symlink_to(self.spec/'epic.md')
        self.migrate('--apply', code=1)
        self.assertTrue((folder/'.crm-spec-kit-keep').is_symlink())

    def test_ids_and_retired_workflow(self):
        for prefix in ['STORY', 'TASK']:
            base.cli(self.root, 'next-id', prefix, code=2)
        for prefix in ['CAP', 'EPIC']:
            self.assertIn(prefix+'-CRM-',json.dumps(base.cli(self.root,'next-id',prefix)))
        self.context('crm-prepare-stories',code=2)

    def test_capability_before_epic_and_questions(self):
        (self.spec/'epic.md').unlink()
        self.doc('cap',dict(artifact_id=base.CAP,kind='Capability'),
                 '## C01 Need\n## C08 Questions\n### Q01 First\n#### **Q-CAP04-02 Change**\n'
                 '### PIP27-Q03 Later\n```text\n### Q-CAP04-09 Code\n```\n### Other\n')
        d=self.context('--purpose','refine','--target',base.CAP)['project']
        self.assertEqual('sources',d['reading_order'][0])
        self.assertEqual(3,len(d['decision_headings']))

    def test_parent_scope(self):
        self.epic['trace_links']=[dict(id=base.CAP,relation='parent',path='cap.md')]
        self.doc('epic',self.epic,self.body)
        self.doc('cap',dict(artifact_id=base.CAP,kind='Capability'),'## C01 Need\n## C06 Allocation\n```text\n## C08 Hidden\n```\n')
        d=self.context('--purpose','author','--target',base.EPIC)['project']
        scope=d['capability_scope'][0]
        self.assertEqual(scope['id'],base.CAP)
        self.assertEqual([2,3],[s['line'] for s in scope['sections']])

    def test_retired_catalog_bindings(self):
        root=KIT.parents[1]
        manifest=json.loads((root/'reference-manifest.json').read_text())
        self.assertEqual(len(manifest['functions']),14)
        retired=r'(?i)\b(story|stories|task|tasks|epic_direct|story_based|delivery.mode|invest|[st]\d\d)\b'
        self.assertNotRegex(json.dumps(manifest),retired)
        for p in root.rglob('*.md'):
            if p.name.startswith(('UPGRADE','CHANGELOG')):
                continue
            self.assertIsNone(re.search(retired,p.read_text()),p.name)

    def test_e15_applies_to_multiple_deliveries(self):
        opts=['score','--target',base.EPIC,'--item','E15']
        d=base.cli(self.root,*opts,'--init','--artifact','spec/epic.md','--kind','Epic',
                   '--revision','r1','--scope','release-1')
        t=d['targets'][0]
        t['items'][0].update(applicability='applies',present=False,level=0,
                              rationale='Missing allocation across two releases')
        (self.root/'score.json').write_text(json.dumps(d))
        base.cli(self.root,*opts,'--assessment','score.json')
