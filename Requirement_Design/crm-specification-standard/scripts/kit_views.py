"""Multi-View Specification & Review Model Engine for CRM Spec Kit 4.6.1 (`kit.py view`).

Architectural Boundary (RC4 Anti-Hardcode Refactor):
- Kit owns methodology, structural parsing, scoped `Owner::LocalID` resolution, provenance/pin validation,
  source-driven candidate comparison, intermediate `Review Model` schema, and Markdown/HTML rendering.
- Project documents (`Domain`, `Shared Data`, `Capability`, `DEC`, `CST`, `ASM`, `Epic`) own 100% of
  domain entities, business rules, roles, authorities, and exceptions.
- AI workflows perform full semantic contradiction/exception analysis (`--emit-review-packet` / `--ai-review`).
- Standalone CLI runs offline without any LLM API key and explicitly reports `semantic_review_status: NOT_EXECUTED`
  when `--ai-review` is not supplied.
- Never fabricates fallback policy quotes (`UNVERIFIED`), never exempts an artifact by hardcoded ID, and
  evaluates 3 independent status axes (`coverage`, `finding`, `authority`).
"""
from __future__ import annotations
from collections import defaultdict
import difflib
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

PROPOSAL_MARKERS_RE = re.compile(
    r'(\[đề\s+xuất[^\]]*\]|\blà\s+đề\s+xuất\b|\bđề\s+xuất\s+tạm\b|\bgiả\s+định\b|\bASM-[A-Z]+-\d+\b|'
    r'chờ\s+[A-Z0-9-]+|cần\s+xác\s+nhận|chưa\s+xác\s+nhận|chưa\s+chốt|còn\s+mở)',
    re.I,
)
OPEN_Q_ID_RE = re.compile(
    r'\b(?:[A-Z]{2,8}\d+-Q\d+|[A-Z]{2,8}-Q\d+|Q-CAP\d+-\d+|Q-CAP\d+|Q-[A-Z]{2,8}\d*(?:-\d+)?|Q-\d{2,}|BL-\d{2,})\b'
)
EPIC_LOCAL_Q_ID_RE = re.compile(
    r'\b(?:[A-Z]{2,8}\d+-Q\d+|[A-Z]{2,8}-Q\d+|Q-\d{2,})\b'
)
UPSTREAM_Q_ID_RE = re.compile(
    r'\b(?:Q-CAP\d+-\d+|Q-CAP\d+|Q-[A-Z]{2,8}\d+(?:-\d+)?|[A-Z]{2,8}-Q\d+|BL-\d{2,})\b'
)
NEGATED_CONDITION_SPAN_RE = re.compile(
    r'\b(?:khi\s+chưa|chưa\s+ở|không\s+ở|trước\s+khi|ngoài\s+trạng\s+thái|trừ\s+khi|trừ\s+trạng\s+thái)\s+[^,;.\n]{1,55}',
    re.I,
)
LINK_RE = re.compile(r'\[([^\]]+)\]\(([^)\n]+)\)')
CLOSED_NOTE_RE = re.compile(r'\b(?:đã\s+đóng|đã\s+chốt|đã\s+bãi\s+bỏ|bãi\s+bỏ\s+theo)\b', re.I)


def _wrap_line(text: str, width: int = 240) -> list[str]:
    """Break long lines cleanly on sentence/clause boundaries without losing characters."""
    clean = re.sub(r'\s+', ' ', (text or '').strip())
    if len(clean) <= width:
        return [clean] if clean else []
    parts: list[str] = []
    rem = clean
    while len(rem) > width:
        cut = -1
        for sep in ('; ', '. ', ' · ', ', ', ' '):
            idx = rem.rfind(sep, 60, width)
            if idx != -1:
                cut = idx + len(sep.rstrip())
                break
        if cut <= 0:
            cut = width
        parts.append(rem[:cut].strip())
        rem = rem[cut:].strip()
    if rem:
        parts.append(rem)
    return parts


def _clean_inline(text: str) -> str:
    txt = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text or '')
    txt = re.sub(r'<br\s*/?>', ' · ', txt, flags=re.I)
    return re.sub(r'\s+', ' ', txt).strip()


def _split_table_cells(row: str) -> list[str]:
    s = row.strip()
    if s.startswith('|'):
        s = s[1:]
    if s.endswith('|'):
        s = s[:-1]
    return [c.strip() for c in s.split('|')]


def extract_open_questions(
    section_text: str,
    owner_id: str = '',
    is_cap_c08: bool = False,
    section_present: bool = True,
    upstream_open_lookup: dict[str, dict] | None = None,
) -> dict:
    """Universal Open-Question Parser across Headings, Markdown Tables, Bullets & Gap Rows + Coverage Status."""
    if not section_present:
        return {
            'questions': [],
            'evidence_copy_gaps_count': 0,
            'unparsed_warnings': [],
            'coverage_status': 'UNKNOWN',
            'coverage_100_pct': False,
        }
    if not section_text.strip():
        return {
            'questions': [],
            'evidence_copy_gaps_count': 0,
            'unparsed_warnings': [],
            'coverage_status': 'COMPLETE',
            'coverage_100_pct': True,
        }

    lines = section_text.splitlines()
    questions: list[dict] = []
    seen_ids: set[str] = set()
    consumed_lines: set[int] = set()
    evidence_copy_gaps = 0

    # Pass 1: ATX Headings (### / ####) starting with an explicit Question ID
    heading_q_re = re.compile(
        r'^(#{3,5})\s+\**`?((?:[A-Z]{2,8}\d*-Q\d+|Q-CAP\d+-\d+|Q-CAP\d+|Q-[A-Z]{2,8}\d*(?:-\d+)?|Q-\d{2,}|BL-\d{2,}))`?\**\s*[—–:-]?\s*(.*?)\s*$'
    )
    i = 0
    while i < len(lines):
        m = heading_q_re.match(lines[i].strip())
        if not m:
            i += 1
            continue
        lvl = len(m.group(1))
        qid = m.group(2).strip()
        qtitle = m.group(3).strip('* ')
        end = i + 1
        while end < len(lines):
            hm = re.match(r'^(#{2,5})\s+', lines[end].strip())
            if hm and len(hm.group(1)) <= lvl:
                break
            end += 1
        block_lines = lines[i + 1:end]
        for k in range(i, end):
            consumed_lines.add(k)
        raw_block = '\n'.join(block_lines).strip()
        q_obj = _build_question_item(qid, qtitle, raw_block, owner_id, upstream_open_lookup=upstream_open_lookup)
        questions.append(q_obj)
        seen_ids.add(qid)
        i = end

    # Pass 2: Markdown Tables (Question tables & Provenance/Gap tables)
    i = 0
    while i < len(lines):
        if i in consumed_lines or not lines[i].strip().startswith('|'):
            i += 1
            continue
        tbl_indices = []
        while i < len(lines) and lines[i].strip().startswith('|'):
            tbl_indices.append(i)
            i += 1
        if len(tbl_indices) < 2:
            continue
        header_cells = _split_table_cells(lines[tbl_indices[0]])
        header_join = ' '.join(header_cells).casefold()
        is_question_table = any(
            kw in header_join for kw in ('câu hỏi', 'mã câu hỏi', 'việc cần quyết', 'điểm mở', 'vấn đề nghiệp vụ cần chốt', 'question')
        )
        authority_col_idx = None
        for ci, hc in enumerate(header_cells):
            hcl = hc.casefold()
            if any(ak in hcl for ak in ('bên xử lý', 'bên quyết định', 'thẩm quyền', 'authority', 'người chốt', 'owner')):
                authority_col_idx = ci
                break

        for r_idx in tbl_indices[2:]:
            row_raw = lines[r_idx].strip()
            if not row_raw or re.fullmatch(r'[\|\s:-]+', row_raw):
                continue
            cells = _split_table_cells(row_raw)
            if not cells:
                continue
            c0 = cells[0]
            c0_q = OPEN_Q_ID_RE.search(c0)
            if is_question_table or c0_q:
                consumed_lines.add(r_idx)
                qid = c0_q.group(0) if c0_q else f"OPEN-R{r_idx + 1}"
                if qid in seen_ids:
                    continue
                if CLOSED_NOTE_RE.search(' | '.join(cells)) and not is_cap_c08:
                    seen_ids.add(qid)
                    continue
                c0_rem = re.sub(r'^`?\**' + re.escape(qid) + r'\**`?\s*[—–:-]?\s*', '', c0).strip(' *`')
                body_cells = cells[1:] if len(cells) > 1 else [c0_rem]
                if c0_rem and len(cells) > 1:
                    title_src = c0_rem
                    detail_src = ' | '.join(body_cells)
                else:
                    first_cell_parts = re.split(r'<br\s*/?>', body_cells[0], maxsplit=1, flags=re.I)
                    title_src = _clean_inline(first_cell_parts[0]).strip('* ')
                    detail_src = ' \n '.join(body_cells)
                expanded_detail = re.sub(r'<br\s*/?>', '\n', detail_src, flags=re.I)
                explicit_col_auth = ''
                if authority_col_idx is not None and authority_col_idx < len(cells):
                    col_val = cells[authority_col_idx]
                    if not re.search(r'(?:Authority|Thẩm\s+quyền|Bên\s+quyết\s+định|Đề\s+xuất)\s*:', col_val, flags=re.I):
                        explicit_col_auth = _clean_inline(col_val)
                q_obj = _build_question_item(
                    qid, title_src, expanded_detail, owner_id,
                    fallback_col_authority=explicit_col_auth,
                    upstream_open_lookup=upstream_open_lookup,
                )
                questions.append(q_obj)
                seen_ids.add(qid)
            else:
                row_join = ' | '.join(cells)
                if re.search(r'\b(?:chờ\s+`?BL-\d+|chưa\s+chốt|cần\s+[^\n|]{1,25}\s+chốt|chờ\s+xác\s+nhận)\b', row_join, flags=re.I):
                    consumed_lines.add(r_idx)
                    q_match = OPEN_Q_ID_RE.search(row_join)
                    qid = q_match.group(0) if (q_match and q_match.group(0) not in seen_ids) else f"GAP-R{r_idx + 1}"
                    q_obj = _build_question_item(qid, _clean_inline(c0)[:140], re.sub(r'<br\s*/?>', '\n', row_join, flags=re.I), owner_id, upstream_open_lookup=upstream_open_lookup)
                    questions.append(q_obj)
                    seen_ids.add(qid)
                elif re.search(r'chưa\s+có\s+bản\s+sao|chưa\s+ghi\s+danh\s+tính', row_join, flags=re.I):
                    consumed_lines.add(r_idx)
                    evidence_copy_gaps += 1

    # Pass 3: Open-Question Bullets & Gap Paragraphs
    in_open_subsection = False
    for idx, raw_ln in enumerate(lines):
        if idx in consumed_lines:
            continue
        s = raw_ln.strip()
        if not s:
            continue
        hm = re.match(r'^#{3,5}\s+(.+)$', s)
        if hm:
            htxt = hm.group(1).casefold()
            in_open_subsection = any(k in htxt for k in ('câu hỏi', 'điểm mở', 'cần làm rõ', 'đối soát', 'chưa chốt'))
            continue
        is_bullet = bool(re.match(r'^(?:[-*+]|\d+\.)\s+', s))
        explicit_open_bullet = bool(re.search(
            r'^(?:[-*+]|\d+\.)\s+\**(?:câu\s+hỏi\s+mở|điểm\s+mở|cần\s+xác\s+nhận|chưa\s+chốt)',
            s, flags=re.I,
        ))
        has_gap_tag = bool(
            re.search(r'⚠\s*Gap|đối\s+soát|đối\s+chiếu\s+phạm\s+vi', s, flags=re.I)
            or (EPIC_LOCAL_Q_ID_RE.search(s) and PROPOSAL_MARKERS_RE.search(s) and not CLOSED_NOTE_RE.search(s))
        )
        starts_with_qid = re.match(
            r'^(?:[-*+]|\d+\.)\s+[`*_]*((?:[A-Z]{2,8}\d*-Q\d+|Q-CAP\d+-\d+|Q-CAP\d+|Q-[A-Z]{2,8}\d*(?:-\d+)?|Q-\d{2,}|BL-\d{2,}))[`*_]*\s*[—–:-]\s*(.+)$',
            s,
        )
        if starts_with_qid:
            qid, rem = starts_with_qid.group(1), starts_with_qid.group(2)
            if CLOSED_NOTE_RE.search(rem) and not is_cap_c08:
                consumed_lines.add(idx)
                seen_ids.add(qid)
                continue
            if qid not in seen_ids:
                consumed_lines.add(idx)
                questions.append(_build_question_item(qid, _clean_inline(rem)[:140], rem, owner_id, upstream_open_lookup=upstream_open_lookup))
                seen_ids.add(qid)
        elif explicit_open_bullet or (is_bullet and in_open_subsection) or has_gap_tag:
            if re.match(r'^[-*+]\s*Approval\s*:', s, flags=re.I):
                continue
            if CLOSED_NOTE_RE.search(s) and not PROPOSAL_MARKERS_RE.search(s):
                consumed_lines.add(idx)
                continue
            consumed_lines.add(idx)
            clean_b = re.sub(r'^(?:[-*+]|\d+\.)\s+', '', s)
            q_tokens = [
                tok for tok in OPEN_Q_ID_RE.findall(clean_b)
                if not re.search(r'sau\s+khi\s+[^)]*' + re.escape(tok) + r'[^)]*đã\s+đóng', clean_b, flags=re.I)
            ]
            qid = next((t for t in q_tokens if t not in seen_ids), None) or f"OPEN-L{idx + 1}"
            parts = clean_b.split(':', 1)
            title_part = _clean_inline(parts[0]) if len(parts) > 1 else _clean_inline(clean_b)[:130]
            body_part = parts[1].strip() if len(parts) > 1 else clean_b
            questions.append(_build_question_item(qid, title_part, clean_b if len(parts) == 1 else f"{parts[0]}: {body_part}", owner_id, upstream_open_lookup=upstream_open_lookup))
            seen_ids.add(qid)

    # Pass 4: Fail-Safe Coverage Verifier
    all_extracted_text = '\n'.join(q['id'] + ' ' + q['raw_text'] + ' ' + ' '.join(q['linked_upstream']) for q in questions)
    unparsed_warnings = []
    in_history_table = False
    for idx, raw_ln in enumerate(lines):
        if idx in consumed_lines:
            continue
        s = raw_ln.strip()
        if not s:
            in_history_table = False
            continue
        if s.startswith('|') and re.search(r'\|\s*(?:Phiên\s+bản|Revision|Version)\s*\|', s, flags=re.I):
            in_history_table = True
            continue
        if in_history_table and s.startswith('|'):
            continue
        if s.startswith('#'):
            in_history_table = bool(re.search(r'lịch\s+sử|changelog|nhật\s+ký\s+thay\s+đổi', s, flags=re.I))
            continue
        for tok in EPIC_LOCAL_Q_ID_RE.findall(s):
            if tok in seen_ids or tok in all_extracted_text:
                continue
            if re.search(r'đã\s+đóng|đã\s+chốt|bãi\s+bỏ|bỏ\s+khái\s+niệm|đồng\s+bộ\s+quyết\s+định', s, flags=re.I):
                continue
            unparsed_warnings.append(f"L{idx + 1}: Phát hiện mã câu hỏi `{tok}` chưa được trích xuất cấu trúc — `{_clean_inline(s)[:150]}`")

    if not questions and not unparsed_warnings and not is_cap_c08:
        for idx, raw_ln in enumerate(lines):
            if idx in consumed_lines:
                continue
            s = raw_ln.strip()
            if (
                ('?' in s or re.search(r'\b(?:chưa\s+chốt|câu\s+hỏi|cần\s+xác\s+nhận|phương\s+án\s+A)\b', s, flags=re.I))
                and not s.startswith('#')
                and not re.search(r'^\s*[-*+]?\s*(?:không\s+(?:còn|có)|đã\s+chốt\s+(?:hết|toàn\s+bộ)|0\s+(?:câu\s+hỏi|điểm\s+mở))\b', s, flags=re.I)
            ):
                unparsed_warnings.append(f"L{idx + 1}: Nghi vấn còn nội dung mở trong E16 chưa phân tách — `{_clean_inline(s)[:180]}`")

    cov_complete = len(unparsed_warnings) == 0
    return {
        'questions': questions,
        'evidence_copy_gaps_count': evidence_copy_gaps,
        'unparsed_warnings': unparsed_warnings,
        'coverage_status': 'COMPLETE' if cov_complete else 'PARTIAL',
        'coverage_100_pct': cov_complete,
    }


def _build_question_item(
    qid: str,
    title: str,
    raw_block: str,
    owner_id: str,
    *,
    fallback_col_authority: str = '',
    upstream_open_lookup: dict[str, dict] | None = None,
) -> dict:
    options: list[str] = []
    recommendation = ''
    authority = ''
    context_note = ''

    for ln in raw_block.splitlines():
        s = ln.strip().lstrip('-*+ ').strip()
        if not s:
            continue
        if re.match(r'^\**(?:Phương\s+án|Option)\s+[A-E]\b', s, flags=re.I):
            opt_clean = _clean_inline(s)
            options.append(opt_clean)
            if re.search(r'khuyến\s+nghị|đề\s+xuất|recommended', s, flags=re.I) and not recommendation:
                m_opt = re.match(r'^\**((?:Phương\s+án|Option)\s+[A-E])\b', opt_clean, flags=re.I)
                if m_opt:
                    recommendation = m_opt.group(1)
        elif re.match(r'^\**(?:Đề\s+xuất|Khuyến\s+nghị)\s*:', s, flags=re.I):
            recommendation = _clean_inline(re.sub(r'^\**(?:Đề\s+xuất|Khuyến\s+nghị)\**\s*:\s*', '', s, flags=re.I))
        elif re.match(r'^\**(?:Authority|Thẩm\s+quyền[^:]*|Bên\s+cần\s+xác\s+nhận|Bên\s+quyết\s+định|Người\s+chốt)\**\s*:', s, flags=re.I):
            authority = _clean_inline(re.sub(r'^\**(?:Authority|Thẩm\s+quyền[^:]*|Bên\s+cần\s+xác\s+nhận|Bên\s+quyết\s+định|Người\s+chốt)\**\s*:\s*', '', s, flags=re.I))
        elif re.match(r'^\**(?:Bối\s+cảnh[^:]*)\**\s*:', s, flags=re.I):
            context_note = _clean_inline(re.sub(r'^\**(?:Bối\s+cảnh[^:]*)\**\s*:\s*', '', s, flags=re.I))

    if not authority:
        m_auth = re.search(r'\*\*(?:Bên\s+cần\s+xác\s+nhận|Thẩm\s+quyền[^*]*|Authority|Bên\s+quyết\s+định|Người\s+chốt):\*\*\s*([^.\n|]+)', raw_block, flags=re.I)
        if m_auth:
            authority = _clean_inline(m_auth.group(1))
    if not authority and fallback_col_authority:
        authority = fallback_col_authority

    if not context_note:
        plain_lines = [
            _clean_inline(ln)
            for ln in raw_block.splitlines()
            if ln.strip() and not re.match(r'^\**(?:Phương\s+án|Option|Các\s+phương\s+án|Đề\s+xuất|Authority|Thẩm\s+quyền|Người\s+chốt)', ln.strip().lstrip('-*+ '), flags=re.I)
        ]
        if plain_lines:
            context_note = plain_lines[0]

    linked_up = sorted({u for u in UPSTREAM_Q_ID_RE.findall(title + ' ' + raw_block) if u != qid})
    blocked = sorted(set(re.findall(r'\b(?:AC-[A-Z]+-\d+|BR-[A-Z]+-\d+|STP\d{2}|E\d{2}|DT\d{2})\b', raw_block)))

    quality_flags = evaluate_question_quality(
        qid, title, raw_block, options, authority, linked_up,
        upstream_open_lookup=upstream_open_lookup,
    )
    return {
        'id': qid,
        'owner': owner_id,
        'title': re.sub(r'\s+', ' ', title.replace('**', '')).strip(' :'),
        'context': context_note.replace('**', '').strip(' :'),
        'options': [o.replace('**', '').strip() for o in options],
        'recommendation': recommendation.replace('**', '').strip(' :'),
        'authority': authority.replace('**', '').strip(' :.'),
        'linked_upstream': linked_up,
        'blocked_scope': blocked,
        'quality_flags': quality_flags,
        'raw_text': raw_block,
    }


def evaluate_question_quality(
    qid: str,
    title: str,
    raw_block: str,
    options: list[str],
    authority: str,
    linked_up: list[str],
    *,
    upstream_open_lookup: dict[str, dict] | None = None,
) -> list[dict]:
    """Domain-agnostic structural & authority candidate evaluator (Zero business/Pilot keywords!)."""
    flags: list[dict] = []
    combined = f"{title}\n{raw_block}"
    low = combined.casefold()

    # 1. Structural Multi-Decision / Coupled-Option Candidate Detection (P1-01: candidate signal only)
    coupled_in_options = sum(1 for opt in options if re.search(r'\bđồng\s+thời\b', opt, flags=re.I)) >= 1
    explicit_simul_context = bool(re.search(r'\b(?:chốt\s+đồng\s+thời|gộp\s+chung|quyết\s+định\s+kép)\b', low))
    authority_parts = [p.strip() for p in re.split(r'[,/&+·]|\bvà\b', authority) if p.strip()] if authority else []

    upstream_owners = set()
    if upstream_open_lookup:
        for uq in linked_up:
            uinfo = upstream_open_lookup.get(uq)
            if uinfo and uinfo.get('authority'):
                upstream_owners.add(uinfo['authority'].casefold())

    if len(linked_up) >= 2 and (coupled_in_options or explicit_simul_context or len(upstream_owners) >= 2):
        flags.append({
            'code': 'MULTI_AXIS_BUNDLED',
            'classification': 'CANDIDATE',
            'origin': 'STRUCTURAL_CANDIDATE',
            'message': (
                f"Ứng viên câu hỏi gộp nhiều quyết định cấp trên (`{', '.join(linked_up)}`) "
                + (f"với thẩm quyền nguồn khác nhau (`{len(upstream_owners)}` nhóm) " if len(upstream_owners) >= 2 else '')
                + "trong cùng một lựa chọn — AI/Engineer cần rà soát tách thành từng câu hỏi độc lập nếu có thể chốt riêng."
            ),
        })
    elif coupled_in_options and (explicit_simul_context or len(authority_parts) >= 2):
        flags.append({
            'code': 'MULTI_AXIS_BUNDLED',
            'classification': 'CANDIDATE',
            'origin': 'STRUCTURAL_CANDIDATE',
            'message': (
                "Ứng viên câu hỏi ghép nhiều mệnh đề bằng 'đồng thời' trong phương án lựa chọn "
                + (f"với nhiều bên phê duyệt (`{authority}`) " if len(authority_parts) >= 2 else '')
                + "— cần kiểm tra xem đây là hai quyết định độc lập hay một gói ràng buộc."
            ),
        })
    elif len(linked_up) >= 2:
        flags.append({
            'code': 'MULTI_UPSTREAM_Q_LINKED',
            'classification': 'CANDIDATE',
            'origin': 'STRUCTURAL_CANDIDATE',
            'message': f"Tham chiếu đồng thời `{', '.join(linked_up)}` — rà soát xem các điểm mở này có chặn chéo nhau không.",
        })

    # 2. Universal Authority & Option Completeness Check across ALL open questions (P1-02 / T13)
    if not authority or not authority.strip():
        flags.append({
            'code': 'MISSING_DECISION_OWNER',
            'classification': 'STRUCTURAL',
            'origin': 'STRUCTURAL_VERIFIED',
            'message': 'Chưa xác định người chốt (thiếu trường Authority / Thẩm quyền quyết định).',
        })
    if len(options) < 2 and '?' not in combined and not qid.startswith(('Q-CAP', 'BL-')):
        flags.append({
            'code': 'MISSING_CONCRETE_OPTIONS',
            'classification': 'STRUCTURAL',
            'origin': 'STRUCTURAL_VERIFIED',
            'message': 'Chưa trình bày tối thiểu 2 phương án lựa chọn cụ thể để người có thẩm quyền ra quyết định.',
        })

    return flags


def _parse_epic_rules(e05_text: str) -> list[dict]:
    """Extract Epic E05 BR-* rules across headings, tables, or bullets."""
    rules = []
    h_re = re.compile(r'^(#{3,4})\s+\**`?(BR-[A-Z]+-\d+)`?\**\s*[—–:-]?\s*(.*?)\s*$', re.M)
    matches = list(h_re.finditer(e05_text))
    if matches:
        for idx, m in enumerate(matches):
            bid = m.group(2).strip()
            btitle = m.group(3).strip('* ')
            start = m.end()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(e05_text)
            bbody = re.split(r'^#{3,4}\s+(?!`?BR-[A-Z]+-)', e05_text[start:end], flags=re.M)[0].strip()
            st_m = re.search(r'\*\*Rule\s*\(([^)]+)\):\*\*', bbody)
            explicit_status = st_m.group(1).strip() if st_m else ''
            has_open_or_prop = bool(PROPOSAL_MARKERS_RE.search(btitle + ' ' + bbody) or OPEN_Q_ID_RE.search(btitle + ' ' + bbody))
            status = explicit_status or ('Đề xuất / Có điểm mở' if has_open_or_prop else 'Đã chốt')
            rules.append({'id': bid, 'title': btitle, 'status': status, 'body': bbody})
    else:
        for ln in e05_text.splitlines():
            s = ln.strip()
            if s.startswith('|'):
                cells = _split_table_cells(s)
                if len(cells) >= 2:
                    m = re.match(r'^`?\**(BR-[A-Z]+-\d+)\**`?$', cells[0])
                    if m:
                        bid = m.group(1)
                        bbody = ' | '.join(cells[1:])
                        raw_st = _clean_inline(cells[2]) if len(cells) >= 3 else ''
                        if len(raw_st) > 70 or not raw_st:
                            status = 'Đề xuất / Có điểm mở' if PROPOSAL_MARKERS_RE.search(bbody) else 'Đã chốt'
                        else:
                            status = raw_st
                        rules.append({'id': bid, 'title': '', 'status': status, 'body': _clean_inline(bbody)})
            else:
                bm = re.match(r'^(?:[-*+]|\d+\.)\s+\**`?(BR-[A-Z]+-\d+)`?\**\s*[—–:-]?\s*(.+)$', s)
                if bm:
                    bbody = bm.group(2)
                    rules.append({
                        'id': bm.group(1),
                        'title': '',
                        'status': 'Đề xuất / Có điểm mở' if PROPOSAL_MARKERS_RE.search(bbody) else 'Đã chốt',
                        'body': _clean_inline(bbody),
                    })
    return rules


def _parse_structured_acs(e14_text: str, full_body: str) -> dict:
    """Parse structured AC items honestly (`T14`: never default unparseable ACs to Ready/Unblocked!)."""
    all_mentioned_acs = sorted(set(re.findall(r'\bAC-[A-Z]+-\d{2,}\b', e14_text or full_body)))
    if not e14_text or not e14_text.strip():
        return {
            'status': 'UNKNOWN' if all_mentioned_acs else 'MISSING_E14',
            'items': [],
            'total_acs': len(all_mentioned_acs) if all_mentioned_acs else 0,
            'unblocked_acs': None,
        }

    items: list[dict] = []
    seen: set[str] = set()

    # 1. Heading format: ### AC-CRM-xxx ...
    ac_blocks = re.split(r'(?=^#{3,5}\s+\**`?AC-[A-Z]+-\d+)', e14_text, flags=re.M)
    for ab in ac_blocks:
        lines = ab.strip().splitlines()
        if not lines:
            continue
        m = re.match(r'^#{3,5}\s+\**`?(AC-[A-Z]+-\d+)`?\**\s*[—–:.-]?\s*(.*?)\s*$', lines[0])
        if m:
            aid = m.group(1)
            if aid not in seen:
                seen.add(aid)
                items.append({
                    'id': aid,
                    'title': _clean_inline(m.group(2)) or aid,
                    'raw': ab,
                    'blocked_by_open_q': bool(OPEN_Q_ID_RE.search(ab) or PROPOSAL_MARKERS_RE.search(ab)),
                })

    # 2. Markdown table or bullet format
    for ln in e14_text.splitlines():
        s = ln.strip()
        if s.startswith('|'):
            cells = _split_table_cells(s)
            if len(cells) >= 2:
                m = re.match(r'^`?\**(AC-[A-Z]+-\d+)\**`?$', cells[0])
                if m and m.group(1) not in seen:
                    aid = m.group(1)
                    seen.add(aid)
                    items.append({
                        'id': aid,
                        'title': _clean_inline(cells[1])[:140] or aid,
                        'raw': s,
                        'blocked_by_open_q': bool(OPEN_Q_ID_RE.search(s) or PROPOSAL_MARKERS_RE.search(s)),
                    })
        else:
            bm = re.match(r'^(?:[-*+]|\d+\.)\s+\**`?(AC-[A-Z]+-\d+)`?\**\s*[—–:.-]?\s*(.+)$', s)
            if bm and bm.group(1) not in seen:
                aid = bm.group(1)
                seen.add(aid)
                items.append({
                    'id': aid,
                    'title': _clean_inline(bm.group(2))[:140] or aid,
                    'raw': s,
                    'blocked_by_open_q': bool(OPEN_Q_ID_RE.search(s) or PROPOSAL_MARKERS_RE.search(s)),
                })

    body_lines_non_hdr = [ln.strip() for ln in e14_text.splitlines() if ln.strip() and not ln.strip().startswith(('#', '<!--'))]
    if not items and (body_lines_non_hdr or all_mentioned_acs):
        # E14 has prose/unparseable content or AC IDs could not be isolated -> UNKNOWN (never claim ready!)
        return {
            'status': 'UNKNOWN',
            'items': [],
            'total_acs': len(all_mentioned_acs),
            'unblocked_acs': None,
        }
    if all_mentioned_acs and len(items) < len(set(re.findall(r'\bAC-[A-Z]+-\d{2,}\b', e14_text))):
        return {
            'status': 'PARTIAL',
            'items': items,
            'total_acs': len(set(re.findall(r'\bAC-[A-Z]+-\d{2,}\b', e14_text))),
            'unblocked_acs': None,
        }

    return {
        'status': 'COMPLETE',
        'items': items,
        'total_acs': len(items),
        'unblocked_acs': sum(1 for it in items if not it['blocked_by_open_q']),
    }


def _normalize_term(term: str, aliases: dict[str, str]) -> str:
    t = re.sub(r'\s+', ' ', term.strip()).casefold()
    return aliases.get(t, t)


def _expand_feature_aliases(feats: dict, aliases: dict[str, str]) -> tuple[set[str], set[str]]:
    exp_terms = set()
    exp_tokens = set(feats.get('tokens') or ())
    for et in feats.get('explicit_terms') or ():
        norm = _normalize_term(et, aliases)
        exp_terms.add(et)
        exp_terms.add(norm)
        for w in re.findall(r'[0-9a-zA-ZÀ-ỹ_]{2,}', norm):
            exp_tokens.add(w)
    for tok in list(exp_tokens):
        if tok in aliases:
            full = aliases[tok]
            exp_terms.add(full)
            for w in re.findall(r'[0-9a-zA-ZÀ-ỹ_]{2,}', full):
                exp_tokens.add(w)
    return exp_terms, exp_tokens


def _positive_clause_features(own_mod, clause_text: str, aliases: dict[str, str]) -> tuple[dict, set[str], set[str]]:
    """Extract features while stripping concepts that only appear inside negated guards (`khi chưa ở X`, `trừ X`)."""
    raw_feats = own_mod.extract_concepts_and_actions(clause_text)
    stripped_clause = NEGATED_CONDITION_SPAN_RE.sub(' ', clause_text)
    pos_feats = own_mod.extract_concepts_and_actions(stripped_clause)
    pos_terms, pos_tokens = _expand_feature_aliases(pos_feats, aliases)
    return raw_feats, pos_terms, pos_tokens


def _collect_epic_upstream_scope(repo: Path, index: dict, doc_info: dict, parent_id: str | None) -> dict:
    """Identify upstream paths & artifact IDs in the Epic's declared/linked dependency closure."""
    meta = doc_info['meta']
    body = doc_info['body']
    doc_path = doc_info['path']

    allowed_rels: set[str] = set()
    allowed_aids: set[str] = set()

    if parent_id:
        allowed_aids.add(parent_id)
        if parent_id in index['by_id']:
            allowed_rels.add(index['by_id'][parent_id])

    for tl in (meta.get('trace_links') or []):
        if not isinstance(tl, dict):
            continue
        tid = tl.get('id')
        if isinstance(tid, str) and tid:
            allowed_aids.add(tid)
            if tid in index['by_id']:
                allowed_rels.add(index['by_id'][tid])
        tpath = tl.get('path')
        if isinstance(tpath, str) and tpath.strip():
            ps = urlsplit(tpath.strip())
            if not ps.scheme and ps.path:
                dest = (doc_path.parent / unquote(ps.path)).resolve()
                if dest.is_file() and dest.is_relative_to(repo):
                    allowed_rels.add(dest.relative_to(repo).as_posix())

    # Follow Markdown links in Epic body and Parent CAP body (e.g. Domain files, records)
    scan_sources = [(doc_path, body)]
    if parent_id and parent_id in index['by_id']:
        p_info = index['docs'].get(index['by_id'][parent_id])
        if p_info:
            scan_sources.append((p_info['path'], p_info['body']))

    for src_p, src_body in list(scan_sources):
        for _, href in LINK_RE.findall(src_body):
            ps = urlsplit(href.strip())
            if ps.scheme or not ps.path:
                continue
            dest = (src_p.parent / unquote(ps.path)).resolve()
            if dest.is_file() and dest.is_relative_to(repo):
                drel = dest.relative_to(repo).as_posix()
                dinfo = index['docs'].get(drel)
                if dinfo and not dinfo.get('is_prototype') and dinfo.get('kind') != 'Epic':
                    allowed_rels.add(drel)
                    if dinfo['meta'].get('artifact_id'):
                        allowed_aids.add(dinfo['meta']['artifact_id'])

    # Follow 1-hop links from linked Domain files to shared Domain concepts
    for drel in list(allowed_rels):
        dinfo = index['docs'].get(drel)
        if not dinfo or not dinfo.get('is_domain'):
            continue
        for _, href in LINK_RE.findall(dinfo['body']):
            ps = urlsplit(href.strip())
            if ps.scheme or not ps.path:
                continue
            dest = (dinfo['path'].parent / unquote(ps.path)).resolve()
            if dest.is_file() and dest.is_relative_to(repo):
                srel = dest.relative_to(repo).as_posix()
                sinfo = index['docs'].get(srel)
                if sinfo and sinfo.get('is_domain'):
                    allowed_rels.add(srel)

    # Any global DEC/CST/ASM/CAP explicitly cited by ID in Epic body
    for gid in re.findall(r'\b(?:DEC|CST|ASM|CAP)-[A-Z]+-\d{2,}\b', body):
        allowed_aids.add(gid)
        if gid in index['by_id']:
            allowed_rels.add(index['by_id'][gid])

    return {'rels': allowed_rels, 'aids': allowed_aids}


def _decision_closes(index, decision_ids, question, art_id, parent_id):
    """A topic match never grants authority. Require an explicit, scoped resolution."""
    authority = question.get('authority', '').strip().casefold()
    if not authority:
        return False
    ids = set(question.get('linked_upstream') or [question['id']])
    for did in decision_ids:
        rec = index['global_defs'].get(did)
        if not rec or rec['kind'] != 'Decision':
            continue
        record = index['docs'][rec['path']]['meta'].get('record') or {}
        if str(record.get('authority', '')).strip().casefold() != authority:
            continue
        if record.get('scope') not in ('Project', art_id, parent_id) or not record.get('scope'):
            continue
        statement = str(record.get('statement') or '')
        if PROPOSAL_MARKERS_RE.search(statement) or record.get('decision_state', 'Approved') != 'Approved':
            continue
        # Bind approval to the actual identifier, not a separate clause about another question.
        approved = re.findall(
            r'(?:^|[.;\n])\s*(?:đã chốt|đã phê duyệt|đã đóng|approved|resolved)\s+`?([\w-]+)\b',
            statement, re.I,
        )
        if ids.issubset(approved):
            return True
    return False


def detect_findings_from_sources(
    api,
    repo: Path,
    ws: dict,
    index: dict,
    doc_info: dict,
    extracted_e16: dict,
    epic_rules: list[dict],
    before_path: Path | None = None,
) -> tuple[list[dict], list[dict]]:
    """Zero-hardcode structural & source-driven comparator against actual project sources (`Domain`/`CAP`/`DEC`/`CST`)."""
    own_mod = api['support']('ownership')
    sections_mod = api['support']('sections')
    sync_mod = api['support']('sync_meta')
    validator = api['load_validator']()

    findings: list[dict] = []
    unverified_refs: list[dict] = []

    parsed = doc_info['parsed']
    meta = doc_info['meta']
    body = doc_info['body']
    art_id = meta.get('artifact_id') or doc_info['path'].stem
    aliases = index.get('term_aliases') or {}

    parent_ids = [
        t['id'] for t in (meta.get('trace_links') or [])
        if isinstance(t, dict) and t.get('relation') == 'parent' and isinstance(t.get('id'), str)
    ]
    parent_id = parent_ids[0] if parent_ids else None
    scope = _collect_epic_upstream_scope(repo, index, doc_info, parent_id)

    scoped_clauses = [
        c for c in index['upstream_clauses']
        if c['path'] in scope['rels'] or (c.get('artifact_id') and c['artifact_id'] in scope['aids'])
    ]
    scoped_open_items = [
        oi for oi in index['upstream_open_items']
        if oi['path'] in scope['rels'] or (oi.get('owner_id') and oi['owner_id'] in scope['aids'])
    ]

    # Precompute title terms of upstream owners (CTL/DEC/CST) for precise topical matching
    owner_title_terms: dict[str, set[str]] = {}
    for skey, srec in index['scoped_defs'].items():
        tf = own_mod.extract_concepts_and_actions(srec['title'])
        owner_title_terms[skey], _ = _expand_feature_aliases(tf, aliases)
    for gkey, grec in index['global_defs'].items():
        tf = own_mod.extract_concepts_and_actions(grec['title'])
        owner_title_terms[gkey], _ = _expand_feature_aliases(tf, aliases)

    normative_line_pairs = sections_mod.resolve_non_covered_lines(parsed, {'E16'})

    # 1. Verify ALL cited Authority / Control / Decision / Constraint references (`P0-03`, `P1-03`, `T05`, `T07`)
    seen_ref_checks: set[tuple[str, str]] = set()
    if parent_id and parent_id not in index['by_id']:
        unv = {
            'status': 'UNVERIFIED',
            'reason': 'MISSING_AUTHORITY_SOURCE',
            'requested_reference': parent_id,
            'evidence': [],
            'requires_review': True,
        }
        unverified_refs.append(unv)
        findings.append({
            'severity': 'RED',
            'code': 'UNVERIFIED_AUTHORITY_SOURCE',
            'detection_origin': 'STRUCTURAL_VERIFIED',
            'verification': unv,
            'title': f"Thiếu hồ sơ nguồn sở hữu cha `{parent_id}` (`UNVERIFIED`)",
            'location': f"{art_id}:Metadata",
            'upstream_rule': f"UNVERIFIED (`MISSING_AUTHORITY_SOURCE`): Không tìm thấy tệp định nghĩa `{parent_id}` trong `spec_root`.",
            'epic_statement': f"`trace_links` khai báo parent `{parent_id}` nhưng nguồn không tồn tại.",
            'assessment': 'Công cụ không tự suy diễn nội dung quy định gốc khi thiếu tệp nguồn.',
            'impact': 'Không thể kiểm chứng tính tuân thủ các kiểm soát kế thừa từ Capability cha.',
            'recommendation': f"Khôi phục hoặc liên kết đúng đường dẫn của `{parent_id}` trước khi duyệt.",
        })

    for ln_no, raw_ln in normative_line_pairs:
        s = raw_ln.strip()
        if not s or s.startswith(('<!--', '```')):
            continue
        # Global authority citations (DEC/CST/ASM/CAP)
        for gid in re.findall(r'\b(?:DEC|CST|ASM|CAP)-[A-Z]+-\d{2,}\b', s):
            if gid == art_id or (gid, 'global') in seen_ref_checks:
                continue
            seen_ref_checks.add((gid, 'global'))
            res = own_mod.resolve_reference(index, gid, default_owner=parent_id, line_text=s, doc_path=doc_info['path'], repo=repo)
            if res['status'] != 'RESOLVED':
                unverified_refs.append(res)
                findings.append({
                    'severity': 'RED',
                    'code': 'UNVERIFIED_AUTHORITY_SOURCE',
                    'detection_origin': 'STRUCTURAL_VERIFIED',
                    'verification': res,
                    'title': f"Tham chiếu nguồn `{gid}` không tồn tại hoặc chưa xác minh (`UNVERIFIED`)",
                    'location': f"{art_id}:L{ln_no}",
                    'upstream_rule': f"UNVERIFIED (`{res['reason']}`): Không tìm thấy nguồn định nghĩa chính thức cho `{gid}`.",
                    'epic_statement': _clean_inline(s),
                    'assessment': 'Epic viện dẫn mã quy định/quyết định nhưng hồ sơ nguồn không có trong kho đặc tả (Zero Fabrication: không tự sinh câu chữ thay thế).',
                    'impact': 'Mất căn cứ pháp lý/kiến trúc cho quy tắc đang viết.',
                    'recommendation': f"Kiểm tra lại mã `{gid}`, bổ sung hồ sơ nguồn còn thiếu hoặc gỡ bỏ tham chiếu sai.",
                })

        # Scoped CTL / ACC citations (Owner::LocalID strict resolution, T07)
        for lid in re.findall(r'\b(?:CTL|ACC)\d+\b', s):
            if (lid, str(ln_no)) in seen_ref_checks:
                continue
            seen_ref_checks.add((lid, str(ln_no)))
            res = own_mod.resolve_reference(index, lid, default_owner=parent_id, line_text=s, doc_path=doc_info['path'], repo=repo)
            if res['status'] in {'AMBIGUOUS', 'UNQUALIFIED_CROSS_OWNER'}:
                unverified_refs.append(res)
                cands_str = ', '.join(f"`{c}`" for c in (res.get('candidate_owners') or []))
                findings.append({
                    'severity': 'RED',
                    'code': 'AMBIGUOUS_SCOPED_REFERENCE',
                    'detection_origin': 'STRUCTURAL_VERIFIED',
                    'verification': res,
                    'title': f"Tham chiếu cục bộ `{lid}` mơ hồ hoặc khác Capability sở hữu (`{res['status']}`)",
                    'location': f"{art_id}:L{ln_no}",
                    'upstream_rule': f"Không tìm thấy `{parent_id}::{lid}`" + (f"; các chủ sở hữu ứng viên trong kho: {cands_str}." if cands_str else '.'),
                    'epic_statement': _clean_inline(s),
                    'assessment': 'Mã CTL/ACC có phạm vi cục bộ theo từng Capability; công cụ không tự fallback sang Capability khác khi chưa chỉ định rõ owner.',
                    'impact': 'Nguy cơ áp dụng nhầm kiểm soát của phân hệ khác.',
                    'recommendation': f"Ghi rõ mã Capability sở hữu (ví dụ `CAP-... {lid}`) kèm liên kết Markdown tới tệp nguồn.",
                })
            elif res['status'] == 'UNVERIFIED':
                unverified_refs.append(res)
                findings.append({
                    'severity': 'RED',
                    'code': 'UNVERIFIED_AUTHORITY_SOURCE',
                    'detection_origin': 'STRUCTURAL_VERIFIED',
                    'verification': res,
                    'title': f"Không tìm thấy định nghĩa `{res['requested_reference']}` tại nguồn sở hữu (`UNVERIFIED`)",
                    'location': f"{art_id}:L{ln_no}",
                    'upstream_rule': f"UNVERIFIED (`MISSING_AUTHORITY_SOURCE`): `{res['requested_reference']}` chưa được định nghĩa.",
                    'epic_statement': _clean_inline(s),
                    'assessment': 'Tham chiếu tới kiểm soát không tồn tại trong Capability sở hữu.',
                    'impact': 'Thiếu căn cứ kiểm soát kế thừa.',
                    'recommendation': f"Đối chiếu lại mã kiểm soát tại `{parent_id or 'Capability cha'}`.",
                })

    # 2. Source-Driven Polarity & Cardinality Contradiction Check against ACTUAL upstream clauses (`P0-01`, `P0-02`, `T01..T04`, `T16`)
    kind_to_code = {
        'Capability': 'PARENT_RULE_CONTRADICTION',
        'CapabilityControl': 'PARENT_RULE_CONTRADICTION',
        'Constraint': 'CONSTRAINT_VIOLATION',
        'Decision': 'DECISION_CONTRADICTION',
        'Assumption': 'ASSUMPTION_CONTRADICTION',
        'Domain': 'DOMAIN_INVARIANT_CONTRADICTION',
    }


    for ln_no, raw_ln in normative_line_pairs:
        s = raw_ln.strip()
        if not s or s.startswith(('#', '<!--', '```', '|---')):
            continue
        for sent in re.split(r'(?<=[.!?])\s+|\s+;\s+', s):
            sent_clean = _clean_inline(sent)
            if len(sent_clean) < 12:
                continue
            ep_feat, pos_ep_terms, pos_ep_tokens = _positive_clause_features(own_mod, sent, aliases)

            # 2A. Quantitative Cardinality Opposition (only fires when upstream source explicitly defines single-cardinality!)
            if ep_feat['card_many'] and scoped_clauses:
                m_a = _normalize_term(ep_feat['card_many'][0], aliases)
                m_b = _normalize_term(ep_feat['card_many'][1], aliases)
                for up in scoped_clauses:
                    uc = up['features'].get('card_single')
                    if not uc:
                        continue
                    u_a = _normalize_term(uc[0], aliases)
                    u_b = _normalize_term(uc[1], aliases)
                    a_match = (m_a == u_a or m_a in u_a or u_a in m_a)
                    b_match = (m_b == u_b or m_b in u_b or u_b in m_b)
                    if a_match and b_match:
                        findings.append({
                            'severity': 'RED',
                            'code': 'DOMAIN_CARDINALITY_CONTRADICTION',
                            'detection_origin': 'SOURCE_HEURISTIC_CANDIDATE',
                            'title': f"Mâu thuẫn bội số quan hệ với nguồn `{up['owner_id']}`",
                            'location': f"{art_id}:L{ln_no}",
                            'upstream_rule': f"`{up['owner_id']}` (`{up['path']}:L{up['line']}`): {up['text']}",
                            'epic_statement': sent_clean,
                            'assessment': 'Bội số quan hệ một-nhiều trong mệnh đề Epic trái với ràng buộc tối đa một được khai báo tại tệp nguồn.',
                            'impact': 'Nguy cơ sai lệch khóa liên kết và điều kiện đối soát dữ liệu liên thực thể.',
                            'recommendation': f"Đối chiếu và chỉnh lại quan hệ khớp `{up['path']}:L{up['line']}` hoặc lập Decision có thẩm quyền nếu đổi mô hình.",
                        })
                        break

            # 2B. Polarity Opposition (`PROHIBIT` upstream vs `ALLOW_AUTO` in Epic)
            if ep_feat['polarity'] == 'ALLOW_AUTO' and ep_feat['actions'] and scoped_clauses:
                best_up = None
                best_score = 0
                for up in scoped_clauses:
                    uf = up['features']
                    if uf['polarity'] != 'PROHIBIT':
                        continue
                    shared_acts = ep_feat['actions'] & uf['actions']
                    if not shared_acts:
                        continue
                    up_terms, up_tokens = _expand_feature_aliases(uf, aliases)
                    shared_terms = pos_ep_terms & up_terms
                    shared_tokens = pos_ep_tokens & up_tokens
                    title_terms = owner_title_terms.get(up['owner_id'], set())
                    shared_title_terms = pos_ep_terms & title_terms

                    matched = False
                    if (shared_acts & {'REOPEN', 'DELETE', 'LOG_PLAINTEXT'}) and len(shared_tokens) >= 1:
                        matched = True
                    elif len(shared_terms) >= 2:
                        matched = True
                    elif len(shared_title_terms) >= 1 and len(shared_tokens) >= 2:
                        matched = True
                    elif len(shared_terms) >= 1 and len(shared_tokens) >= 4:
                        matched = True

                    if matched:
                        sc = len(shared_terms) * 4 + len(shared_tokens) + (3 if shared_title_terms else 0)
                        if sc > best_score:
                            best_score = sc
                            best_up = up

                if best_up is not None:
                    f_code = kind_to_code.get(best_up['kind'], 'PARENT_RULE_CONTRADICTION')
                    findings.append({
                        'severity': 'RED',
                        'code': f_code,
                        'detection_origin': 'SOURCE_HEURISTIC_CANDIDATE',
                        'title': f"Xung đột chiều quy tắc với `{best_up['owner_id']}`",
                        'location': f"{art_id}:L{ln_no}",
                        'upstream_rule': f"`{best_up['owner_id']}` (`{best_up['path']}:L{best_up['line']}`): {best_up['text']}",
                        'epic_statement': sent_clean,
                        'assessment': 'Nguồn sở hữu quy định cấm/khóa hành vi này, nhưng mệnh đề trong Epic đang cho phép hoặc tự động thực hiện mà chưa có Decision hợp lệ.',
                        'impact': 'Nguy cơ phá vỡ ràng buộc của tầng trên khi triển khai.',
                        'recommendation': f"Chỉnh lại mệnh đề tuân thủ `{best_up['owner_id']}` hoặc chuyển thành đề xuất kèm Decision được phê duyệt.",
                    })

    # 3. Source-Driven Unauthorized Closure of Active Upstream Open Items & Intra-Epic Open Items (`P0-01`, `P0-02`)
    # Also collect explicitly open clauses inside Epic E04 (lifecycle/state section) to catch E04-open vs E05-settled conflicts
    e04_txt = sections_mod.resolve_section_text(parsed, 'E04')
    intra_open_clauses: list[dict] = []
    if e04_txt:
        for e4_ln in e04_txt.splitlines():
            s4 = e4_ln.strip()
            if s4 and not s4.startswith('#') and (PROPOSAL_MARKERS_RE.search(s4) or OPEN_Q_ID_RE.search(s4)):
                intra_open_clauses.append({
                    'source': f"{art_id}:E04",
                    'text': _clean_inline(s4),
                    'features': own_mod.extract_concepts_and_actions(s4),
                })

    # Exclude generic target artifact primary noun from lone-term escalation triggers
    h1_feats = own_mod.extract_concepts_and_actions(parsed.get('h1_title') or '')
    generic_doc_terms, _ = _expand_feature_aliases(h1_feats, aliases)

    for br in epic_rules:
        raw_lines_br = [ln.strip() for ln in br['body'].splitlines() if ln.strip()] or [br['body']]
        clauses = [sub.strip() for ln_c in raw_lines_br for sub in re.split(r';\s+', ln_c) if sub.strip()]
        br_header_hedged = bool(PROPOSAL_MARKERS_RE.search(br['status'] + ' ' + br['title']) or OPEN_Q_ID_RE.search(br['title']))

        for cl in clauses:
            has_local_hedging = br_header_hedged or bool(PROPOSAL_MARKERS_RE.search(cl) or OPEN_Q_ID_RE.search(cl))
            if has_local_hedging:
                continue
            cl_feat = own_mod.extract_concepts_and_actions(cl)
            cl_terms, cl_tokens = _expand_feature_aliases(cl_feat, aliases)
            specific_cl_terms = cl_terms - generic_doc_terms
            # 3A. Compare settled BR clause against active upstream open questions/confirmations (CAP C08 + Domain `Cần xác nhận`)
            best_open = None
            best_open_score = 0
            for oi in scoped_open_items:
                of = oi['features']
                o_terms, o_tokens = _expand_feature_aliases(of, aliases)
                specific_shared_terms = (specific_cl_terms & o_terms) or (cl_terms & (o_terms - generic_doc_terms))
                shared_tokens = cl_tokens & o_tokens
                if (
                    len(specific_shared_terms) >= 2
                    or (len(specific_shared_terms) >= 1 and len(shared_tokens) >= 3)
                    or len(shared_tokens) >= 5
                ):
                    sc = len(specific_shared_terms) * 4 + len(shared_tokens)
                    if sc > best_open_score:
                        best_open_score = sc
                        best_open = oi

            if best_open is not None:
                findings.append({
                    'severity': 'RED',
                    'code': 'UNAUTHORIZED_MODALITY_ESCALATION',
                    'detection_origin': 'SOURCE_HEURISTIC_CANDIDATE',
                    'title': f"Tự chốt nội dung đang để mở tại nguồn `{best_open['owner_id']}` (`{best_open['id']}`)",
                    'location': f"{art_id}:{br['id']}",
                    'upstream_rule': f"`{best_open['owner_id']}` (`{best_open['id']}`, `{best_open['path']}`): {best_open['text'][:240]}",
                    'epic_statement': _clean_inline(cl),
                    'assessment': 'Vấn đề này đang ở trạng thái chờ xác nhận tại tầng trên, nhưng mệnh đề tại E05 được viết như quy tắc đã chốt mà không gắn nhãn `[Đề xuất]` hay mã câu hỏi mở.',
                    'impact': 'Nguy cơ triển khai cứng hành vi chưa được người có thẩm quyền phê duyệt.',
                    'recommendation': f"Gắn nhãn `[Đề xuất — chờ {best_open['id']}]` hoặc dẫn chiếu câu hỏi mở tại E16.",
                })
                continue

            # 3B. Compare settled E05 clause against Epic's own E04 open statements (`INTRA_EPIC_MODALITY_CONFLICT`)
            for ioc in intra_open_clauses:
                io_terms, io_tokens = _expand_feature_aliases(ioc['features'], aliases)
                shared_t = (specific_cl_terms & io_terms)
                shared_w = cl_tokens & io_tokens
                if (len(shared_t) >= 1 and len(shared_w) >= 3) or len(shared_w) >= 4:
                    findings.append({
                        'severity': 'RED',
                        'code': 'INTRA_EPIC_MODALITY_CONFLICT',
                        'detection_origin': 'SOURCE_HEURISTIC_CANDIDATE',
                        'title': f"Mâu thuẫn trạng thái quyết định nội tại giữa `E04` (đang để mở) và `{br['id']}` (`E05`)",
                        'location': f"{art_id}:{br['id']}",
                        'upstream_rule': f"`{ioc['source']}` đang ghi nhận điểm mở: {ioc['text'][:230]}",
                        'epic_statement': _clean_inline(cl),
                        'assessment': 'Mục E04 trong cùng Epic đang đánh dấu hành vi này chờ xác nhận, nhưng E05 lại chốt cứng không kèm nhãn đề xuất/câu hỏi mở.',
                        'impact': 'Xung đột đặc tả ngay trong cùng một tài liệu Epic.',
                        'recommendation': 'Đồng bộ trạng thái giữa E04, E05 và E16 cho tới khi có quyết định chính thức.',
                    })
                    break

    # 4. Baseline (`--before`) Question-Deletion & Modality-Drop Guard with Relevant Authority Check (`P0-04`, `T06`, `T17`)
    if before_path and before_path.is_file():
        b_raw = before_path.read_text(encoding='utf-8')
        b_body, _, _ = sync_mod.split_body_meta(b_raw)
        b_parsed = sections_mod.parse_document(validator, b_raw)
        b_e16_txt = sections_mod.resolve_section_text(b_parsed, 'E16')
        b_e05_txt = sections_mod.resolve_section_text(b_parsed, 'E05') or b_body
        b_qs = extract_open_questions(b_e16_txt, owner_id=art_id, section_present=bool(b_e16_txt))['questions']

        curr_q_ids = {q['id'] for q in extracted_e16['questions']}
        curr_decs = set(re.findall(r'\bDEC-[A-Z]+-\d{2,}\b', body))
        for bq in b_qs:
            if bq['id'] in curr_q_ids:
                continue
            linked = set(bq.get('linked_upstream') or [])
            ids = linked | {bq['id']}
            open_ids = {oi['id'] for oi in scoped_open_items}
            # A live owner always wins over a downstream claim or unrelated DEC.
            closed = {key for key in ids if key in index['closed_upstream_items']
                      and index['closed_upstream_items'][key]['path'] in scope['rels']}
            owner_closed = linked <= closed if linked else bq['id'] in closed
            if ids & open_ids or not (owner_closed or _decision_closes(index, curr_decs, bq, art_id, parent_id)):
                findings.append({
                    'severity': 'RED',
                    'code': 'DROPPED_OPEN_DECISION_WITHOUT_AUTHORITY',
                    'detection_origin': 'STRUCTURAL_VERIFIED',
                    'title': f"Xóa câu hỏi mở `{bq['id']}` so với bản trước mà chưa có căn cứ đóng hợp lệ",
                    'location': f"{art_id}:E16",
                    'upstream_rule': f"Bản trước (`{before_path.name}`) đang theo dõi `{bq['id']}`: {bq['title']}",
                    'epic_statement': f"`{bq['id']}` không còn trong E16 và chưa có xác nhận đóng đúng thẩm quyền tại nguồn sở hữu.",
                    'assessment': 'Thêm một mã DEC không tồn tại hoặc không liên quan không đủ điều kiện đóng câu hỏi mở.',
                    'impact': 'Che giấu điểm mở chưa được phê duyệt khỏi quá trình review.',
                    'recommendation': f"Khôi phục `{bq['id']}` tại E16, hoặc liên kết tới Decision/nguồn sở hữu thực sự đã chốt nội dung này.",
                })

        b_rules = {r['id']: r for r in _parse_epic_rules(b_e05_txt)}
        for br in epic_rules:
            old_r = b_rules.get(br['id'])
            if not old_r:
                continue
            old_props = set(m.group(0).casefold() for m in PROPOSAL_MARKERS_RE.finditer(old_r['title'] + ' ' + old_r['status'] + ' ' + old_r['body']))
            new_props = set(m.group(0).casefold() for m in PROPOSAL_MARKERS_RE.finditer(br['title'] + ' ' + br['status'] + ' ' + br['body']))
            if old_props and not new_props:
                findings.append({
                    'severity': 'RED',
                    'code': 'MODALITY_ESCALATION_VS_BASELINE',
                    'detection_origin': 'STRUCTURAL_VERIFIED',
                    'title': f"Làm rơi nhãn Đề xuất / Giả định tại `{br['id']}` so với bản trước",
                    'location': f"{art_id}:{br['id']}",
                    'upstream_rule': f"Bản trước gắn nhãn trạng thái: `{', '.join(sorted(old_props))}`",
                    'epic_statement': f"`{br['id']}` hiện ghi `{br['status']}` — cần kiểm tra căn cứ bỏ nhãn đề xuất.",
                    'assessment': 'Nội dung đề xuất đã được nâng thành quy tắc bắt buộc mà chưa xác minh nguồn phê duyệt.',
                    'impact': 'Người duyệt có thể hiểu nhầm đề xuất của AI là quy định đã được chốt.',
                    'recommendation': 'Giữ nhãn `[Đề xuất]` / `ASM` hoặc dẫn chiếu nguồn quyết định hợp lệ.',
                })
    # 5. Metadata Pin / Locator Drift Check
    if meta:
        drift = sync_mod.audit_drift(api, repo, ws, doc_info['path'], doc_info['raw'], doc_info['body'], meta)
        for sp in drift['stale_evidence_pins'] + drift['stale_trace_pins']:
            findings.append({
                'severity': 'RED',
                'code': 'STALE_METADATA_PIN',
                'detection_origin': 'STRUCTURAL_VERIFIED',
                'title': f"Chứng cứ hoặc liên kết ghim SHA-256 đã lệch (`{sp['path']}`)",
                'location': f"{art_id}:Metadata",
                'upstream_rule': f"Mã băm đã ghim: `{str(sp.get('pinned_sha256', ''))[:16]}…`",
                'epic_statement': f"Trạng thái tệp đích hiện tại: `{sp['reason']}`" + (f" (`{str(sp.get('actual_sha256', ''))[:16]}…`)" if sp.get('actual_sha256') else ''),
                'assessment': 'Nguồn chứng cứ hoặc hồ sơ phụ thuộc đã thay đổi sau thời điểm ghim.',
                'impact': 'Quy tắc trong Epic có nguy cơ lệch với nguồn cập nhật mới nhất.',
                'recommendation': 'Đối chiếu nội dung thay đổi của tệp nguồn trước khi cập nhật revision và pin mới.',
            })

    # 6. Unparsed E16 Fail-Safe Banner
    for uw in extracted_e16['unparsed_warnings']:
        findings.append({
            'severity': 'RED',
            'code': 'UNPARSED_OPEN_DECISIONS',
            'detection_origin': 'STRUCTURAL_VERIFIED',
            'title': 'Phát hiện nội dung điểm mở tại E16 chưa được phân tách hết',
            'location': f"{art_id}:E16",
            'upstream_rule': 'Yêu cầu bảo toàn toàn bộ câu hỏi mở từ E16 sang Review Model.',
            'epic_statement': uw,
            'assessment': 'Phát hiện mã câu hỏi hoặc dòng nghi vấn mở trong E16 chưa khớp cấu trúc bảng/tiêu đề/bullet.',
            'impact': 'Độ bao phủ E16 chỉ đạt Một phần (`PARTIAL`); nguy cơ bỏ sót quyết định nếu không kiểm tra dòng gốc.',
            'recommendation': 'Mở trực tiếp dòng tương ứng tại E16 để xem nguyên văn và chuẩn hóa cấu trúc câu hỏi.',
        })

    dedup = []
    seen_f = set()
    for f in findings:
        k = (f['code'], f['location'], f['title'])
        if k not in seen_f:
            seen_f.add(k)
            if f['detection_origin'] == 'SOURCE_HEURISTIC_CANDIDATE':
                raw = json.dumps(f, sort_keys=True, ensure_ascii=False).encode()
                f['candidate_id'] = hashlib.sha256(raw).hexdigest()
            dedup.append(f)
    return dedup, unverified_refs


def _canonical_excerpt(claim, text):
    """Return the actual source line or sentence. Never score word overlap."""
    def normalize(value):
        return ' '.join(value.replace('`', '').split())
    if not isinstance(claim, str) or not normalize(claim):
        return None
    wanted = normalize(claim)
    for line in text.splitlines():
        line = line.strip()
        for excerpt in (line, *re.split(r'(?<=[.!?])\s+', line)):
            if normalize(excerpt) == wanted:
                return line
    return None


def _compute_packet_fingerprints(repo: Path, index: dict, doc_info: dict, parent_id: str | None, candidates, before_path) -> tuple[str, str]:
    art_id = doc_info['meta'].get('artifact_id') or doc_info['path'].stem
    rev = str(doc_info['meta'].get('revision') or 'draft')
    target_sha = hashlib.sha256(doc_info['raw'].encode('utf-8')).hexdigest()
    scope = _collect_epic_upstream_scope(repo, index, doc_info, parent_id)
    up_hashes = []
    for srel in sorted(scope['rels']):
        sinfo = index['docs'].get(srel)
        if sinfo:
            up_hashes.append((srel, hashlib.sha256(sinfo['raw'].encode('utf-8')).hexdigest()))
    pkt_blob = json.dumps({'artifact_id': art_id, 'revision': rev, 'target_sha256': target_sha, 'upstream': up_hashes,
                           'schema': '4.6.1', 'candidates': candidates,
                           'baseline': hashlib.sha256(before_path.read_bytes()).hexdigest() if before_path else None}, sort_keys=True)
    return target_sha, hashlib.sha256(pkt_blob.encode('utf-8')).hexdigest()


def _resolve_ai_upstream_evidence(own_mod, repo: Path, index: dict, doc_info: dict, parent_id: str | None, af: dict) -> dict:
    """Use one scoped owner, or a unique path in the packet for unnumbered sources."""
    scope = _collect_epic_upstream_scope(repo, index, doc_info, parent_id)['rels']
    ref = (af.get('upstream_reference_id') or '').strip()
    path = (af.get('upstream_path') or '').strip()
    failure = {'status': 'UNVERIFIED', 'reason': 'MISSING_OR_AMBIGUOUS_SOURCE', 'requested': ref or path}
    if ref:
        result = own_mod.resolve_reference(index, ref, default_owner=parent_id)
        if result['status'] == 'RESOLVED':
            rec = result['record']
            ref = result['scoped_id']
        else:
            matches = [item for item in index['upstream_open_items']
                       if item['id'] == ref and item['path'] in scope]
            if len(matches) != 1 or (path and path != matches[0]['path']):
                return failure
            item = matches[0]
            rec = {'path': item['path'], 'statement': item['text'], 'start_line': item.get('line', 1)}
            return {'status': 'RESOLVED', 'scoped_id': ref, 'record': rec, 'corpus': item['text']}
        if path and path != rec['path']:
            return failure
    else:
        if not path or not (af.get('upstream_rule') or af.get('upstream_quote')):
            return failure
        rec = {'path': path, 'start_line': 1}
        ref = path
    doc = index['docs'].get(rec['path'])
    if not doc or doc['is_prototype'] or rec['path'] not in scope or rec['path'] == doc_info['rel']:
        return failure
    lines = doc['body'].splitlines()
    corpus = '\n'.join(lines[rec['start_line']-1:rec.get('end_line')])
    return {'status': 'RESOLVED', 'scoped_id': ref, 'record': rec, 'corpus': corpus}


def _apply_ai_review_overlay(
    own_mod,
    repo: Path,
    index: dict,
    doc_info: dict,
    parent_id: str | None,
    base_findings: list[dict],
    q_items: list[dict],
    ai_review_path: Path | None,
    before_path: Path | None,
) -> tuple[list[dict], str, dict | None]:
    """Strictly validate `--ai-review` target binding, packet hash/revision, and verbatim quote/statement grounding."""
    if ai_review_path is None:
        return base_findings, 'NOT_EXECUTED', None
    if not ai_review_path.is_file():
        raise FileNotFoundError(f"AI review JSON file not found: {ai_review_path}")

    art_id = doc_info['meta'].get('artifact_id') or doc_info['path'].stem
    rev = str(doc_info['meta'].get('revision') or 'draft')
    target_sha, expected_packet_sha = _compute_packet_fingerprints(repo, index, doc_info, parent_id, base_findings, before_path)

    try:
        payload = json.loads(ai_review_path.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        err_f = {
            'severity': 'RED',
            'code': 'INVALID_AI_REVIEW_PAYLOAD',
            'detection_origin': 'STRUCTURAL_VERIFIED',
            'title': 'Tệp `--ai-review` không phải JSON hợp lệ',
            'location': art_id,
            'upstream_rule': 'Yêu cầu gói AI Review JSON hợp lệ gắn đúng hồ sơ.',
            'epic_statement': str(exc),
            'assessment': 'Không thể phân tích cú pháp tệp AI Review.',
            'impact': 'Trạng thái Semantic Review giữ ở mức chưa xác nhận (`PENDING`).',
            'recommendation': 'Sinh lại gói review từ `--emit-review-packet`.',
        }
        return [*base_findings, err_f], 'INVALID_AI_REVIEW', {'error': 'INVALID_JSON'}

    is_authenticated_clean = (isinstance(payload, dict) and payload.get('reviewed_clean') is True
                              and bool(payload.get('reviewer')))
    has_review_substance = isinstance(payload, dict) and bool(
        payload.get('findings')
        or payload.get('question_reviews')
        or payload.get('dismissals')
        or is_authenticated_clean
    )
    if (not isinstance(payload, dict) or not has_review_substance or 'dismissed_heuristic_locations' in payload
            or any(not isinstance(payload.get(k, []), list) or any(not isinstance(row, dict) for row in payload[k])
                   for k in ('findings', 'dismissals', 'question_reviews') if k in payload)):
        err_f = {
            'severity': 'RED',
            'code': 'INVALID_AI_REVIEW_PAYLOAD',
            'detection_origin': 'STRUCTURAL_VERIFIED',
            'title': 'Gói `--ai-review` rỗng hoặc chưa chứa bằng chứng kiểm tra',
            'location': art_id,
            'upstream_rule': 'Không chấp nhận JSON rỗng `{}` làm bằng chứng `AI_REVIEW_APPLIED`.',
            'epic_statement': f"Tệp `{ai_review_path.name}` không có `findings`, `question_reviews` hoặc xác nhận `reviewed_clean` hợp lệ.",
            'assessment': 'Gói AI Review thiếu dữ liệu kiểm chứng thực tế.',
            'impact': 'Từ chối gắn nhãn `AI_REVIEW_APPLIED`; giữ trạng thái `PENDING`.',
            'recommendation': 'Thực hiện đầy đủ bước đối chiếu trên gói `--emit-review-packet` trước khi truyền `--ai-review`.',
        }
        return [*base_findings, err_f], 'INVALID_AI_REVIEW', {'error': 'EMPTY_OR_INCOMPLETE_AI_REVIEW'}

    declared_aid = payload.get('artifact_id')
    if isinstance(declared_aid, str) and declared_aid.strip() and declared_aid.strip() != art_id:
        err_f = {
            'severity': 'RED',
            'code': 'AI_REVIEW_TARGET_MISMATCH',
            'detection_origin': 'STRUCTURAL_VERIFIED',
            'title': f"Gói `--ai-review` thuộc hồ sơ khác (`{declared_aid.strip()}` ≠ `{art_id}`)",
            'location': art_id,
            'upstream_rule': f"Gói AI Review phải khớp đúng `artifact_id = {art_id}`.",
            'epic_statement': f"Payload khai báo `artifact_id = {declared_aid.strip()}`.",
            'assessment': 'Áp nhầm kết quả review của Epic khác.',
            'impact': 'Toàn bộ kết luận trong gói AI Review bị từ chối xác nhận.',
            'recommendation': f"Chạy lại AI Review trên đúng gói `--emit-review-packet` của `{art_id}`.",
        }
        return [*base_findings, err_f], 'INVALID_AI_REVIEW', {'error': 'TARGET_ARTIFACT_MISMATCH', 'declared_artifact_id': declared_aid.strip()}

    declared_rev = payload.get('revision')
    if isinstance(declared_rev, (str, int, float)) and str(declared_rev).strip() and str(declared_rev).strip() != rev:
        err_f = {
            'severity': 'RED',
            'code': 'STALE_AI_REVIEW_REVISION',
            'detection_origin': 'STRUCTURAL_VERIFIED',
            'title': f"Gói `--ai-review` đã cũ (`revision {declared_rev}` ≠ `{rev}` hiện hành)",
            'location': art_id,
            'upstream_rule': f"Revision hiện hành của `{art_id}` là `{rev}`.",
            'epic_statement': f"Payload AI Review được chạy trên revision `{declared_rev}`.",
            'assessment': 'Nội dung Epic có thể đã thay đổi sau lần review trước.',
            'impact': 'Từ chối áp nhãn `AI_REVIEW_APPLIED` cho kết quả cũ.',
            'recommendation': 'Chạy lại AI Review trên revision hiện hành.',
        }
        return [*base_findings, err_f], 'STALE_AI_REVIEW', {'error': 'REVISION_MISMATCH'}

    declared_pkt_sha = payload.get('packet_sha256')
    declared_tgt_sha = payload.get('target_sha256')
    if (isinstance(declared_pkt_sha, str) and declared_pkt_sha.strip() and declared_pkt_sha.strip() != expected_packet_sha) or (
        isinstance(declared_tgt_sha, str) and declared_tgt_sha.strip() and declared_tgt_sha.strip() != target_sha
    ):
        err_f = {
            'severity': 'RED',
            'code': 'STALE_AI_REVIEW_PACKET',
            'detection_origin': 'STRUCTURAL_VERIFIED',
            'title': 'Mã băm gói `--ai-review` (`packet_sha256` / `target_sha256`) lệch với tài liệu hiện tại',
            'location': art_id,
            'upstream_rule': f"Expected `packet_sha256 = {expected_packet_sha[:16]}…`.",
            'epic_statement': f"Payload `packet_sha256 = {str(declared_pkt_sha or declared_tgt_sha)[:16]}…`.",
            'assessment': 'Tài liệu Epic hoặc nguồn thượng nguồn đã thay đổi sau khi xuất review packet.',
            'impact': 'Từ chối công nhận `AI_REVIEW_APPLIED`.',
            'recommendation': 'Xuất lại `--emit-review-packet` mới và kiểm chứng lại.',
        }
        return [*base_findings, err_f], 'STALE_AI_REVIEW', {'error': 'PACKET_HASH_MISMATCH'}

    def reject(reason):
        issue = dict(severity='RED', code='INVALID_AI_REVIEW_PAYLOAD', detection_origin='STRUCTURAL_VERIFIED',
                     title='Gói AI Review chưa hợp lệ', location=art_id, upstream_rule=reason,
                     epic_statement=art_id, assessment=reason, impact='Chưa xác nhận kết quả review.',
                     recommendation='Xuất lại packet và kiểm tra bằng chứng.')
        return [*base_findings, issue], 'INVALID_AI_REVIEW', {'error': reason}

    if declared_aid != art_id or declared_rev is None or str(declared_rev) != rev or declared_pkt_sha != expected_packet_sha:
        return reject('MISSING_OR_INVALID_PACKET_BINDING')
    if 'target_sha256' in payload and declared_tgt_sha != target_sha:
        return reject('INVALID_TARGET_HASH')
    candidates = {f['candidate_id']: f for f in base_findings if f.get('candidate_id')}
    valid_dismissed = {}
    for item in payload.get('dismissals', []):
        key = item.get('candidate_id')
        if not isinstance(key, str) or key not in candidates or key in valid_dismissed:
            return reject('UNKNOWN_OR_DUPLICATE_CANDIDATE')
        candidate = candidates[key]
        if not isinstance(item.get('reason'), str) or not item['reason'].strip():
            return reject('MISSING_DISMISSAL_REASON')
        if not candidate.get('upstream_rule') or item.get('evidence') != candidate['upstream_rule']:
            return reject('MISSING_OR_MISMATCHED_CANDIDATE_EVIDENCE')
        valid_dismissed[key] = {'candidate_id': key, 'reason': item['reason'],
                                'evidence': candidate['upstream_rule'], 'location': candidate['location']}
    ai_findings = []

    ai_verified_count = 0
    ai_unverified_count = 0
    wrong_epic_findings = 0
    raw_findings = [af for af in (payload.get('findings') or []) if isinstance(af, dict)]

    for af in raw_findings:
        loc_str = str(af.get('location') or art_id).strip()
        m_other_epic = re.match(r'^(EPIC-[A-Z]+-\d+)\b', loc_str)
        if any(not isinstance(value, str) for value in af.values()):
            return reject('INVALID_FINDING_FIELD')
        up_rule_txt = (af.get('upstream_rule') or af.get('upstream_quote') or '').strip()
        if af.get('upstream_quote') and af['upstream_quote'].strip() != up_rule_txt:
            return reject('INCONSISTENT_QUOTES')
        epic_stmt = (af.get('epic_statement') or '').strip()
        unverified_reasons: list[str] = []

        if m_other_epic and m_other_epic.group(1) != art_id:
            wrong_epic_findings += 1
            unverified_reasons.append(f"WRONG_EPIC_LOCATION({m_other_epic.group(1)}!={art_id})")

        ev_res = _resolve_ai_upstream_evidence(own_mod, repo, index, doc_info, parent_id, af)
        if ev_res['status'] != 'RESOLVED':
            unverified_reasons.append(f"UNRESOLVED_UPSTREAM({ev_res.get('requested')}:{ev_res.get('reason')})")
        else:
            rec = ev_res['record']
            canonical = (_canonical_excerpt(up_rule_txt, ev_res['corpus']) if up_rule_txt
                         else ev_res['corpus'].strip())
            if not canonical:
                unverified_reasons.append('FABRICATED_OR_MISMATCHED_UPSTREAM_QUOTE')
            else:
                up_rule_txt = f"`{ev_res['scoped_id']}` (`{rec['path']}`) — {canonical}"

        epic_text = doc_info['body']
        local_id = loc_str.removeprefix(art_id + ':')
        node = doc_info['parsed']['id_index'].get(local_id)
        if node:
            epic_text = '\n'.join(epic_text.splitlines()[node['start']-1:node['end']])
        elif re.fullmatch(r'L\d+', local_id):
            ln = int(local_id[1:])
            epic_text = '\n'.join(epic_text.splitlines()[ln-1:ln])
        elif loc_str != art_id:
            unverified_reasons.append('UNKNOWN_EPIC_LOCATION')
        actual = _canonical_excerpt(epic_stmt, epic_text)
        if not actual:
            unverified_reasons.append('UNGROUNDED_EPIC_STATEMENT')
        else:
            epic_stmt = actual

        if unverified_reasons:
            ver_state = 'AI_CITATION_UNVERIFIED'
            up_rule_txt = f"UNVERIFIED AI EVIDENCE (`{', '.join(unverified_reasons)}`): {up_rule_txt}"
            ai_unverified_count += 1
        else:
            ver_state = 'EVIDENCE_VERIFIED'
            ai_verified_count += 1

        entry = {
            'severity': af.get('severity') or 'RED',
            'code': af.get('code') or 'AI_SEMANTIC_FINDING',
            'detection_origin': ver_state,
            'assessment_origin': 'AI_ASSESSED',
            'title': af.get('title') or 'Phát hiện ngữ nghĩa từ AI Review',
            'location': loc_str,
            'upstream_rule': up_rule_txt or 'Cần kiểm tra nguồn đối chiếu.',
            'epic_statement': epic_stmt,
            'assessment': af.get('assessment') or '',
            'impact': af.get('impact') or '',
            'recommendation': af.get('recommendation') or '',
        }
        ai_findings.append(entry)

    # A partially invalid review must not hide any original warnings.
    if ai_unverified_count:
        valid_dismissed.clear()
    merged = [f for f in base_findings if f.get('candidate_id') not in valid_dismissed] + ai_findings
    q_by_id = {q['id']: q for q in q_items}
    matched_q_reviews = 0
    reviews = payload.get('question_reviews', [])
    for qr in reviews:
        if not isinstance(qr.get('id'), str) or qr['id'] not in q_by_id:
            return reject('UNKNOWN_QUESTION')
        if qr.get('dismiss_structural_bundle') is True:
            if not isinstance(qr.get('reason'), str) or not qr['reason'].strip():
                return reject('MISSING_DISMISSAL_REASON')
        elif not isinstance(qr.get('bundled_axes_note'), str) or not qr['bundled_axes_note'].strip():
            return reject('MISSING_QUESTION_REVIEW')
    for qr in reviews if not ai_unverified_count else []:
        matched_q_reviews += 1
        target_q = q_by_id[qr['id']]
        if qr.get('dismiss_structural_bundle') is True:
            target_q['quality_flags'] = [fl for fl in target_q['quality_flags'] if fl['code'] != 'MULTI_AXIS_BUNDLED']
        if qr.get('bundled_axes_note'):
            target_q['quality_flags'] = [fl for fl in target_q['quality_flags'] if fl['code'] != 'MULTI_AXIS_BUNDLED']
            target_q['quality_flags'].insert(0, {
                'code': 'MULTI_AXIS_BUNDLED',
                'classification': 'AI_CONFIRMED',
                'origin': 'AI_ASSESSED',
                'message': _clean_inline(qr['bundled_axes_note']),
            })

    meta_info = {
        'reviewer': payload.get('reviewer') or 'AI Workflow',
        'verified_findings_count': ai_verified_count,
        'unverified_citations_count': ai_unverified_count,
        'expected_packet_sha256': expected_packet_sha,
        'dismissals': list(valid_dismissed.values()),
    }

    if raw_findings and wrong_epic_findings == len(raw_findings):
        return merged, 'INVALID_AI_REVIEW', {**meta_info, 'error': 'ALL_FINDINGS_WRONG_EPIC'}
    if ai_verified_count == 0 and matched_q_reviews == 0 and not valid_dismissed and not is_authenticated_clean:
        err_code = 'ZERO_VERIFIED_EVIDENCE' if ai_unverified_count > 0 else 'NO_MATCHING_EPIC_EVIDENCE'
        if err_code == 'NO_MATCHING_EPIC_EVIDENCE':
            merged.append({
                'severity': 'RED',
                'code': 'AI_REVIEW_TARGET_MISMATCH',
                'detection_origin': 'STRUCTURAL_VERIFIED',
                'title': f"Gói `--ai-review` không chứa mục kiểm chứng nào khớp với `{art_id}`",
                'location': art_id,
                'upstream_rule': f"Mọi `findings`, `question_reviews` hoặc `dismissed_heuristic_locations` phải gắn với `{art_id}`.",
                'epic_statement': f"0 mục trong `{ai_review_path.name}` khớp với `{art_id}`.",
                'assessment': 'Gói AI Review thuộc hồ sơ khác hoặc thiếu mã băm xác thực `packet_sha256`.',
                'impact': 'Từ chối gắn nhãn `AI_REVIEW_APPLIED`.',
                'recommendation': f"Chạy lại AI Review trên gói `--emit-review-packet` của `{art_id}`.",
            })
            return merged, 'INVALID_AI_REVIEW', {**meta_info, 'error': err_code}
        return merged, 'AI_REVIEW_UNVERIFIED', {**meta_info, 'error': err_code}
    if ai_unverified_count:
        return merged, 'AI_REVIEW_UNVERIFIED', meta_info
    return merged, 'AI_REVIEW_APPLIED', meta_info


def build_review_packet(api, repo: Path, ws: dict, doc_path: Path, before_path: Path | None = None) -> dict:
    """Emit structured, zero-hardcode input packet pairing Epic clauses & upstream project sources for AI Semantic Review."""
    own_mod = api['support']('ownership')
    sections_mod = api['support']('sections')
    sync_mod = api['support']('sync_meta')
    validator = api['load_validator']()

    index = own_mod.build_knowledge_index(api, repo, ws, open_q_extractor=extract_open_questions)
    rel = doc_path.resolve().relative_to(repo).as_posix()
    if rel in index['docs']:
        doc_info = index['docs'][rel]
    else:
        raw = doc_path.read_text(encoding='utf-8')
        body, raw_meta, _ = sync_mod.split_body_meta(raw)
        meta = json.loads(raw_meta) if raw_meta else {}
        parsed = sections_mod.parse_document(validator, raw)
        doc_info = {'path': doc_path, 'rel': rel, 'raw': raw, 'body': body, 'meta': meta, 'parsed': parsed}

    meta = doc_info['meta']
    parsed = doc_info['parsed']
    art_id = meta.get('artifact_id') or doc_path.stem
    parent_ids = [
        t['id'] for t in (meta.get('trace_links') or [])
        if isinstance(t, dict) and t.get('relation') == 'parent' and isinstance(t.get('id'), str)
    ]
    parent_id = parent_ids[0] if parent_ids else None
    scope = _collect_epic_upstream_scope(repo, index, doc_info, parent_id)

    e05_txt = sections_mod.resolve_section_text(parsed, 'E05')
    e16_nodes = sections_mod.resolve_sections(parsed, 'E16')
    e16_txt = sections_mod.resolve_section_text(parsed, 'E16')
    up_q_lookup = {oi['id']: oi for oi in index['upstream_open_items']}
    extracted_e16 = extract_open_questions(
        e16_txt, owner_id=art_id, section_present=bool(e16_nodes), upstream_open_lookup=up_q_lookup
    )
    epic_rules = _parse_epic_rules(e05_txt)
    candidates, unverified = detect_findings_from_sources(
        api, repo, ws, index, doc_info, extracted_e16, epic_rules, before_path=before_path
    )

    upstream_sources = []
    for srel in sorted(scope['rels']):
        sinfo = index['docs'].get(srel)
        if not sinfo:
            continue
        upstream_sources.append({
            'path': srel,
            'artifact_id': sinfo['meta'].get('artifact_id'),
            'kind': sinfo.get('kind'),
            'revision': sinfo['meta'].get('revision'),
            'excerpt': _clean_inline(sinfo['body'])[:1200],
        })

    target_sha, packet_sha = _compute_packet_fingerprints(repo, index, doc_info, parent_id, candidates, before_path)
    return {
        'packet_version': '4.6.1',
        'artifact_id': art_id,
        'revision': meta.get('revision') or 'draft',
        'target_sha256': target_sha,
        'packet_sha256': packet_sha,
        'parent_capability': parent_id,
        'file': rel,
        'epic_rules': epic_rules,
        'epic_open_questions': extracted_e16['questions'],
        'upstream_sources': upstream_sources,
        'upstream_open_items': [
            {k: v for k, v in oi.items() if k != 'features'}
            for oi in index['upstream_open_items']
            if oi['path'] in scope['rels'] or oi.get('owner_id') in scope['aids']
        ],
        'unverified_references': unverified,
        'structural_and_heuristic_candidates': candidates,
        'instructions_for_ai_reviewer': (
            'Copy artifact_id, revision and packet_sha256. Quote exact source lines in epic_statement and upstream_rule. '
            'For dismissals send candidate_id, reason and evidence copied from the candidate upstream_rule. '
            'Supply upstream_path relative to the repository for sources without an ID. For a clean review send reviewer and reviewed_clean=true. '
            'Compare epic_rules and normative Epic statements against upstream_sources and upstream_open_items. '
            'Confirm, refine, or dismiss heuristic candidates using strictly cited upstream_reference_id values. '
            'Never invent rules missing from upstream_sources; mark missing sources UNVERIFIED.'
        ),
    }


def render_decision_view(
    api,
    repo: Path,
    ws: dict,
    doc_path: Path,
    before_path: Path | None = None,
    ai_review_path: Path | None = None,
    fmt: str = 'markdown',
):
    own_mod = api['support']('ownership')
    sections_mod = api['support']('sections')
    sync_mod = api['support']('sync_meta')
    validator = api['load_validator']()
    layout_mod = api['support']('layout')

    index = own_mod.build_knowledge_index(api, repo, ws, open_q_extractor=extract_open_questions)
    rel = doc_path.resolve().relative_to(repo).as_posix()
    if rel not in index['docs']:
        raw = doc_path.read_text(encoding='utf-8')
        body, raw_meta, _ = sync_mod.split_body_meta(raw)
        meta = json.loads(raw_meta) if raw_meta else {}
        parsed = sections_mod.parse_document(validator, raw)
        doc_info = {'path': doc_path, 'rel': rel, 'raw': raw, 'body': body, 'meta': meta, 'parsed': parsed}
    else:
        doc_info = index['docs'][rel]

    body = doc_info['body']
    meta = doc_info['meta']
    parsed = doc_info['parsed']
    art_id = meta.get('artifact_id') or doc_path.stem
    rev = meta.get('revision') or 'draft'
    verdict = meta.get('review_verdict') or 'Chưa kiểm'

    parent_ids = [
        t['id'] for t in (meta.get('trace_links') or [])
        if isinstance(t, dict) and t.get('relation') == 'parent' and isinstance(t.get('id'), str)
    ]
    parent_id = parent_ids[0] if parent_ids else None

    # Use unified `kit_sections.resolve_section_text` across all sections (`P1-04`: multi-section & crm:covers aware!)
    e01_txt = sections_mod.resolve_section_text(parsed, 'E01')
    e02_txt = sections_mod.resolve_section_text(parsed, 'E02')
    e03_txt = sections_mod.resolve_section_text(parsed, 'E03')
    e04_txt = sections_mod.resolve_section_text(parsed, 'E04')
    e05_txt = sections_mod.resolve_section_text(parsed, 'E05')
    e12_txt = sections_mod.resolve_section_text(parsed, 'E12')
    e14_txt = sections_mod.resolve_section_text(parsed, 'E14')
    e16_nodes = sections_mod.resolve_sections(parsed, 'E16')
    e16_txt = sections_mod.resolve_section_text(parsed, 'E16')

    up_q_lookup = {oi['id']: oi for oi in index['upstream_open_items']}
    extracted_e16 = extract_open_questions(
        e16_txt,
        owner_id=art_id,
        section_present=bool(e16_nodes),
        upstream_open_lookup=up_q_lookup,
    )
    q_items = extracted_e16['questions']
    epic_rules = _parse_epic_rules(e05_txt)

    base_findings, unverified_refs = detect_findings_from_sources(
        api, repo, ws, index, doc_info, extracted_e16, epic_rules, before_path=before_path
    )
    red_findings, semantic_review_status, ai_review_meta = _apply_ai_review_overlay(
        own_mod, repo, index, doc_info, parent_id, base_findings, q_items, ai_review_path, before_path
    )

    # Resolve inherited controls strictly via `OwnerID::LocalID` (`P1-03`, `T07`)
    resolved_scoped_controls: list[dict] = []
    seen_scoped: set[str] = set()
    for _, raw_ln in sections_mod.resolve_non_covered_lines(parsed, {'E16'}):
        for lid in re.findall(r'\b(?:CTL|ACC)\d+\b', raw_ln):
            res = own_mod.resolve_reference(
                index, lid, default_owner=parent_id, line_text=raw_ln, doc_path=doc_info['path'], repo=repo
            )
            if res['status'] == 'RESOLVED' and res['scoped_id'] not in seen_scoped:
                seen_scoped.add(res['scoped_id'])
                resolved_scoped_controls.append(res['record'])

    resolved_global_records: dict[str, list[dict]] = {'DEC': [], 'CST': [], 'ASM': []}
    for prefix, rkey in (('DEC', 'DEC'), ('CST', 'CST'), ('ASM', 'ASM')):
        for gid in sorted(set(re.findall(r'\b' + prefix + r'-[A-Z]+-\d{2,}\b', body))):
            res = own_mod.resolve_reference(index, gid, default_owner=parent_id, doc_path=doc_info['path'], repo=repo)
            if res['status'] == 'RESOLVED':
                resolved_global_records[rkey].append(res['record'])

    domain_files = []
    for _, href in LINK_RE.findall(body):
        ps = urlsplit(href.strip())
        if ps.scheme or not ps.path:
            continue
        dest = (doc_info['path'].parent / unquote(ps.path)).resolve()
        if dest.is_file() and dest.is_relative_to(repo):
            drel = dest.relative_to(repo).as_posix()
            if layout_mod.is_domain_rel(drel, index['layout_paths']):
                dname = Path(drel).name
                if dname not in domain_files:
                    domain_files.append(dname)
    domain_files.sort()

    proposals = []
    for ln_idx, ln in sections_mod.resolve_non_covered_lines(parsed, {'E16'}):
        s_ln = ln.strip()
        # Capture `[Đề xuất]` / proposal markers on H3/H4 BR headings as well as prose lines (only skip H1/H2 structural titles)
        if PROPOSAL_MARKERS_RE.search(s_ln) and not re.match(r'^#{1,2}\s+', s_ln):
            proposals.append({'line': ln_idx, 'text': _clean_inline(s_ln.lstrip('#-*+| '))})

    doc_kind = meta.get('kind') or ('Domain' if layout_mod.is_domain_rel(rel, index['layout_paths']) else ('Capability' if layout_mod.is_capability_rel(rel, meta, index['layout_paths']) else 'Epic'))

    # Honest AC parse & mandatory E14 evaluation for Epics (`P0-06`, `T14`)
    e14_nodes = sections_mod.resolve_sections(parsed, 'E14')
    ac_eval = _parse_structured_acs(e14_txt, body)
    if doc_kind == 'Epic' and (not e14_nodes or ac_eval['status'] == 'MISSING_E14'):
        red_findings.append({
            'severity': 'RED',
            'code': 'MISSING_ACCEPTANCE_CRITERIA',
            'detection_origin': 'STRUCTURAL_VERIFIED',
            'title': 'Hồ sơ Epic thiếu mục `E14` (Tiêu chí nghiệm thu / Acceptance Criteria)',
            'location': f"{art_id}:E14",
            'upstream_rule': 'Mỗi Epic bắt buộc có tiêu chí nghiệm thu `E14` để xác định điều kiện đúng/sai.',
            'epic_statement': 'Không tìm thấy mục `E14` hoặc chưa khai báo tiêu chí nghiệm thu có cấu trúc.',
            'assessment': 'Không thể đánh giá mức độ sẵn sàng bàn giao khi thiếu `E14`.',
            'impact': 'Hạ `Coverage` xuống `PARTIAL` và khóa `ready_acs = null`.',
            'recommendation': 'Bổ sung mục `E14` với các tiêu chí `AC-*` gắn rõ quy tắc và kết quả luồng.',
        })
    total_acs = ac_eval['total_acs']
    unblocked_acs = ac_eval['unblocked_acs']

    q_warn_count = sum(len(q['quality_flags']) for q in q_items)
    red_rule_locs = {f['location'].split(':')[-1] for f in red_findings}

    goal_line = next(
        (_clean_inline(ln) for ln in (e01_txt or body).splitlines()
         if ln.strip() and not ln.strip().startswith(('#', '|', '>', '<!--'))),
        parsed['h1_title'] or art_id,
    )

    flow_mod = api['support']('flow_view')
    flow_model = flow_mod.build_flow_centric_model(
        art_id=art_id,
        doc_kind=doc_kind,
        title=re.sub(r'^' + re.escape(art_id) + r'\s*[—–:-]?\s*', '', parsed['h1_title'] or art_id).strip() or art_id,
        rev=rev,
        verdict=verdict,
        semantic_review_status=semantic_review_status,
        parent_id=parent_id,
        goal_line=goal_line,
        body=body,
        parsed=parsed,
        sections_mod=sections_mod,
        e02_txt=e02_txt,
        e03_txt=e03_txt,
        e04_txt=e04_txt,
        e12_txt=e12_txt,
        ac_eval=ac_eval,
        epic_rules=epic_rules,
        q_items=q_items,
        red_findings=red_findings,
        unverified_refs=unverified_refs,
        resolved_scoped_controls=resolved_scoped_controls,
        resolved_decs=resolved_global_records['DEC'],
        resolved_csts=resolved_global_records['CST'],
        resolved_asms=resolved_global_records['ASM'],
        domain_files=domain_files,
        own_mod=own_mod,
        aliases=index.get('term_aliases') or {},
    )
    red_findings = flow_model['combined_red_findings']
    red_rule_locs = {f['location'].split(':')[-1] for f in red_findings}

    # Compute 5 independent document-level status axes (`Flow Integrity`, `Coverage`, `Finding`, `Authority`, `Semantic Review`)
    flow_integrity_axis = flow_model['flow_integrity']
    has_unverified_ai = bool(ai_review_meta and ai_review_meta.get('unverified_citations_count', 0) > 0)
    ac_incomplete_for_epic = (doc_kind == 'Epic' and ac_eval['status'] != 'COMPLETE')

    cov_axis = 'COMPLETE'
    if flow_model['flow_status'] == 'MISSING_FLOW' or extracted_e16['coverage_status'] == 'UNKNOWN' or ac_eval['status'] == 'UNKNOWN':
        cov_axis = 'UNKNOWN' if (flow_model['flow_status'] == 'MISSING_FLOW' and not e16_nodes) else 'PARTIAL'
    elif (
        flow_integrity_axis not in {'VALID', 'NOT_APPLICABLE'}
        or flow_model['flow_errors_count'] > 0
        or flow_model['flow_warnings_count'] > 0
        or bool(unverified_refs)
        or has_unverified_ai
        or ac_incomplete_for_epic
        or extracted_e16['coverage_status'] != 'COMPLETE'
        or ac_eval['status'] == 'PARTIAL'
    ):
        cov_axis = 'PARTIAL'

    has_conflict_red = any(f.get('group') == 'C_CROSS_SOURCE_CONFLICT' or 'CONTRADICTION' in f.get('code', '') or 'CONFLICT' in f.get('code', '') or 'ESCALATION' in f.get('code', '') for f in red_findings)
    if has_conflict_red:
        finding_axis = 'CONFLICT'
    elif red_findings:
        finding_axis = 'STRUCTURAL_ERROR'
    elif q_items or flow_model['flow_warnings_count'] > 0:
        finding_axis = 'OPEN_DECISION'
    elif semantic_review_status != 'AI_REVIEW_APPLIED':
        finding_axis = 'NO_STRUCTURAL_FINDING_SEMANTIC_UNCHECKED'
    else:
        finding_axis = 'NO_FINDING'

    has_rule_proposal = bool(proposals) or any(PROPOSAL_MARKERS_RE.search(f"{r['title']} {r['status']} {r['body']}") for r in epic_rules)
    if unverified_refs or has_unverified_ai or semantic_review_status in {'INVALID_AI_REVIEW', 'STALE_AI_REVIEW', 'AI_REVIEW_UNVERIFIED'}:
        authority_axis = 'UNVERIFIED'
    elif has_rule_proposal or q_items:
        authority_axis = 'PROPOSED'
    elif resolved_global_records['ASM']:
        authority_axis = 'ASSUMED'
    elif verdict == 'Đạt' and cov_axis == 'COMPLETE' and not red_findings:
        authority_axis = 'CONFIRMED'
    else:
        authority_axis = 'UNKNOWN'

    status_axes = {
        'flow_integrity': flow_integrity_axis,
        'coverage': cov_axis,
        'finding': finding_axis,
        'authority': authority_axis,
        'semantic_review': 'AI_REVIEW_APPLIED' if semantic_review_status == 'AI_REVIEW_APPLIED' else 'PENDING',
        'semantic_review_raw': semantic_review_status,
        'e16_coverage': extracted_e16['coverage_status'],
        'ac_parse_status': ac_eval['status'],
        'flow_status': flow_model['flow_status'],
    }

    inherited_count = (
        len(resolved_scoped_controls)
        + len(resolved_global_records['DEC'])
        + len(resolved_global_records['CST'])
    )

    data_payload = {
        'view': 'decision-v4-review-model',
        'artifact_id': art_id,
        'revision': rev,
        'review_verdict': verdict,
        'semantic_review_status': semantic_review_status,
        'ai_review': ai_review_meta,
        'parent_capability': parent_id,
        'file': rel,
        'status_axes': status_axes,
        'triage_summary': flow_model['triage_summary'],
        'summary': {
            'red_findings_count': len(red_findings),
            'flow_errors_count': flow_model['flow_errors_count'],
            'flow_warnings_count': flow_model['flow_warnings_count'],
            'suggestions_count': len(flow_model['suggestions']),
            'unverified_references_count': len(unverified_refs),
            'open_decisions_count': len(q_items),
            'question_quality_warnings_count': q_warn_count,
            'proposals_in_body_count': len(proposals),
            'inherited_controls_count': inherited_count,
            'epic_rules_count': len(epic_rules),
            'ready_acs': (
                unblocked_acs
                if (
                    verdict == 'Đạt'
                    and not red_findings
                    and cov_axis == 'COMPLETE'
                    and authority_axis == 'CONFIRMED'
                    and flow_integrity_axis in {'VALID', 'NOT_APPLICABLE'}
                    and unblocked_acs is not None
                )
                else None
            ),
            'unblocked_acs': unblocked_acs,
            'total_acs': total_acs,
            'ac_parse_status': ac_eval['status'],
            'e16_coverage_status': extracted_e16['coverage_status'],
            'e16_coverage_100_pct': extracted_e16['coverage_100_pct'],
            'evidence_copy_gaps_count': extracted_e16['evidence_copy_gaps_count'],
            'level_4_human_decisions_count': flow_model['triage_summary']['level_4_human_decision_required'],
            'level_1_to_3_ai_resolvable_count': flow_model['triage_summary']['level_1_to_3_ai_resolvable'],
        },
        'flow': flow_model,
        'red_findings': red_findings,
        'flow_warnings': flow_model['flow_warnings'],
        'suggestions': flow_model['suggestions'],
        'unverified_references': unverified_refs,
        'open_decisions': q_items,
        'proposals': proposals,
        'epic_rules': epic_rules,
    }
    if fmt == 'json':
        return data_payload
    if fmt == 'html':
        return flow_mod.render_flow_decision_html(flow_model, data_payload['summary'], status_axes)

    # Map findings and open questions to all applied steps for Markdown presentation
    red_steps_by_idx: dict[int, list[str]] = defaultdict(list)
    q_steps_by_id: dict[str, list[str]] = defaultdict(list)
    for nd in flow_model['nodes']:
        for rf in nd['red_findings']:
            if nd['id'] not in red_steps_by_idx[rf['index']]:
                red_steps_by_idx[rf['index']].append(nd['id'])
        for oq in nd['open_questions']:
            if nd['id'] not in q_steps_by_id[oq['id']]:
                q_steps_by_id[oq['id']].append(nd['id'])

    e16_cov_label = {
        'COMPLETE': 'Bao phủ E16: Đầy đủ',
        'PARTIAL': 'Bao phủ E16: Một phần — có dòng chưa phân tách',
        'UNKNOWN': 'Bao phủ E16: Chưa xác định (thiếu mục E16)',
    }[extracted_e16['coverage_status']]

    ac_status_label = (
        f"`{unblocked_acs}/{total_acs}` AC không vướng Q mở"
        + (' (Đã duyệt)' if verdict == 'Đạt' and not red_findings else ' *(chưa chứng nhận Ready)*')
        if unblocked_acs is not None
        else f"`Unknown` (`{total_acs}` mã AC — chưa phân tách được cấu trúc E14)"
    )

    sem_banner = (
        f"`AI_REVIEW_APPLIED` ({ai_review_meta['reviewer']})"
        if semantic_review_status == 'AI_REVIEW_APPLIED' and ai_review_meta
        else '`PENDING` (`NOT_EXECUTED` — Chế độ CLI độc lập)'
    )
    tsum = flow_model['triage_summary']

    out: list[str] = [
        f"# Flow Decision View — {parsed['h1_title'] or art_id}",
        '',
        f"- **Hồ sơ:** `{art_id}` · **Revision:** `{rev}` · **Verdict:** `{verdict}` · **CAP cha:** `{parent_id or 'Chưa khai báo'}` · **Actor:** {flow_model['actor']}",
        f"- **5 Trục Trạng thái:** `Flow Integrity={status_axes['flow_integrity']}` · `Coverage={status_axes['coverage']}` · `Finding={status_axes['finding']}` · `Authority={status_axes['authority']}` · **Semantic Review:** {sem_banner}",
        f"- **Phân tầng Tự chủ (Mức 1–4):** 👤 **Cần Engineer/BA quyết (Mức 4): `{tsum['level_4_human_decision_required']}`** · 🤖 **AI/Kit xử lý được (Mức 1–3): `{tsum['level_1_to_3_ai_resolvable']}`** *(Mức 1: `{tsum['level_1_owner_retrievable']}`, Mức 2: `{tsum['level_2_standard_derivable']}`, Mức 3: `{tsum['level_3_technical_repairable']}`)*",
    ]
    if flow_model.get('trigger_missing'):
        out.append('- **Trigger:** 🔴 **CHƯA KHAI BÁO TRIGGER TẠI `E03`** *(Công cụ không lấy mục tiêu `E01` đắp thay)*')
    elif flow_model.get('trigger'):
        for idx_tr, gl in enumerate(_wrap_line(flow_model['trigger'], 210)[:2]):
            out.append(f"- **Trigger:** {gl}" if idx_tr == 0 else f"  {gl}")
    for idx_gl, gl in enumerate(_wrap_line(goal_line, 210)[:2]):
        out.append(f"- **Mục tiêu:** {gl}" if idx_gl == 0 else f"  {gl}")
    out.extend([
        '',
        '## 1. Bản đồ Luồng Tổng thể & Định vị Điểm nóng theo Bước (`Flow Spine`)',
        '',
        *flow_mod.render_flow_mermaid(flow_model),
        '',
        '| Bước / Nhóm | Hành vi & Nhánh rẽ | Rule áp dụng (`Owner::ID` / `BR`) | Trạng thái Review tại Bước |',
        '|---|---|---|---|',
    ])
    for nd in flow_model['nodes']:
        if nd['id'] == 'UNMAPPED' and not (nd['red_findings'] or nd['open_questions'] or nd['epic_rules'] or nd['inherited_rules']):
            continue
        br_tags = [f"`{r['id']}`" for r in nd['epic_rules']] + [f"`{ir['scoped_id']}`" for ir in nd['inherited_rules'][:4]]
        b_tags = [f"`{b['id']}`→`{'/'.join(b['outcomes']) or 'Chưa rõ đích'}`" for b in nd['branches']]
        act_short = _wrap_line(nd['summary'], 105)[0] if nd['summary'] else nd['title']
        if b_tags:
            act_short += f" *(Nhánh: {', '.join(b_tags)})*"
        hot = []
        for rf in nd['red_findings']:
            hot.append(f"🔴 **Lỗi #{rf['index']}** (`{rf['location'].split(':')[-1]}`)")
        for oq in nd['open_questions']:
            b_flag = ' ⚠️*Ứng viên gộp*' if any(fl['code'] == 'MULTI_AXIS_BUNDLED' for fl in oq['quality_flags']) else ''
            hot.append(f"🟠 **`{oq['id']}`**{b_flag}")
        if hot:
            hot_cell = '<br/>'.join(hot)
        elif nd['status'] == 'GREEN':
            hot_cell = '🟢 Đã xác nhận'
        else:
            hot_cell = '🔵 Chưa có cảnh báo · Chờ xác nhận'
        out.append(f"| **`{nd['id']}`**<br/>{nd['title']} | {act_short} | {', '.join(br_tags) or '—'} | {hot_cell} |")

    out.extend([
        '',
        '| Nhóm kiểm soát toàn Epic | Số lượng | Ý nghĩa hành động cho Engineer / BA |',
        '|---|---:|---|',
        f"| 🔴 **Xung đột nguồn / Nguồn `UNVERIFIED` / Tự chốt vượt quyền** | **{len(red_findings)}** | {'Cần xử lý hoặc xác minh nguồn trước khi duyệt' if red_findings else 'Không phát hiện cảnh báo cấu trúc/ứng viên xung đột'} |",
        f"| 🟠 **Quyết định nghiệp vụ còn mở (`{e16_cov_label}`)** | **{len(q_items)}** | Cần người có thẩm quyền chốt phương án |",
        f"| 🟠 **Cảnh báo cấu trúc câu hỏi mở (thiếu người chốt / ứng viên gộp)** | **{q_warn_count}** | {'Cần bổ sung người chốt hoặc rà soát tách câu hỏi' if q_warn_count else 'Các câu hỏi mở đã có người chốt & phương án'} |",
        f"| 🔵 **Quy tắc đã định vị nguồn & AC** | **{inherited_count + len(epic_rules)}** | `{len(domain_files)}` Domain · `{len(resolved_scoped_controls)}` CTL/ACC · `{len(resolved_global_records['DEC'])}` DEC · `{len(resolved_global_records['CST'])}` CST · `{len(epic_rules)}` BR ({ac_status_label}) |",
        '',
    ])

    # Section 2: RED Findings
    out.append('## 2. 🔴 Các vấn đề cần xử lý / xác minh trước (Gắn theo Bước trong Flow)')
    out.append('')
    if not red_findings:
        note_sem = (
            'Đã kiểm chứng ngữ nghĩa qua `--ai-review`.'
            if semantic_review_status == 'AI_REVIEW_APPLIED'
            else 'Lưu ý: Chưa chạy `--ai-review`; kết quả trên mới bao gồm kiểm tra cấu trúc, tham chiếu nguồn và ứng viên đối chiếu tự động.'
        )
        out.append(f"- 🔵 **Không phát hiện cảnh báo đỏ ở bước kiểm tra hiện tại.** {note_sem}")
        out.append('')
    else:
        for idx_f, f in enumerate(red_findings, 1):
            st_lbl = ', '.join(red_steps_by_idx.get(idx_f) or ['UNMAPPED'])
            origin_tag = f.get('detection_origin') or 'STRUCTURAL_VERIFIED'
            out.append(f"### 🔴 `[{st_lbl}]` Vấn đề {idx_f}: {f['title']} (`{f['location']}` · `{origin_tag}`)")
            for w in _wrap_line(f['upstream_rule'], 210):
                out.append(f"- **Căn cứ tại nguồn:** {w}" if w == _wrap_line(f['upstream_rule'], 210)[0] else f"  {w}")
            for w in _wrap_line(f['epic_statement'], 210):
                out.append(f"- **Nội dung Epic đang ghi:** {w}" if w == _wrap_line(f['epic_statement'], 210)[0] else f"  {w}")
            if f.get('assessment'):
                out.append(f"- **Đánh giá:** {f['assessment']}")
            if f.get('impact'):
                out.append(f"- **Ảnh hưởng:** {f['impact']}")
            if f.get('recommendation'):
                out.append(f"- **Khuyến nghị kỹ thuật:** {f['recommendation']}")
            out.append('')

    # Section 3: ORANGE Open Decisions
    out.append(f"## 3. 🟠 Các quyết định cần xử lý (`{e16_cov_label}`)")
    out.append('')
    if not q_items:
        if extracted_e16['coverage_status'] == 'UNKNOWN':
            out.append('- ⚠️ **Chưa xác định (`UNKNOWN`):** Hồ sơ chưa có mục `E16` nên không thể kết luận đã hết quyết định mở.')
        elif extracted_e16['evidence_copy_gaps_count'] > 0:
            out.append(
                f"- Không còn câu hỏi lựa chọn hành vi mở tại `E16`; ghi nhận `{extracted_e16['evidence_copy_gaps_count']}` mục chờ nhập bản sao biên bản gốc vào kho `sources/`."
            )
        else:
            out.append('- Không có câu hỏi mở nào trong mục `E16` hiện tại.')
        out.append('')
    else:
        for q in q_items:
            st_q = ', '.join(q_steps_by_id.get(q['id']) or ['UNMAPPED'])
            up_str = f" *(Liên kết: `{', '.join(q['linked_upstream'][:6])}`)*" if q['linked_upstream'] else ''
            q_title_short = _wrap_line(q['title'], 150)[0] if q['title'] else q['id']
            out.append(f"### 🟠 `[{st_q}]` `{q['id']}` — {q_title_short}{up_str}")
            for qf in q['quality_flags']:
                for idx_qf, w in enumerate(_wrap_line(qf['message'], 190)):
                    out.append(f"- ⚠️ **Kiểm tra câu hỏi (`{qf['code']}`):** {w}" if idx_qf == 0 else f"  {w}")
            if q['context']:
                for idx_cx, w in enumerate(_wrap_line(q['context'], 205)[:3]):
                    out.append(f"- **Bối cảnh & căn cứ:** {w}" if idx_cx == 0 else f"  {w}")
            if q['options']:
                out.append('- **Các phương án lựa chọn:**')
                for opt in q['options']:
                    for idx_o, w in enumerate(_wrap_line(opt, 200)):
                        out.append(f"  - {w}" if idx_o == 0 else f"    {w}")
            if q['recommendation']:
                for idx_r, w in enumerate(_wrap_line(q['recommendation'], 200)[:2]):
                    out.append(f"- **Khuyến nghị tạm áp dụng:** {w}" if idx_r == 0 else f"  {w}")
            auth_txt = (_wrap_line(q['authority'], 120)[0] if q['authority'] else 'Chưa xác định người chốt')
            blk_txt = ', '.join(f"`{b}`" for b in q['blocked_scope'][:8]) if q['blocked_scope'] else 'Chưa khai báo tường minh'
            out.append(f"- **Người có thẩm quyền chốt:** {auth_txt} · **Phạm vi ảnh hưởng:** {blk_txt}")
            out.append('')

    if proposals or resolved_global_records['ASM']:
        out.append('### 🟡 Giả định & Đề xuất đang gắn nhãn trong thân bài')
        for arec in resolved_global_records['ASM']:
            out.append(f"- **`{arec['id']}`** (`{arec['path']}`): {arec['title']}")
        for p in proposals[:10]:
            for idx_p, w in enumerate(_wrap_line(p['text'], 205)[:2]):
                out.append(f"- `L{p['line']}`: {w}" if idx_p == 0 else f"  {w}")
        out.append('')

    # Section 4: Resolved Inherited & Epic Rules (Collapsible)
    out.append('## 4. 📘 Danh mục Quy định Kế thừa đã Định vị Nguồn & Quy tắc Epic (Thu gọn)')
    out.append('')
    out.append(f"<details>\n<summary>Xem chi tiết {inherited_count} quy định kế thừa (`Owner::ID`) & {len(epic_rules)} quy tắc tại Epic</summary>")
    out.append('')
    if domain_files:
        out.append(f"- **Tài liệu Domain liên kết trực tiếp:** {', '.join(f'`{d}`' for d in domain_files)}")
    if resolved_scoped_controls:
        out.append('- **Kiểm soát & Nghiệm thu kế thừa từ Capability (`Owner::LocalID`):**')
        for crec in resolved_scoped_controls:
            for idx_c, w in enumerate(_wrap_line(crec['title'], 200)[:2]):
                out.append(f"  - **`{crec['scoped_id']}`** (`{crec['path']}:L{crec['start_line']}`): {w}" if idx_c == 0 else f"    {w}")
    if resolved_global_records['DEC'] or resolved_global_records['CST']:
        out.append('- **Decision & Constraint đã xác minh nguồn:**')
        for grec in resolved_global_records['DEC'] + resolved_global_records['CST']:
            for idx_d, w in enumerate(_wrap_line(grec['title'], 200)[:2]):
                out.append(f"  - **`{grec['id']}`** (`{grec['path']}`): {w}" if idx_d == 0 else f"    {w}")
    if epic_rules:
        out.append('- **Quy tắc đặc thù tại Epic (`E05`):**')
        for br in epic_rules:
            flag_note = ' *(⚠️ Có cảnh báo tại Mục 2)*' if br['id'] in red_rule_locs else ''
            summary_1 = _clean_inline((br['title'] + ': ' if br['title'] else '') + br['body'])
            first_chunk = _wrap_line(summary_1, 205)[0] if summary_1 else br['id']
            out.append(f"  - **`{br['id']}`** (`{br['status']}`){flag_note}: {first_chunk}")
    out.append('')
    out.append('</details>')
    out.append('')

    bounded_out: list[str] = []
    for ln in out:
        if len(ln) <= 350 or ln.lstrip().startswith(('|', '<details>', '<summary>', '<!--')):
            bounded_out.append(ln)
        else:
            indent_m = re.match(r'^(\s*(?:[-*+]\s+)?)', ln)
            lead = indent_m.group(1) if indent_m else ''
            cont_indent = ' ' * len(lead)
            chunks = _wrap_line(ln[len(lead):], 220)
            for ci, ch in enumerate(chunks):
                bounded_out.append((lead if ci == 0 else cont_indent) + ch)

    return '\n'.join(bounded_out).rstrip() + '\n'


def render_spec_view(api, doc_path: Path) -> str:
    sync_mod = api['support']('sync_meta')
    raw = doc_path.read_text(encoding='utf-8')
    body, raw_meta, _ = sync_mod.split_body_meta(raw)
    non_empty = [ln for ln in body.splitlines() if ln.strip()]
    gt_350 = sum(1 for ln in non_empty if len(ln) > 350)
    meta_lines = len(raw_meta.splitlines()) + 4 if raw_meta else 0
    header = (
        f"<!-- Specification View (Metadata {meta_lines} lines hidden) | "
        f"Body: {len(body.splitlines())} lines, {len(body.split())} words | "
        f"Lines >350 chars: {gt_350}/{len(non_empty)} -->\n\n"
    )
    return header + body + '\n'


def render_compiled_view(api, repo: Path, ws: dict, doc_path: Path) -> str:
    """Self-contained reader embedding Thin Epic + inherited Domain, CAP CTL*, and DEC/CST/ASM slices."""
    sync_mod = api['support']('sync_meta')
    raw = doc_path.read_text(encoding='utf-8')
    body, raw_meta, _ = sync_mod.split_body_meta(raw)
    meta = json.loads(raw_meta) if raw_meta else {}
    art_id = meta.get('artifact_id')

    out = [
        '<!-- Compiled View (Read-only synthesized document — Do NOT maintain manually) -->',
        f"> **Góc nhìn Tổng hợp Tự chứa (`Compiled View`):** Tài liệu này ghép nguyên văn đặc tả `{art_id or doc_path.stem}` với các lát cắt quy định gốc được kế thừa từ `Domain`, `Capability` và `DEC`/`CST`/`ASM` để thành viên mới hoặc người review đọc trọn vẹn tại một nơi mà không cần mở thêm tệp phụ thuộc.",
        '',
        body,
        '',
        '---',
        '',
        '## Phụ lục Tri thức Kế thừa Chính thức (Tổng hợp tự động từ Nguồn Sở hữu)',
        '',
    ]

    if art_id:
        v2 = api['support']('context_v2')
        plan = v2.build_plan(api, repo, ws, art_id, 'review', None, 'focused', inline_required=True, compact=True)
        inherited_blocks = [b for b in plan.get('required_common', []) if b.get('id') != art_id]
    else:
        inherited_blocks = []

    if not inherited_blocks:
        out.append('- *Không phát hiện lát cắt kế thừa ngoài tệp hiện tại hoặc hồ sơ chưa khai báo `artifact_id` trong workstream.*')
    else:
        for blk in inherited_blocks:
            label = f"`{blk['id']}` (`{blk['path']}`)" if blk.get('id') else f"`{blk['path']}`"
            rev = f" · rev `{blk['revision']}`" if blk.get('revision') else ''
            out.append(f"### Nguồn kế thừa: {label}{rev} — *{blk['kind']}*")
            for sl in blk['slices']:
                reasons = '; '.join(sl.get('reasons') or [])
                out.append(f"**Phạm vi trích dẫn:** `L{sl['start']}–L{sl['end']}` ({reasons})")
                out.append('')
                out.append('```markdown')
                out.append(sl.get('content', '').strip())
                out.append('```')
                out.append('')

    bounded_out: list[str] = []
    for ln in out:
        if len(ln) <= 350 or ln.lstrip().startswith(('|', '<details>', '<summary>', '<!--')):
            bounded_out.append(ln)
        else:
            indent_m = re.match(r'^(\s*(?:[-*+]\s+)?)', ln)
            lead = indent_m.group(1) if indent_m else ''
            cont_indent = ' ' * len(lead)
            chunks = _wrap_line(ln[len(lead):], 220)
            for ci, ch in enumerate(chunks):
                bounded_out.append((lead if ci == 0 else cont_indent) + ch)

    return '\n'.join(bounded_out).rstrip() + '\n'


def render_change_review_view(api, after_repo: Path, ws: dict, before_repo: Path | None = None, fmt: str = 'markdown'):
    """5-Bucket Graph Classifier (`Changed`, `Impacted, inherited`, `Impacted, verification required`, `No direct dependency found`, `Unassessed`)."""
    sync_mod = api['support']('sync_meta')
    validator = api['load_validator']()
    sections_mod = api['support']('sections')
    layout_mod = api['support']('layout')
    own_mod = api['support']('ownership')

    if before_repo is None:
        raise api['KitError']('view --view change requires --before-repo <baseline-repo-dir>')
    before_repo = before_repo.resolve()
    after_repo = after_repo.resolve()

    layout_paths = layout_mod.resolved_layout_paths(after_repo, ws, api['KitError'])
    after_spec = api['relative'](after_repo, ws['spec_root'])
    before_spec = before_repo / Path(ws['spec_root'])
    if not after_spec.is_dir() or not before_spec.is_dir():
        raise api['KitError']('Both --before-repo and --repo must contain workstream spec_root')

    after_index = own_mod.build_knowledge_index(api, after_repo, ws, open_q_extractor=extract_open_questions)
    aliases = after_index.get('term_aliases') or {}

    def collect_files(root_dir: Path, spec_dir: Path) -> dict[str, Path]:
        res = {}
        for p in sorted(spec_dir.rglob('*.md')):
            if p.is_file() and not p.is_symlink() and p.name not in {'AGENTS.md', 'AGENTS.override.md', 'CLAUDE.md'}:
                res[p.relative_to(root_dir).as_posix()] = p
        return res

    before_files = collect_files(before_repo, before_spec)
    after_files = collect_files(after_repo, after_spec)
    all_rels = sorted(set(before_files) | set(after_files))

    after_docs = {}
    id_to_rel = {}
    sha_after = {}
    for rel, p in after_files.items():
        raw = p.read_text(encoding='utf-8')
        sha_after[rel] = hashlib.sha256(raw.encode('utf-8')).hexdigest()
        body, raw_meta, _ = sync_mod.split_body_meta(raw)
        meta_ok = True
        try:
            meta = json.loads(raw_meta) if raw_meta else {}
        except ValueError:
            meta = {}
            meta_ok = False
        parsed = sections_mod.parse_document(validator, raw)
        anchors_set, _ = validator.anchors(raw)
        after_docs[rel] = {
            'rel': rel,
            'path': p,
            'raw': raw,
            'body': body,
            'meta': meta,
            'meta_ok': meta_ok,
            'parsed': parsed,
            'anchors': anchors_set,
        }
        aid = meta.get('artifact_id')
        if isinstance(aid, str) and aid:
            id_to_rel[aid] = rel

    changed_owners = []
    changed_epics = []
    changed_rels: set[str] = set()
    changed_ids_by_rel: dict[str, set[str]] = defaultdict(set)
    changed_terms_by_rel: dict[str, set[str]] = defaultdict(set)
    removed_anchors_by_rel: dict[str, set[str]] = defaultdict(set)
    modality_warnings = []
    unchanged_rels = []

    for rel in all_rels:
        b_raw = before_files[rel].read_text(encoding='utf-8') if rel in before_files else ''
        a_raw = after_files[rel].read_text(encoding='utf-8') if rel in after_files else ''
        if b_raw == a_raw:
            unchanged_rels.append(rel)
            continue

        changed_rels.add(rel)
        b_body, _, _ = sync_mod.split_body_meta(b_raw)
        a_body, _, _ = sync_mod.split_body_meta(a_raw)
        diff = list(difflib.unified_diff(
            b_body.splitlines(), a_body.splitlines(),
            fromfile=f"before/{Path(rel).name}", tofile=f"after/{Path(rel).name}", n=1, lineterm='',
        ))
        added = [d[1:] for d in diff if d.startswith('+') and not d.startswith('+++')]
        removed = [d[1:] for d in diff if d.startswith('-') and not d.startswith('---')]

        a_info = after_docs.get(rel)
        owned_by_rel = set()
        if a_info:
            if isinstance(a_info['meta'].get('artifact_id'), str):
                owned_by_rel.add(a_info['meta']['artifact_id'])
                changed_ids_by_rel[rel].add(a_info['meta']['artifact_id'])
            for did in (a_info['meta'].get('defined_ids') or []):
                if isinstance(did, str):
                    owned_by_rel.add(did)
            owned_by_rel.update(a_info['parsed']['id_index'].keys())
        for line_chg in added + removed:
            c_feats = own_mod.extract_concepts_and_actions(line_chg)
            c_terms, _ = _expand_feature_aliases(c_feats, aliases)
            changed_terms_by_rel[rel].update(c_terms)
            for tok in re.findall(r'\b(?:(?:CAP|EPIC|BR|AC|DEC|ASM|CST|REQ)-[A-Z]+-\d+|CTL\d+|ACC\d+|Q-CAP\d+-\d+)\b', line_chg):
                if tok in owned_by_rel:
                    changed_ids_by_rel[rel].add(tok)
        if b_raw and a_raw:
            b_anc, _ = validator.anchors(b_raw)
            a_anc = a_info['anchors'] if a_info else set()
            removed_anchors_by_rel[rel] = b_anc - a_anc

        # Modality changes need review even when a DEC is mentioned (`P0-04`)
        rem_markers = {m.group(0).casefold() for r in removed for m in PROPOSAL_MARKERS_RE.finditer(r)}
        add_markers = {m.group(0).casefold() for a in added for m in PROPOSAL_MARKERS_RE.finditer(a)}
        dropped = sorted(rem_markers - add_markers)
        if dropped:
            modality_warnings.append({'file': rel, 'dropped_status_markers': dropped})

        entry = {
            'path': rel,
            'artifact_id': a_info['meta'].get('artifact_id') if a_info else None,
            'body_changed': b_body != a_body,
            'metadata_only': b_body == a_body,
            'added_count': len(added),
            'removed_count': len(removed),
            'touched_ids': sorted(changed_ids_by_rel[rel]),
            'removed_anchors': sorted(removed_anchors_by_rel[rel]),
            'diff_excerpt': '\n'.join(diff[:36]) if diff else '(Metadata-only update)',
        }
        if layout_mod.is_epic_rel(rel, a_info['meta'] if a_info else None, layout_paths):
            changed_epics.append(entry)
        else:
            changed_owners.append(entry)

    all_changed_global_ids = {
        gid for s in changed_ids_by_rel.values() for gid in s
        if not gid.startswith(('CTL', 'ACC'))
    }

    impacted_verify = []
    impacted_inherited = []
    no_direct_dep = []
    unassessed = []

    for rel in unchanged_rels:
        info = after_docs.get(rel)
        if not info:
            continue
        meta = info['meta']
        is_domain_doc = layout_mod.is_domain_rel(rel, layout_paths)
        is_proto_companion = layout_mod.is_prototype_rel(rel, layout_paths)
        is_index_or_readme = Path(rel).name.lower() in {'readme.md', 'index.md'}

        if not is_domain_doc and not is_proto_companion and not is_index_or_readme:
            if not info['meta_ok'] or not meta or not meta.get('kind'):
                unassessed.append({'path': rel, 'reason': 'missing_or_invalid_metadata'})
                continue
            if meta.get('kind') == 'Epic':
                parents = [
                    t for t in (meta.get('trace_links') or [])
                    if isinstance(t, dict) and t.get('relation') == 'parent' and isinstance(t.get('id'), str)
                ]
                if not parents:
                    unassessed.append({'path': rel, 'artifact_id': meta.get('artifact_id'), 'reason': 'epic_missing_parent_trace_link'})
                    continue
                if any(p['id'] not in id_to_rel for p in parents):
                    unassessed.append({'path': rel, 'artifact_id': meta.get('artifact_id'), 'reason': f"unresolved_parent:{parents[0]['id']}"})
                    continue

        verify_reasons = []
        inherit_reasons = []
        linked_changed_targets: set[str] = set()
        broken_dep = None
        parent_rel_for_scoped = None

        for tl in (meta.get('trace_links') or []):
            if not isinstance(tl, dict):
                continue
            tid = tl.get('id')
            tpath = tl.get('path')
            target_rel = None
            frag = None
            if isinstance(tpath, str) and tpath.strip():
                ps = urlsplit(tpath.strip())
                frag = validator.normalize_fragment(ps.fragment) if ps.fragment else None
                if ps.path:
                    resolved = (info['path'].parent / unquote(ps.path)).resolve()
                    if resolved.is_file() and resolved.is_relative_to(after_repo):
                        target_rel = resolved.relative_to(after_repo).as_posix()
                    else:
                        broken_dep = f"missing_trace_path:{tpath}"
            if not target_rel and isinstance(tid, str) and tid in id_to_rel:
                target_rel = id_to_rel[tid]
            if tl.get('relation') == 'parent' and target_rel:
                parent_rel_for_scoped = target_rel

            if target_rel and target_rel in changed_rels:
                linked_changed_targets.add(target_rel)
                binding = tl.get('binding') or 'live'
                pinned_sha = tl.get('sha256')
                if binding == 'snapshot' or (pinned_sha and sha_after.get(target_rel) != pinned_sha):
                    verify_reasons.append(f"pinned `{binding}` trace_link to changed `{tid or target_rel}` requires re-verification")
                elif frag and frag in removed_anchors_by_rel.get(target_rel, set()):
                    verify_reasons.append(f"inbound anchor `#{frag}` on `{target_rel}` was removed/renamed")
                elif tl.get('relation') == 'verifies':
                    verify_reasons.append(f"verifies changed `{tid or target_rel}`")
                else:
                    inherit_reasons.append(f"live `{tl.get('relation', 'depends-on')}` link to changed `{tid or Path(target_rel).name}`")

        if broken_dep and not verify_reasons and not inherit_reasons:
            unassessed.append({'path': rel, 'artifact_id': meta.get('artifact_id'), 'reason': broken_dep})
            continue

        for ev in (meta.get('evidence') or []):
            if not isinstance(ev, dict) or not isinstance(ev.get('path'), str):
                continue
            ps = urlsplit(ev['path'].strip())
            if not ps.path:
                continue
            resolved = (info['path'].parent / unquote(ps.path)).resolve()
            if resolved.is_file() and resolved.is_relative_to(after_repo):
                ev_rel = resolved.relative_to(after_repo).as_posix()
                if ev_rel in changed_rels and ev.get('sha256') and hashlib.sha256(resolved.read_bytes()).hexdigest() != ev['sha256']:
                    verify_reasons.append(f"stale SHA-256 evidence pin on `{ev_rel}`")

        verif_ranges = [
            (n['start'], n['end']) for n in (
                sections_mod.resolve_sections(info['parsed'], 'E14')
                + sections_mod.resolve_sections(info['parsed'], 'C07')
            )
        ]
        rule_ranges = [
            (n['start'], n['end']) for n in (
                sections_mod.resolve_sections(info['parsed'], 'E05')
                + sections_mod.resolve_sections(info['parsed'], 'C05')
            )
        ]

        def in_ranges(line_no: int, rngs: list[tuple[int, int]]) -> bool:
            return any(s <= line_no <= e for s, e in rngs)

        for ln_no, raw_ln in enumerate(info['parsed']['lines'][:info['parsed']['max_line']], 1):
            for _, href in LINK_RE.findall(raw_ln):
                ps = urlsplit(href.strip())
                if ps.scheme in {'http', 'https', 'mailto'} or not ps.path:
                    continue
                resolved = (info['path'].parent / unquote(ps.path)).resolve()
                if not resolved.is_file() or not resolved.is_relative_to(after_repo):
                    continue
                t_rel = resolved.relative_to(after_repo).as_posix()
                if t_rel not in changed_rels:
                    continue
                linked_changed_targets.add(t_rel)
                frag = validator.normalize_fragment(ps.fragment) if ps.fragment else None
                if frag and frag in removed_anchors_by_rel.get(t_rel, set()):
                    verify_reasons.append(f"L{ln_no}: broken `#anchor` (`#{frag}`) to changed `{Path(t_rel).name}`")
                elif in_ranges(ln_no, verif_ranges):
                    verify_reasons.append(f"L{ln_no}: AC/C07 verification directly cites changed `{Path(t_rel).name}`")
                else:
                    inherit_reasons.append(f"links to changed owner `{Path(t_rel).name}`")

            for gid in re.findall(r'\b(?:(?:CAP|EPIC|BR|AC|DEC|ASM|CST|REQ)-[A-Z]+-\d+|Q-CAP\d+-\d+)\b', raw_ln):
                if gid in all_changed_global_ids and gid != meta.get('artifact_id'):
                    if in_ranges(ln_no, verif_ranges):
                        verify_reasons.append(f"L{ln_no}: AC/C07 verifies modified `{gid}`")
                    else:
                        inherit_reasons.append(f"cites modified `{gid}`")

            if parent_rel_for_scoped and parent_rel_for_scoped in changed_rels:
                parent_touched_ctls = {x for x in changed_ids_by_rel[parent_rel_for_scoped] if x.startswith(('CTL', 'ACC'))}
                for sub_ctl in re.findall(r'\b(?:CTL|ACC)\d+\b', raw_ln):
                    if sub_ctl in parent_touched_ctls:
                        if in_ranges(ln_no, verif_ranges):
                            verify_reasons.append(f"L{ln_no}: AC/C07 verifies modified parent control `{sub_ctl}`")
                        elif in_ranges(ln_no, rule_ranges):
                            # P1-05: If Epic E05 writes local rule prose around the modified parent CTL (beyond pure inheritance citation), require verification for local override risk!
                            ln_feats = own_mod.extract_concepts_and_actions(raw_ln)
                            if ln_feats['polarity'] != 'NEUTRAL' and len(_clean_inline(raw_ln)) > 65:
                                verify_reasons.append(f"L{ln_no}: local E05/C05 rule restates or specializes modified `{sub_ctl}` — verify no override conflict")
                            else:
                                inherit_reasons.append(f"inherits modified parent control `{sub_ctl}`")
                        else:
                            inherit_reasons.append(f"inherits modified parent control `{sub_ctl}`")

        # P1-05: Check if a live-inheriting Epic has local E05 rules defining opposing/overlapping terms on modified upstream concepts
        if inherit_reasons and not verify_reasons and linked_changed_targets:
            e05_local_txt = sections_mod.resolve_section_text(info['parsed'], 'E05')
            if e05_local_txt:
                loc_feats = own_mod.extract_concepts_and_actions(e05_local_txt)
                loc_terms, _ = _expand_feature_aliases(loc_feats, aliases)
                mod_terms = set().union(*(changed_terms_by_rel[tr] for tr in linked_changed_targets))
                if len(loc_terms & mod_terms) >= 3:
                    verify_reasons.append('local E05 rules share >=3 explicit concepts with modified upstream lines — verify local specialization compatibility')

        if verify_reasons:
            impacted_verify.append({
                'path': rel,
                'artifact_id': meta.get('artifact_id'),
                'reasons': sorted(dict.fromkeys(verify_reasons))[:4],
            })
        elif inherit_reasons:
            impacted_inherited.append({
                'path': rel,
                'artifact_id': meta.get('artifact_id'),
                'reasons': sorted(dict.fromkeys(inherit_reasons))[:4],
            })
        else:
            no_direct_dep.append({
                'path': rel,
                'artifact_id': meta.get('artifact_id'),
                'basis': 'no_direct_link_or_cited_id_in_scanned_graph',
            })

    payload = {
        'view': 'change-v3',
        'classification_basis': 'direct_trace_links_markdown_links_and_cited_ids',
        'total_spec_files': len(all_rels),
        'buckets': {
            'changed_count': len(changed_owners) + len(changed_epics),
            'changed_owners_count': len(changed_owners),
            'changed_epics_count': len(changed_epics),
            'impacted_inherited_count': len(impacted_inherited),
            'impacted_verification_required_count': len(impacted_verify),
            'no_direct_dependency_found_count': len(no_direct_dep),
            'unrelated_count': len(no_direct_dep),  # backward-compatible key alias; semantics clarified by classification_basis
            'unassessed_count': len(unassessed),
        },
        'modality_warnings': modality_warnings,
        'changed_owners': changed_owners,
        'changed_epics': changed_epics,
        'impacted_inherited': impacted_inherited,
        'impacted_verification_required': impacted_verify,
        'no_direct_dependency_found': no_direct_dep,
        'unrelated': no_direct_dep,
        'unassessed': unassessed,
    }
    if fmt == 'json':
        return payload

    b = payload['buckets']
    md = [
        '# Change Review View v3 (5-Bucket Dependency & Pin Impact Summary)',
        '',
        '| Nhóm phân loại tác động (`5 Buckets`) | Số tệp | Căn cứ & Ý nghĩa đối với Engineer / QA |',
        '|---|---:|---|',
        f"| **1. `Changed` (Sửa trực tiếp)** | **{b['changed_count']}** | `{b['changed_owners_count']}` nguồn sở hữu dùng chung + `{b['changed_epics_count']}` Epic đổi nội dung |",
        f"| **2. `Impacted, inherited` (`0` dòng sửa — Kế thừa trực tiếp)** | **{b['impacted_inherited_count']}** | Liên kết `live` tới nguồn vừa đổi, không gãy pin/anchor và không phát hiện quy tắc ghi đè cục bộ |",
        f"| **3. `Impacted, verification required` (`0` dòng sửa — Cần kiểm chứng lại)** | **{b['impacted_verification_required_count']}** | Có ghim `sha256`/`snapshot`, gãy `#anchor`, có `AC`/`C07` hoặc quy tắc cục bộ giao cắt với vùng vừa sửa |",
        f"| **4. `No direct dependency found` (Không phát hiện liên kết trực tiếp)** | **{b['no_direct_dependency_found_count']}** | Không có `trace_links`, Markdown link hoặc mã ID tham chiếu trực tiếp tới tệp vừa đổi trong phạm vi quét |",
        f"| **5. `Unassessed` (Chưa đủ metadata/liên kết để kết luận)** | **{b['unassessed_count']}** | Tệp thiếu metadata chuẩn hoặc đứt đường dẫn cha, cần kiểm tra thủ công nếu liên quan |",
        f"| **⚠️ Cảnh báo leo thang trạng thái (`Modality Guard`)** | **{len(modality_warnings)}** | Phát hiện dòng sửa làm rơi nhãn `[Đề xuất]` / `ASM` mà chưa có `DEC` hợp lệ cùng chủ đề |",
        '',
    ]

    if modality_warnings:
        md.append('## 🔴 Cảnh báo Thay đổi Mức độ Xác nhận (`Modality Escalation Guard`)')
        for w in modality_warnings:
            md.append(f"- **`{w['file']}`:** Mất nhãn trạng thái `{', '.join(w['dropped_status_markers'])}` mà chưa có `DEC` hợp lệ cùng chủ đề — cần xác nhận lại thẩm quyền.")
        md.append('')

    if changed_owners:
        md.append('## 1A. Thay đổi tại Nguồn Sở hữu Dùng chung (`Domain` / `CAP` / `DEC` / `CST` / `ASM`)')
        for oc in changed_owners:
            md.append(f"### `{oc['path']}` (`+{oc['added_count']} / -{oc['removed_count']}`)")
            md.append(f"```diff\n{oc['diff_excerpt']}\n```")
        md.append('')

    if changed_epics:
        md.append('## 1B. Thay đổi Hành vi Đặc thù tại Epic')
        for ed in changed_epics:
            md.append(f"### `{ed['path']}` (`+{ed['added_count']} / -{ed['removed_count']}`)")
            md.append(f"```diff\n{ed['diff_excerpt']}\n```")
        md.append('')

    if impacted_verify:
        md.append('## 2. 🟠 `Impacted, verification required` (Cần kiểm chứng lại Pin / AC / Quy tắc cục bộ)')
        for iv in impacted_verify:
            lbl = f"`{iv['artifact_id']}` (`{iv['path']}`)" if iv.get('artifact_id') else f"`{iv['path']}`"
            md.append(f"- {lbl}: {'; '.join(iv['reasons'])}")
        md.append('')

    if impacted_inherited:
        md.append('## 3. 🔵 `Impacted, inherited` (`0` dòng sửa — Kế thừa qua liên kết `live`)')
        for ii in impacted_inherited:
            lbl = f"`{ii['artifact_id']}` (`{ii['path']}`)" if ii.get('artifact_id') else f"`{ii['path']}`"
            md.append(f"- {lbl}: {'; '.join(ii['reasons'])}")
        md.append('')

    if unassessed:
        md.append('## 4. ⚪ `Unassessed` (Chưa đủ Metadata / Liên kết cha để phân loại tự động)')
        for ua in unassessed[:20]:
            md.append(f"- `{ua['path']}` — lý do: `{ua['reason']}`")
        if len(unassessed) > 20:
            md.append(f"- *(và {len(unassessed) - 20} tệp khác)*")
        md.append('')

    md.append(f"## 5. `No direct dependency found` (`{len(no_direct_dep)}` tệp không có liên kết trực tiếp trong đồ thị đã quét)")
    return '\n'.join(md).rstrip() + '\n'


def _resolve_doc_path(api, repo: Path, ws: dict, target: str | None, file_arg: str | None) -> Path:
    if file_arg:
        p = api['relative'](repo, file_arg)
        if not p.is_file():
            raise api['KitError']('Target Markdown file not found: ' + file_arg)
        return p
    if not target:
        raise api['KitError']('Specify --target <ARTIFACT-ID> or --file <repo-relative-path>')
    spec_root = api['relative'](repo, ws['spec_root'])
    matches = []
    for p in sorted(spec_root.rglob('*.md')):
        if not p.is_file() or p.is_symlink():
            continue
        if p.name.startswith(target + '-') or p.stem == target:
            matches.append(p)
            continue
        meta = api['metadata'](p.read_text(encoding='utf-8'))
        if meta and meta.get('artifact_id') == target:
            matches.append(p)
    if len(matches) != 1:
        raise api['KitError'](f"Cannot uniquely locate target {target} (matches={len(matches)})")
    return matches[0]


def run(api, args):
    repo = args.repo.resolve()
    cfg = api['load_config'](repo, args.config)
    ws = api['select_stream'](cfg, args.workstream)
    vkind = args.view
    fmt = getattr(args, 'format', 'markdown')

    if vkind != 'test' and (getattr(args,'test_choices',None) or getattr(args,'test_restyle',False) or getattr(args, 'test_design', None) or getattr(args, 'test_run', None) or getattr(args, 'test_hub', None) or getattr(args, 'test_notes', False) or getattr(args, 'test_baseline', None)):
        raise ValueError('--test-design and --test-run require --view test')
    if vkind == 'test':
        if args.file or not args.target or args.before or args.before_repo or args.ai_review or args.emit_review_packet:
            raise ValueError('Use --target for test review, without other view inputs')
        path = _resolve_doc_path(api, repo, ws, args.target, None)
        return api['support']('test_review').run(api, args, repo, path, ws)
    if vkind == 'change':
        before_repo = args.before_repo.resolve() if getattr(args, 'before_repo', None) else None
        return render_change_review_view(api, repo, ws, before_repo=before_repo, fmt=fmt)

    doc_path = _resolve_doc_path(api, repo, ws, getattr(args, 'target', None), getattr(args, 'file', None))
    before_file = None
    if getattr(args, 'before', None):
        try:
            cand = api['relative'](repo, args.before)
            if cand.is_file():
                before_file = cand
        except api['KitError']:
            pass
        if before_file is None:
            ext = Path(args.before).resolve()
            if ext.is_file():
                before_file = ext
            else:
                raise api['KitError']('Baseline --before file not found: ' + str(args.before))

    if getattr(args, 'emit_review_packet', False):
        return build_review_packet(api, repo, ws, doc_path, before_path=before_file)

    ai_review_path = args.ai_review.resolve() if getattr(args, 'ai_review', None) else None

    if vkind == 'decision':
        return render_decision_view(
            api, repo, ws, doc_path, before_path=before_file, ai_review_path=ai_review_path, fmt=fmt
        )
    if vkind == 'spec':
        txt = render_spec_view(api, doc_path)
        return {'view': 'spec', 'file': doc_path.relative_to(repo).as_posix(), 'markdown': txt} if fmt == 'json' else txt
    if vkind == 'compiled':
        txt = render_compiled_view(api, repo, ws, doc_path)
        return {'view': 'compiled', 'file': doc_path.relative_to(repo).as_posix(), 'markdown': txt} if fmt == 'json' else txt
    raise api['KitError']('Unknown view: ' + str(vkind))
