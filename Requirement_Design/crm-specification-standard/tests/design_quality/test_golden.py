"""Each scenario must transfer unchanged to all three domains."""
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
import kit_test_review as rules
from .fixtures import samples


class DesignQuality(unittest.TestCase):
    def test_coverage(self):
        counts=Counter((code,label) for code,label,*_ in samples())
        self.assertEqual(len(counts),15)
        for (_,label),count in counts.items():
            self.assertEqual(count,dict(BAD=5,GOOD=4,EDGE=3)[label])
        self.assertEqual(len({r[2] for r in samples()}),60)

    def test_no_domain_constants(self):
        import inspect
        for fn in (rules.design_constraints, rules.valid_reports, rules.check_migration):
            self.assertNotRegex(inspect.getsource(fn),r'(?i)\b(?:order|invoice|warehouse|pipeline|wo|ams|fc)\b|EPIC-CRM-')


def test_method(index):
    def run(self):
        for entity in ('Order','Invoice','Warehouse'):
            code,label,name,d,old=list(samples(entity))[index]
            with self.subTest(entity=entity,code=code,label=label,name=name):
                findings=rules.audit_design_checks(d)
                if old:
                    findings+=rules.audit_migration(d['cases'][0],old)
                actual=[f['code'] for f in findings if f['code']!='OPEN_DOMAIN_DENOMINATOR_UNKNOWN']
                self.assertEqual(actual, [code] if label=='BAD' else [])
    return run


for idx, (_,label,name,*_) in enumerate(samples()):
    setattr(DesignQuality, 'test_%02d_%s_%s'%(idx+1,label,name.replace(' ','_')),test_method(idx))
del test_method
