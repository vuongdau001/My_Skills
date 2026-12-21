"""Regression suite for CRM Spec Kit 4.6.0 (Context Engine v2.2, Safe sync-meta, 4 Views & P0 fixes)."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import test_v4 as base


def cli_text(repo, *args):
    r = subprocess.run([sys.executable, '-B', str(base.KIT), *args, '--repo', str(repo)],
                       text=True, capture_output=True)
    if r.returncode != 0:
        raise AssertionError((r.returncode, args, r.stderr[:500], r.stdout[:500]))
    return r.stdout


class Kit46(unittest.TestCase):
    config = base.Project.config
    doc = base.Project.doc
    context = base.Project.context

    def setUp(self):
        base.Project.setUp(self)
        (self.root / 'input.md').write_text('# Source input\n', encoding='utf-8')
        self.ws['sources'] = [{'id': 'SRC-IN', 'path': 'input.md'}]
        self.config()
        (self.spec / '00-project/01-domain/03-sales').mkdir(parents=True, exist_ok=True)
        (self.spec / '00-project/02-decisions').mkdir(parents=True, exist_ok=True)
        (self.spec / '00-project/04-constraints').mkdir(parents=True, exist_ok=True)
        (self.spec / '01-capabilities').mkdir(parents=True, exist_ok=True)
        (self.spec / '02-epics').mkdir(parents=True, exist_ok=True)

        # Write Domain file
        (self.spec / '00-project/01-domain/03-sales/pipeline.md').write_text(
            '# Pipeline — Cơ hội kinh doanh\n\n'
            '## 1. Định danh và vòng đời\n\n'
            'Mỗi `Pipeline` thuộc một `Customer` và có tối đa một `WO Sale`.\n',
            encoding='utf-8',
        )

        # Write Decision & Constraint records
        dec_body = (
            '# DEC-CRM-113 — Chuẩn hiển thị thông báo lỗi\n\n'
            '## 1. Nội dung\n\n'
            'Hiển thị lỗi hệ thống bằng Toast chung `ERR_SYS_01`.\n\n'
            '```crm-spec-kit\n'
            + json.dumps({
                'schema_version': 3,
                'artifact_id': 'DEC-CRM-113',
                'kind': 'Decision',
                'revision': 'r2',
                'record': {
                    'kind': 'Decision',
                    'revision': 'r2',
                    'scope': 'Project',
                    'statement': 'Toast ERR_SYS_01',
                    'owner': 'BA',
                    'authority': 'BA',
                    'decided_at': '2026-11-20',
                },
            })
            + '\n```\n'
        )
        (self.spec / '00-project/02-decisions/DEC-CRM-113-toast.md').write_text(dec_body, encoding='utf-8')

        # Write Parent Capability with C04, C05 (CTL04, CTL07) and C08 (open Q-CAP04-02, Q-CAP04-06, Q-CAP04-15)
        cap_md = (
            '# CAP-CRM-004 — Pipeline Management\n\n'
            '## C01 — Nhu cầu\nQuản lý cơ hội bán hàng.\n\n'
            '## C04 — Phạm vi\nQuản lý từ khởi tạo tới kết thúc vòng đời.\n\n'
            '## C05 — Kiểm soát dùng chung\n\n'
            '### CTL04 Khóa trạng thái kết thúc và cấm xóa\n'
            'Không xóa vật lý `Pipeline`. Trạng thái kết thúc `Closed` / `Cancel` không mở lại.\n\n'
            '### CTL07 Phân quyền ghi và khóa cứng sau kết thúc\n'
            'Khi đã chuyển sang `Cancel`, khóa chỉnh sửa với mọi `Role` kể cả `AMS`.\n\n'
            '## C07 — Nghiệm thu liên Epic\n\n'
            '### ACC03 Hủy cơ hội giữ nguyên lịch sử\n'
            'Hồ sơ hủy giữ nguyên lý do và không mở lại.\n\n'
            '## C08 — Quyết định và điểm mở\n\n'
            '| Mã câu hỏi | Việc cần quyết | Bên xử lý |\n'
            '|---|---|---|\n'
            '| `Q-CAP04-02` | Chính sách giữ `Snapshot` hay tính lại `Expected Value` theo `Win Probability` / `Exchange Rate` | BA, Finance |\n'
            '| `Q-CAP04-04` | Tác động cascade sang `Project Code` (`PC Draft`) và `Work Order` khi hủy đơn lẻ `Pipeline` | PO, CAP-005 |\n'
            '| `Q-CAP04-06` | Ma trận `Role` được phép thực hiện thao tác vòng đời `Cancel` | BA, Security |\n'
            '| `Q-CAP04-15` | Ranh giới giao dịch và đồng bộ `Dashboard` khi mất ACK | TL, Ops |\n\n'
            '<details>\n<summary>Metadata</summary>\n\n```crm-spec-kit\n'
            + json.dumps({
                'schema_version': 1,
                'artifact_id': 'CAP-CRM-004',
                'kind': 'Capability',
                'revision': 'v0.12.7',
                'defined_ids': ['REQ-CRM-101'],
                'review_verdict': 'Chưa kiểm',
            }, ensure_ascii=False, indent=2)
            + '\n```\n\n</details>\n'
        )
        (self.spec / '01-capabilities/CAP-CRM-004-pipeline-management.md').write_text(cap_md, encoding='utf-8')
        # Remove default test_v4 epic.md so CAP-CRM-004 / EPIC IDs do not collide
        if (self.spec / 'epic.md').exists():
            (self.spec / 'epic.md').unlink()

    def _write_epic(self, filename: str, artifact_id: str, body: str, meta_extra: dict = None):
        ev_sha = hashlib.sha256((self.root / 'input.md').read_bytes()).hexdigest()
        meta = {
            'schema_version': 1,
            'artifact_id': artifact_id,
            'kind': 'Epic',
            'revision': 'v0.5.0',
            'defined_ids': ['BR-CRM-501', 'AC-CRM-501'],
            'review_verdict': 'Chưa kiểm',
            'work_status': 'inprogress',
            'epic_policy': 'use-case-v1',
            'use_case': {'level': 'user-goal', 'locator': '#e03-use-case'},
            'references': [
                '../01-capabilities/CAP-CRM-004-pipeline-management.md',
                '../00-project/02-decisions/DEC-CRM-113-toast.md',
                '../../input.md',
            ],
            'trace_links': [
                {
                    'id': 'CAP-CRM-004',
                    'path': '../01-capabilities/CAP-CRM-004-pipeline-management.md#c05--kiểm-soát-dùng-chung',
                    'relation': 'parent',
                    'binding': 'live',
                },
                {
                    'id': 'DEC-CRM-113',
                    'path': '../00-project/02-decisions/DEC-CRM-113-toast.md',
                    'relation': 'depends-on',
                    'binding': 'live',
                    'revision': 'r2',
                },
            ],
            'evidence': [
                {'path': '../../input.md', 'revision': '2026-11-02', 'sha256': ev_sha},
            ],
        }
        if meta_extra:
            meta.update(meta_extra)
        full = (
            body.rstrip()
            + '\n\n<details>\n<summary>Metadata</summary>\n\n```crm-spec-kit\n'
            + json.dumps(meta, ensure_ascii=False, indent=2)
            + '\n```\n\n</details>\n'
        )
        p = self.spec / '02-epics' / filename
        p.write_text(full, encoding='utf-8')
        return p, meta

    def test_crm_covers_in_overlap_and_epics(self):
        body = (
            '# EPIC-CRM-068 — Hủy Pipeline\n\n'
            '## Mục tiêu sử dụng\n<!-- crm:covers E01 -->\nHủy một cơ hội đang mở.\n\n'
            '## Luồng hủy cơ hội\n<!-- crm:covers E03 -->\nNgười dùng nhập lý do hủy và xác nhận.\n\n'
            '## Quy tắc và phân quyền đặc thù\n<!-- crm:covers E05,E07 -->\n'
            '### BR-CRM-501 Bắt buộc nhập lý do hủy\nÁp dụng `CTL04` và `CTL07`.\n\n'
            '## Nghiệm thu\n<!-- crm:covers E14 -->\n'
            '### AC-CRM-501 Hủy thành công khi đủ lý do\nKiểm tra `BR-CRM-501` và `ACC03`.\n'
        )
        self._write_epic(
            'EPIC-CRM-068-cancel-pipeline.md',
            'EPIC-CRM-068',
            body,
            meta_extra={'use_case': {'level': 'user-goal', 'locator': '#luồng-hủy-cơ-hội'}},
        )
        lint_res = base.cli(self.root, 'lint', '--target', 'EPIC-CRM-068')
        err_codes = [i['code'] for i in lint_res['issues'] if i['level'] == 'ERROR']
        self.assertEqual(err_codes, [])

        ov = base.cli(self.root, 'overlap', '--target', 'EPIC-CRM-068')
        ep_doc = next(d for d in ov['documents'] if d['id'] == 'EPIC-CRM-068')
        self.assertIn('E03', ep_doc['sections'])
        self.assertIn('E05', ep_doc['sections'])
        self.assertIn('E07', ep_doc['sections'])

    def test_p0_01_decision_view_table_bullet_heading_and_failsafe(self):
        body = (
            '# EPIC-CRM-013 — Xem chi tiết Contact\n\n'
            '## E01 Mục tiêu\nXem hồ sơ chi tiết.\n\n'
            '## E03 Use Case\nMở màn chi tiết.\n\n'
            '## E05 Quy tắc\n### BR-CRM-501 Hiển thị lỗi\nDùng [DEC-CRM-113](../00-project/02-decisions/DEC-CRM-113-toast.md).\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-501 Mở thành công\nKiểm `BR-CRM-501`.\n\n'
            '## E16 Quyết định còn mở\n\n'
            '| Mã câu hỏi | Vấn đề nghiệp vụ cần chốt | Các phương án lựa chọn | Đề xuất & Bên quyết định |\n'
            '|---|---|---|---|\n'
            '| `CON13-Q01` | Phạm vi `Data Scope` mở màn chi tiết | **Option A:** Đồng nhất List.<br/>**Option B:** Hẹp hơn List. | **Đề xuất:** Option A.<br/>**Authority:** BA, Security. |\n'
            '| `CON13-Q02` | Che một phần `Phone` trên giao diện | **Option A:** Hiện đầy đủ.<br/>**Option B:** Masking mặc định. | **Đề xuất:** Option B.<br/>**Authority:** Security. |\n\n'
            '- Câu hỏi mở `Q-04` (`⚠ Gap`): Xác nhận quyền sửa Email cho `AM Involved`.\n'
        )
        self._write_epic('EPIC-CRM-013-view-contact.md', 'EPIC-CRM-013', body)
        js = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-013', '--format', 'json')
        self.assertEqual(js['summary']['open_decisions_count'], 3)
        self.assertTrue(js['summary']['e16_coverage_100_pct'])
        qids = [q['id'] for q in js['open_decisions']]
        self.assertEqual(qids, ['CON13-Q01', 'CON13-Q02', 'Q-04'])

        md_raw = cli_text(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-013')
        self.assertNotIn('Không có quyết định nghiệp vụ mở', md_raw)
        self.assertLessEqual(max(len(ln) for ln in md_raw.splitlines()), 360)

        # Inject an unformatted orphan question ID in E16 prose -> fail-safe must emit UNPARSED_OPEN_DECISIONS
        body_unparsed = body + '\nĐoạn văn rời nhắc tới CON13-Q99 nhưng chưa đưa vào bảng hay bullet chuẩn.\n'
        self._write_epic('EPIC-CRM-013-view-contact.md', 'EPIC-CRM-013', body_unparsed)
        js2 = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-013', '--format', 'json')
        self.assertFalse(js2['summary']['e16_coverage_100_pct'])
        self.assertIn('UNPARSED_OPEN_DECISIONS', [f['code'] for f in js2['red_findings']])

    def test_p0_02_sync_meta_init_check_update_idempotency_and_pin_safety(self):
        # 1. --init on brand-new Epic without Metadata
        new_ep = self.spec / '02-epics/EPIC-CRM-090-new-epic.md'
        new_ep.write_text(
            '# EPIC-CRM-090 — Tạo nhanh cơ hội\n\n'
            '## E03 Use Case\nNhập thông tin theo [Pipeline](../00-project/01-domain/03-sales/pipeline.md) và [DEC-CRM-113](../00-project/02-decisions/DEC-CRM-113-toast.md) từ [nguồn](../../input.md).\n\n'
            '## E05 Quy tắc\n### BR-CRM-901 Kiểm tra đầu vào\nÁp dụng `CTL04`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-901 Tạo hợp lệ\nKiểm `BR-CRM-901`.\n',
            encoding='utf-8',
        )
        init_res = base.cli(
            self.root, 'sync-meta', '--file', 'spec/02-epics/EPIC-CRM-090-new-epic.md',
            '--init', '--parent', 'CAP-CRM-004', '--revision', 'v0.1.0', '--apply',
        )
        self.assertTrue(init_res['applied'])
        self.assertEqual(init_res['defined_ids'], ['BR-CRM-901', 'AC-CRM-901'])

        # 2. Idempotency & preservation on existing Epic with custom fields, #anchor trace_link, and pinned evidence
        body = (
            '# EPIC-CRM-027 — Tạo Pipeline\n\n'
            '## E03 Use Case\nTạo cơ hội mới theo [CAP](../01-capabilities/CAP-CRM-004-pipeline-management.md) và [DEC-CRM-113](../00-project/02-decisions/DEC-CRM-113-toast.md) từ [nguồn](../../input.md).\n\n'
            '## E05 Quy tắc\n### BR-CRM-501 Kiểm dữ liệu\nTuân thủ `CTL04`.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-501 Lưu thành công\nKiểm `BR-CRM-501`.\n'
        )
        ep_path, orig_meta = self._write_epic(
            'EPIC-CRM-027-create-pipeline.md',
            'EPIC-CRM-027',
            body,
            meta_extra={'revision': 'v0.8.5', 'review_verdict': 'Đạt', 'custom_tag': 'keep-me'},
        )
        orig_bytes = ep_path.read_bytes()
        upd_noop = base.cli(self.root, 'sync-meta', '--file', 'spec/02-epics/EPIC-CRM-027-create-pipeline.md', '--update', '--apply')
        self.assertFalse(upd_noop['changed'])
        self.assertEqual(orig_bytes, ep_path.read_bytes())

        # Mutate input.md to make evidence pin stale + add BR-CRM-502 in Epic body -> --update MUST NOT overwrite stale sha256!
        (self.root / 'input.md').write_text('# Modified source content\n', encoding='utf-8')
        ep_path.write_text(
            ep_path.read_text(encoding='utf-8').replace('### AC-CRM-501', '### BR-CRM-502 Quy tắc mới\nChi tiết.\n\n### AC-CRM-501'),
            encoding='utf-8',
        )
        upd_add = base.cli(self.root, 'sync-meta', '--file', 'spec/02-epics/EPIC-CRM-027-create-pipeline.md', '--update', '--apply')
        self.assertTrue(upd_add['applied'])
        self.assertEqual(upd_add['added']['defined_ids'], ['BR-CRM-502'])
        self.assertEqual(len(upd_add['warnings']['stale_evidence_pins_preserved_not_overwritten']), 1)

        after_txt = ep_path.read_text(encoding='utf-8')
        after_meta = json.loads(after_txt.split('```crm-spec-kit\n')[1].split('\n```')[0])
        self.assertEqual(after_meta['revision'], 'v0.8.5')
        self.assertEqual(after_meta['review_verdict'], 'Đạt')
        self.assertEqual(after_meta['custom_tag'], 'keep-me')
        self.assertEqual(after_meta['trace_links'], orig_meta['trace_links'])
        self.assertEqual(after_meta['evidence'], orig_meta['evidence'])

    def test_decision_view_v2_catches_contradiction_escalation_and_bundled_question(self):
        seeded_body = (
            '# EPIC-CRM-068 — Hủy Pipeline\n\n'
            '## E01 Mục tiêu\nHủy cơ hội đang mở.\n\n'
            '## E03 Use Case\nNhập lý do hủy.\n\n'
            '## E05 Quy tắc nghiệp vụ\n\n'
            '### BR-CRM-501 Khóa sau hủy và ngoại lệ khôi phục\n'
            '- **Rule (`Đã chốt`):** Không xóa vật lý (`CTL04`). Ngoại lệ duy nhất cho phép `AMS` thực hiện `Reopen` đưa `Pipeline` về `previous_status` trong 24h.\n'
            '- `Expected Value` tính theo `Win Probability` và bắt buộc giữ cố định `Snapshot` không tính lại khi đổi cấu hình về sau.\n'
            '- Với `Project Code`: hệ thống tự động cascade `Cancel` mọi hồ sơ `PC` đang ở `Draft` (`Đã chốt`).\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-501 Kiểm hủy\nKiểm `BR-CRM-501`.\n\n'
            '## E16 Quyết định còn mở\n\n'
            '### PIP68-Q04 Gói phân quyền vai trò Cancel và đồng bộ Dashboard\n'
            '- **Bối cảnh:** Chốt đồng thời nhóm vai trò bấm `Cancel` (`Q-CAP04-06`) và giao dịch gửi ACK sang `Dashboard` (`Q-CAP04-15`).\n'
            '- **Các phương án lựa chọn:**\n'
            '  - **Phương án A (Khuyến nghị):** Cho phép `AM Host` hủy, đồng thời ghi outbox bất đồng bộ sang `Dashboard`.\n'
            '  - **Phương án B:** Chỉ cho cấp quản lý hủy, đồng thời bắt buộc nhận ACK đồng bộ từ `Dashboard`.\n'
            '- **Thẩm quyền:** BA, TL.\n'
        )
        self._write_epic('EPIC-CRM-068-cancel-pipeline.md', 'EPIC-CRM-068', seeded_body)
        js = base.cli(self.root, 'view', '--view', 'decision', '--target', 'EPIC-CRM-068', '--format', 'json')
        red_codes = [f['code'] for f in js['red_findings']]
        self.assertIn('PARENT_RULE_CONTRADICTION', red_codes)
        self.assertGreaterEqual(red_codes.count('UNAUTHORIZED_MODALITY_ESCALATION'), 2)
        q_codes = [qf['code'] for q in js['open_decisions'] for qf in q['quality_flags']]
        self.assertIn('MULTI_AXIS_BUNDLED', q_codes)

    def test_p0_03_change_view_five_buckets_and_compiled_view(self):
        # Create 3 Epics + 1 Unrelated Customer CAP/Epic + 1 Unassessed broken Epic
        ep_edit_body = (
            '# EPIC-CRM-027 — Tạo Pipeline\n\n## E03 Use Case\nTạo theo [Pipeline](../00-project/01-domain/03-sales/pipeline.md).\n\n'
            '## E05 Quy tắc\n### BR-CRM-501 Quy tắc tạo (`[Đề xuất]`)\nĐề xuất kiểm trùng tên.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-501 Kiểm tạo\nKiểm `BR-CRM-501`.\n'
        )
        self._write_epic('EPIC-CRM-027-create-pipeline.md', 'EPIC-CRM-027', ep_edit_body)

        ep_inherit_body = (
            '# EPIC-CRM-028 — Sửa Pipeline\n\n## E03 Use Case\nSửa theo `CTL04`.\n\n'
            '## E05 Quy tắc\n### BR-CRM-501 Quy tắc riêng\nChỉ sửa khi mở.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-501 Kiểm sửa\nKiểm dữ liệu sửa.\n'
        )
        self._write_epic('EPIC-CRM-028-update-pipeline.md', 'EPIC-CRM-028', ep_inherit_body, meta_extra={'defined_ids': ['BR-CRM-510', 'AC-CRM-510']})

        ep_verify_body = (
            '# EPIC-CRM-030 — Đổi Stage\n\n## E03 Use Case\nChuyển Stage.\n\n'
            '## E05 Quy tắc\n### BR-CRM-520 Chuyển hợp lệ\nTheo CAP.\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-520 Kiểm khóa kết thúc\nKiểm trực tiếp `CTL07` tại [CAP](../01-capabilities/CAP-CRM-004-pipeline-management.md).\n'
        )
        self._write_epic('EPIC-CRM-030-stage.md', 'EPIC-CRM-030', ep_verify_body, meta_extra={'defined_ids': ['BR-CRM-520', 'AC-CRM-520']})

        # Unrelated Customer CAP
        (self.spec / '01-capabilities/CAP-CRM-001-customer.md').write_text(
            '# CAP-CRM-001 — Customer\n\n## C01 Nhu cầu\nQuản lý khách hàng độc lập.\n\n'
            '```crm-spec-kit\n' + json.dumps({'schema_version': 1, 'artifact_id': 'CAP-CRM-001', 'kind': 'Capability', 'revision': 'v1'}) + '\n```\n',
            encoding='utf-8',
        )
        # Unassessed Epic (missing metadata!)
        (self.spec / '02-epics/EPIC-CRM-099-unassessed.md').write_text('# EPIC-CRM-099 — Chưa có metadata\n\nNội dung nháp.\n', encoding='utf-8')

        # Test Compiled View before change
        comp = cli_text(self.root, 'view', '--view', 'compiled', '--target', 'EPIC-CRM-027')
        self.assertIn('Phụ lục Tri thức Kế thừa Chính thức', comp)
        self.assertIn('CTL04', comp)

        with tempfile.TemporaryDirectory() as td:
            before_repo = Path(td) / 'before_repo'
            shutil.copytree(self.root, before_repo)

            # Modify CAP-CRM-004 CTL07 and silently drop `[Đề xuất]` in EPIC-CRM-027
            cap_p = self.spec / '01-capabilities/CAP-CRM-004-pipeline-management.md'
            cap_p.write_text(cap_p.read_text(encoding='utf-8').replace('kể cả `AMS`.', 'kể cả `AMS` và `PMO`.'), encoding='utf-8')
            ep27_p = self.spec / '02-epics/EPIC-CRM-027-create-pipeline.md'
            ep27_p.write_text(ep27_p.read_text(encoding='utf-8').replace('(`[Đề xuất]`)', '(Đã chốt)').replace('Đề xuất kiểm', 'Bắt buộc kiểm'), encoding='utf-8')

            chg = base.cli(self.root, 'view', '--view', 'change', '--before-repo', str(before_repo), '--format', 'json')
            b = chg['buckets']
            self.assertEqual(b['changed_count'], 2)
            self.assertEqual([x['artifact_id'] for x in chg['impacted_inherited']], ['EPIC-CRM-028'])
            self.assertEqual([x['artifact_id'] for x in chg['impacted_verification_required']], ['EPIC-CRM-030'])
            self.assertIn('CAP-CRM-001', [x['artifact_id'] for x in chg['unrelated']])
            self.assertEqual([Path(x['path']).name for x in chg['unassessed']], ['EPIC-CRM-099-unassessed.md'])
            self.assertGreaterEqual(len(chg['modality_warnings']), 1)

    def test_context_v22_plan_budget_and_query_reverse_pins(self):
        body = (
            '# EPIC-CRM-027 — Tạo Pipeline\n\n'
            '## E01 Mục tiêu\nTạo cơ hội mới cho `AM Host` và `AM Involved`.\n\n'
            '## E03 Use Case\nNhập thông tin theo [Pipeline](../00-project/01-domain/03-sales/pipeline.md#1-định-danh-và-vòng-đời).\n\n'
            '## E05 Quy tắc\n### BR-CRM-501 Kiểm khóa\nTuân thủ `CTL04` và [DEC-CRM-113](../00-project/02-decisions/DEC-CRM-113-toast.md).\n\n'
            '## E14 Nghiệm thu\n### AC-CRM-501 Tạo hợp lệ\nKiểm `BR-CRM-501`.\n'
        )
        self._write_epic('EPIC-CRM-027-create-pipeline.md', 'EPIC-CRM-027', body)

        plan_b = base.cli(self.root, 'context', '--target', 'EPIC-CRM-027', '--purpose', 'implement', '--plan', '--budget', '10', '--format', 'json')
        self.assertIsNotNone(plan_b['budget_report'])
        # Priority 0 essential core rules are never silently dropped even under tiny budget
        self.assertGreater(plan_b['summary']['required_lines'], 0)

        q_plan = base.cli(
            self.root, 'context', '--query', 'Phân quyền AM Host và khóa trạng thái Cancel trên Pipeline',
            '--purpose', 'impact', '--inline-required', '--compact', '--format', 'json',
        )
        self.assertIn('CAP-CRM-004', q_plan['query_resolution']['matched_capabilities'])
        self.assertIn('EPIC-CRM-027', q_plan['query_resolution']['matched_epics'])
        prot = q_plan['reverse_impact']['protected_inbound_anchors']
        self.assertTrue(any('pipeline.md' in k or 'CAP-CRM-004' in k for k in prot))
