import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from kit_test_review import audit_design_checks


class CoverageTest(unittest.TestCase):
    def test_layer_warning(self):
        check = dict(id='C1', obligationId='O1', target='Edit', proof=dict(layers=['API']))
        case = dict(id='TC1', action='Xem nút sửa', checks=[check])
        design = dict(cases=[case], obligations=[dict(id='O1', expected='Từ chối sửa')])
        def warnings():
            return [(f['severity'],f['checkId']) for f in audit_design_checks(design)
                    if f['code']=='LAYER_ACTION_MISMATCH']
        self.assertEqual(warnings(), [('warning','C1')])
        check['expected'] = '[Q#scope-and-403] Hiện chi tiết'
        self.assertFalse(warnings())
        check['target'] = 'API · Khóa Edit'
        self.assertTrue(warnings())
        for case['action'] in ['Mở Network kiểm tra request', 'Gửi yêu cầu sửa', 'Đọc lại cùng khóa', 'POST /save', 'Gọi API']:
            self.assertFalse(warnings())
        case['action'] = 'Quan sát nút'
        check['proof']['layers'] = ['UI']
        self.assertFalse(warnings())
