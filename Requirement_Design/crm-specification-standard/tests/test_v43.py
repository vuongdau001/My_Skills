"""Domain authoring, consumption and change review in isolated workstreams."""
import unittest
import test_v4 as base


class Domain(unittest.TestCase):
    config = base.Project.config
    doc = base.Project.doc
    context = base.Project.context

    def setUp(self):
        base.Project.setUp(self)
        self.domain = self.spec / '00-project/01-domain'
        self.path = self.domain / 'customer.md'

    def add_domain(self):
        self.domain.mkdir(parents=True)
        self.path.write_text('# Customer\n<a id="lifecycle"></a>\n## 1. Vòng đời\nActive')
        self.doc('epic', self.epic, self.body+'[Active](00-project/01-domain/customer.md#lifecycle)')

    def test_discovery_before_creation(self):
        d = self.context('--purpose','discover')
        self.assertNotIn('domain', d['project'])
        self.assertIn('references/domain-knowledge.md',[f['path'] for f in d['files']])
        self.assertIn('assets/templates/domain-policy.md',d['available_references'])
        self.assertIn('assets/templates/domain-object.md',d['available_references'])
        files = self.context('--focus','domain')['files']
        self.assertTrue({'domain-object.md','domain-policy.md','domain-map-and-data.md',
                         'domain-knowledge.md','domain-examples.md'} <= {i['path'].split('/')[-1] for i in files})
        self.assertFalse(self.domain.exists())

    def test_context_and_impact(self):
        self.add_domain()
        ref = self.context('--target',base.EPIC)['project']['domain']['references'][0]
        self.assertEqual(ref['anchors'],['lifecycle'])
        self.assertNotIn('content',ref)
        full = self.context('--target',base.EPIC,'--depth','full')
        self.assertIn('Active',full['project']['domain']['references'][0]['content'])
        d = self.context('--purpose','impact','--focus','customer')['project']['domain']
        self.assertEqual(d['used_by'][ref['path']],['spec/epic.md'])
        self.assertNotIn('EPIC',self.path.read_text())

    def test_forbid_backlink_and_generated_anchor(self):
        self.add_domain()
        self.path.write_text('# Customer\n## Lifecycle\n[Back](../../epic.md)')
        d = base.cli(self.root,'lint',code=1)
        codes = {i['code'] for i in d['issues']}
        self.assertTrue({'domain-backlink','domain-unstable-anchor'} <= codes)

    def test_duplicate_anchor(self):
        self.add_domain()
        self.path.write_text(self.path.read_text()+'\n<a id="lifecycle"></a>')
        self.assertIn('domain-anchor',[i['code'] for i in base.cli(self.root,'lint',code=1)['issues']])
