"""Domain lint and release regressions in isolated projects."""
import json
import sys
import unittest
import test_v4 as base

sys.path.insert(0, str(base.ROOT/'scripts'))
import kit
import release


class Review(unittest.TestCase):
    config = base.Project.config
    doc = base.Project.doc
    context = base.Project.context

    def setUp(self):
        base.Project.setUp(self)
        self.d = self.spec/'00-project/01-domain'
        self.d.mkdir(parents=True)
        self.index = self.d/'README.md'
        self.page = self.d/'customer.md'
        self.page.write_text('# Customer')

    def issues(self, code=0):
        return {(x['level'], x['code']) for x in base.cli(self.root,'lint',code=code)['issues']}

    def test_navigation(self):
        self.page.write_text('[self](customer.md)')
        self.assertTrue({('WARN','domain-index'),('WARN','domain-orphan')} <= self.issues())
        (self.d/'domain-map.md').write_text('[customer](customer.md)')
        self.index.write_text('[map](domain-map.md)')
        self.assertNotIn(('WARN','domain-orphan'), self.issues())
        self.assertIn(('WARN','domain-index'), self.issues())
        self.index.write_text('[map](domain-map.md) [customer](customer.md)')
        self.assertFalse(any(c.startswith('domain-') for _, c in self.issues()))

    def test_placeholder_and_fence(self):
        self.page.write_text('~~~markdown\n<Tên miền>\n~~~\n<a id="scope"></a>')
        self.assertNotIn(('WARN','domain-placeholder'),self.issues())
        self.page.write_text('> Bounded Context: <Tên miền>')
        self.assertIn(('WARN','domain-placeholder'),self.issues())

    def test_backlink_warning(self):
        self.page.write_text('CAP-CRM-001')
        self.assertIn(('WARN','domain-backlink'), self.issues())
        self.page.write_text('[consumer](../../epic.md)')
        self.assertIn(('WARN','domain-backlink'), self.issues())

    def test_missing_targets_and_removed_anchor(self):
        for name in ['domain-map.md','00-shared/shared-data.md']:
            path = self.d/name
            path.parent.mkdir(exist_ok=True)
            path.write_text('[missing](missing.md)')
            self.assertIn(('ERROR','broken-link'),self.issues(1))
            path.write_text('# Test')
        self.index.write_text('[customer](customer.md#removed)')
        self.assertIn(('ERROR','domain-unstable-anchor'),self.issues(1))

    def test_context(self):
        data = self.context('--purpose','review','--focus','domain')
        guide = next(f['content'] for f in data['files'] if f['path']=='references/domain-knowledge.md')
        for term in ['Concept Review','Bounded Context Review','Cross-context Review',
                     'Năm câu hỏi','Ảnh hưởng của vòng đời','chi phí duy trì','Thuật ngữ theo ngữ cảnh']:
            self.assertIn(term,guide)

    def test_clean_package(self):
        for name in ['.DS_Store','Thumbs.db','__MACOSX/a','__pycache__/b','._extra',
                     '.pytest_cache/c','nested/.DS_Store','x.pyc']:
            path = self.d/name
            path.parent.mkdir(exist_ok=True)
            path.write_text('ignore')
        self.assertEqual(set(kit.package_files(self.d)), {'customer.md'})

    def test_version_mismatch(self):
        version = release.version(base.ROOT)
        (self.d/'reference-manifest.json').write_text(json.dumps({'version':version}))
        (self.d/'CHANGELOG.md').write_text('# Previous 0.0.1')
        with self.assertRaisesRegex(ValueError, 'CHANGELOG'):
            release.version(self.d)
