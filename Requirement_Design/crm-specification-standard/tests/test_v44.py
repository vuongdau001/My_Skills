"""Check guidance delivery, not semantic correctness of project content."""
import unittest
import test_v4 as base


class DomainLayers(unittest.TestCase):
    config = base.Project.config
    doc = base.Project.doc
    context = base.Project.context
    setUp = base.Project.setUp

    def test_five_templates_without_project_domain(self):
        for purpose in ('discover', 'review', 'refine'):
            with self.subTest(purpose=purpose):
                d = self.context('--purpose', purpose, '--focus', 'domain')
                files = [i['path'] for i in d['files']]
                for name in ('domain-map', 'domain-object', 'domain-policy', 'shared-concept', 'shared-data'):
                    path = 'assets/templates/'+name+'.md'
                    self.assertEqual(files.count(path), 1)
                    self.assertIn(path, d['available_references'])
        self.assertFalse((self.spec/'00-project/01-domain').exists())

    def test_semantic_review_guidance(self):
        d = self.context('--purpose', 'review', '--focus', 'domain')
        bodies = {i['path']: i['content'] for i in d['files']}
        guide = bodies['references/domain-knowledge.md']
        for layer in ('Domain', 'Capability', 'Epic', 'Solution'):
            self.assertIn('| '+layer+' |', guide)
        checklist = guide.split('## Tám câu hỏi review Domain')[1]
        for n in range(1, 9):
            self.assertIn('\n'+str(n)+'. ', checklist)
        examples = bodies['references/domain-examples.md']
        for choice in ('Có', 'Không', 'Một phần', 'Chưa chốt'):
            self.assertIn('| '+choice+' |', examples)

    def test_previous_template_id_still_resolves(self):
        d = self.context('--reference','TPL-DOMAIN-MAP-DATA')
        old = next(i for i in d['files'] if i['path'].endswith('domain-map-and-data.md'))
        for link in ('domain-map.md', 'shared-data.md'):
            self.assertIn('('+link+')', old['content'])

    def test_change_assessment_is_read_only(self):
        before = {p:p.read_bytes() for p in self.spec.rglob('*.md')}
        d = self.context('--purpose','impact','--focus','domain')
        content = next(i['content'] for i in d['files'] if i['path']=='workflows/crm-assess-change.md')
        self.assertIn('thay đổi nghĩa', content)
        self.assertEqual(before,{p:p.read_bytes() for p in self.spec.rglob('*.md')})
