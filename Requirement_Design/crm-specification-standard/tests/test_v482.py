"""Evidence boundaries for beta.2."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import kit_test_review as review


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.need = dict(proof=dict(layers=['UI'],screen='/create',
                                    inputs={'zoom':75},expected={'editable':False}))
        self.ob = dict(sources=['L1'])
        self.actual = dict(data='A',steps='Set zoom',observed='Disabled',layers=['UI'],
                           screen='/create',inputs={'zoom':75},outputs={'editable':False})
        self.check = dict(id='X',note='[Màn hình] A | [Các bước] B | [Thực tế] C | [Căn cứ Spec] L1',
                          verdict='PASS',basis=['L1'],actual=self.actual)

    def validate(self):
        return review.check_observation(self.check,self.need,self.ob,'T',[],None)

    def test_scope(self):
        self.assertEqual(self.validate(),[])
        self.need['proof']['layers'].append('API')
        with self.assertRaisesRegex(ValueError,'layer'):
            self.validate()

    def test_sample(self):
        for inputs in ({'viewport':75},{'zoom':'75'},{'zoom':125}):
            self.actual['inputs']=inputs
            with self.assertRaises(ValueError):
                self.validate()

    def test_false_pass(self):
        for output in (True,0):
            self.actual['outputs']['editable']=output
            with self.assertRaisesRegex(ValueError,'contradicts'):
                self.validate()

    def test_fail_and_image(self):
        self.check.update(verdict='FAIL')
        with self.assertRaisesRegex(ValueError,'contradicts'):
            self.validate()
        self.actual['outputs']['editable']=True
        self.assertTrue(self.validate())
        self.check['image']={'name':'wrong.png'}
        with self.assertRaisesRegex(ValueError,'unlinked'):
            self.validate()

    def test_pending(self):
        self.ob['pending']=True
        with self.assertRaisesRegex(ValueError,'unresolved'):
            self.validate()

    def test_screen_basis(self):
        self.actual['screen']='/detail'
        with self.assertRaisesRegex(ValueError,'wrong screen'):
            self.validate()
        self.check.update(basis=['L2'])
        with self.assertRaisesRegex(ValueError,'basis'):
            self.validate()

    def test_reaudit(self):
        run=dict(baseRun='A',at='2',baseDesignHash='abc',baseDigest='xyz',environment='dev')
        base=dict(run='A',at='1',designHash='abc',runDigest='xyz',environment='dev',
                  checks={'Y':dict(note='PC hidden',verdict='FAIL',evidence='md',evidenceHash='hash')})
        self.check.update(fromCheck='Y',excerpt='PC hidden',reviewReason='split',
                          evidence='md',evidenceHash='hash')
        def verify():
            review.verify_reaudit(run,base,{'X':self.check},'T',{'X':self.need})
        with self.assertRaisesRegex(ValueError,'remap'):
            verify()
        self.need['proof']['splitFrom']='Y'
        verify()
        self.check.update(excerpt='invented')
        with self.assertRaisesRegex(ValueError,'excerpt'):
            verify()
        base.update(runDigest='edited')
        with self.assertRaisesRegex(ValueError,'Changed live'):
            verify()


    def test_evidence_metadata(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'run.md'
            path.write_text('`designHash = '+'a'*64+'`',encoding='utf-8')
            check = review.check_evidence_design
            self.assertFalse(check(path,'a'*64,'T',None,{},True))
            self.assertTrue(check(path,'b'*64,'T',None,{},False))
            with self.assertRaisesRegex(ValueError,'Mốc thiết kế'):
                check(path,'b'*64,'T',None,{},True)

