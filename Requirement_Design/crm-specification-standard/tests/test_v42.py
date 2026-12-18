"""Black-box ownership review and preservation regressions."""
import unittest
import test_v4 as base


class Overlap(unittest.TestCase):
    config = base.Project.config
    doc = base.Project.doc
    context = base.Project.context

    def setUp(self):
        base.Project.setUp(self)
        self.cap = dict(artifact_id=base.CAP, kind='Capability')
        self.doc('cap', self.cap, '## C01 Need\nAM follows two opportunities.\n')
        self.epic['trace_links'] = [dict(relation='parent', id=base.CAP)]
        self.doc('epic',self.epic,self.body)

    def scan(self, target=base.EPIC, *flags, code=0):
        return base.cli(self.root,'overlap','--target',target,*flags,code=code)

    def test_scope_and_read_only(self):
        self.doc('sibling', dict(self.epic,artifact_id='EPIC-CRM-066'),self.body)
        self.doc('other',dict(self.epic,artifact_id='EPIC-CRM-009',trace_links=[]))
        before={p:p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(len(self.scan(base.CAP)['documents']),1)
        self.assertEqual(len(self.scan()['documents']),2)
        r=self.scan(base.CAP,'--include-epics')
        self.assertEqual([d['id'] for d in r['documents']],[base.CAP,base.EPIC,'EPIC-CRM-066'])
        self.assertEqual(before,{p:p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
        self.assertFalse(r['semantic_approval'])

    def test_candidate_types_and_fences(self):
        text='Customer, Host, BU, Amount\nAmount = Rate * Duration\nEach business opportunity has its own unique history of applied changes.\n'
        self.doc('cap',self.cap,'## C07 Acceptance\n'+text)
        self.doc('epic',self.epic,'## E14 AC\n~~~\n'+text+'~~~\n'+text)
        result=self.scan()
        self.assertEqual({c['reason'] for c in result['candidates']},{'field-list','formula','same-text'})
        for c in result['candidates']:
            self.assertEqual(len(c['locations']),2)
            self.assertGreater(c['locations'][1]['line'],7)
        self.assertTrue(result['valid'])

    def test_reference_and_specific_test_are_legitimate(self):
        self.doc('cap',self.cap,'## C05 Controls\nCTL11 Each Pipeline receives one WO Sale.\n')
        self.doc('epic',self.epic,'## E05 BR\nUse CTL11.\n## E14 AC\nRetry B after timeout. Count one linked WO for B and check A is unchanged.\n')
        self.assertEqual(self.scan()['candidates'],[])

    def test_missing_or_ambiguous(self):
        self.assertTrue(self.scan('CAP-CRM-099',code=1)['gaps'])
        self.doc('double',self.cap)
        self.assertEqual(self.scan(code=1)['gaps'][0]['problem'],'ambiguous')
        self.doc('epic',dict(self.epic,trace_links=[]))
        self.assertEqual(self.scan(code=1)['gaps'][0]['problem'],'missing parent')

    def test_context_and_opt_in_lint(self):
        result=self.context('--purpose','review','--target',base.EPIC)
        self.assertEqual(result['project']['overlap_review']['documents'][0]['sections']['C01'],2)
        self.assertIn('references/content-ownership.md',[r['path'] for r in result['files']])
        base.cli(self.root,'lint','--overlap',code=2)
        a=base.cli(self.root,'lint','--target',base.EPIC,code=1)
        b=base.cli(self.root,'lint','--target',base.EPIC,'--overlap',code=1)
        self.assertIn('overlap_review',b)
        self.assertEqual(a['issues'],b['issues'])

    def test_similar_rule_and_no_numeric_source_lists(self):
        text='BR-CRM-123 Bắt buộc kiểm quyền trên từng hồ sơ khi gửi lại yêu cầu '
        self.doc('epic',self.epic,'## E03 Flow\n'+text+'trên form.\nSRC-FL 17, 35, 57\n## E05 Rules\n'+text+'qua API.\nSRC-FL 17, 35, 57\n')
        self.assertEqual([c['reason'] for c in self.scan()['candidates']],['similar-control'])

    def test_compare_before_and_after(self):
        saved=self.root/'before.md'
        saved.write_bytes((self.spec/'epic.md').read_bytes())
        self.doc('epic',dict(self.epic,revision='r2'),'## E03 Use Case\nB01\n## E14 AC\n### AC-CRM-310\n')
        result=self.scan(base.EPIC,'--before','before.md')['preservation']
        self.assertEqual(result['after'],'r2')
        self.assertIn('PIP27-Q06',result['changes']['headings']['removed'])
        self.assertIn('BR-CRM-001',result['changes']['locators']['removed'])
        self.scan(base.CAP,'--before','before.md',code=2)
        self.scan(base.EPIC,'--before','../before.md',code=2)
        self.scan(base.EPIC,'--before','spec/epic.md',code=2)
