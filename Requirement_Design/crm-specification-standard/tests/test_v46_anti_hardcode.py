"""Anti-Hardcode & Architectural Boundary Regression Suite (`T01`–`T18`) for CRM Spec Kit 4.6.0 RC4."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

import test_v4 as base


def cli_text(repo: Path, *args: str) -> str:
    r = subprocess.run(
        [sys.executable, '-B', str(base.KIT), *args, '--repo', str(repo)],
        text=True,
        capture_output=True,
    )
    if r.returncode != 0:
        raise AssertionError((r.returncode, args, r.stderr[:600], r.stdout[:600]))
    return r.stdout


class AntiHardcodeSuite(unittest.TestCase):
    config = base.Project.config
    doc = base.Project.doc

    def setUp(self):
        base.Project.setUp(self)
        if (self.spec / 'epic.md').exists():
            (self.spec / 'epic.md').unlink()
        (self.root / 'input.md').write_text('# Source Note\n', encoding='utf-8')
        self.ws['sources'] = [{'id': 'SRC-NOTE', 'path': 'input.md'}]
        self.config()
        (self.spec / '00-project/01-domain/01-core').mkdir(parents=True, exist_ok=True)
        (self.spec / '00-project/02-decisions').mkdir(parents=True, exist_ok=True)
        (self.spec / '00-project/04-constraints').mkdir(parents=True, exist_ok=True)
        (self.spec / '01-capabilities').mkdir(parents=True, exist_ok=True)
        (self.spec / '02-epics').mkdir(parents=True, exist_ok=True)
        (self.spec / '06-prototypes').mkdir(parents=True, exist_ok=True)

    def _write_cap(self, cap_id: str, filename: str, body: str) -> Path:
        meta = {
            'schema_version': 1,
            'artifact_id': cap_id,
            'kind': 'Capability',
            'revision': 'v1.0',
            'defined_ids': [],
            'review_verdict': 'Chưa kiểm',
        }
        p = self.spec / '01-capabilities' / filename
        p.write_text(
            body.rstrip() + '\n\n```crm-spec-kit\n' + json.dumps(meta, ensure_ascii=False, indent=2) + '\n```\n',
            encoding='utf-8',
        )
        return p

    def _write_epic(
        self,
        epic_id: str,
        filename: str,
        parent_id: str,
        parent_file: str,
        body: str,
        *,
        defined_ids: list[str] | None = None,
        extra_refs: list[str] | None = None,
        extra_traces: list[dict] | None = None,
        verdict: str = 'Chưa kiểm',
        locator: str = '#e03-use-case',
    ) -> Path:
        ev_sha = hashlib.sha256((self.root / 'input.md').read_bytes()).hexdigest()
        refs = [f'../01-capabilities/{parent_file}', '../../input.md', *(extra_refs or [])]
        traces = [
            {'id': parent_id, 'path': f'../01-capabilities/{parent_file}', 'relation': 'parent', 'binding': 'live'},
            *(extra_traces or []),
        ]
        meta = {
            'schema_version': 1,
            'artifact_id': epic_id,
            'kind': 'Epic',
            'revision': 'v0.1.0',
            'defined_ids': defined_ids or ['BR-CRM-701', 'AC-CRM-701'],
            'review_verdict': verdict,
            'work_status': 'inprogress',
            'epic_policy': 'use-case-v1',
            'use_case': {'level': 'user-goal', 'locator': locator},
            'references': list(dict.fromkeys(refs)),
            'trace_links': traces,
            'evidence': [{'path': '../../input.md', 'revision': 'r1', 'sha256': ev_sha}],
        }
        p = self.spec / '02-epics' / filename
        p.write_text(
            body.rstrip() + '\n\n<details>\n<summary>Metadata</summary>\n\n```crm-spec-kit\n'
            + json.dumps(meta, ensure_ascii=False, indent=2) + '\n```\n\n</details>\n',
            encoding='utf-8',
        )
        return p

    def _ledger_fixture(self):
        """T01: Renaming domain entities while preserving relationships produces equivalent findings."""
        (self.spec / '00-project/01-domain/01-core/ledger.md').write_text(
            '# Quota Portion (`QP`)\n\n'
            'Mỗi `ServiceVoucher` chỉ thuộc một `EngagementCase`.\n'
            'Khi thực hiện `ReassignCustodian`, hệ thống tuyệt đối không tự động chuyển `QuotaPortion` sang người mới.\n',
            encoding='utf-8',
        )
        self._write_cap(
            'CAP-CRM-050',
            'CAP-CRM-050-engagement.md',
            '# CAP-CRM-050 — Engagement\n\n## C05 Kiểm soát\n### CTL01 Bảo toàn phân bổ\nXem [Ledger](../00-project/01-domain/01-core/ledger.md).\n',
        )
        self._write_epic(
            'EPIC-CRM-501',
            'EPIC-CRM-501-reassign.md',
            'CAP-CRM-050',
            'CAP-CRM-050-engagement.md',
            '# EPIC-CRM-501 — Đổi người phụ trách\n\n'
            '## E03 Use Case\n- **STP01** — Xử lý: Thực hiện theo [Ledger](../00-project/01-domain/01-core/ledger.md).\n\n'
            '## E05 Quy tắc\n### BR-CRM-701 Tự gán và bội số\n'
            'Một `ServiceVoucher` gắn nhiều `EngagementCase`.\n'
            'Khi `ReassignCustodian`, hệ thống tự động chuyển `QuotaPortion` sang người mới.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-701 Kiểm\nKiểm `BR-CRM-701`.\n',
            extra_refs=['../00-project/01-domain/01-core/ledger.md'],
        )
    def test_t01_entity_rename_isomorphism(self):
        self._ledger_fixture()
        js = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-501', '--format', 'json')
        codes = [f['code'] for f in js['red_findings']]
        self.assertIn('DOMAIN_CARDINALITY_CONTRADICTION', codes)
        self.assertIn('DOMAIN_INVARIANT_CONTRADICTION', codes)

    def test_t02_epic_id_invariance_no_id_exemptions(self):
        """T02: EPIC-CRM-005 and EPIC-CRM-999 with identical content/links produce identical findings."""
        self._write_cap(
            'CAP-CRM-060',
            'CAP-CRM-060-sub.md',
            '# CAP-CRM-060 — Subscription\n\n## C05 Kiểm soát\n### CTL01 Hủy đơn lẻ\nGiữ độc lập.\n\n'
            '## C08 Điểm mở\n| Mã câu hỏi | Việc cần quyết | Bên xử lý |\n|---|---|---|\n'
            '| `Q-CAP60-01` | Chính sách tự động cascade `Cancel` sang `BillingSchedule` khi hủy hồ sơ | PO |\n',
        )
        common_body_tpl = (
            '# {eid} — Hủy hồ sơ\n\n'
            '## E03 Use Case\n'
            '- **Trigger:** Người dùng bấm nút hủy hồ sơ.\n'
            '- **STP01** — Hủy: Xác nhận hủy và kết thúc tại `OUT01`.\n'
            '- **OUT01** — Đã hủy: Hoàn tất lưu trạng thái hủy.\n\n'
            '## E05 Quy tắc\n### {brid} Cascade\nHệ thống tự động cascade `Cancel` sang `BillingSchedule` (`Đã chốt`).\n\n'
            '## E14 Nghiệm thu\n### {acid} Kiểm\nKiểm `{brid}`.\n'
        )
        self._write_epic(
            'EPIC-CRM-005',
            'EPIC-CRM-005-a.md',
            'CAP-CRM-060',
            'CAP-CRM-060-sub.md',
            common_body_tpl.format(eid='EPIC-CRM-005', brid='BR-CRM-701', acid='AC-CRM-701'),
            defined_ids=['BR-CRM-701', 'AC-CRM-701'],
        )
        self._write_epic(
            'EPIC-CRM-999',
            'EPIC-CRM-999-b.md',
            'CAP-CRM-060',
            'CAP-CRM-060-sub.md',
            common_body_tpl.format(eid='EPIC-CRM-999', brid='BR-CRM-702', acid='AC-CRM-702'),
            defined_ids=['BR-CRM-702', 'AC-CRM-702'],
        )
        r005 = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-005', '--format', 'json')
        r999 = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-999', '--format', 'json')
        self.assertEqual([f['code'] for f in r005['red_findings']], ['UNAUTHORIZED_MODALITY_ESCALATION'])
        self.assertEqual([f['code'] for f in r005['red_findings']], [f['code'] for f in r999['red_findings']])

    def test_t03_active_passive_paraphrase_and_empty_index_zero_fabrication(self):
        """T03: Active vs passive phrasing yields identical finding; empty Domain index fabricates zero Domain conflicts."""
        # 1. Empty Domain knowledge -> zero fabricated Domain contradictions!
        self._write_cap('CAP-CRM-061', 'CAP-CRM-061-empty.md', '# CAP-CRM-061 — Empty\n\n## C05 Kiểm soát\nChưa có quy tắc khóa.\n')
        self._write_epic(
            'EPIC-CRM-610',
            'EPIC-CRM-610-empty.md',
            'CAP-CRM-061',
            'CAP-CRM-061-empty.md',
            '# EPIC-CRM-610 — Thử trên kho rỗng\n\n## E03 Use Case\n'
            '- **Trigger:** Người dùng bấm nút xử lý.\n'
            '- **STP01** — Xử lý: Chạy và kết thúc tại `OUT01`.\n'
            '- **OUT01** — Hoàn tất: Lưu thành công.\n\n'
            '## E05 Quy tắc\n### BR-CRM-701 Thử\nMột `Ticket` gắn nhiều `Dossier`.\nKhi `SwitchHandler`, `CreditRatio` được chuyển tự động sang người mới.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-701 Kiểm\nKiểm `BR-CRM-701`.\n',
        )
        empty_res = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-610', '--format', 'json')
        self.assertEqual(empty_res['red_findings'], [])

        # 2. Now add Domain prohibiting transfer -> BOTH active and passive phrasing must be caught identically!
        (self.spec / '00-project/01-domain/01-core/credit.md').write_text(
            '# Credit Ratio\n\nKhi `SwitchHandler`, tuyệt đối không tự chuyển `CreditRatio` sang người mới.\n',
            encoding='utf-8',
        )
        for idx_variant, sentence in enumerate([
            'Khi `SwitchHandler`, tự động chuyển `CreditRatio` sang người mới.',
            'Khi `SwitchHandler`, `CreditRatio` được chuyển tự động sang người mới.',
        ], 1):
            eid = f'EPIC-CRM-61{idx_variant}'
            self._write_epic(
                eid,
                f'{eid}.md',
                'CAP-CRM-061',
                'CAP-CRM-061-empty.md',
                f'# {eid} — Biến thể {idx_variant}\n\n## E03 Use Case\n- **STP01** — Xử lý: Theo [Credit](../00-project/01-domain/01-core/credit.md).\n\n'
                f'## E05 Quy tắc\n### BR-CRM-71{idx_variant} Chuyển\n{sentence}\n\n'
                f'## E14 Nghiệm thu\n### AC-CRM-71{idx_variant} Kiểm\nKiểm `BR-CRM-71{idx_variant}`.\n',
                defined_ids=[f'BR-CRM-71{idx_variant}', f'AC-CRM-71{idx_variant}'],
                extra_refs=['../00-project/01-domain/01-core/credit.md'],
            )
            res = base.cli(self.root, 'view', '--view', 'decision', '--target', eid, '--format', 'json')
            self.assertIn('DOMAIN_INVARIANT_CONTRADICTION', [f['code'] for f in res['red_findings']])

    def test_t04_and_t16_inverting_or_updating_source_flips_verdict_without_code_change(self):
        """T04 & T16: Updating/inverting Domain or CAP policy dynamically changes review results without editing Python."""
        dom_p = self.spec / '00-project/01-domain/01-core/archive.md'
        dom_p.write_text('# Archive Policy\n\nHồ sơ đã đóng trạng thái `Archived` cấm mở lại dưới mọi hình thức.\n', encoding='utf-8')
        self._write_cap('CAP-CRM-062', 'CAP-CRM-062-arch.md', '# CAP-CRM-062 — Archive\n\n## C05 Kiểm soát\nTheo [Archive](../00-project/01-domain/01-core/archive.md).\n')
        self._write_epic(
            'EPIC-CRM-620',
            'EPIC-CRM-620-reopen.md',
            'CAP-CRM-062',
            'CAP-CRM-062-arch.md',
            '# EPIC-CRM-620 — Khôi phục Archive\n\n## E03 Use Case\n'
            '- **Trigger:** Quản trị viên chọn mở lại hồ sơ.\n'
            '- **STP01** — Khôi phục: Theo [Archive](../00-project/01-domain/01-core/archive.md) và kết thúc tại `OUT01`.\n'
            '- **OUT01** — Hoàn tất: Đã mở lại.\n\n'
            '## E05 Quy tắc\n### BR-CRM-701 Mở lại\nCho phép quản trị viên mở lại hồ sơ `Archived` trong 48 giờ.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-701 Kiểm\nKiểm `BR-CRM-701`.\n',
            extra_refs=['../00-project/01-domain/01-core/archive.md'],
        )
        before_flip = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-620', '--format', 'json')
        self.assertIn('DOMAIN_INVARIANT_CONTRADICTION', [f['code'] for f in before_flip['red_findings']])

        # Invert Domain policy to allow reopening -> contradiction must vanish!
        dom_p.write_text('# Archive Policy\n\nHồ sơ `Archived` được phép mở lại trong 48 giờ bởi quản trị viên.\n', encoding='utf-8')
        after_flip = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-620', '--format', 'json')
        self.assertEqual(after_flip['red_findings'], [])

    def test_t05_missing_authority_source_returns_unverified_never_fabricates_quote(self):
        """T05: Referencing a missing CST/DEC/CTL returns UNVERIFIED (MISSING_AUTHORITY_SOURCE) with empty evidence."""
        self._write_cap('CAP-CRM-063', 'CAP-CRM-063.md', '# CAP-CRM-063 — Core\n\n## C05 Kiểm soát\n### CTL01 Cơ bản\nKiểm tra cơ bản.\n')
        self._write_epic(
            'EPIC-CRM-630',
            'EPIC-CRM-630.md',
            'CAP-CRM-063',
            'CAP-CRM-063.md',
            '# EPIC-CRM-630 — Thiếu nguồn\n\n## E03 Use Case\n- **STP01** — Ghi log: Tuân thủ `CST-CRM-404` và `CTL99`.\n\n'
            '## E05 Quy tắc\n### BR-CRM-701 Bảo mật\nÁp dụng `CST-CRM-404`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-701 Kiểm\nKiểm `BR-CRM-701`.\n',
        )
        js = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-630', '--format', 'json')
        unv_Refs = {u['requested_reference']: u for u in js['unverified_references']}
        self.assertIn('CST-CRM-404', unv_Refs)
        self.assertEqual(unv_Refs['CST-CRM-404']['status'], 'UNVERIFIED')
        self.assertEqual(unv_Refs['CST-CRM-404']['reason'], 'MISSING_AUTHORITY_SOURCE')
        self.assertEqual(unv_Refs['CST-CRM-404']['evidence'], [])
        self.assertTrue(unv_Refs['CST-CRM-404']['requires_review'])
        self.assertEqual(js['status_axes']['authority'], 'UNVERIFIED')

    def test_t06_and_t17_unrelated_or_fake_dec_rejected_while_valid_source_closure_accepted(self):
        """T06 & T17: Unrelated/fake DEC cannot silence dropped question; valid upstream C08 closure is accepted."""
        # Unrelated DEC about UI theme
        (self.spec / '00-project/02-decisions/DEC-CRM-300-theme.md').write_text(
            '# DEC-CRM-300 — Bảng màu biểu đồ\n\n## 1. Nội dung\nDùng bảng màu trung tính cho biểu đồ.\n\n'
            '```crm-spec-kit\n' + json.dumps({
                'schema_version': 3, 'artifact_id': 'DEC-CRM-300', 'kind': 'Decision', 'revision': 'r1',
                'record': {'kind': 'Decision', 'revision': 'r1', 'scope': 'Project', 'statement': 'Bảng màu biểu đồ', 'owner': 'UX', 'authority': 'UX', 'decided_at': '2026-12-01'},
            }) + '\n```\n',
            encoding='utf-8',
        )
        cap_p = self._write_cap(
            'CAP-CRM-064',
            'CAP-CRM-064.md',
            '# CAP-CRM-064 — Settlement\n\n## C05 Kiểm soát\n### CTL01 Đối soát\nKiểm kỳ hạn.\n\n'
            '## C08 Điểm mở\n| Mã câu hỏi | Việc cần quyết | Bên xử lý |\n|---|---|---|\n'
            '| `Q-CAP64-09` | Ngưỡng sai số làm tròn thuế ngoại tệ khi quyết toán | Finance |\n',
        )
        baseline_md = (
            '# EPIC-CRM-640 — Quyết toán\n\n## E03 Use Case\n- **STP01** — Tính thuế: Tính toán.\n\n'
            '## E05 Quy tắc\n### BR-CRM-701 Làm tròn (`[Đề xuất]`)\nĐề xuất làm tròn 2 chữ số.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-701 Kiểm\nKiểm `BR-CRM-701`.\n\n'
            '## E16 Quyết định còn mở\n### SET64-Q01 Ngưỡng sai số làm tròn thuế ngoại tệ (`Q-CAP64-09`)\n'
            '- **Phương án A:** 0.01.\n- **Phương án B:** 1 VND.\n- **Thẩm quyền:** Finance.\n'
        )
        before_file = self.root / 'before_epic_640.md'
        before_file.write_text(baseline_md, encoding='utf-8')

        # T06: Drop SET64-Q01 & `[Đề xuất]` and cite fake DEC-CRM-999 + unrelated DEC-CRM-300 -> MUST still alert!
        after_bad = (
            '# EPIC-CRM-640 — Quyết toán\n\n## E03 Use Case\n- **STP01** — Tính thuế: Tham khảo `DEC-CRM-999` và [DEC-CRM-300](../00-project/02-decisions/DEC-CRM-300-theme.md).\n\n'
            '## E05 Quy tắc\n### BR-CRM-701 Làm tròn (Đã chốt)\nLàm tròn 2 chữ số.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-701 Kiểm\nKiểm `BR-CRM-701`.\n\n'
            '## E16 Quyết định còn mở\nKhông còn điểm mở.\n'
        )
        self._write_epic(
            'EPIC-CRM-640', 'EPIC-CRM-640.md', 'CAP-CRM-064', 'CAP-CRM-064.md', after_bad,
            extra_refs=['../00-project/02-decisions/DEC-CRM-300-theme.md'],
        )
        res_bad = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-640', '--before', 'before_epic_640.md', '--format', 'json')
        bad_codes = [f['code'] for f in res_bad['red_findings']]
        self.assertIn('DROPPED_OPEN_DECISION_WITHOUT_AUTHORITY', bad_codes)
        self.assertIn('MODALITY_ESCALATION_VS_BASELINE', bad_codes)
        self.assertIn('UNVERIFIED_AUTHORITY_SOURCE', bad_codes)

        # T17: Close Q-CAP64-09 legitimately in CAP-CRM-064 C08 ("Đã đóng") and keep valid EPIC body -> dropped-question alert clears!
        cap_p.write_text(
            cap_p.read_text(encoding='utf-8').replace(
                '| `Q-CAP64-09` | Ngưỡng sai số làm tròn thuế ngoại tệ khi quyết toán | Finance |',
                '| `Q-CAP64-09` | Đã đóng theo biên bản Finance: chốt sai số làm tròn thuế ngoại tệ 1 VND | Finance |',
            ),
            encoding='utf-8',
        )
        after_valid_close = after_bad.replace('Tham khảo `DEC-CRM-999` và ', '').replace('(Đã chốt)', '(`[Đề xuất]`)').replace('Làm tròn 2 chữ số.', 'Đề xuất làm tròn 2 chữ số.')
        self._write_epic(
            'EPIC-CRM-640', 'EPIC-CRM-640.md', 'CAP-CRM-064', 'CAP-CRM-064.md', after_valid_close,
            extra_refs=['../00-project/02-decisions/DEC-CRM-300-theme.md'],
        )
        res_ok = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-640', '--before', 'before_epic_640.md', '--format', 'json')
        self.assertNotIn('DROPPED_OPEN_DECISION_WITHOUT_AUTHORITY', [f['code'] for f in res_ok['red_findings']])

    def test_t07_and_t08_scoped_ctl_collision_and_prototype_isolation(self):
        """T07 & T08: Duplicate CTL01 across CAPs resolves to exact owner or flags AMBIGUOUS; Prototypes never steal CST/DEC ownership."""
        (self.spec / '00-project/04-constraints/CST-CRM-777-enc.md').write_text(
            '# CST-CRM-777 — Mã hóa trường nhạy cảm\n\n## 1. Quy định\nBắt buộc mã hóa AES-256 cho `TaxSecret`.\n\n'
            '```crm-spec-kit\n' + json.dumps({
                'schema_version': 3, 'artifact_id': 'CST-CRM-777', 'kind': 'Constraint', 'revision': 'r1',
                'record': {'kind': 'Constraint', 'revision': 'r1', 'scope': 'Project', 'statement': 'Mã hóa AES-256 TaxSecret', 'owner': 'Sec', 'authority': 'Sec'},
            }) + '\n```\n',
            encoding='utf-8',
        )
        # Prototype mentioning CST-CRM-777 with bogus scenario text
        (self.spec / '06-prototypes/scenarios.md').write_text(
            '# Prototype Scenarios\n\n### CST-CRM-777 Kịch bản mô phỏng UI giả lập\nNội dung nháp của prototype không phải nguồn quy định.\n',
            encoding='utf-8',
        )
        self._write_cap('CAP-CRM-071', 'CAP-CRM-071.md', '# CAP-CRM-071 — Alpha\n\n## C05 Kiểm soát\n### CTL01 Kiểm soát riêng Alpha\nNội dung Alpha.\n')
        self._write_cap('CAP-CRM-072', 'CAP-CRM-072.md', '# CAP-CRM-072 — Beta\n\n## C05 Kiểm soát\n### CTL01 Kiểm soát riêng Beta\nNội dung Beta.\n')
        self._write_cap('CAP-CRM-073', 'CAP-CRM-073.md', '# CAP-CRM-073 — Gamma\n\n## C05 Kiểm soát\n### CTL09 Kiểm soát Gamma\nNội dung Gamma.\n')

        # Epic under Beta citing CTL01 + CST-CRM-777 -> must resolve to CAP-CRM-072::CTL01 and canonical CST-CRM-777!
        self._write_epic(
            'EPIC-CRM-720', 'EPIC-CRM-720.md', 'CAP-CRM-072', 'CAP-CRM-072.md',
            '# EPIC-CRM-720 — Beta Flow\n\n## E03 Use Case\n- **STP01** — Kiểm: Tuân thủ `CTL01` và [CST-CRM-777](../00-project/04-constraints/CST-CRM-777-enc.md).\n\n'
            '## E05 Quy tắc\n### BR-CRM-701 Mã hóa\nTheo `CTL01`.\n\n## E14 Nghiệm thu\n### AC-CRM-701 Kiểm\nKiểm `BR-CRM-701`.\n',
            extra_refs=['../00-project/04-constraints/CST-CRM-777-enc.md'],
        )
        md_beta = cli_text(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-720')
        self.assertIn('CAP-CRM-072::CTL01', md_beta)
        self.assertIn('Kiểm soát riêng Beta', md_beta)
        self.assertNotIn('Kiểm soát riêng Alpha', md_beta)
        self.assertIn('Mã hóa trường nhạy cảm', md_beta)
        self.assertNotIn('Kịch bản mô phỏng UI giả lập', md_beta)

        # Epic under Gamma (which has NO CTL01) citing unqualified CTL01 -> must flag AMBIGUOUS_SCOPED_REFERENCE!
        self._write_epic(
            'EPIC-CRM-730', 'EPIC-CRM-730.md', 'CAP-CRM-073', 'CAP-CRM-073.md',
            '# EPIC-CRM-730 — Gamma Flow\n\n## E03 Use Case\n- **STP01** — Kiểm: Áp dụng `CTL01`.\n\n'
            '## E05 Quy tắc\n### BR-CRM-702 Quy tắc\nChi tiết.\n\n## E14 Nghiệm thu\n### AC-CRM-702 Kiểm\nKiểm `BR-CRM-702`.\n',
            defined_ids=['BR-CRM-702', 'AC-CRM-702'],
        )
        js_gamma = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-730', '--format', 'json')
        self.assertIn('AMBIGUOUS_SCOPED_REFERENCE', [f['code'] for f in js_gamma['red_findings']])

    def test_t09_and_t14_missing_flow_and_unparseable_acs_never_fabricate_green_or_ready(self):
        """T09 & T14: Epic without structured E03 steps reports MISSING_FLOW (0 fake STPs) and unparseable E14 reports UNKNOWN."""
        self._write_cap('CAP-CRM-074', 'CAP-CRM-074.md', '# CAP-CRM-074 — Cap\n\n## C05 Kiểm soát\n### CTL01 Quy tắc\nChi tiết.\n')
        self._write_epic(
            'EPIC-CRM-740', 'EPIC-CRM-740.md', 'CAP-CRM-074', 'CAP-CRM-074.md',
            '# EPIC-CRM-740 — Chưa viết Flow chuẩn\n\n'
            '## E03 Use Case\nĐoạn văn mô tả sơ bộ chưa chia bước.\n\n'
            '## E05 Quy tắc\n### BR-CRM-701 Kiểm\nÁp dụng `CTL01`.\n\n'
            '## E14 Nghiệm thu\nĐoạn văn nhắc tới AC-CRM-701 và AC-CRM-702 nhưng chưa định nghĩa cấu trúc.\n',
            defined_ids=['BR-CRM-701', 'AC-CRM-701', 'AC-CRM-702'],
        )
        js = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-740', '--format', 'json')
        self.assertEqual(js['flow']['flow_status'], 'MISSING_FLOW')
        step_nodes = [n for n in js['flow']['nodes'] if n['kind'] == 'step']
        self.assertEqual(step_nodes, [])
        self.assertTrue(all(n['status'] != 'GREEN' for n in js['flow']['nodes']))
        self.assertEqual(js['summary']['ac_parse_status'], 'UNKNOWN')
        self.assertIsNone(js['summary']['unblocked_acs'])
        self.assertIsNone(js['summary']['ready_acs'])
        self.assertFalse(js['summary']['e16_coverage_100_pct'])

        md = cli_text(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-740')
        self.assertIn('MISSING_FLOW', md)
        self.assertNotIn('bao phủ 100%', md.casefold())

    def test_t10_t11_t12_t13_t18_six_outcomes_branch_semantics_multistep_missing_authority_and_loops(self):
        """T10, T11, T12, T13, T18: 6 outcomes rendered, B03 Cancel at STP01, multi-step BR, missing authority, and retry loop."""
        self._write_cap('CAP-CRM-075', 'CAP-CRM-075.md', '# CAP-CRM-075 — Workflow\n\n## C05 Kiểm soát\n### CTL01 Kiểm\nChi tiết.\n')
        body = (
            '# EPIC-CRM-750 — Quy trình nhiều nhánh và vòng lặp\n\n'
            '## E03 Use Case\n'
            '```mermaid\n'
            'flowchart TD\n'
            '  S1["STP01 Khởi tạo"] --> S2["STP02 Thẩm định nhanh"]\n'
            '  S1 -.-> B03{"B03 Hủy phiếu"}\n'
            '  B03 --> O5(["OUT05 Đã hủy"])\n'
            '  S2 -->|"Đủ ĐK rút gọn"| O2(["OUT02 Duyệt rút gọn"])\n'
            '  S2 --> S3["STP03 Thẩm định sâu"]\n'
            '  S3 -.-> B02{"B02 Bổ sung"}\n'
            '  B02 -.->|"Lặp lại"| S1\n'
            '  B02 --> O4(["OUT04 Giữ nháp"])\n'
            '  S3 --> S4["STP04 Ký xác nhận"]\n'
            '  S4 --> O1(["OUT01 Hoàn tất"])\n'
            '```\n'
            '- **Trigger:** Người dùng mở quy trình.\n'
            '- **STP01** — Khởi tạo phiếu: Kiểm điều kiện hoặc hủy qua `B03`.\n'
            '- **STP02** — Thẩm định nhanh: Nếu đủ điều kiện rút gọn thì kết thúc tại `OUT02` (dừng luồng); nếu cần thẩm định sâu đi tới `STP03`.\n'
            '- **STP03** — Thẩm định sâu: Nếu hồ sơ thiếu chứng từ rẽ `B02`; nếu đạt đi tới `STP04`.\n'
            '- **STP04** — Ký xác nhận cuối: Hoàn tất và kết thúc tại `OUT01`.\n'
            '- **B01** — Sai định dạng tại `STP01`: Dẫn tới `OUT03`.\n'
            '- **B02** — Yêu cầu bổ sung tại `STP03`: Quay lại `STP01` để nộp bổ sung hoặc tạm lưu `OUT04`.\n'
            '- **B03** — Người dùng bấm Hủy ngay tại `STP01`: Kết thúc tại `OUT05`.\n'
            '- **B04** — Nhánh lỗi hạ tầng chưa gắn mã bước: Ghi nhận `OUT06`.\n'
            '- **OUT01** — Phê duyệt hoàn tất: Đã ký.\n'
            '- **OUT02** — Duyệt rút gọn: Đã duyệt nhanh.\n'
            '- **OUT03** — Từ chối định dạng: Không lưu.\n'
            '- **OUT04** — Chờ bổ sung hồ sơ: Giữ nháp.\n'
            '- **OUT05** — Đã hủy theo yêu cầu: Hủy tại bước đầu.\n'
            '- **OUT06** — Lỗi kết nối: Thử lại sau.\n\n'
            '## E05 Quy tắc\n'
            '### BR-CRM-701 Kiểm chữ ký số xuyên bước\n'
            'Áp dụng kiểm tra chữ ký tại cả `STP01` và `STP04`.\n\n'
            '## E14 Nghiệm thu\n'
            '### AC-CRM-701 Kiểm quy trình\nKiểm `BR-CRM-701` tại `STP01` và `STP04`.\n\n'
            '## E16 Quyết định còn mở\n'
            '### WF75-Q01 Thời hạn tối đa cho phép lặp lại nộp bổ sung tại `STP03`\n'
            '- **Phương án A:** Tối đa 3 lần.\n'
            '- **Phương án B:** Không giới hạn.\n'
        )
        self._write_epic('EPIC-CRM-750', 'EPIC-CRM-750.md', 'CAP-CRM-075', 'CAP-CRM-075.md', body)
        js = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-750', '--format', 'json')
        md = cli_text(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-750')
        html_out = cli_text(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-750', '--format', 'html')

        # T10: All 6 outcomes present in model, Mermaid, and HTML
        self.assertEqual(len(js['flow']['outcomes']), 6)
        for idx_o in range(1, 7):
            oid = f'OUT0{idx_o}'
            self.assertIn(oid, md)
            self.assertIn(oid, html_out)

        # T11: B03 (Cancel) bound strictly to STP01 (NOT step_ids[-2]=STP03!), and B04 marked UNRESOLVED
        b_by_id = {b['id']: b for b in js['flow']['branches']}
        self.assertEqual(b_by_id['B03']['from_steps'], ['STP01'])
        self.assertEqual(b_by_id['B03']['mapping'], 'EXPLICIT')
        self.assertEqual(b_by_id['B04']['from_steps'], [])
        self.assertEqual(b_by_id['B04']['mapping'], 'UNRESOLVED')

        # T12: BR-CRM-701 preserved on BOTH STP01 and STP04
        node_by_id = {n['id']: n for n in js['flow']['nodes']}
        self.assertIn('BR-CRM-701', [r['id'] for r in node_by_id['STP01']['epic_rules']])
        self.assertIn('BR-CRM-701', [r['id'] for r in node_by_id['STP04']['epic_rules']])

        # T13: WF75-Q01 has no authority -> MISSING_DECISION_OWNER flagged & honest text rendered
        q01 = js['open_decisions'][0]
        self.assertIn('MISSING_DECISION_OWNER', [fl['code'] for fl in q01['quality_flags']])
        self.assertIn('Chưa xác định người chốt', md)
        self.assertIn('Chưa xác định người chốt', html_out)

        # T18 & Codex Bug #2/#3 Regression: Inline `S1["STP01"] --> S2["STP02"]` MUST be preserved, ZERO duplicate edges, multi-evidence merged!
        edges = js['flow']['edges']
        edge_pairs = [(e['from'], e['to']) for e in edges]
        self.assertEqual(len(edge_pairs), len(set(edge_pairs)), f'Duplicate edges found: {edge_pairs}')
        edge_by_pair = {(e['from'], e['to']): e for e in edges}
        self.assertIn(('STP01', 'STP02'), edge_by_pair)
        self.assertEqual(edge_by_pair[('STP01', 'STP02')]['mapping'], 'EXPLICIT')
        self.assertIn(('STP01', 'B03'), edge_by_pair)
        self.assertEqual(edge_by_pair[('STP01', 'B03')]['evidence'], ['E03#mermaid', 'E03#B03'])
        self.assertTrue(any(e['from'] == 'B02' and e['to'] == 'STP01' and e.get('is_loop') for e in edges))
        self.assertTrue(any(e['from'] == 'STP02' and e['to'] == 'OUT02' and e['mapping'] == 'EXPLICIT' for e in edges))

    def test_t15_unseen_subsystem_and_ai_review_citation_verification(self):
        """T15: Brand-new Warranty Claim subsystem works end-to-end including --emit-review-packet and --ai-review."""
        (self.spec / '00-project/01-domain/01-core/warranty.md').write_text(
            '# Warranty Claim (`WC`)\n\n'
            '| Vai trò | Mô tả |\n|---|---|\n| `WarrantyInspector` | Chuyên viên giám định bảo hành |\n\n'
            'Phiếu `WarrantyClaim` ở trạng thái `Settled` khóa chỉnh sửa hoàn toàn.\n',
            encoding='utf-8',
        )
        self._write_cap(
            'CAP-CRM-088', 'CAP-CRM-088-warranty.md',
            '# CAP-CRM-088 — Warranty Management\n\n## C04 Phạm vi\nQuản lý yêu cầu bảo hành.\n\n'
            '## C05 Kiểm soát\n### CTL01 Giám định bắt buộc\nTheo [Warranty](../00-project/01-domain/01-core/warranty.md).\n',
        )
        self._write_epic(
            'EPIC-CRM-881', 'EPIC-CRM-881-settle.md', 'CAP-CRM-088', 'CAP-CRM-088-warranty.md',
            '# EPIC-CRM-881 — Quyết toán phiếu bảo hành\n\n'
            '## E03 Use Case\n- **STP01** — Giám định: `WarrantyInspector` kiểm phiếu theo `CTL01` và [Warranty](../00-project/01-domain/01-core/warranty.md).\n'
            '- **OUT01** — Hoàn tất: Lưu kết quả.\n\n'
            '## E05 Quy tắc\n### BR-CRM-881 Khóa sau quyết toán\nTuân thủ khóa `Settled`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-881 Kiểm khóa\nKiểm `BR-CRM-881` tại `STP01`.\n',
            defined_ids=['BR-CRM-881', 'AC-CRM-881'],
            extra_refs=['../00-project/01-domain/01-core/warranty.md'],
        )
        packet = base.cli(self.root, 'view', '--target', 'EPIC-CRM-881', '--emit-review-packet', '--format', 'json')
        self.assertEqual(packet['artifact_id'], 'EPIC-CRM-881')
        self.assertTrue(any('warranty.md' in s['path'] for s in packet['upstream_sources']))

        # Provide an AI review overlay with 1 valid citation (CAP-CRM-088::CTL01) and 1 hallucinated citation (DEC-CRM-999)
        ai_json = self.root / 'ai_review_881.json'
        ai_json.write_text(json.dumps({
            **{k: packet[k] for k in ('artifact_id', 'revision', 'packet_sha256')},
            'reviewer': 'Codex-Semantic-Verifier',
            'findings': [
                {
                    'code': 'SEMANTIC_EDGE_GAP',
                    'upstream_reference_id': 'CAP-CRM-088::CTL01',
                    'title': 'Thiếu mô tả biên bản giám định đính kèm',
                    'location': 'EPIC-CRM-881:BR-CRM-881',
                    'epic_statement': 'Tuân thủ khóa Settled.',
                    'assessment': 'CTL01 yêu cầu giám định bắt buộc nhưng Epic chưa nêu định dạng biên bản.',
                },
                {
                    'code': 'HALLUCINATED_CHECK',
                    'upstream_reference_id': 'DEC-CRM-999',
                    'title': 'Trích dẫn DEC không tồn tại',
                    'location': 'EPIC-CRM-881:STP01',
                    'epic_statement': 'Kiểm phiếu.',
                },
            ],
        }, ensure_ascii=False), encoding='utf-8')

        reviewed = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-881', '--ai-review', str(ai_json), '--format', 'json')
        self.assertEqual(reviewed['semantic_review_status'], 'AI_REVIEW_UNVERIFIED')
        by_code = {f['code']: f for f in reviewed['red_findings']}
        self.assertEqual(by_code['SEMANTIC_EDGE_GAP']['detection_origin'], 'EVIDENCE_VERIFIED')
        self.assertEqual(by_code['HALLUCINATED_CHECK']['detection_origin'], 'AI_CITATION_UNVERIFIED')

    def test_t19_to_t25_strict_flow_integrity_defects_and_zero_autofill(self):
        """T19-T25: Flow View refuses to auto-fill incomplete/conflicting flows, separates warnings/suggestions, and emits canonical Group A-C codes."""
        cap_p = self._write_cap('CAP-CRM-099', 'CAP-CRM-099-flow.md', '# CAP-CRM-099 — Flow Test\n\n## C05 Kiểm soát\n### CTL01 Kiểm\nChi tiết.\n')

        # T19: Non-Epic target (Capability) reports NOT_APPLICABLE_NON_EPIC / NOT_APPLICABLE
        cap_view = base.cli(self.root, 'view', '--view', 'decision', '--target', 'CAP-CRM-099', '--format', 'json')
        self.assertEqual(cap_view['flow']['flow_status'], 'NOT_APPLICABLE_NON_EPIC')
        self.assertEqual(cap_view['status_axes']['flow_integrity'], 'NOT_APPLICABLE')

        # T20-T25: Epic with missing Trigger, sequence gap (STP01 -> STP03 missing STP02), dead-end STP03 (no suggested arrow!),
        # orphan OUT02, dangling branch B02, undefined ref STP09/OUT09, and Mermaid-vs-Prose conflict on B01 (OUT01 vs OUT03)
        broken_flow_body = (
            '# EPIC-CRM-990 — Luồng lỗi cấu trúc và mâu thuẫn nội tại\n\n'
            '## E01 Mục tiêu\nMục tiêu này không được phép tự đắp sang Trigger.\n\n'
            '## E03 Use Case\n'
            '```mermaid\n'
            'flowchart TD\n'
            '  S1["STP01 Mở phiếu"] -->|"B01"| O1(["OUT01 Thành công"])\n'
            '```\n'
            '- **STP01** — Mở phiếu: Nếu lỗi đi `B01`.\n'
            '- **STP03** — Bước nhảy cóc thiếu STP02 và cụt đầu ra: Không ghi kết quả nào.\n'
            '- **B01** — Lỗi tại `STP01`: Lời văn ghi kết thúc ở `OUT03` (trái ngược Mermaid vẽ sang `OUT01`).\n'
            '- **B02** — Nhánh treo lơ lửng: Chưa ghi bước nguồn cũng chưa ghi kết quả đích.\n'
            '- **OUT01** — Thành công: Hoàn tất.\n'
            '- **OUT02** — Kết quả mồ côi: Không ai trỏ tới.\n'
            '- **OUT03** — Từ chối: Đóng.\n\n'
            '## E05 Quy tắc\n'
            '### BR-CRM-701 Tham chiếu mã luồng không tồn tại\n'
            'Áp dụng kiểm tra tại `STP09` và dẫn tới `OUT09`.\n\n'
            '## E14 Nghiệm thu\n'
            '### AC-CRM-701 Kiểm\nKiểm `BR-CRM-701`.\n'
        )
        self._write_epic('EPIC-CRM-990', 'EPIC-CRM-990-broken.md', 'CAP-CRM-099', cap_p.name, broken_flow_body)
        js = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-990', '--format', 'json')
        md_out = cli_text(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-990')
        html_out = cli_text(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-990', '--format', 'html')

        self.assertEqual(js['flow']['flow_status'], 'INCOMPLETE_OR_CONFLICTING_FLOW')
        self.assertEqual(js['status_axes']['flow_integrity'], 'INVALID')
        self.assertNotEqual(js['status_axes']['coverage'], 'COMPLETE')
        self.assertTrue(js['flow']['trigger_missing'])
        self.assertEqual(js['flow']['trigger'], '')
        # Verify zero SUGGESTED edges exist in main diagram `edges`, while AI suggestions live in `js['suggestions']`!
        self.assertFalse(any(e.get('mapping') == 'SUGGESTED' for e in js['flow']['edges']))
        self.assertFalse(any(e['from'] == 'START' for e in js['flow']['edges']))
        self.assertTrue(len(js['suggestions']) >= 1)

        red_codes = {f['code'] for f in js['red_findings']}
        warn_codes = {w['code'] for w in js['flow_warnings']}
        self.assertIn('MISSING_TRIGGER', red_codes)
        self.assertIn('MISSING_TRANSITION', red_codes)
        self.assertIn('MERMAID_PROSE_CONFLICT', red_codes)
        self.assertIn('DANGLING_BRANCH', red_codes)
        self.assertIn('DEAD_END_STEP', red_codes)
        self.assertIn('UNREACHABLE_STEP', red_codes)
        self.assertIn('ORPHAN_OUTCOME', red_codes)
        self.assertIn('UNDEFINED_FLOW_NODE_REF', red_codes)
        # STEP_SEQUENCE_GAP is an AMBER check warning (Level 3), not assumed a business RED error!
        self.assertIn('STEP_SEQUENCE_GAP', warn_codes)
        self.assertNotIn('STEP_SEQUENCE_GAP', red_codes)

        # Verify JSON, Markdown, and HTML report identical conclusions
        self.assertIn('Flow Integrity=INVALID', md_out)
        self.assertIn('MERMAID_PROSE_CONFLICT', html_out)
        self.assertIn('STP09', html_out)
        self.assertIn('Outcome mồ côi', html_out)
        self.assertIn('Thiếu Trigger', html_out)

    def test_t26_codex_negation_replacement_historical_and_unverified_transitions(self):
        """T26: Negated/replaced/historical ID mentions NEVER create reverse/bogus EXPLICIT edges; bare mentions flag UNVERIFIED_TRANSITION."""
        cap_p = self._write_cap('CAP-CRM-101', 'CAP-CRM-101-tax.md', '# CAP-CRM-101 — Tax\n\n## C05 Kiểm soát\n### CTL01 Thuế\nChuẩn.\n')
        body = (
            '# EPIC-CRM-991 — Kiểm tra phủ định và thay thế mã luồng\n\n'
            '## E03 Use Case\n'
            '- **Trigger:** Người dùng bấm Tính thuế.\n'
            '- **STP01** — Tính thuế: Không kết thúc tại `OUT02`. Kết thúc tại `OUT01`. Không chuyển sang `STP03`. '
            'Không áp dụng `B01` trong trường hợp này. Trước đây sử dụng `OUT03`, hiện đã bỏ.\n'
            '- **STP02** — Kiểm tra lại: Chỉ quay lại `STP01` nếu dữ liệu không hợp lệ. Nếu hợp lệ kết thúc tại `OUT01`.\n'
            '- **STP03** — Đối soát phụ: `OUT01` thay thế `OUT02`. Dẫn tới `OUT01`.\n'
            '- **B01** — Ngoại lệ thuế tại `STP02`: Kết thúc tại `OUT02`.\n'
            '- **OUT01** — Thành công: Hoàn tất tính thuế.\n'
            '- **OUT02** — Hủy: Đã hủy.\n'
            '- **OUT03** — Kết quả lịch sử: Không còn dùng.\n\n'
            '## E05 Quy tắc\n### BR-CRM-901 Quy tắc\nTuân thủ `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-901 Kiểm\nKiểm `BR-CRM-901`.\n'
        )
        self._write_epic('EPIC-CRM-991', 'EPIC-CRM-991-neg.md', 'CAP-CRM-101', cap_p.name, body)
        js = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-991', '--format', 'json')

        edges_from_stp01 = {(e['from'], e['to']): e for e in js['flow']['edges'] if e['from'] == 'STP01'}
        # STP01 MUST connect to OUT01 (EXPLICIT), and MUST NOT connect to OUT02, OUT03, STP03, or B01!
        self.assertIn(('STP01', 'OUT01'), edges_from_stp01)
        self.assertEqual(edges_from_stp01[('STP01', 'OUT01')]['mapping'], 'EXPLICIT')
        self.assertNotIn(('STP01', 'OUT02'), edges_from_stp01)
        self.assertNotIn(('STP01', 'OUT03'), edges_from_stp01)
        self.assertNotIn(('STP01', 'STP03'), edges_from_stp01)
        self.assertNotIn(('STP01', 'B01'), edges_from_stp01)

        # STP02 conditional loop back to STP01 preserved with condition
        edge_2_to_1 = next((e for e in js['flow']['edges'] if e['from'] == 'STP02' and e['to'] == 'STP01'), None)
        self.assertIsNotNone(edge_2_to_1)
        self.assertTrue(edge_2_to_1['is_loop'])
        self.assertTrue(any('nếu dữ liệu không hợp lệ' in c.casefold() for c in edge_2_to_1['conditions']))

        # STP03 MUST NOT connect to OUT02 from `"OUT01 thay thế OUT02"`
        self.assertFalse(any(e['from'] == 'STP03' and e['to'] == 'OUT02' for e in js['flow']['edges']))

        # Now test bare ambiguous mention without directional verb -> emits UNVERIFIED_TRANSITION & Coverage != COMPLETE
        ambig_body = (
            '# EPIC-CRM-992 — Mệnh đề mơ hồ chưa rõ chiều chuyển bước\n\n'
            '## E03 Use Case\n'
            '- **Trigger:** Bấm nút.\n'
            '- **STP01** — Xử lý: Tham khảo định dạng của `OUT02`, sau đó kết thúc tại `OUT01`.\n'
            '- **B01** — Nhánh phụ tại `STP01`: Kết thúc tại `OUT02`.\n'
            '- **OUT01** — Xong: Lưu.\n'
            '- **OUT02** — Phụ: Đóng.\n\n'
            '## E05 Quy tắc\n### BR-CRM-902 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-902 Kiểm\nKiểm `BR-CRM-902`.\n'
        )
        self._write_epic('EPIC-CRM-992', 'EPIC-CRM-992-ambig.md', 'CAP-CRM-101', cap_p.name, ambig_body)
        js_amb = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-992', '--format', 'json')
        self.assertFalse(any(e['from'] == 'STP01' and e['to'] == 'OUT02' for e in js_amb['flow']['edges']))
        warn_codes = {w['code'] for w in js_amb['flow_warnings']}
        self.assertIn('UNVERIFIED_TRANSITION', warn_codes)
        self.assertIn('SEMANTIC_REVIEW_REQUIRED', warn_codes)
        self.assertEqual(js_amb['status_axes']['coverage'], 'PARTIAL')

    def test_t27_mermaid_inline_vs_multiline_semantic_equivalence_and_deduplication(self):
        """T27: Inline node+edge Mermaid syntax and separate-line Mermaid syntax yield 100% identical Evidence Graphs."""
        cap_p = self._write_cap('CAP-CRM-102', 'CAP-CRM-102-eq.md', '# CAP-CRM-102 — Eq\n\n## C05 Kiểm soát\n### CTL01 Chuẩn\nOK.\n')
        common_prose = (
            '- **Trigger:** Mở màn hình.\n'
            '- **STP01** — Khởi tạo: Nếu hủy đi `B01`.\n'
            '- **STP02** — Xác nhận: Kết thúc tại `OUT01`.\n'
            '- **B01** — Hủy tại `STP01`: Dẫn tới `OUT02`.\n'
            '- **OUT01** — Hoàn tất: Đã lưu.\n'
            '- **OUT02** — Đã hủy: Không lưu.\n\n'
            '## E05 Quy tắc\n### BR-CRM-903 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-903 Kiểm\nKiểm `BR-CRM-903`.\n'
        )
        inline_mermaid = (
            '# EPIC-CRM-993 — Inline Mermaid\n\n## E03 Use Case\n'
            '```mermaid\nflowchart LR\n'
            '  S1["STP01 Khởi tạo"] --> S2["STP02 Xác nhận"] --> O1(["OUT01 Hoàn tất"])\n'
            '  S1 -.-> B01{"B01 Hủy"} --> O2(["OUT02 Đã hủy"])\n'
            '```\n' + common_prose
        )
        multiline_mermaid = (
            '# EPIC-CRM-994 — Multiline Mermaid\n\n## E03 Use Case\n'
            '```mermaid\nflowchart LR\n'
            '  S1["STP01 Khởi tạo"]\n  S2["STP02 Xác nhận"]\n  B01{"B01 Hủy"}\n'
            '  O1(["OUT01 Hoàn tất"])\n  O2(["OUT02 Đã hủy"])\n'
            '  S1 --> S2\n  S2 --> O1\n  S1 -.-> B01\n  B01 --> O2\n'
            '```\n' + common_prose
        )
        self._write_epic('EPIC-CRM-993', 'EPIC-CRM-993-inl.md', 'CAP-CRM-102', cap_p.name, inline_mermaid)
        self._write_epic('EPIC-CRM-994', 'EPIC-CRM-994-mul.md', 'CAP-CRM-102', cap_p.name, multiline_mermaid)
        ja = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-993', '--format', 'json')
        jb = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-994', '--format', 'json')

        sig = lambda edges: sorted((e['from'], e['to'], e['mapping'], tuple(e['evidence'])) for e in edges)
        self.assertEqual(sig(ja['flow']['edges']), sig(jb['flow']['edges']))
        self.assertEqual(ja['status_axes']['flow_integrity'], 'VALID')
        self.assertEqual(len(ja['flow']['edges']), 5)  # START->STP01, STP01->STP02, STP02->OUT01, STP01->B01, B01->OUT02

    def test_t28_thin_epic_standard_conventions_vs_multi_outcome_ambiguity(self):
        """T28: Minimal Thin Epic derives edges with provenance via CONV-FLOW-SEQ-01/SINGLE-OUT-02, but refuses to guess among 2+ OUTs."""
        cap_p = self._write_cap('CAP-CRM-103', 'CAP-CRM-103-thin.md', '# CAP-CRM-103 — Thin\n\n## C05 Kiểm soát\n### CTL01 Chuẩn\nOK.\n')
        thin_ok = (
            '# EPIC-CRM-995 — Thin Epic tối giản đúng chuẩn\n\n'
            '## E03 Use Case\n'
            'Trigger: Người dùng chọn Tạo hồ sơ.\n\n'
            '### Luồng chính\n'
            '- **STP01** — Nhập thông tin: Điền biểu mẫu.\n'
            '- **STP02** — Kiểm tra dữ liệu: Đối chiếu điều kiện.\n'
            '- **STP03** — Lưu hồ sơ: Ghi cơ sở dữ liệu.\n\n'
            '### Kết quả\n'
            '- **OUT01** — Hồ sơ được tạo thành công: Hoàn tất.\n\n'
            '## E05 Quy tắc\n### BR-CRM-904 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-904 Kiểm\nKiểm `BR-CRM-904`.\n\n'
            '## E16 Quyết định còn mở\nKhông còn câu hỏi mở.\n'
        )
        self._write_epic('EPIC-CRM-995', 'EPIC-CRM-995-thin.md', 'CAP-CRM-103', cap_p.name, thin_ok)
        j_ok = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-995', '--format', 'json')
        self.assertEqual(j_ok['status_axes']['flow_integrity'], 'VALID')
        self.assertEqual(j_ok['status_axes']['coverage'], 'COMPLETE')
        by_pair = {(e['from'], e['to']): e for e in j_ok['flow']['edges']}
        self.assertEqual(by_pair[('STP01', 'STP02')]['mapping'], 'DERIVED')
        self.assertIn('CRM-DECISION-REVIEW::CONV-FLOW-SEQ-01', by_pair[('STP01', 'STP02')]['evidence'])
        self.assertEqual(by_pair[('STP03', 'OUT01')]['mapping'], 'DERIVED')
        self.assertIn('CRM-DECISION-REVIEW::CONV-FLOW-SINGLE-OUT-02', by_pair[('STP03', 'OUT01')]['evidence'])

        # Adding a second unlinked outcome OUT02 MUST disable CONV-FLOW-SINGLE-OUT-02 ("never pick first OUT")
        thin_two_outs = thin_ok.replace(
            '- **OUT01** — Hồ sơ được tạo thành công: Hoàn tất.\n',
            '- **OUT01** — Hồ sơ được tạo thành công: Hoàn tất.\n- **OUT02** — Từ chối tạo: Báo lỗi.\n',
        ).replace('EPIC-CRM-995', 'EPIC-CRM-996')
        self._write_epic('EPIC-CRM-996', 'EPIC-CRM-996-two.md', 'CAP-CRM-103', cap_p.name, thin_two_outs)
        j_two = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-996', '--format', 'json')
        self.assertEqual(j_two['status_axes']['flow_integrity'], 'INVALID')
        self.assertEqual(j_two['status_axes']['coverage'], 'PARTIAL')
        self.assertFalse(any(e['from'] == 'STP03' for e in j_two['flow']['edges']))
        rcodes = {f['code'] for f in j_two['red_findings']}
        self.assertIn('DEAD_END_STEP', rcodes)
        self.assertIn('ORPHAN_OUTCOME', rcodes)

    def test_t29_to_t32_group_b_c_d_cycles_conflicts_parser_limits_and_triage_levels(self):
        """T29-T32: Group B (cycles/duplicates/ambiguous), Group C (Rule/AC/Condition conflicts), Group D (unsupported/partial Mermaid) & Level 1-4 Triage."""
        cap_p = self._write_cap('CAP-CRM-104', 'CAP-CRM-104-adv.md', '# CAP-CRM-104 — Adv\n\n## C05 Kiểm soát\n### CTL01 Chuẩn\nOK.\n')

        # 1. Group B: MISSING_ENTRY_STEP (starts at STP02), DUPLICATE_FLOW_NODE (dup STP02), LOOP_WITHOUT_EXIT & NO_TERMINAL_PATH & AMBIGUOUS_TRANSITION
        gb_body = (
            '# EPIC-CRM-997 — Lỗi đồ thị Nhóm B\n\n'
            '## E03 Use Case\n'
            '- **Trigger:** Kích hoạt.\n'
            '- **STP02** — Vòng lặp A: Chuyển sang `STP03` hoặc `STP04`.\n'
            '- **STP02** — Định nghĩa trùng mã STP02: Bản sao lỗi.\n'
            '- **STP03** — Vòng lặp B: Quay lại `STP02`.\n'
            '- **STP04** — Vòng lặp C: Quay lại `STP02`.\n'
            '- **OUT01** — Kết quả không bao giờ tới được: Treo.\n\n'
            '## E05 Quy tắc\n### BR-CRM-905 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-905 Kiểm\nKiểm `BR-CRM-905`.\n'
        )
        self._write_epic('EPIC-CRM-997', 'EPIC-CRM-997-gb.md', 'CAP-CRM-104', cap_p.name, gb_body)
        j_gb = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-997', '--format', 'json')
        gb_codes = {f['code'] for f in j_gb['red_findings']}
        self.assertIn('MISSING_ENTRY_STEP', gb_codes)
        self.assertIn('DUPLICATE_FLOW_NODE', gb_codes)
        self.assertIn('AMBIGUOUS_TRANSITION', gb_codes)
        self.assertIn('LOOP_WITHOUT_EXIT', gb_codes)
        self.assertIn('NO_TERMINAL_PATH', gb_codes)

        # 2. Group C: FLOW_RULE_CONFLICT, FLOW_AC_CONFLICT & TRANSITION_CONDITION_CONFLICT
        gc_body = (
            '# EPIC-CRM-998 — Xung đột đa nguồn Nhóm C\n\n'
            '## E03 Use Case\n'
            '```mermaid\nflowchart TD\n'
            '  S1["STP01 Kiểm định"] -->|"Khi dữ liệu hợp lệ"| S2["STP02 Lưu"]\n'
            '  S2 --> O1(["OUT01 Thành công"])\n'
            '```\n'
            '- **Trigger:** Bấm gửi.\n'
            '- **STP01** — Kiểm định: Nếu dữ liệu không hợp lệ thì chuyển sang `STP02`.\n'
            '- **STP02** — Lưu: Kết thúc tại `OUT01`.\n'
            '- **B01** — Từ chối tại `STP01`: Kết thúc tại `OUT02`.\n'
            '- **OUT01** — Thành công: Đã lưu.\n'
            '- **OUT02** — Từ chối: Đóng.\n\n'
            '## E05 Quy tắc\n'
            '### BR-CRM-906 Cấm lưu thẳng\n'
            'Tại `STP02`, hệ thống không được kết thúc tại `OUT01` khi chưa có chữ ký.\n\n'
            '## E14 Nghiệm thu\n'
            '### AC-CRM-906 Kiểm đầu ra STP02\n'
            'Tại `STP02`, hệ thống kết thúc tại `OUT02`.\n'
        )
        self._write_epic('EPIC-CRM-998', 'EPIC-CRM-998-gc.md', 'CAP-CRM-104', cap_p.name, gc_body)
        j_gc = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-998', '--format', 'json')
        gc_codes = {f['code'] for f in j_gc['red_findings']}
        self.assertIn('TRANSITION_CONDITION_CONFLICT', gc_codes)
        self.assertIn('FLOW_RULE_CONFLICT', gc_codes)
        self.assertIn('FLOW_AC_CONFLICT', gc_codes)

        # 3. Group D: UNSUPPORTED_FLOW_SYNTAX (`stateDiagram-v2`) & PARTIAL_FLOW_PARSE + Level 1-4 Triage verification
        gd_body = (
            '# EPIC-CRM-989 — Giới hạn cú pháp Mermaid Nhóm D\n\n'
            '## E03 Use Case\n'
            '```mermaid\nstateDiagram-v2\n  [*] --> STP01\n  STP01 --> OUT01\n```\n'
            '- **Trigger:** Mở.\n'
            '- **STP01** — Xử lý: Thực hiện và kết thúc tại `OUT01`.\n'
            '- **OUT01** — Hoàn tất: Xong.\n\n'
            '## E05 Quy tắc\n### BR-CRM-907 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-907 Kiểm\nKiểm `BR-CRM-907`.\n\n'
            '## E16 Quyết định còn mở\n'
            '### ADV-Q01 Có thu phí xử lý nhanh không?\n'
            '- **Người chốt:** PO\n'
            '- **Phương án A:** Có.\n'
            '- **Phương án B:** Không.\n'
        )
        self._write_epic('EPIC-CRM-989', 'EPIC-CRM-989-gd.md', 'CAP-CRM-104', cap_p.name, gd_body)
        j_gd = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-989', '--format', 'json')
        self.assertEqual(j_gd['red_findings'], [])  # Spec prose is valid -> ZERO false RED errors blaming the Spec!
        gd_warns = {w['code']: w for w in j_gd['flow_warnings']}
        self.assertIn('UNSUPPORTED_FLOW_SYNTAX', gd_warns)
        self.assertEqual(gd_warns['UNSUPPORTED_FLOW_SYNTAX']['autonomy_level'], 3)
        self.assertEqual(j_gd['status_axes']['flow_integrity'], 'PARTIAL_OR_UNVERIFIED')
        self.assertEqual(j_gd['status_axes']['coverage'], 'PARTIAL')
        # Triage separates Level 1-3 technical/AI items from Level 4 human decision ADV-Q01!
        self.assertGreaterEqual(j_gd['triage_summary']['level_1_to_3_ai_resolvable'], 1)
        self.assertEqual(j_gd['triage_summary']['level_4_human_decision_required'], 1)

        # Verify generated HTML contains 100% valid embedded JSON and valid JavaScript syntax (via macOS Safari JSC when present)
        html_gd = cli_text(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-989', '--format', 'html')
        m_json = re.search(r'<script id="flow-data" type="application/json">(.*?)</script>', html_gd, flags=re.S)
        self.assertIsNotNone(m_json)
        parsed_embedded = json.loads(m_json.group(1))
        self.assertEqual(parsed_embedded['flow']['artifact_id'], 'EPIC-CRM-989')
        m_js = re.search(r'<script>\s*(\(\(\)\s*=>.*)</script>', html_gd, flags=re.S)
        self.assertIsNotNone(m_js)
        self.assertNotIn("lines.join('\n')", m_js.group(1))
        jsc_bin = Path('/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc')
        if jsc_bin.is_file():
            js_probe = self.root / 'probe_syntax.js'
            js_probe.write_text('function __verify_html_js_syntax__() {\n' + m_js.group(1) + '\n}\n', encoding='utf-8')
            r_jsc = subprocess.run([str(jsc_bin), str(js_probe)], capture_output=True, text=True)
            self.assertEqual(r_jsc.returncode, 0, f'JavaScript syntax error in rendered HTML: {r_jsc.stdout} {r_jsc.stderr}')

    def test_t33_priority_ladder_negative_and_unresolved_block_derived_conventions(self):
        """T33 (Codex P0-01): Explicit negation & unresolved clauses block CONV-FLOW-SEQ-01 / SINGLE-OUT-02 and conflict with Mermaid."""
        cap_p = self._write_cap('CAP-CRM-133', 'CAP-CRM-133.md', '# CAP-CRM-133 — Ladder\n\n## C05 Kiểm soát\n### CTL01 Kiểm\nOK.\n')

        # Experiment A: `Không chuyển sang STP02` -> MUST NOT derive `STP01 -> STP02`!
        exp_a = (
            '# EPIC-CRM-933 — Thử nghiệm A\n\n'
            '## E03 Use Case\n'
            'Trigger: Bắt đầu.\n\n'
            '### Luồng chính\n'
            '- **STP01** — Tính thuế: Không chuyển sang `STP02`.\n'
            '- **STP02** — Lưu: Ghi dữ liệu.\n'
            '- **OUT01** — Thành công.\n\n'
            '## E05 Quy tắc\n### BR-CRM-933 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-933 Kiểm\nKiểm `BR-CRM-933`.\n'
        )
        self._write_epic('EPIC-CRM-933', 'EPIC-CRM-933-a.md', 'CAP-CRM-133', cap_p.name, exp_a)
        ja = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-933', '--format', 'json')
        edges_a = {(e['from'], e['to']) for e in ja['flow']['edges']}
        self.assertNotIn(('STP01', 'STP02'), edges_a)
        self.assertTrue(any(n['from'] == 'STP01' and n['to'] == 'STP02' and n['polarity'] == 'NEGATIVE' for n in ja['flow']['negative_evidence']))
        self.assertTrue(any(s['from'] == 'STP01' and s['to'] == 'STP02' for s in ja['flow']['suppressed_derived_edges']))
        self.assertEqual(ja['status_axes']['flow_integrity'], 'INVALID')
        codes_a = {f['code'] for f in ja['red_findings']}
        self.assertIn('DEAD_END_STEP', codes_a)
        self.assertIn('UNREACHABLE_STEP', codes_a)

        # Experiment B: `Không kết thúc tại OUT01` -> MUST NOT derive `STP01 -> OUT01` nor suggest `STP01 -> OUT01`!
        exp_b = (
            '# EPIC-CRM-934 — Thử nghiệm B\n\n'
            '## E03 Use Case\n'
            'Trigger: Bắt đầu.\n\n'
            '- **STP01** — Tính thuế: Không kết thúc tại `OUT01`.\n'
            '- **OUT01** — Thành công.\n\n'
            '## E05 Quy tắc\n### BR-CRM-934 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-934 Kiểm\nKiểm `BR-CRM-934`.\n'
        )
        self._write_epic('EPIC-CRM-934', 'EPIC-CRM-934-b.md', 'CAP-CRM-133', cap_p.name, exp_b)
        jb = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-934', '--format', 'json')
        edges_b = {(e['from'], e['to']) for e in jb['flow']['edges']}
        self.assertNotIn(('STP01', 'OUT01'), edges_b)
        self.assertFalse(any(sg['from'] == 'STP01' and sg['to'] == 'OUT01' for sg in jb['flow']['suggestions']))
        self.assertEqual(jb['status_axes']['flow_integrity'], 'INVALID')
        codes_b = {f['code'] for f in jb['red_findings']}
        self.assertIn('DEAD_END_STEP', codes_b)
        self.assertIn('ORPHAN_OUTCOME', codes_b)
        self.assertIn('NO_TERMINAL_PATH', codes_b)

        # Experiment C: `Chưa xác định kết quả.` -> `UNRESOLVED` blocks `CONV-FLOW-SINGLE-OUT-02`!
        exp_c = (
            '# EPIC-CRM-935 — Thử nghiệm C\n\n'
            '## E03 Use Case\n'
            'Trigger: Bắt đầu.\n\n'
            '- **STP01** — Xử lý: Chưa xác định kết quả.\n'
            '- **OUT01** — Thành công.\n\n'
            '## E05 Quy tắc\n### BR-CRM-935 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-935 Kiểm\nKiểm `BR-CRM-935`.\n'
        )
        self._write_epic('EPIC-CRM-935', 'EPIC-CRM-935-c.md', 'CAP-CRM-133', cap_p.name, exp_c)
        jc = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-935', '--format', 'json')
        edges_c = {(e['from'], e['to']) for e in jc['flow']['edges']}
        self.assertNotIn(('STP01', 'OUT01'), edges_c)
        self.assertTrue(any(u['from'] == 'STP01' and u['polarity'] == 'UNRESOLVED' for u in jc['flow']['unresolved_evidence']))
        self.assertEqual(jc['status_axes']['flow_integrity'], 'INVALID')
        self.assertIn('DEAD_END_STEP', {f['code'] for f in jc['red_findings']})

        # Tier 1 Polarity Conflict: Mermaid draws `STP01 --> OUT02` while E03 prose says `Không kết thúc tại OUT02`
        exp_d = (
            '# EPIC-CRM-936 — Xung đột cực tính Mermaid vs Prose\n\n'
            '## E03 Use Case\n'
            'Trigger: Bắt đầu.\n'
            '```mermaid\nflowchart LR\n  STP01 --> OUT02\n```\n'
            '- STP01 — Tính thuế: Không kết thúc tại OUT02. Kết thúc tại OUT01.\n'
            '- OUT01 — Thành công.\n'
            '- OUT02 — Đã hủy.\n\n'
            '## E05 Quy tắc\n### BR-CRM-936 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-936 Kiểm\nKiểm `BR-CRM-936`.\n'
        )
        self._write_epic('EPIC-CRM-936', 'EPIC-CRM-936-d.md', 'CAP-CRM-133', cap_p.name, exp_d)
        jd = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-936', '--format', 'json')
        self.assertEqual(jd['status_axes']['flow_integrity'], 'INVALID')
        self.assertIn('MERMAID_PROSE_CONFLICT', {f['code'] for f in jd['red_findings']})

    def test_t34_markdown_surface_invariance_across_seven_formats(self):
        """T34 (Codex P0-02): Plain text, no-period, backticks, bold, links, multi-line heading bullets, and tables yield identical edges."""
        cap_p = self._write_cap('CAP-CRM-134', 'CAP-CRM-134.md', '# CAP-CRM-134 — Surface\n\n## C05 Kiểm soát\n### CTL01 Kiểm\nOK.\n')
        e03_variants = [
            # 1. Plain text without backticks (Codex exact reproducer!)
            '- STP01 — Tính thuế: Không kết thúc tại OUT02. Kết thúc tại OUT01.\n- B01 — Lỗi tại STP01: Kết thúc tại OUT02.\n- OUT01 — Thành công.\n- OUT02 — Hủy.',
            # 2. Plain text without trailing period
            '- STP01 — Tính thuế: Không kết thúc tại OUT02. Kết thúc tại OUT01\n- B01 — Lỗi tại STP01: Kết thúc tại OUT02\n- OUT01 — Thành công\n- OUT02 — Hủy',
            # 3. Inline code backticks
            '- `STP01` — Tính thuế: Không kết thúc tại `OUT02`. Kết thúc tại `OUT01`.\n- `B01` — Lỗi tại `STP01`: Kết thúc tại `OUT02`.\n- `OUT01` — Thành công.\n- `OUT02` — Hủy.',
            # 4. Bold markers
            '- **STP01** — **Tính thuế**: **Không** kết thúc tại **OUT02**. Kết thúc tại **OUT01**.\n- **B01** — Lỗi tại **STP01**: Kết thúc tại **OUT02**.\n- **OUT01** — Thành công.\n- **OUT02** — Hủy.',
            # 5. Markdown links
            '- [STP01](#stp01) — Tính thuế: Không kết thúc tại [OUT02](#out02). Kết thúc tại [OUT01](#out01).\n- [B01](#b01) — Lỗi tại [STP01](#stp01): Kết thúc tại [OUT02](#out02).\n- [OUT01](#out01) — Thành công.\n- [OUT02](#out02) — Hủy.',
            # 6. Multi-line headings with sub-bullets lacking trailing periods
            '### STP01 — Tính thuế\n- Không kết thúc tại OUT02\n- Kết thúc tại OUT01\n\n### B01 — Lỗi\n- Tại STP01\n- Kết thúc tại OUT02\n\n### OUT01 — Thành công\nHoàn tất.\n\n### OUT02 — Hủy\nĐóng.',
            # 7. Multi-column Markdown tables
            '| Bước | Tên | Ràng buộc | Đầu ra |\n|---|---|---|---|\n| STP01 | Tính thuế | Không kết thúc tại OUT02 | Kết thúc tại OUT01 |\n\n'
            '| Nhánh | Nguồn | Xử lý |\n|---|---|---|\n| B01 | Tại STP01 | Kết thúc tại OUT02 |\n\n'
            '| Mã | Kết quả |\n|---|---|\n| OUT01 | Thành công |\n| OUT02 | Hủy |',
        ]
        expected_edges = {('START', 'STP01'), ('STP01', 'OUT01'), ('STP01', 'B01'), ('B01', 'OUT02')}
        for idx, e03_chunk in enumerate(e03_variants, 1):
            aid = f'EPIC-CRM-94{idx}'
            doc_body = (
                f'# {aid} — Biến thể định dạng #{idx}\n\n'
                '## E03 Use Case\n'
                'Trigger: Khởi phát.\n\n'
                f'{e03_chunk}\n\n'
                f'## E05 Quy tắc\n### BR-CRM-94{idx} Kiểm\nTheo `CTL01`.\n\n'
                f'## E14 Nghiệm thu\n### AC-CRM-94{idx} Kiểm\nKiểm `BR-CRM-94{idx}`.\n'
            )
            self._write_epic(aid, f'{aid}.md', 'CAP-CRM-134', cap_p.name, doc_body, defined_ids=[f'BR-CRM-94{idx}', f'AC-CRM-94{idx}'])
            res = base.cli(self.root, 'view', '--view', 'decision', '--target', aid, '--format', 'json')
            got_edges = {(e['from'], e['to']) for e in res['flow']['edges']}
            self.assertEqual(got_edges, expected_edges, f'Variant #{idx} edge mismatch: {got_edges}')
            self.assertEqual(res['status_axes']['flow_integrity'], 'VALID', f'Variant #{idx} flow_integrity failed: {res["red_findings"]}')
            self.assertTrue(
                any(n['from'] == 'STP01' and n['to'] == 'OUT02' for n in res['flow']['negative_evidence']),
                f'Variant #{idx} lost negative_evidence(STP01, OUT02)',
            )

    def test_t35_question_closure_rejects_stub_source_and_open_cap_question(self):
        """T35 (Codex §4.2): Dropping an open question cannot be justified by `# Source Note` stub or a CAP where C08 is still open."""
        cap_p = self._write_cap(
            'CAP-CRM-135',
            'CAP-CRM-135.md',
            '# CAP-CRM-135 — Thanh toán\n\n## C05 Kiểm soát\n### CTL01 Đối soát\nKiểm hóa đơn.\n\n'
            '## C08 Điểm mở\n| Mã câu hỏi | Việc cần quyết | Bên xử lý |\n|---|---|---|\n'
            '| `Q-CAP135-01` | Hạn mức tạm ứng tối đa không cần bảo lãnh ngân hàng | Finance |\n',
        )
        before_md = (
            '# EPIC-CRM-950 — Tạm ứng\n\n## E03 Use Case\nTrigger: Tạo phiếu.\n- **STP01** — Kiểm hạn mức: Xử lý.\n- **OUT01** — Xong.\n\n'
            '## E05 Quy tắc\n### BR-CRM-950 Hạn mức\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-950 Kiểm\nKiểm `BR-CRM-950`.\n\n'
            '## E16 Quyết định còn mở\n### PAY-Q01 Hạn mức tạm ứng tối đa không cần bảo lãnh ngân hàng (`Q-CAP135-01`)\n'
            '- **Người chốt:** Finance\n- **Phương án A:** 50 triệu.\n- **Phương án B:** 100 triệu.\n'
        )
        (self.root / 'before_950.md').write_text(before_md, encoding='utf-8')

        # 1. Citing stub `input.md` (`# Source Note`) AND parent `CAP-CRM-135.md` (where `Q-CAP135-01` is STILL OPEN!) -> MUST FAIL!
        after_stub_and_open_cap = (
            '# EPIC-CRM-950 — Tạm ứng\n\n## E03 Use Case\nTrigger: Tạo phiếu.\n'
            '- **STP01** — Kiểm hạn mức: Xem [Biên bản](../../../input.md) và [CAP](../01-capabilities/CAP-CRM-135.md).\n'
            '- **OUT01** — Xong.\n\n'
            '## E05 Quy tắc\n### BR-CRM-950 Hạn mức\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-950 Kiểm\nKiểm `BR-CRM-950`.\n\n'
            '## E16 Quyết định còn mở\nKhông còn câu hỏi mở.\n'
        )
        self._write_epic(
            'EPIC-CRM-950', 'EPIC-CRM-950.md', 'CAP-CRM-135', cap_p.name, after_stub_and_open_cap,
            defined_ids=['BR-CRM-950', 'AC-CRM-950'],
        )
        r1 = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-950', '--before', 'before_950.md', '--format', 'json')
        self.assertIn('DROPPED_OPEN_DECISION_WITHOUT_AUTHORITY', [f['code'] for f in r1['red_findings']])

        # 2. Even if `input.md` adds text matching the topic, as long as `Q-CAP135-01` is STILL OPEN in `CAP-CRM-135` C08 -> MUST STILL FAIL!
        (self.root / 'input.md').write_text(
            '# Biên bản họp Finance\nĐã chốt hạn mức tạm ứng tối đa không cần bảo lãnh ngân hàng là 50 triệu đồng.\n',
            encoding='utf-8',
        )
        r2 = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-950', '--before', 'before_950.md', '--format', 'json')
        self.assertIn('DROPPED_OPEN_DECISION_WITHOUT_AUTHORITY', [f['code'] for f in r2['red_findings']])

        # 3. Once `Q-CAP135-01` is closed in `CAP-CRM-135` C08 AND `input.md` carries the settled clause -> closure is legitimately accepted!
        cap_p.write_text(
            cap_p.read_text(encoding='utf-8').replace(
                '| `Q-CAP135-01` | Hạn mức tạm ứng tối đa không cần bảo lãnh ngân hàng | Finance |',
                '| `Q-CAP135-01` | Đã chốt theo biên bản Finance: hạn mức tạm ứng tối đa không cần bảo lãnh ngân hàng là 50 triệu | Finance |',
            ),
            encoding='utf-8',
        )
        r3 = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-950', '--before', 'before_950.md', '--format', 'json')
        self.assertNotIn('DROPPED_OPEN_DECISION_WITHOUT_AUTHORITY', [f['code'] for f in r3['red_findings']])

    def _otp_packet(self):
        """T36 (Codex §4.1): Reject empty `{}`, wrong Epic, stale revision/hash, and fabricated upstream/Epic quotes in `--ai-review`."""
        cap_p = self._write_cap(
            'CAP-CRM-136', 'CAP-CRM-136.md',
            '# CAP-CRM-136 — Bảo mật\n\n## C05 Kiểm soát\n### CTL01 Xác thực hai lớp\nMọi giao dịch vượt 500 triệu bắt buộc xác thực OTP ký số.\n',
        )
        self._write_epic(
            'EPIC-CRM-960', 'EPIC-CRM-960.md', 'CAP-CRM-136', cap_p.name,
            '# EPIC-CRM-960 — Duyệt lệnh chi\n\n## E03 Use Case\nTrigger: Gửi lệnh.\n'
            '- **STP01** — Duyệt: Cho phép duyệt nhanh không cần OTP cho lệnh 1 tỷ theo `CTL01`.\n'
            '- **OUT01** — Đã chi.\n\n'
            '## E05 Quy tắc\n### BR-CRM-960 Duyệt nhanh\nMiễn OTP cho khách VIP.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-960 Kiểm\nKiểm `BR-CRM-960`.\n\n'
            '## E16 Quyết định còn mở\nKhông còn câu hỏi mở.\n',
            defined_ids=['BR-CRM-960', 'AC-CRM-960'],
        )
        pkt = base.cli(self.root, 'view', '--target', 'EPIC-CRM-960', '--emit-review-packet', '--format', 'json')
        self.assertIn('packet_sha256', pkt)
        self.assertIn('target_sha256', pkt)

        return pkt

    def test_t36_ai_review_binding_hash_and_quote_grounding_verification(self):
        pkt = self._otp_packet()
        # 1. Empty `{}` JSON -> rejected (`INVALID_AI_REVIEW`, axis stays `PENDING`)
        p_empty = self.root / 'ai_empty.json'
        p_empty.write_text('{}', encoding='utf-8')
        j_empty = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-960', '--ai-review', str(p_empty), '--format', 'json')
        self.assertEqual(j_empty['semantic_review_status'], 'INVALID_AI_REVIEW')
        self.assertEqual(j_empty['status_axes']['semantic_review'], 'PENDING')
        self.assertIn('INVALID_AI_REVIEW_PAYLOAD', [f['code'] for f in j_empty['red_findings']])

        # 2. Wrong Epic (`artifact_id: EPIC-CRM-999` or wrong-Epic `question_reviews`) -> rejected (`INVALID_AI_REVIEW`)
        p_wrong = self.root / 'ai_wrong.json'
        p_wrong.write_text(json.dumps({
            'artifact_id': 'EPIC-CRM-999',
            'reviewer': 'Bot',
            'findings': [{'code': 'CONFLICT', 'location': 'EPIC-CRM-999:BR-CRM-001', 'upstream_reference_id': 'CAP-CRM-136::CTL01', 'epic_statement': 'Miễn OTP'}],
        }), encoding='utf-8')
        j_wrong = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-960', '--ai-review', str(p_wrong), '--format', 'json')
        self.assertEqual(j_wrong['semantic_review_status'], 'INVALID_AI_REVIEW')
        self.assertIn('AI_REVIEW_TARGET_MISMATCH', [f['code'] for f in j_wrong['red_findings']])

        # 3. Stale `packet_sha256` -> rejected (`STALE_AI_REVIEW`)
        p_stale = self.root / 'ai_stale.json'
        p_stale.write_text(json.dumps({
            'artifact_id': 'EPIC-CRM-960',
            'revision': pkt['revision'],
            'packet_sha256': '0' * 64,
            'findings': [{'code': 'CONFLICT', 'location': 'EPIC-CRM-960:BR-CRM-960', 'upstream_reference_id': 'CAP-CRM-136::CTL01', 'epic_statement': 'Miễn OTP cho khách VIP.'}],
        }), encoding='utf-8')
        j_stale = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-960', '--ai-review', str(p_stale), '--format', 'json')
        self.assertEqual(j_stale['semantic_review_status'], 'STALE_AI_REVIEW')
        self.assertEqual(j_stale['status_axes']['semantic_review'], 'PENDING')
        self.assertIn('STALE_AI_REVIEW_PACKET', [f['code'] for f in j_stale['red_findings']])

        # 4. Real `upstream_reference_id` (`CAP-CRM-136::CTL01`) but FABRICATED `upstream_rule` quote -> `AI_CITATION_UNVERIFIED` & `AI_REVIEW_UNVERIFIED`!
        p_fab = self.root / 'ai_fab.json'
        p_fab.write_text(json.dumps({
            'artifact_id': 'EPIC-CRM-960',
            'revision': pkt['revision'],
            'packet_sha256': pkt['packet_sha256'],
            'findings': [{
                'code': 'FABRICATED_QUOTE_TEST',
                'location': 'EPIC-CRM-960:BR-CRM-960',
                'upstream_reference_id': 'CAP-CRM-136::CTL01',
                'upstream_rule': 'CTL01 quy định cấm chuyển khoản quốc tế bằng ngoại tệ mặt vào cuối tuần.',
                'epic_statement': 'Miễn OTP cho khách VIP.',
            }],
        }, ensure_ascii=False), encoding='utf-8')
        j_fab = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-960', '--ai-review', str(p_fab), '--format', 'json')
        self.assertEqual(j_fab['semantic_review_status'], 'AI_REVIEW_UNVERIFIED')
        self.assertEqual(j_fab['status_axes']['semantic_review'], 'PENDING')
        fab_f = next(f for f in j_fab['red_findings'] if f['code'] == 'FABRICATED_QUOTE_TEST')
        self.assertEqual(fab_f['detection_origin'], 'AI_CITATION_UNVERIFIED')
        self.assertIn('FABRICATED_OR_MISMATCHED_UPSTREAM_QUOTE', fab_f['upstream_rule'])

        # 5. Grounded upstream quote + grounded Epic statement + matching `packet_sha256` -> `AI_REVIEW_APPLIED` & `EVIDENCE_VERIFIED`!
        p_valid = self.root / 'ai_valid.json'
        p_valid.write_text(json.dumps({
            'artifact_id': 'EPIC-CRM-960',
            'revision': pkt['revision'],
            'packet_sha256': pkt['packet_sha256'],
            'findings': [{
                'code': 'OTP_POLICY_CONTRADICTION',
                'location': 'EPIC-CRM-960:BR-CRM-960',
                'upstream_reference_id': 'CAP-CRM-136::CTL01',
                'upstream_rule': 'Mọi giao dịch vượt 500 triệu bắt buộc xác thực OTP ký số.',
                'epic_statement': 'Miễn OTP cho khách VIP.',
            }],
        }, ensure_ascii=False), encoding='utf-8')
        j_valid = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-960', '--ai-review', str(p_valid), '--format', 'json')
        self.assertEqual(j_valid['semantic_review_status'], 'AI_REVIEW_APPLIED')
        self.assertEqual(j_valid['status_axes']['semantic_review'], 'AI_REVIEW_APPLIED')
        val_f = next(f for f in j_valid['red_findings'] if f['code'] == 'OTP_POLICY_CONTRADICTION')
        self.assertEqual(val_f['detection_origin'], 'EVIDENCE_VERIFIED')

    def test_t37_missing_e14_coverage_partial_and_heading_proposal_authority(self):
        """T37 (Codex §4.3): Missing `E14` forces `Coverage = PARTIAL` (`MISSING_ACCEPTANCE_CRITERIA`); `[Đề xuất]` on `### BR` forces `Authority = PROPOSED`."""
        cap_p = self._write_cap('CAP-CRM-137', 'CAP-CRM-137.md', '# CAP-CRM-137 — Cap\n\n## C05 Kiểm soát\n### CTL01 Chuẩn\nOK.\n')

        # 1. Missing `## E14` completely -> `Coverage = PARTIAL`, `MISSING_ACCEPTANCE_CRITERIA`, `ready_acs = None`
        no_e14 = (
            '# EPIC-CRM-970 — Thiếu hoàn toàn mục E14\n\n'
            '## E03 Use Case\nTrigger: Mở.\n- **STP01** — Xử lý: Thực hiện và kết thúc tại `OUT01`.\n- **OUT01** — Xong.\n\n'
            '## E05 Quy tắc\n### BR-CRM-970 Quy tắc\nTheo `CTL01`.\n\n'
            '## E16 Quyết định còn mở\nKhông còn câu hỏi mở.\n'
        )
        self._write_epic('EPIC-CRM-970', 'EPIC-CRM-970.md', 'CAP-CRM-137', cap_p.name, no_e14, defined_ids=['BR-CRM-970'])
        j_no14 = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-970', '--format', 'json')
        self.assertEqual(j_no14['status_axes']['coverage'], 'PARTIAL')
        self.assertEqual(j_no14['summary']['ac_parse_status'], 'MISSING_E14')
        self.assertIsNone(j_no14['summary']['unblocked_acs'])
        self.assertIsNone(j_no14['summary']['ready_acs'])
        self.assertIn('MISSING_ACCEPTANCE_CRITERIA', [f['code'] for f in j_no14['red_findings']])

        # 2. `[Đề xuất]` on `### BR-*` heading (with clean body, verdict='Đạt', and authenticated clean AI Review) -> MUST stay `Authority = PROPOSED`, `ready_acs = None`!
        prop_heading = (
            '# EPIC-CRM-972 — Đề xuất ngay trên tiêu đề BR\n\n'
            '## E03 Use Case\nTrigger: Mở.\n- **STP01** — Xử lý: Thực hiện và kết thúc tại `OUT01`.\n- **OUT01** — Xong.\n\n'
            '## E05 Quy tắc\n### BR-CRM-972 Giới hạn tần suất gửi yêu cầu `[Đề xuất]`\nGiới hạn tối đa 5 lần mỗi phút theo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-972 Kiểm tần suất\nKiểm `BR-CRM-972` tại `STP01`.\n\n'
            '## E16 Quyết định còn mở\nKhông còn câu hỏi mở.\n'
        )
        ep_p = self.spec / '02-epics/EPIC-CRM-972.md'
        meta_972 = {
            'schema_version': 3,
            'artifact_id': 'EPIC-CRM-972',
            'kind': 'Epic',
            'revision': '1.0',
            'status': {'state': 'inprogress'},
            'review': {'verdict': 'Đạt'},
            'trace_links': [{'relation': 'parent', 'id': 'CAP-CRM-137', 'path': f'../01-capabilities/{cap_p.name}'}],
            'defined_ids': ['BR-CRM-972', 'AC-CRM-972'],
        }
        ep_p.write_text(prop_heading + '\n```crm-spec-kit\n' + json.dumps(meta_972, ensure_ascii=False, indent=2) + '\n```\n', encoding='utf-8')
        pkt_972 = base.cli(self.root, 'view', '--target', 'EPIC-CRM-972', '--emit-review-packet', '--format', 'json')
        clean_ai = self.root / 'ai_clean_972.json'
        clean_ai.write_text(json.dumps({
            'artifact_id': 'EPIC-CRM-972',
            'revision': '1.0',
            'packet_sha256': pkt_972['packet_sha256'],
            'reviewer': 'Verifier',
            'reviewed_clean': True,
        }), encoding='utf-8')
        j_prop = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-972', '--ai-review', str(clean_ai), '--format', 'json')
        self.assertEqual(j_prop['status_axes']['semantic_review'], 'AI_REVIEW_APPLIED')
        self.assertEqual(j_prop['status_axes']['authority'], 'PROPOSED')
        self.assertIsNone(j_prop['summary']['ready_acs'])

    def test_t38_orphan_epic_unqualified_ctl_and_long_dec_normative_reading(self):
        """T38 (Codex §5.3): Unqualified `CTL01` without parent owner never guesses single-CAP repo fallback; >12-line DEC reads full normative body."""
        # Single CAP in repo defining CTL01
        self._write_cap('CAP-CRM-138', 'CAP-CRM-138.md', '# CAP-CRM-138 — Duy nhất\n\n## C05 Kiểm soát\n### CTL01 Nội bộ CAP 138\nQuy tắc riêng.\n')
        # Long DEC with >18 lines of context before `## 2. Quyết định`
        long_context = '\n'.join(f'- Dòng bối cảnh lịch sử thứ {k}: phân tích hiện trạng hệ thống cũ.' for k in range(1, 20))
        (self.spec / '00-project/02-decisions/DEC-CRM-380-archive.md').write_text(
            f'# DEC-CRM-380 — Chính sách lưu trữ hồ sơ kiểm toán\n\n## 1. Bối cảnh\n{long_context}\n\n'
            '## 2. Quyết định chính thức\nCấm xóa vật lý hồ sơ kiểm toán `AuditDossier` trong mọi trường hợp; chỉ cho phép chuyển trạng thái `Archived`.\n\n'
            '```crm-spec-kit\n' + json.dumps({
                'schema_version': 3, 'artifact_id': 'DEC-CRM-380', 'kind': 'Decision', 'revision': 'r1',
                'record': {'kind': 'Decision', 'revision': 'r1', 'scope': 'Project', 'statement': 'Lưu trữ AuditDossier', 'owner': 'Sec', 'authority': 'Sec', 'decided_at': '2026-12-10'},
            }) + '\n```\n',
            encoding='utf-8',
        )
        # Orphan Epic (no `parent` link in trace_links!) citing bare `CTL01` and contradicting line 25 of `DEC-CRM-380`
        orphan_p = self.spec / '02-epics/EPIC-CRM-980.md'
        orphan_body = (
            '# EPIC-CRM-980 — Epic thiếu khai báo CAP cha\n\n'
            '## E03 Use Case\nTrigger: Xóa.\n- **STP01** — Xử lý: Áp dụng `CTL01` và [DEC-CRM-380](../00-project/02-decisions/DEC-CRM-380-archive.md), kết thúc tại `OUT01`.\n'
            '- **OUT01** — Đã xóa.\n\n'
            '## E05 Quy tắc\n### BR-CRM-980 Xóa hồ sơ\nCho phép xóa vật lý hồ sơ kiểm toán `AuditDossier` ngay trên giao diện quản trị.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-980 Kiểm xóa\nKiểm `BR-CRM-980`.\n'
        )
        orphan_meta = {
            'schema_version': 3,
            'artifact_id': 'EPIC-CRM-980',
            'kind': 'Epic',
            'revision': '0.1',
            'status': {'state': 'todo'},
            'review': {'verdict': 'Chưa kiểm'},
            'trace_links': [{'relation': 'implements', 'id': 'DEC-CRM-380', 'path': '../00-project/02-decisions/DEC-CRM-380-archive.md'}],
            'defined_ids': ['BR-CRM-980', 'AC-CRM-980'],
        }
        orphan_p.write_text(orphan_body + '\n```crm-spec-kit\n' + json.dumps(orphan_meta, ensure_ascii=False, indent=2) + '\n```\n', encoding='utf-8')

        j_orph = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-980', '--format', 'json')
        self.assertEqual(j_orph['status_axes']['authority'], 'UNVERIFIED')
        unv_by_ref = {u['requested_reference']: u for u in j_orph['unverified_references']}
        self.assertIn('CTL01', unv_by_ref)
        self.assertEqual(unv_by_ref['CTL01']['reason'], 'MISSING_OWNER_FOR_SCOPED_REFERENCE')
        # Verify >12-line DEC normative clause was NOT truncated and caught the physical-delete contradiction!
        self.assertTrue(
            any('DEC-CRM-380' in f.get('upstream_rule', '') and 'xóa vật lý' in f.get('upstream_rule', '').casefold() for f in j_orph['red_findings']),
            f"Expected DEC-CRM-380 normative clause past line 12 to be read; findings={j_orph['red_findings']}",
        )

    def test_t39_to_t42_multirow_svg_zero_intersections_step_strip_and_tooltips(self):
        """T39-T42 (Codex P1-01 & P1-02): 10-branch 3-row SVG has 0 wire-box intersections, honest Step Strip connectors, and full tooltips."""
        cap_p = self._write_cap('CAP-CRM-139', 'CAP-CRM-139.md', '# CAP-CRM-139 — Geometry\n\n## C05 Kiểm soát\n### CTL01 Chuẩn\nOK.\n')
        multirow_body = (
            '# EPIC-CRM-999 — Luồng 10 nhánh 3 hàng và bước đứt đoạn\n\n'
            '## E03 Use Case\n'
            '- **Trigger:** Chuyên viên bấm Khởi tạo giao dịch.\n'
            '- **STP01** — Khởi tạo: Kiểm quyền hoặc rẽ `B01`, `B02`.\n'
            '- **STP02** — Nhập liệu: Rẽ `B03`, `B04` nếu lỗi.\n'
            '- **STP03** — Thẩm định: Rẽ `B05`, `B06` nếu thiếu hồ sơ.\n'
            '- **STP04** — Ký duyệt: Không chuyển sang `STP05`. Chuyển sang `STP06`, hoặc rẽ `B07`, `B08`.\n'
            '- **STP05** — Bước cô lập: Không có đường vào và không đi tiếp.\n'
            '- **STP06** — Phát hành: Rẽ `B09`, `B10` nếu lỗi cổng, hoặc kết thúc tại `OUT01`.\n'
            '- **B01** — Không đủ quyền tại `STP01`, `STP02`, `STP03`, `STP04`: Kết thúc tại `OUT02`.\n'
            '- **B02** — Hồ sơ khóa tại `STP01`: Kết thúc tại `OUT02`.\n'
            '- **B03** — Thiếu mã số tại `STP02`: Quay lại `STP01`.\n'
            '- **B04** — Trùng bản ghi tại `STP02`, `STP03`, `STP04`: Kết thúc tại `OUT03`.\n'
            '- **B05** — Hạn mức vượt trần tại `STP03`, `STP04`: Kết thúc tại `OUT02`.\n'
            '- **B06** — Yêu cầu bổ sung tại `STP03`: Quay lại `STP02`.\n'
            '- **B07** — Chữ ký hết hạn tại `STP04`: Kết thúc tại `OUT03`.\n'
            '- **B08** — Mất kết nối HSM tại `STP04`: Kết thúc tại `OUT04`.\n'
            '- **B09** — Cổng đối tác timeout tại `STP06`: Kết thúc tại `OUT04`.\n'
            '- **B10** — Hủy phát hành tại `STP06`: Quay lại `STP01`.\n'
            '- **OUT01** — Phát hành thành công: Hoàn tất.\n'
            '- **OUT02** — Từ chối thẩm quyền/hạn mức: Không ghi.\n'
            '- **OUT03** — Lỗi dữ liệu/chữ ký: Giữ nháp.\n'
            '- **OUT04** — Lỗi tích hợp hạ tầng: Chờ đối soát.\n\n'
            '## E05 Quy tắc\n### BR-CRM-999 Kiểm\nTheo `CTL01`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-999 Kiểm\nKiểm `BR-CRM-999`.\n'
        )
        self._write_epic('EPIC-CRM-999', 'EPIC-CRM-999.md', 'CAP-CRM-139', cap_p.name, multirow_body, defined_ids=['BR-CRM-999', 'AC-CRM-999'])
        html_mr = cli_text(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-999', '--format', 'html')

        jsc_bin = Path('/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc')
        if jsc_bin.is_file():
            j_str = re.search(r'<script id="flow-data" type="application/json">(.*?)</script>', html_mr, re.S).group(1)
            js_body = re.search(r'<script>\s*(\(\(\)\s*=>.*)</script>', html_mr, re.S).group(1)
            dom_harness = (
                "function makeEl(tag){return{tagName:tag,id:'',className:'',textContent:'',_h:'',style:{},attributes:{},"
                "classList:{_s:{},add(c){this._s[c]=1;},remove(c){delete this._s[c];},toggle(c,f){if(f===undefined)f=!this._s[c];if(f)this._s[c]=1;else delete this._s[c];},contains(c){return!!this._s[c];}},"
                "set innerHTML(v){this._h=String(v);},get innerHTML(){return this._h;},querySelectorAll(){return[];},addEventListener(){},getAttribute(k){return this.attributes[k]||'';}};}\n"
                "const els={};const document={documentElement:makeEl('HTML'),getElementById(id){if(!els[id]){els[id]=makeEl('DIV');els[id].id=id;}return els[id];},querySelectorAll(){return[];}};\n"
                "const navigator={clipboard:{writeText:async()=>{}}};function setTimeout(){}\n"
                f"document.getElementById('flow-data').textContent = {json.dumps(j_str)};\n"
                + js_body
                + "\nprint(JSON.stringify({svg:document.getElementById('flowchart-canvas').innerHTML,strip:document.getElementById('step-strip').innerHTML,branches:document.getElementById('ipane-branches').innerHTML}));\n"
            )
            harness_p = self.root / 'verify_svg_geom.js'
            harness_p.write_text(dom_harness, encoding='utf-8')
            rj = subprocess.run([str(jsc_bin), str(harness_p)], text=True, capture_output=True, check=True)
            rendered = json.loads(rj.stdout)
            svg_txt = rendered['svg']
            strip_txt = rendered['strip']

            # 1. Step Strip fidelity: `STP01->STP02` exists, while `STP04->STP05` and `STP05->STP06` DO NOT exist!
            self.assertIn('data-strip-conn="STP01->STP02"', strip_txt)
            self.assertNotIn('data-strip-conn="STP04->STP05"', strip_txt)
            self.assertNotIn('data-strip-conn="STP05->STP06"', strip_txt)

            # 2. Full untruncated `<title>` tooltip preserves all 4 origin steps of B01 (`Từ STP01, STP02, STP03, STP04`)!
            self.assertIn('B01 (Từ STP01, STP02, STP03, STP04', svg_txt)

            # 3. Zero wire-through-box intersections across all 10 multi-row branches, 6 steps (with skip), and 4 outcomes!
            rects = {}
            for rm in re.finditer(r'<rect class="node-frame" data-box-key="([^"]+)" x="([0-9.-]+)" y="([0-9.-]+)" width="([0-9.-]+)" height="([0-9.-]+)"', svg_txt):
                k, x, y, w, h = rm.group(1), float(rm.group(2)), float(rm.group(3)), float(rm.group(4)), float(rm.group(5))
                rects[k] = (x, y, x + w, y + h)
            self.assertGreaterEqual(len(rects), 20)
            intersections = []
            wires = list(re.finditer(r'<path class="flow-wire" data-from="([^"]+)" data-to="([^"]+)" data-pts="([^"]+)"', svg_txt))
            self.assertGreaterEqual(len(wires), 25)
            for pm in wires:
                fk, tk, pts_s = pm.group(1), pm.group(2), pm.group(3)
                pts = [tuple(map(float, p.split(','))) for p in pts_s.split()]
                for i in range(len(pts) - 1):
                    ax, ay = pts[i]
                    bx, by = pts[i + 1]
                    for rk, (rx1, ry1, rx2, ry2) in rects.items():
                        margin = -1.5 if rk in (fk, tk) else 0.5
                        qx1, qy1, qx2, qy2 = rx1 - margin, ry1 - margin, rx2 + margin, ry2 + margin
                        if abs(ay - by) < 0.5 and qy1 < ay < qy2 and max(ax, bx) > qx1 and min(ax, bx) < qx2:
                            intersections.append((fk, tk, rk, (ax, ay), (bx, by)))
                        elif abs(ax - bx) < 0.5 and qx1 < ax < qx2 and max(ay, by) > qy1 and min(ay, by) < qy2:
                            intersections.append((fk, tk, rk, (ax, ay), (bx, by)))
            self.assertEqual(intersections, [], f'Found wire-through-box intersections: {intersections}')


    def _review(self, packet, **changes):
        data = {k: packet[k] for k in ('artifact_id', 'revision', 'packet_sha256')}
        data.update(changes)
        data = {k: v for k, v in data.items() if v is not None}
        path = self.root / 'review.json'
        path.write_text(json.dumps(data), encoding='utf-8')
        return base.cli(self.root, 'view', '--view', 'decision', '--target', packet['artifact_id'],
                        '--format', 'json', '--ai-review', str(path))

    def _check_bad_quote(self, quote):
        result = self._review(self._otp_packet(), findings=[{
            'location': 'EPIC-CRM-960:BR-CRM-960', 'epic_statement': 'Miễn OTP cho khách VIP.',
            'upstream_reference_id': 'CAP-CRM-136::CTL01', 'upstream_rule': quote,
        }])
        self.assertEqual(result['semantic_review_status'], 'AI_REVIEW_UNVERIFIED')
        self.assertEqual(result['ai_review']['verified_findings_count'], 0)

    def test_t43_wrong_amount(self):
        self._check_bad_quote('Mọi giao dịch vượt 900 triệu bắt buộc xác thực OTP ký số.')

    def test_t44_negated_quote(self):
        self._check_bad_quote('Mọi giao dịch vượt 500 triệu không bắt buộc xác thực OTP ký số.')

    def test_t45_require_all_bindings(self):
        pkt = self._otp_packet()
        for field in ('artifact_id', 'revision', 'packet_sha256'):
            with self.subTest(field=field):
                j = self._review(pkt, **{field: None}, target_sha256=pkt['target_sha256'],
                                 findings=[{'location':'EPIC-CRM-960:BR-CRM-960',
                                            'epic_statement':'Miễn OTP cho khách VIP.',
                                            'upstream_reference_id':'CAP-CRM-136::CTL01'}])
                self.assertEqual(j['semantic_review_status'], 'INVALID_AI_REVIEW')

    def test_t46_nonexistent_dismissal(self):
        pkt = self._otp_packet()
        for data in ({'dismissed_heuristic_locations':['EPIC-CRM-960:BR-CRM-99999']},
                     {'dismissals':[{'candidate_id':'unknown','reason':'test','evidence':'a'}]}):
            self.assertEqual(self._review(pkt, **data)['semantic_review_status'], 'INVALID_AI_REVIEW')

    def test_t47_dismissal_requires_matching_evidence_and_reason(self):
        self._ledger_fixture()
        pkt = base.cli(self.root, 'view', '--target', 'EPIC-CRM-501', '--emit-review-packet', '--format', 'json')
        c = next(f for f in pkt['structural_and_heuristic_candidates'] if f.get('candidate_id'))
        item = {'candidate_id': c['candidate_id'], 'reason':'Reviewed exception', 'evidence': c['upstream_rule']}
        for field in ('reason','evidence'):
            bad = self._review(pkt, dismissals=[{**item, field:''}])
            self.assertEqual(bad['semantic_review_status'], 'INVALID_AI_REVIEW')
            self.assertIn(c['candidate_id'], [f.get('candidate_id') for f in bad['red_findings']])
        ok = self._review(pkt, dismissals=[item])
        self.assertEqual(ok['semantic_review_status'], 'AI_REVIEW_APPLIED')
        self.assertEqual(ok['ai_review']['dismissals'][0]['candidate_id'], c['candidate_id'])
        self.assertNotIn(c['candidate_id'], [f.get('candidate_id') for f in ok['red_findings']])

    def _closure_check(self, authority, statement, active=False):
        cap = '# CAP-CRM-064 — Settlement\n\n## C05 Kiểm soát\n### CTL01 Thuế\nKiểm số liệu.\n'
        if active:
            cap += ('\n## C08 Điểm mở\n| Mã câu hỏi | Việc cần quyết | Bên xử lý |\n|---|---|---|\n'
                    '| `Q-CAP64-09` | Ngưỡng sai số làm tròn thuế ngoại tệ | Finance |\n')
        self._write_cap('CAP-CRM-064','CAP-CRM-064.md',cap)
        record = {'kind':'Decision', 'scope':'Project', 'authority':authority, 'owner':authority,
                  'statement':statement, 'decided_at':'2026-12-01', 'revision':'r1'}
        meta = {'artifact_id':'DEC-CRM-300','schema_version':3,'kind':'Decision','record':record,'revision':'r1'}
        (self.spec/'00-project/02-decisions/DEC-CRM-300.md').write_text(
            '# DEC-CRM-300 — Bảng màu biểu đồ thuế ngoại tệ\n\n'+statement+'\n\n```crm-spec-kit\n'+json.dumps(meta)+'\n```\n')
        body = ('# EPIC-CRM-640 — Quyết toán\n\n## E03 Use Case\nTrigger: Bắt đầu.\n'
                '- **STP01** — Tính thuế: Kết thúc tại OUT01.\n- **OUT01** — Thành công.\n'
                '## E14 Nghiệm thu\n### AC-CRM-701 Kiểm\nKiểm giá trị.\n## E16 Quyết định còn mở\n')
        before = body+'### SET64-Q01 Ngưỡng sai số làm tròn thuế ngoại tệ'+(' (`Q-CAP64-09`)' if active else '')+'\n- **Thẩm quyền:** Finance.\n'
        (self.root/'before.md').write_text(before)
        self._write_epic('EPIC-CRM-640','EPIC-CRM-640.md','CAP-CRM-064','CAP-CRM-064.md',
                         body+'Không còn điểm mở. Tham khảo DEC-CRM-300.\n',verdict='Đạt')
        j = base.cli(self.root,'view','--view','decision','--target','EPIC-CRM-640','--before','before.md','--format','json')
        return 'DROPPED_OPEN_DECISION_WITHOUT_AUTHORITY' in [f['code'] for f in j['red_findings']]

    def test_t48_decision_needs_authority_and_exact_question(self):
        self.assertTrue(self._closure_check('UX', 'Bảng màu biểu đồ thuế ngoại tệ.'))
        self.assertTrue(self._closure_check('UX', 'Đã chốt SET64-Q01 ở mức 1 VND.'))
        self.assertTrue(self._closure_check('Finance', 'Đã chốt SET64-Q02 ở mức 1 VND.'))
        self.assertFalse(self._closure_check('Finance', 'Đã chốt SET64-Q01 ở mức 1 VND.'))

    def test_t49_open_owner_blocks_decision(self):
        self.assertTrue(self._closure_check('Finance','Đã chốt SET64-Q01 ở mức 1 VND.', active=True))

    def test_t50_missing_explicit_owner(self):
        self._write_cap('CAP-CRM-064','CAP-CRM-064.md','# CAP-CRM-064 — Sổ\n## C05 Kiểm soát\n### CTL01 Kiểm\nNội dung cha.\n')
        for ref in ('CAP-CRM-999 CTL01','`CAP-CRM-999::CTL01`','[CTL01](../01-capabilities/CAP-CRM-999.md)'):
            self._write_epic('EPIC-CRM-640','EPIC-CRM-640.md','CAP-CRM-064','CAP-CRM-064.md',
                             '# EPIC-CRM-640 — Sổ\n## E03 Use Case\n- **STP01** — Kiểm: Theo '+ref+'.\n')
            j=base.cli(self.root,'view','--view','decision','--target','EPIC-CRM-640','--format','json')
            self.assertEqual(j['summary']['inherited_controls_count'], 0, ref)
            self.assertEqual(j['status_axes']['authority'], 'UNVERIFIED', ref)

    def test_t51_stale_upstream_only(self):
        pkt = self._otp_packet()
        cap = self.spec/'01-capabilities/CAP-CRM-136.md'
        cap.write_text(cap.read_text().replace('500 triệu','900 triệu'))
        j = self._review(pkt, reviewed_clean=True, reviewer='Agent')
        self.assertEqual(j['semantic_review_status'], 'STALE_AI_REVIEW')


if __name__ == '__main__':
    unittest.main()
