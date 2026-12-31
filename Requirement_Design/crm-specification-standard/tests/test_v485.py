"""Regression tests for 4.8.1: proof.rule, English ISTQB model inference, and Review Hub v8 clarity."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import kit_test_review as review
import kit_review_hub as hub


class ClarityAndRulesTests(unittest.TestCase):
    def setUp(self):
        self.text = (
            '# EPIC-EX-1 — Sample Search\n\n'
            '## E05 Business Rules\n\n'
            '### BR-EX-001 Search rule\n\n'
            'Search matches substrings.\n'
        )
        self.ob = dict(id='O1', title='Search rule', sources=['L7'], expected='Matches substring', fault='Exact only')
        self.model = dict(
            id='M1', title='Filter combinations', category='Business Rules',
            kind='Decision Table', technique='Combinatorial Filtering',
            why='Verify independent filter dimensions and catch missing pairs.',
            variables='Filter flags -> matched record set',
            branches=[dict(id='B1', condition='Three dimensions')],
        )
        self.design = dict(
            schema='review-2', target='EPIC-EX-1', basisHash='pin', contract='book',
            sourceHash=review.digest(self.text), questions=[],
            models=[self.model], obligations=[self.ob],
            cases=[dict(
                id='TC-EX-001', branch='B1', title='Check rule',
                scenario='User filters records across three dimensions.',
                setup='Log in as <User_Marketing> with 4 sample records.',
                action='1. Filter single dimension\n2. Filter all three',
                mustNot='Return records outside active filter.',
                execProfile=dict(mode='read_ui_api', account='specific_role', data='live_query'),
                checks=[dict(id='X1', target='Filter check', obligationId='O1', proof=dict(layers=['UI']))],
            )],
        )

    def _sub(self, verdict, actual):
        return dict(
            id='X1', target='Filter check', obligationId='O1', verdict=verdict,
            note='[Màn hình] /list | [Các bước] Filter | [Thực tế] Observed | [Căn cứ Spec] L7',
            reason='Verified observation', nextStep='Archive', basis=['L7'], actual=actual,
        )

    def test_combinatorial_two_spaces_and_open_domain(self):
        rule = dict(
            kind='combinatorial', domainStatus='open', questionRef='Q1#logic',
            recordPairs=dict(dimensions=['d1', 'd2', 'd3'], strength=2),
            activeFilterSets=dict(dimensions=['f1', 'f2', 'f3'], exclude=['000']),
        )
        ev = review.evaluate_combinatorial_rule(rule, ['111', '011', '101', '110'], ['100', '010', '001', '111'])
        self.assertEqual((ev['recordPairs']['covered'], ev['recordPairs']['total']), (9, 12))
        self.assertEqual((ev['activeFilterSets']['pairwiseCovered'], ev['activeFilterSets']['pairwiseTotal']), (12, 12))
        self.assertIsNone(ev['activeFilterSets']['nonEmptyTotal'])
        need = dict(proof=dict(layers=['UI'], rule=rule))
        # Non-PASS draft allowed even when open
        res_pending = review.enforce_check_rule(self._sub('PENDING', {'layers': ['UI']}), need, self.ob, 'TC-EX-001')
        self.assertFalse(res_pending['enforced'])
        # PASS blocked while domainStatus='open'
        with self.assertRaisesRegex(ValueError, "domainStatus='open'"):
            review.enforce_check_rule(
                self._sub('PASS', {
                    'layers': ['UI'],
                    'recordPatterns': ['111', '011', '101', '110', '000'],
                    'activeSets': ['100', '010', '001', '110', '101', '011', '111'],
                }),
                need, self.ob, 'TC-EX-001',
            )

    def test_required_matrix_blocks_missing_param_and_accepts_complete_and_draft(self):
        rule = dict(
            kind='required_matrix', domainStatus='approved',
            dimensions=dict(role=['AM', 'FC'], stage=['Cancel', 'Completed']),
        )
        need = dict(proof=dict(layers=['API'], rule=rule))
        partial = [
            dict(role='AM', stage='Cancel', observed='409'),
            dict(role='FC', stage='Cancel', observed='409'),
        ]
        # Missing Completed blocks PASS
        with self.assertRaisesRegex(ValueError, 'Completed'):
            review.enforce_check_rule(self._sub('PASS', {'layers': ['API'], 'matrix': partial}), need, self.ob, 'TC-EX-001')
        # Partial recorded as INSUFFICIENT_EVIDENCE is allowed
        self.assertFalse(review.enforce_check_rule(
            self._sub('INSUFFICIENT_EVIDENCE', {'layers': ['API'], 'matrix': partial}),
            need, self.ob, 'TC-EX-001',
        )['enforced'])
        # Complete matrix under 1 check ID passes
        full = partial + [
            dict(role='AM', stage='Completed', observed='409'),
            dict(role='FC', stage='Completed', observed='409'),
        ]
        res = review.enforce_check_rule(self._sub('PASS', {'layers': ['API'], 'matrix': full}), need, self.ob, 'TC-EX-001')
        self.assertEqual(res['coveredTuples'], 4)

    def test_formula_oracle_catches_additive_constant_error(self):
        rule = dict(kind='formula_oracle', mode='delta_plus_absolute', domainStatus='approved')
        need = dict(proof=dict(layers=['UI'], rule=rule))
        before = [
            dict(id='A', stage='KT1', amount=1000, winRate=0.2, currency='USD', teams=['T1', 'T2']),
            dict(id='A', stage='KT1', amount=1000, winRate=0.2, currency='USD', teams=['T1', 'T2']),
            dict(id='B', stage='KT2', amount=600, winRate=0.5, currency='USD', teams=['T1']),
            dict(id='C', stage='Cancel', amount=200, winRate=0.5, currency='USD', teams=['T1']),
        ]
        after = copy.deepcopy(before)
        after[2]['amount'] = 900  # EV +150
        # Constant offset +100 keeps delta == +150, but absolute oracle catches it
        with self.assertRaisesRegex(ValueError, 'offset=100'):
            review.enforce_check_rule(
                self._sub('PASS', {
                    'layers': ['UI'],
                    'inputs': {'fixedId': 'A', 'changedId': 'B'},
                    'before': {'records': before, 'observedOpenEV': 600},
                    'after': {'records': after, 'observedOpenEV': 750},
                }),
                need, self.ob, 'TC-EX-001',
            )
        ok = review.enforce_check_rule(
            self._sub('PASS', {
                'layers': ['UI'],
                'inputs': {'fixedId': 'A', 'changedId': 'B'},
                'before': {'records': before, 'observedOpenEV': 500},
                'after': {'records': after, 'observedOpenEV': 650},
            }),
            need, self.ob, 'TC-EX-001',
        )
        self.assertEqual(ok['deltaEV'], 150)

    def test_set_relation_race_guard_and_confirmed_empty_control(self):
        race_need = dict(proof=dict(layers=['UI'], rule=dict(kind='set_relation', mode='stale_response_guard', domainStatus='approved')))
        with self.assertRaisesRegex(ValueError, 'f1Ids'):
            review.enforce_check_rule(
                self._sub('PASS', {'layers': ['UI'], 'inputs': {}, 'outputs': {'staleOverwroteNew': False}}),
                race_need, self.ob, 'TC-EX-001',
            )
        ok_race = review.enforce_check_rule(
            self._sub('PASS', {
                'layers': ['UI'],
                'inputs': {'f1Ids': ['P1', 'P2', 'P3'], 'f2Ids': ['P4', 'P5']},
                'outputs': {'renderedIds': ['P4', 'P5'], 'summaryCount': 2, 'newRenderedBeforeRelease': True, 'staleOverwroteNew': False},
            }),
            race_need, self.ob, 'TC-EX-001',
        )
        self.assertEqual((ok_race['f1Count'], ok_race['f2Count']), (3, 2))

        empty_need = dict(proof=dict(layers=['UI'], rule=dict(kind='set_relation', mode='confirmed_empty', domainStatus='approved')))
        ok_empty = review.enforce_check_rule(
            self._sub('PASS', {
                'layers': ['UI'],
                'inputs': {'keyword': 'NO_MATCH'},
                'outputs': {'apiMatchedIds': [], 'renderedIds': [], 'emptyStateShown': True, 'summaryCount': 0, 'preservedQuery': 'NO_MATCH'},
            }),
            empty_need, self.ob, 'TC-EX-001',
        )
        self.assertTrue(ok_empty['confirmedEmpty'])

    def test_audit_design_checks_and_english_istqb_visual_inference(self):
        bad = copy.deepcopy(self.design)
        bad['cases'][0]['execProfile']['account'] = 'any_reader'
        bad['cases'][0]['checks'][0]['target'] = 'Tổng Amount mở — Amount mở 500'
        codes = {f['code'] for f in review.audit_design_checks(bad)}
        self.assertIn('ACCOUNT_PROFILE_MISMATCH', codes)
        self.assertIn('UNGROUNDED_HARDCODED_TOTAL', codes)

        for kind, expected_shape, is_cl in [
            ('Permission Matrix', 'matrix_2d', False),
            ('State Machine', 'state_flow', False),
            ('Event Timeline', 'timeline', False),
            ('Entity Graph', 'entity_tree', False),
            ('Boundary Analysis', 'boundary_set', False),
            ('Checklist', 'set_cards', True),
        ]:
            d = copy.deepcopy(self.design)
            d['models'][0]['kind'] = kind
            bound = hub.bind(review.prepare('EPIC-EX-1', self.text, d))
            self.assertEqual(bound['models']['M1']['visual']['type'], expected_shape)
            self.assertEqual(bound['models']['M1']['checklist'], is_cl)

    def test_render_hub_v8_clarity_sections(self):
        report = review.prepare('EPIC-EX-1', self.text, self.design)
        html = hub.render(report)
        self.assertIn('tc-zone-spec', html)
        self.assertIn('tc-zone-result', html)
        self.assertIn('CLAUSE_META', html)
        self.assertIn('fmtInlineWithVars', html)
        self.assertIn('Chờ xác minh độc lập', html)
        self.assertNotIn('/*V8_DATA*/', html)


if __name__ == '__main__':
    unittest.main()
