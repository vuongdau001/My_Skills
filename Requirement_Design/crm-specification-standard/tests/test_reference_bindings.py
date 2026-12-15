"""Integration tests: link binding must not weaken identity or evidence checks."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1] / 'scripts/kit.py'


class Bindings(unittest.TestCase):
    def lint(self, relation, binding=None, pins=False, missing=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / '.agents').mkdir()
            (root / 'spec').mkdir()
            (root / '.agents/crm-spec-kit.json').write_text(json.dumps({
                'schema_version': 1, 'kit_id': 'crm-specification-standard',
                'id_namespace': 'CRM', 'workstreams': [{
                    'id': 'p3', 'spec_root': 'spec', 'sources': [], 'read_only': []}]}))
            def write(name, meta):
                (root / 'spec' / name).write_text('# Fixture\n\n```crm-spec-kit\n' + json.dumps(meta) + '\n```\n')
            write('target.md', {'schema_version': 1, 'artifact_id': 'CAP-CRM-001',
                                'kind': 'Capability', 'revision': 'r2', 'defined_ids': [], 'references': []})
            ref = {'id': 'CAP-CRM-001', 'path': 'missing.md' if missing else 'target.md', 'relation': relation}
            if binding:
                ref['binding'] = binding
            if pins:
                ref.update(revision='r1', sha256='0' * 64)
            write('consumer.md', {'schema_version': 1, 'artifact_id': 'CAP-CRM-002',
                                  'kind': 'Capability', 'revision': 'r1', 'defined_ids': [],
                                  'references': [], 'trace_links': [ref]})
            run = subprocess.run([sys.executable, str(KIT), 'lint', '--repo', str(root),
                                  '--workstream', 'p3'], capture_output=True, text=True)
            self.assertIn(run.returncode, (0, 1), run.stderr + run.stdout)
            return json.loads(run.stdout)['issues']

    def codes(self, *args, **kwargs):
        return {i['code'] for i in self.lint(*args, **kwargs)}

    def test_parent_without_pin(self):
        self.assertNotIn('reference-revision', self.codes('parent'))

    def test_legacy_structural_pins_do_not_cascade(self):
        codes = self.codes('parent', pins=True)
        self.assertFalse(codes & {'stale-revision', 'stale-reference', 'dependency-review'})

    def test_live_without_pin(self):
        self.assertNotIn('reference-revision', self.codes('depends-on'))

    def test_changed_live_pin_is_review_warning(self):
        issues = [i for i in self.lint('depends-on', pins=True) if i['code'] == 'dependency-review']
        self.assertTrue(issues)
        self.assertTrue(all(i['level'] == 'WARN' for i in issues))

    def test_snapshot_still_blocks_changed_input(self):
        codes = self.codes('verifies', pins=True)
        self.assertTrue({'stale-reference', 'stale-revision'} <= codes)

    def test_snapshot_requires_pins(self):
        self.assertTrue({'reference-revision', 'evidence-pin'} <= self.codes('verifies'))

    def test_cannot_downgrade_verification(self):
        self.assertIn('reference-binding', self.codes('verifies', 'live'))

    def test_missing_target_still_fails(self):
        self.assertIn('reference-path', self.codes('parent', missing=True))

    def test_invalid_binding_fails(self):
        self.assertIn('reference-binding', self.codes('depends-on', 'unknown'))


if __name__ == '__main__':
    unittest.main()
