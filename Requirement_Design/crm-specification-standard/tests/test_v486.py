"""Regression tests for 4.8.2: early presentation checks, variable/meta/taxonomy audits, configurable states, and fake-DB notice."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import kit_test_review as review


class SpecKit482Tests(unittest.TestCase):
    def setUp(self):
        self.text = (
            '# EPIC-EX-2 — Sample Rules\n\n'
            '## E05 Business Rules\n\n'
            '### BR-EX-001 Rule\n\n'
            'Record updates must validate owner.\n'
            '- **Người chốt:** BA\n'
            '- **Phạm vi bị chặn:** Save flow\n'
        )
        self.ob = dict(
            id='O1', title='Owner validation', sources=['L7'],
            expected='Rejected when unauthorized', fault='Unauthorized write',
        )
        self.model = dict(
            id='M1', title='Owner matrix', category='Access Control',
            kind='Permission Matrix', technique='Decision Table',
            why='Catch unauthorized writes across roles.',
            variables='Role -> allowed or rejected',
            branches=[dict(id='B1', condition='Role check')],
        )
        self.design = dict(
            schema='review-2', target='EPIC-EX-2', basisHash='pin', contract='book',
            sourceHash=review.digest(self.text), questions=[],
            models=[self.model], obligations=[self.ob],
            cases=[dict(
                id='TC-EX-001', branch='B1', title='Check owner rule',
                scenario='Verify update permissions.',
                setup='Sign in as <User_AM_Host> with <Rec_Owned> and <ldap>.',
                action='1. Open <Rec_Owned>\n2. Submit update as <User_AM_Host>',
                mustNot='Mutate <Rec_Owned> without permission.',
                execProfile=dict(mode='read_ui_api', account='specific_role', data='live_query'),
                checks=[dict(
                    id='X1', target='Update <Rec_Owned> by <User_AM_Host>',
                    obligationId='O1', proof=dict(layers=['API']),
                )],
            )],
        )

    def test_undeclared_case_variable_and_lowercase_ignored(self):
        self.assertEqual(review.audit_design_checks(self.design, self.text), [])

        bad = copy.deepcopy(self.design)
        bad['cases'][0]['action'] = '1. Open <Rec_Missing> with <ldap>'
        bad['cases'][0]['mustNot'] = 'Leak <Secret_Rec>'
        bad['cases'][0]['checks'][0]['target'] = 'Compare <Target_Missing>'
        findings = review.audit_design_checks(bad, self.text)
        var_findings = [f for f in findings if f['code'] == 'UNDECLARED_CASE_VARIABLE']
        self.assertEqual(len(var_findings), 2)
        case_f = next(f for f in var_findings if f['checkId'] is None)
        chk_f = next(f for f in var_findings if f['checkId'] == 'X1')
        self.assertIn('Rec_Missing', case_f['message'])
        self.assertIn('Secret_Rec', case_f['message'])
        self.assertNotIn('ldap', case_f['message'])
        self.assertIn('Target_Missing', chk_f['message'])

    def test_expanded_account_profile_mismatch(self):
        for role_var in ('<User_AM_Host>', '<User_PMO>', '<User_Sale_Support>'):
            with self.subTest(role_var=role_var):
                d = copy.deepcopy(self.design)
                d['cases'][0]['setup'] = f'Sign in as {role_var}.'
                d['cases'][0]['action'] = f'1. Open view as {role_var}'
                d['cases'][0]['mustNot'] = 'Bypass scope.'
                d['cases'][0]['checks'][0]['target'] = f'Verify {role_var}'
                d['cases'][0]['execProfile']['account'] = 'any_reader'
                codes = {f['code'] for f in review.audit_design_checks(d, self.text)}
                self.assertIn('ACCOUNT_PROFILE_MISMATCH', codes)

        for ok_var in ('<User_Creator>', '<User_Editor>', '<User_Export>', '<User_Viewer>'):
            with self.subTest(ok_var=ok_var):
                d = copy.deepcopy(self.design)
                d['cases'][0]['setup'] = f'Sign in as {ok_var}.'
                d['cases'][0]['action'] = f'1. Open view as {ok_var}'
                d['cases'][0]['mustNot'] = 'Bypass scope.'
                d['cases'][0]['checks'][0]['target'] = f'Verify {ok_var}'
                d['cases'][0]['execProfile']['account'] = 'any_reader'
                codes = {f['code'] for f in review.audit_design_checks(d, self.text)}
                self.assertNotIn('ACCOUNT_PROFILE_MISMATCH', codes)

    def test_question_meta_in_obligation_detected(self):
        bad = copy.deepcopy(self.design)
        bad['obligations'][0]['sources'] = ['L7', 'L8', 'L9']
        findings = [
            f for f in review.audit_design_checks(bad, self.text)
            if f['code'] == 'QUESTION_META_IN_OBLIGATION'
        ]
        self.assertEqual(len(findings), 2)
        self.assertTrue(all(f['severity'] == 'error_block_pass' for f in findings))
        self.assertTrue(all(f['obligationId'] == 'O1' for f in findings))

    def test_non_standard_taxonomy_and_mixed_checklist_warnings(self):
        bad_tax = copy.deepcopy(self.design)
        bad_tax['models'][0]['category'] = 'Quy tắc nghiệp vụ'
        bad_tax['models'][0]['kind'] = 'Bảng quyết định'
        findings = review.audit_design_checks(bad_tax, self.text)
        tax_f = [f for f in findings if f['code'] == 'NON_STANDARD_MODEL_TAXONOMY']
        self.assertEqual(len(tax_f), 1)
        self.assertEqual(tax_f[0]['severity'], 'warning')

        mixed = copy.deepcopy(self.design)
        mixed['models'][0]['category'] = 'Review Checklist'
        mixed['models'][0]['kind'] = 'Checklist'
        mixed['cases'][0]['checks'][0]['proof']['layers'] = ['PERFORMANCE']
        findings = review.audit_design_checks(mixed, self.text)
        mix_f = [f for f in findings if f['code'] == 'MIXED_CHECKLIST_MODEL']
        self.assertEqual(len(mix_f), 1)
        self.assertEqual(mix_f[0]['severity'], 'warning')

    def test_early_presentation_validation_in_prepare(self):
        bad = copy.deepcopy(self.design)
        bad['models'][0]['presentation'] = dict(
            type='decision_table',
            columns=['Role', 'Action', 'Outcome'],
            rows=[dict(cells=['AM', 'Edit'], cases=['TC-EX-001'])],
        )
        with self.assertRaisesRegex(
            ValueError,
            r'Invalid presentation for M1: row 1 has 2 cells, expected 3 matching columns',
        ):
            review.prepare('EPIC-EX-2', self.text, bad)

    def test_formula_oracle_custom_open_closed_states(self):
        rule = dict(
            kind='formula_oracle', mode='absolute', domainStatus='approved',
            openStates=['Draft', 'Active'], closedStates=['Cancelled', 'Closed'],
            requireClosedExcluded=True,
        )
        review.validate_proof_rule_schema(rule, 'TC-EX-001/X1')
        need = dict(proof=dict(layers=['API'], rule=rule))
        records = [
            dict(id='PC-1', stage='Draft', amount=100, winRate=0.5, currency='USD'),
            dict(id='PC-2', stage='Active', amount=200, winRate=1.0, currency='USD'),
            dict(id='PC-3', stage='Closed', amount=500, winRate=1.0, currency='USD'),
            dict(id='PC-4', stage='Cancelled', amount=300, winRate=0.5, currency='USD'),
        ]
        sub = dict(
            id='X1', target='Totals', obligationId='O1', verdict='PASS',
            note='[Màn hình] /pc | [Các bước] Query | [Thực tế] OK | [Căn cứ Spec] L7',
            reason='Matches oracle', nextStep='Keep trace', basis=['L7'],
            actual=dict(layers=['API'], records=records, outputs=dict(openAmount=300, openEV=250)),
        )
        res = review.enforce_check_rule(sub, need, self.ob, 'TC-EX-001')
        self.assertTrue(res['enforced'])
        self.assertEqual(res['independent']['openAmount'], 300.0)
        self.assertEqual(res['independent']['openEV'], 250.0)
        self.assertEqual(res['independent']['excludedClosedIds'], ['PC-3', 'PC-4'])

        overlap = dict(rule, closedStates=['Active', 'Closed'])
        with self.assertRaisesRegex(ValueError, 'disjoint'):
            review.validate_proof_rule_schema(overlap, 'TC-EX-001/X1')

    def test_fake_db_layer_observation_notice(self):
        need = dict(proof=dict(layers=['DB']))
        base_sub = dict(
            id='X1', target='Persist', obligationId='O1', verdict='PASS',
            note='[Màn hình] /api | [Các bước] Put then read | [Thực tế] HTTP 200 | [Căn cứ Spec] L7',
            reason='Read back ok', nextStep='Keep trace', basis=['L7'],
            actual=dict(
                layers=['DB'], data='fixture', steps='PUT then GET',
                observed='GET /api/v1/pipelines/7659 returned HTTP 200 with owner saved.',
            ),
        )
        notices = review.check_observation(base_sub, need, self.ob, 'TC-EX-001', [], None, modern=True)
        self.assertTrue(any('tầng DB chỉ dẫn chứng HTTP/REST API' in n for n in notices))

        sql_sub = copy.deepcopy(base_sub)
        sql_sub['actual']['observed'] = 'SELECT owner FROM pipelines WHERE id=7659 returned txdat2 (1 row, HTTP 200 verified separately).'
        notices_sql = review.check_observation(sql_sub, need, self.ob, 'TC-EX-001', [], None, modern=True)
        self.assertFalse(any('tầng DB chỉ dẫn chứng HTTP/REST API' in n for n in notices_sql))


if __name__ == '__main__':
    unittest.main()
