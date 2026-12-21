"""Flow Evidence Extractor, Evidence Graph Builder, Group A-D Flow Integrity Validator & Mermaid Renderer (`kit_flow_view.py` — RC4.6).

Four-Stage Architecture (Zero-Fabrication & Pure Renderer Guarantee):
  1. `extract_flow_evidence(...)` — Markdown-surface-invariant parser for `E03` prose, bullets, headings, tables & Mermaid.
     Extracts positive transitions (`polarity: "POSITIVE"`), explicit negations (`polarity: "NEGATIVE"`), and unresolved/pending
     transitions (`polarity: "UNRESOLVED"`), while distinguishing Spec omissions from Parser limitations (`Group D`).
  2. `build_evidence_graph(...)` — Enforces the 6-Tier Evidence Priority Ladder centrally at edge registration:
       Tier 1: Cross-source / Polarity Conflict (`CONFLICT` -> RED)
       Tier 2: Explicit Negation (`NEGATIVE` -> blocks Tier 5 `DERIVED` & Tier 6 `SUGGESTED`, conflicts with unconditional Tier 4)
       Tier 3: Unresolved / Pending (`UNRESOLVED` -> blocks Tier 5 `DERIVED` so gaps stay visible)
       Tier 4: Explicit Positive (`EXPLICIT` -> drawn on graph)
       Tier 5: Documented Project Convention (`DERIVED` via `CONV-FLOW-SEQ-01`, `CONV-FLOW-SINGLE-OUT-02` ONLY when unblocked)
       Tier 6: Isolated AI/Kit Suggestion (`SUGGESTED` -> stored strictly in `suggestions`, NEVER added to `edges`)
  3. `validate_flow_integrity(...)` — Checks Groups A (Structural Missing), B (Graph Defects & Warnings), C (Cross-Source Conflicts),
     and D (Kit Verification Limits), assigning Level 1–4 Autonomy Triage (`autonomy_level: 1..4`) to every issue.
  4. `Review Model` -> Pure Renderers (`render_flow_mermaid`, and `kit_flow_html.render_flow_decision_html`).
"""
from __future__ import annotations
import importlib.util
from pathlib import Path
import re

_HTML_MOD = None


def _load_html_renderer():
    global _HTML_MOD
    if _HTML_MOD is None:
        p = Path(__file__).resolve().with_name('kit_flow_html.py')
        spec = importlib.util.spec_from_file_location('crm_flow_html', p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _HTML_MOD = mod
    return _HTML_MOD


STEP_HEADING_RE = re.compile(r'^(#{3,5})\s+(STP\d{2,3})\b\s*[—–:.-]?\s*(.*?)\s*$', re.I)
STEP_BULLET_RE = re.compile(r'^\s*(?:[-*+]|\d+\.)\s+(STP\d{2,3})\b\s*([—–:.-]?)\s*(.*)$', re.I)
STEP_TABLE_RE = re.compile(r'^\|\s*(STP\d{2,3})\s*\|\s*([^|]+)\|(.*)$', re.I)

BRANCH_HEADING_RE = re.compile(r'^(#{3,5})\s+(B\d{2,3})\b\s*[—–:.-]?\s*(.*?)\s*$', re.I)
BRANCH_BULLET_RE = re.compile(r'^\s*(?:[-*+]|\d+\.)\s+(B\d{2,3})\b\s*([—–:.-]?)\s*(.*)$', re.I)
BRANCH_TABLE_RE = re.compile(r'^\|\s*(B\d{2,3})\s*\|\s*([^|]+)\|(.*)$', re.I)

OUT_HEADING_RE = re.compile(r'^(#{3,5})\s+(OUT\d{2,3})\b\s*[—–:.-]?\s*(.*?)\s*$', re.I)
OUT_BULLET_RE = re.compile(r'^\s*(?:[-*+]|\d+\.)\s+(OUT\d{2,3})\b\s*([—–:.-]?)\s*(.*)$', re.I)
OUT_TABLE_RE = re.compile(r'^\|\s*(OUT\d{2,3})\s*\|\s*([^|]+)\|(.*)$', re.I)

FLOW_TOKEN_RE = re.compile(r'\b(STP\d{2,3}|B\d{2,3}|OUT\d{2,3})\b')
FLOW_RANGE_RE = re.compile(r'\b(STP|B|OUT)(\d{2,3})\s*[–—-]\s*(?:(STP|B|OUT))?(\d{2,3})\b', re.I)

# Directional prose cues (matched on Markdown-normalized clauses)
CUE_TO_STP_RE = re.compile(
    r'(?P<verb>chuyển\s+(?:thẳng\s+|tiếp\s+|bước\s+)?(?:sang|tới|đến|qua)|đi\s+(?:tiếp\s+)?(?:sang|tới|đến|qua)'
    r'|tiếp\s+tục\s+(?:sang|tới|tại|ở|qua)|quay\s+(?:lại|về)|trở\s+(?:lại|về)|lặp\s+lại'
    r'|tải\s+lại[^\n.;]{0,25}?(?:tại|về)|->|→)\s*'
    r'(?P<id>STP\d{2,3})(?:\s*(?P<disj>hoặc|hay)\s*(?P<id2>STP\d{2,3}))?\b',
    re.I,
)
CUE_TO_OUT_RE = re.compile(
    r'(?P<verb>kết\s+thúc\s+(?:luồng\s+)?(?:tại|ở|theo|với|bằng)|trả\s+(?:về|kết\s+quả\s+theo|theo)'
    r'|dẫn\s+(?:tới|đến)|đạt(?:\s+kết\s+quả)?|theo\s+kết\s+quả|theo\s+(?=OUT\d)|ghi\s+nhận|tạm\s+lưu|->|→)\s*'
    r'(?P<id>OUT\d{2,3})(?:\s*(?P<disj>hoặc|hay)\s*(?P<id2>OUT\d{2,3}))?\b',
    re.I,
)
CUE_TO_BRANCH_RE = re.compile(
    r'(?P<verb>đi(?:\s+theo)?|rẽ(?:\s+sang|\s+nhánh)?|chuyển(?:\s+sang)?|xử\s+lý\s+theo|áp\s+dụng(?:\s+nhánh)?'
    r'|qua(?:\s+nhánh)?|nhánh\s*:|->|→)\s*(?:\[)?(?P<id>B\d{2,3})\b',
    re.I,
)
CUE_FROM_STEP_IN_BRANCH_RE = re.compile(
    r'(?:tại|ở|từ|bước\s+gốc\s*:?|từ\s+bước\s*:?)\s*([^.;\n]{1,90})',
    re.I,
)
PAREN_TRAILING_OUT_RE = re.compile(r'\(\s*(OUT\d{2,3})\s*\)\s*\.?\s*$', re.I)

# Unresolved vs strict negation markers
UNRESOLVED_PREFIX_RE = re.compile(
    r'\b(?:chưa\s+xác\s+định|chưa\s+rõ|chưa\s+chốt|cần\s+chốt|chờ\s+xác\s+nhận|chờ\s+chốt|đang\s+bỏ\s+ngỏ|còn\s+bỏ\s+ngỏ|còn\s+mở|còn\s+thiếu\s+đặc\s+tả|tbd|todo)\b',
    re.I,
)
NEGATION_PREFIX_RE = re.compile(
    r'\b(?:không(?:\s+được|\s+cho\s+phép|\s+thể|\s+tự\s+động)?|chưa(?:\s+thể)?|cấm|tránh|ngoài|trừ\s+khi'
    r'|thay\s+thế(?:\s+cho)?|thay\s+cho|trước\s+đây|đã\s+bỏ|bỏ\s+qua|không\s+còn)\b',
    re.I,
)
HISTORICAL_CLAUSE_RE = re.compile(
    r'\b(?:trước\s+đây|hiện\s+đã\s+bỏ|đã\s+bỏ|đã\s+loại\s+bỏ|không\s+còn\s+dùng|không\s+còn\s+sử\s+dụng)\b',
    re.I,
)
REPLACEMENT_BETWEEN_RE = re.compile(
    r'\b(?P<new>(?:STP|B|OUT)\d{2,3})\s+(?:thay\s+thế(?:\s+cho)?|thay\s+cho)\s+(?P<old>(?:STP|B|OUT)\d{2,3})\b',
    re.I,
)
CONDITION_CUE_RE = re.compile(
    r'\b(chỉ\s+[^\n.;]{0,40}?\s+nếu\s+[^\n.;]+|chỉ\s+khi\s+[^\n.;]+|nếu\s+[^\n.;]+|khi\s+[^\n.;]+|trường\s+hợp\s+[^\n.;]+)',
    re.I,
)

# Category-wide negation & unresolved cues on a step/branch
STEP_WIDE_NEGATION_RE = re.compile(
    r'\b(?:không\s+(?:đi\s+tiếp|chuyển\s+bước(?:\s+tiếp(?:\s+theo)?)?|chuyển\s+sang\s+bước\s+(?:tiếp|kế))|dừng\s+luồng|ngừng\s+luồng)\b',
    re.I,
)
OUT_WIDE_NEGATION_RE = re.compile(
    r'\b(?:không\s+(?:ghi\s+kết\s+quả|tạo\s+kết\s+quả|trả\s+kết\s+quả|kết\s+thúc\s+luồng(?:\s+tại\s+đây)?|sinh\s+kết\s+quả))\b',
    re.I,
)
UNRESOLVED_OUTCOME_CLAUSE_RE = re.compile(
    r'(?:'
    r'\b(?:chưa\s+xác\s+định|chưa\s+rõ|chưa\s+chốt|cần\s+chốt|chờ\s+xác\s+nhận|chờ\s+chốt|đang\s+bỏ\s+ngỏ|còn\s+bỏ\s+ngỏ|còn\s+thiếu\s+đặc\s+tả)\s+'
    r'(?:được\s+)?(?:kết\s+quả|đầu\s+ra|trạng\s+thái\s+kết\s+thúc|đích(?:\s+kết\s+thúc)?|hậu\s+điều\s+kiện|postcondition)'
    r'|\b(?:kết\s+quả|đầu\s+ra|trạng\s+thái\s+kết\s+thúc|đích\s+kết\s+thúc)\s+(?:đang\s+|vẫn\s+|hiện\s+)?'
    r'(?:chưa\s+xác\s+định|chưa\s+rõ|chưa\s+chốt|cần\s+chốt|chờ\s+xác\s+nhận|còn\s+mở|bỏ\s+ngỏ|tbd)\b'
    r')',
    re.I,
)
UNRESOLVED_NEXT_STEP_CLAUSE_RE = re.compile(
    r'(?:'
    r'\b(?:chưa\s+xác\s+định|chưa\s+rõ|chưa\s+chốt|cần\s+chốt|chờ\s+xác\s+nhận|đang\s+bỏ\s+ngỏ|còn\s+thiếu\s+đặc\s+tả)\s+'
    r'(?:bước\s+(?:tiếp(?:\s+theo)?|kế(?:\s+tiếp)?)|hướng\s+(?:đi\s+tiếp|chuyển\s+bước)|luồng\s+đi\s+tiếp|chuyển\s+tiếp)'
    r'|\b(?:bước\s+(?:tiếp(?:\s+theo)?|kế(?:\s+tiếp)?)|luồng\s+đi\s+tiếp)\s+(?:đang\s+|vẫn\s+|hiện\s+)?'
    r'(?:chưa\s+xác\s+định|chưa\s+rõ|chưa\s+chốt|cần\s+chốt|chờ\s+xác\s+nhận|còn\s+mở|tbd)\b'
    r')',
    re.I,
)
STANDALONE_UNRESOLVED_CLAUSE_RE = re.compile(
    r'^\s*(?:chưa\s+xác\s+định|chưa\s+rõ|còn\s+thiếu\s+đặc\s+tả|đang\s+bỏ\s+ngỏ|tbd|todo)\s*\.?\s*$',
    re.I,
)

TERMINAL_STEP_CUE_RE = re.compile(r'\b(?:kết\s+thúc\s+luồng|dừng\s+luồng|không\s+đi\s+tiếp)\b', re.I)
ERROR_OUTCOME_CUE_RE = re.compile(r'\b(?:từ\s+chối|lỗi|thất\s+bại|hủy|huỷ|rollback|rejected|denied|failed|cancelled)\b', re.I)
EXPLICIT_EXCEPTION_ABORT_RE = re.compile(
    r'(?:\b(?:401|403|404|409|422|500|forbidden|unauthorized|err_[a-z0-9_]+|fallback)\b'
    r'|không\s+dẫn\s+tới\s+out\d+|từ\s+chối\s+truy\s+cập|rollback\s+toàn\s+bộ|không\s+gọi\s+api|không\s+lưu\s+giao\s+dịch'
    r'|rời\s+form|đóng\s+(?:popup|drawer)|giữ\s+(?:nguyên\s+dữ\s+liệu|popup|drawer)|không\s+mở\s+popup|quay\s+lại\s+drawer'
    r'|điều\s+hướng\s+sang|mở\s+(?:popup|luồng|epic-)|(?:->|→)\s*epic-[a-z]+-\d+|tiếp\s+theo\s+uc-'
    r'|chuyển\s+sang\s+các\s+tab|grid\s+rỗng|tải\s+file\s+lỗi)',
    re.I,
)
OPEN_BRANCH_GAP_RE = re.compile(r'(?:cần\s+chốt\s+tại|còn\s+thiếu\s+đặc\s+tả)', re.I)

AUTONOMY_HANDLERS = {
    1: 'Mức 1 · AI tự truy xuất từ nguồn sở hữu',
    2: 'Mức 2 · AI/Kit suy diễn theo Standard',
    3: 'Mức 3 · AI/Kit tự sửa kỹ thuật/cú pháp',
    4: 'Mức 4 · Cần Engineer / BA / PO quyết định',
}


def _strip_md_surface(text: str) -> str:
    """Normalize inline Markdown wrappers (links, backticks, bold/italic, `<br/>`) while preserving clause separators."""
    if not text:
        return ''
    txt = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    txt = re.sub(r'<br\s*/?>', '. ', txt, flags=re.I)
    txt = txt.replace('`', '')
    txt = re.sub(r'\*{1,3}([^*\n]+)\*{1,3}', r'\1', txt)
    txt = txt.replace('**', '')
    txt = re.sub(r'(?<!\w)_{1,3}([^_\n]+)_{1,3}(?!\w)', r'\1', txt)
    return txt


def _clean(text: str) -> str:
    txt = _strip_md_surface(text or '')
    return re.sub(r'\s+', ' ', txt).strip(' |:-')


def _clean_multiline_clauses(lines_seq: list[str]) -> str:
    """Join multi-line prose/sub-bullets while inserting `. ` between lines that lack terminal punctuation."""
    chunks: list[str] = []
    for raw in lines_seq:
        s = raw.strip()
        if not s or s.startswith(('```', '~~~', '<a ')):
            continue
        s = re.sub(r'^\s*(?:[-*+]|\d+\.)\s+', '', s)
        c = _clean(s)
        if not c:
            continue
        if chunks and not chunks[-1].endswith(('.', ';', '!', '?')):
            chunks[-1] = chunks[-1] + '.'
        chunks.append(c)
    return ' '.join(chunks)


def _split_bullet_title_and_body(sep: str, remainder: str) -> tuple[str, str]:
    """Deterministically split a normalized bullet line after `STP01 [sep]` into `(title, summary)` without mid-token truncation."""
    rem = _clean(remainder)
    if not rem:
        return '', ''
    # Pattern 1: `Title — Body` or `Title: Body` when `sep` was `—`/`–`/`-` (e.g. `- STP01 — Tính thuế: Không kết thúc tại OUT02.`)
    if sep in {'—', '–', '-'} and ':' in rem:
        head, tail = rem.split(':', 1)
        if 1 <= len(head.strip()) <= 95:
            return _clean(head), _clean(tail)
    # Pattern 2: `- STP01: Title — Body` or `- STP01: Direct clause...`
    if sep == ':':
        m_dash = re.match(r'^([^.;\n]{2,80}?)\s+[—–]\s+(.+)$', rem)
        if m_dash:
            return _clean(m_dash.group(1)), _clean(m_dash.group(2))
        if ':' in rem:
            head, tail = rem.split(':', 1)
            if 1 <= len(head.strip()) <= 80 and not FLOW_TOKEN_RE.search(head.upper()):
                return _clean(head), _clean(tail)
        # Single-segment `- STP01: Không kết thúc tại OUT02. Kết thúc tại OUT01.` -> avoid duplicating prose in both title and summary!
        first_cl = _split_clauses(rem)[0] if _split_clauses(rem) else rem
        short_t = first_cl[:72] if not FLOW_TOKEN_RE.search(first_cl.upper()) else ''
        return short_t, rem
    # Pattern 3: `- STP01 — Tính thuế. Không kết thúc tại OUT02...` (sentence break after short title)
    if '.' in rem:
        head, tail = rem.split('.', 1)
        if 1 <= len(head.strip()) <= 80 and tail.strip() and not FLOW_TOKEN_RE.search(head.upper()):
            return _clean(head), _clean(tail)
    return rem[:95], ''


def _id_num(code: str) -> int:
    return int(re.sub(r'\D', '', code) or '0')


def _extract_blocks_with_duplicates(e03_txt: str, h_re: re.Pattern, b_re: re.Pattern, t_re: re.Pattern) -> tuple[list[dict], list[dict]]:
    """Extract structured E03 definitions (`STPxx` / `Bxx` / `OUTxx`) invariant to Markdown formatting & report duplicates."""
    if not e03_txt:
        return [], []
    lines = e03_txt.splitlines()
    items: list[dict] = []
    seen_first_line: dict[str, int] = {}
    duplicates: list[dict] = []
    heading_covered_lines: set[int] = set()

    i = 0
    while i < len(lines):
        norm_h = _strip_md_surface(lines[i].strip())
        m = h_re.match(norm_h)
        if not m:
            i += 1
            continue
        lvl = len(m.group(1))
        code = m.group(2).upper()
        title = _clean(m.group(3))
        end = i + 1
        while end < len(lines):
            hm = re.match(r'^(#{2,6})\s+', lines[end].strip())
            if hm and len(hm.group(1)) <= lvl:
                break
            end += 1
        for k in range(i, end):
            heading_covered_lines.add(k)
        body = _clean_multiline_clauses(lines[i + 1:end])
        if code in seen_first_line:
            duplicates.append({'id': code, 'first_line': seen_first_line[code], 'dup_line': i + 1, 'title': title})
        else:
            seen_first_line[code] = i + 1
            items.append({'id': code, 'title': title or code, 'summary': body, 'line': i + 1})
        i = end

    in_fence = False
    for idx_ln, ln in enumerate(lines):
        if ln.strip().startswith(('```', '~~~')):
            in_fence = not in_fence
            continue
        if in_fence or idx_ln in heading_covered_lines:
            continue
        norm_ln = _strip_md_surface(ln)
        m = b_re.match(norm_ln)
        if m:
            code = m.group(1).upper()
            sep = m.group(2) or ''
            title, summary = _split_bullet_title_and_body(sep, m.group(3))
            if code in seen_first_line:
                duplicates.append({'id': code, 'first_line': seen_first_line[code], 'dup_line': idx_ln + 1, 'title': title or code})
            else:
                seen_first_line[code] = idx_ln + 1
                items.append({
                    'id': code,
                    'title': title or code,
                    'summary': summary,
                    'line': idx_ln + 1,
                })
            continue
        # Table rows (`| STP01 | Title | Col2 | Col3 |`) — separate columns with `. ` so clauses never bleed across cells!
        s_strip = norm_ln.strip()
        if s_strip.startswith('|') and not re.match(r'^\|\s*[-:]+', s_strip):
            tm = t_re.match(s_strip)
            if tm:
                code = tm.group(1).upper()
                col1 = _clean(tm.group(2))
                extra_cols = [_clean(c) for c in tm.group(3).split('|') if _clean(c)]
                col_rest = '. '.join(
                    c[:-1] if c.endswith('.') else c
                    for c in extra_cols
                )
                if code in seen_first_line:
                    duplicates.append({'id': code, 'first_line': seen_first_line[code], 'dup_line': idx_ln + 1, 'title': col1[:76]})
                else:
                    seen_first_line[code] = idx_ln + 1
                    items.append({
                        'id': code,
                        'title': col1[:76] or code,
                        'summary': col_rest,
                        'line': idx_ln + 1,
                    })

    items.sort(key=lambda x: _id_num(x['id']))
    return items, duplicates


def _compose_item_prose(item: dict) -> str:
    """Combine `title` and `summary` into clean clauses without duplicating identical text."""
    t = (item.get('title') or '').strip()
    s = (item.get('summary') or '').strip()
    item_id = (item.get('id') or '').upper()
    parts: list[str] = []
    if t and t.upper() != item_id:
        parts.append(t if t.endswith(('.', ';', '!', '?')) else t + '.')
    if s and s != t:
        parts.append(s)
    return ' '.join(parts)


def _extract_meta_line(text: str, label_pattern: str) -> str:
    m = re.search(label_pattern, text, flags=re.I | re.M)
    return _clean(m.group(1)) if m else ''


def _extract_trigger_strict(e03_txt: str) -> str:
    """Extract explicitly authored Trigger from E03 ONLY (zero fallback to E01 goal!)."""
    if not e03_txt:
        return ''
    m = re.search(
        r'^(?:\s*[-*+]\s*)?\**(?:Trigger|Sự\s+kiện\s+kích\s+hoạt|Kích\s+hoạt|Khởi\s+đầu|Điểm\s+bắt\s+đầu)\**\s*(?::|—|–|-)\**\s*([^\n]+)',
        e03_txt,
        flags=re.I | re.M,
    )
    if m and _clean(m.group(1)):
        return _clean(m.group(1))
    mb = re.search(
        r'^(?:\s*[-*+]\s*)?\**(?:Trigger|Sự\s+kiện\s+kích\s+hoạt|Kích\s+hoạt|Khởi\s+đầu)\**\s*:\**\s*\n((?:\s+[-*+]\s+[^\n]+\n?)+)',
        e03_txt,
        flags=re.I | re.M,
    )
    if mb:
        bullets = [_clean(re.sub(r'^\s*[-*+]\s+', '', b)) for b in mb.group(1).strip().splitlines() if b.strip()]
        if bullets:
            return ' / '.join(bullets[:2])
    tm = re.search(
        r'^\|\s*\**(?:Trigger|Sự\s+kiện\s+kích\s+hoạt|Kích\s+hoạt|Khởi\s+đầu)\**\s*\|\s*([^|\n]+)\|',
        e03_txt,
        flags=re.I | re.M,
    )
    if tm:
        return _clean(tm.group(1))
    mm = re.search(r'```mermaid\s*(.*?)```', e03_txt, flags=re.S)
    if mm:
        sm = re.search(r'\bSTART\s*(?:\(\[\s*"?([^"\]]+)"?\s*\]\)|\[\s*"?([^"\]]+)"?\s*\])', mm.group(1))
        if sm:
            return _clean(sm.group(1) or sm.group(2))
    return ''


def _expand_flow_ranges_in_label(text: str) -> list[str]:
    norm = _strip_md_surface(text or '')
    expanded: list[str] = []
    for m in FLOW_RANGE_RE.finditer(norm):
        p1 = m.group(1).upper()
        n1 = int(m.group(2))
        p2 = (m.group(3) or p1).upper()
        n2 = int(m.group(4))
        width = len(m.group(2))
        if p1 == p2 and n1 <= n2 and (n2 - n1) <= 20:
            for k in range(n1, n2 + 1):
                tok = f"{p1}{k:0{width}d}"
                if tok not in expanded:
                    expanded.append(tok)
    for tok in FLOW_TOKEN_RE.findall(norm.upper()):
        if tok not in expanded:
            expanded.append(tok)
    return expanded


def _split_clauses(text: str) -> list[str]:
    """Split normalized prose into semantic clauses without breaking decimal numbers (`3.5`), invariant to backticks/bold/links."""
    if not text:
        return []
    norm = _strip_md_surface(text)
    parts = re.split(
        r'[;\n]+|\.(?!\d)(?:\s+|$)|,\s+(?=(?:nhưng|còn|trái\s+lại|ngược\s+lại|không\s+(?:kết|chuyển|áp|dẫn|trả|đi|qua|dùng)|chưa\s+(?:đạt|xác|rõ|chốt)|chỉ\s+(?:quay|chuyển|áp))\b)',
        norm,
    )
    return [p.strip(' .') for p in parts if p and p.strip(' .')]


def _classify_prefix_polarity(clause: str, match_start: int, *, max_distance: int | None = None) -> str | None:
    """Inspect active predicate prefix before `match_start` and return `'HISTORICAL'`, `'UNRESOLVED'`, `'NEGATIVE'`, or `None`."""
    if HISTORICAL_CLAUSE_RE.search(clause):
        return 'HISTORICAL'
    prefix = clause[:match_start]
    cond_split = re.split(r'\b(?:thì|trước\s+khi|sau\s+khi|rồi|để)\b|,', prefix, flags=re.I)
    local_prefix = cond_split[-1]
    if max_distance is not None and len(local_prefix) > max_distance:
        local_prefix = local_prefix[-max_distance:]
    if UNRESOLVED_PREFIX_RE.search(local_prefix):
        return 'UNRESOLVED'
    if NEGATION_PREFIX_RE.search(local_prefix):
        return 'NEGATIVE'
    return None


def _is_negated_before(clause: str, match_start: int) -> bool:
    return _classify_prefix_polarity(clause, match_start) is not None


def _extract_clause_condition(clause: str) -> str:
    m = CONDITION_CUE_RE.search(clause)
    return _clean(m.group(1))[:60] if m else ''


def _extract_step_prose_transitions(step_id: str, text: str, step_set: set[str], branch_set: set[str], out_set: set[str]) -> dict:
    """Extract positive transitions, explicit `negative_evidence`, and `unresolved_evidence` from a Step's prose."""
    to_stps: list[dict] = []
    to_outs: list[dict] = []
    to_branches: list[str] = []
    negative_ev: list[dict] = []
    unresolved_ev: list[dict] = []
    ambiguous: list[dict] = []
    unverified_mentions: list[dict] = []
    accounted_ids: set[str] = {step_id}

    def record_neg(target: str, cond: str, cl: str):
        rec = {
            'from': step_id,
            'to': target,
            'polarity': 'NEGATIVE',
            'unconditional': not bool(cond),
            'condition': cond,
            'source': f"E03#{step_id}",
            'clause': cl,
        }
        if not any(x['to'] == target and x['clause'] == cl for x in negative_ev):
            negative_ev.append(rec)

    def record_unres(target: str, cl: str):
        rec = {
            'from': step_id,
            'to': target,
            'polarity': 'UNRESOLVED',
            'source': f"E03#{step_id}",
            'clause': cl,
        }
        if not any(x['to'] == target and x['clause'] == cl for x in unresolved_ev):
            unresolved_ev.append(rec)

    for cl in _split_clauses(text):
        cond = _extract_clause_condition(cl)

        # Category-wide negation / unresolved cues on this step
        if STEP_WIDE_NEGATION_RE.search(cl):
            record_neg('*STP', cond, cl)
        if OUT_WIDE_NEGATION_RE.search(cl):
            record_neg('*OUT', cond, cl)
        if UNRESOLVED_OUTCOME_CLAUSE_RE.search(cl):
            record_unres('*OUT', cl)
        if UNRESOLVED_NEXT_STEP_CLAUSE_RE.search(cl):
            record_unres('*STP', cl)
        if STANDALONE_UNRESOLVED_CLAUSE_RE.match(cl):
            record_unres('*ANY', cl)

        if REPLACEMENT_BETWEEN_RE.search(cl):
            for r_m in REPLACEMENT_BETWEEN_RE.finditer(cl):
                new_tok = r_m.group('new').upper()
                old_tok = r_m.group('old').upper()
                accounted_ids.update((new_tok, old_tok))
                if old_tok in (step_set | branch_set | out_set):
                    record_neg(old_tok, cond, cl)
                if not CUE_TO_OUT_RE.search(cl) and not CUE_TO_STP_RE.search(cl):
                    unverified_mentions.append({'target': new_tok, 'clause': cl})
        if HISTORICAL_CLAUSE_RE.search(cl):
            for tok in FLOW_TOKEN_RE.findall(cl.upper()):
                accounted_ids.add(tok)
                if tok != step_id and tok in (step_set | branch_set | out_set):
                    record_neg(tok, cond, cl)
            continue

        # 1. Directional Step transitions
        for m in CUE_TO_STP_RE.finditer(cl):
            t1 = m.group('id').upper()
            t2 = m.group('id2').upper() if m.group('id2') else None
            accounted_ids.add(t1)
            if t2:
                accounted_ids.add(t2)
            pol = _classify_prefix_polarity(cl, m.start())
            if pol == 'UNRESOLVED':
                for tx in (t1, t2):
                    if tx and tx in step_set and tx != step_id:
                        record_unres(tx, cl)
                continue
            if pol in {'NEGATIVE', 'HISTORICAL'}:
                for tx in (t1, t2):
                    if tx and tx in step_set and tx != step_id:
                        record_neg(tx, cond, cl)
                continue
            if t1 in step_set and t1 != step_id:
                to_stps.append({'to': t1, 'condition': cond, 'clause': cl})
            if t2 and t2 in step_set and t2 != step_id:
                to_stps.append({'to': t2, 'condition': cond, 'clause': cl})
                ambiguous.append({'targets': [t1, t2], 'clause': cl})

        # 2. Directional Outcome transitions
        for m in CUE_TO_OUT_RE.finditer(cl):
            o1 = m.group('id').upper()
            o2 = m.group('id2').upper() if m.group('id2') else None
            accounted_ids.add(o1)
            if o2:
                accounted_ids.add(o2)
            pol = _classify_prefix_polarity(cl, m.start())
            if pol == 'UNRESOLVED':
                for ox in (o1, o2):
                    if ox and ox in out_set:
                        record_unres(ox, cl)
                continue
            if pol in {'NEGATIVE', 'HISTORICAL'}:
                for ox in (o1, o2):
                    if ox and ox in out_set:
                        record_neg(ox, cond, cl)
                continue
            if o1 in out_set:
                to_outs.append({'to': o1, 'condition': cond, 'clause': cl})
            if o2 and o2 in out_set:
                to_outs.append({'to': o2, 'condition': cond, 'clause': cl})
                ambiguous.append({'targets': [o1, o2], 'clause': cl})

        # 3. Directional Branch transitions
        for m in CUE_TO_BRANCH_RE.finditer(cl):
            b1 = m.group('id').upper()
            accounted_ids.add(b1)
            pol = _classify_prefix_polarity(cl, m.start())
            if pol == 'UNRESOLVED':
                if b1 in branch_set:
                    record_unres(b1, cl)
                continue
            if pol in {'NEGATIVE', 'HISTORICAL'}:
                if b1 in branch_set:
                    record_neg(b1, cond, cl)
                continue
            if b1 in branch_set and b1 not in to_branches:
                to_branches.append(b1)

        # 4. Remaining `STPxx` / `Bxx` / `OUTxx` mentions without standard directional verb
        for m_tok in FLOW_TOKEN_RE.finditer(cl.upper()):
            tok = m_tok.group(1)
            if tok in accounted_ids:
                continue
            accounted_ids.add(tok)
            if tok not in out_set and not (tok in step_set and tok != step_id) and tok not in branch_set:
                continue
            pol = _classify_prefix_polarity(cl, m_tok.start(), max_distance=48)
            if pol == 'UNRESOLVED':
                record_unres(tok, cl)
            elif pol in {'NEGATIVE', 'HISTORICAL'}:
                record_neg(tok, cond, cl)
            else:
                unverified_mentions.append({'target': tok, 'clause': cl})

    return {
        'to_stps': to_stps,
        'to_outs': to_outs,
        'to_branches': to_branches,
        'negative_evidence': negative_ev,
        'unresolved_evidence': unresolved_ev,
        'ambiguous': ambiguous,
        'unverified_mentions': unverified_mentions,
    }


def _extract_branch_prose_relations(branch_id: str, text: str, step_set: set[str], out_set: set[str]) -> dict:
    """Extract origin steps, loop targets, outcomes, `negative_evidence`, and `unresolved_evidence` from a Branch's prose."""
    from_stps: list[str] = []
    to_stps: list[dict] = []
    to_outs: list[str] = []
    negative_ev: list[dict] = []
    unresolved_ev: list[dict] = []
    ambiguous: list[dict] = []
    unverified_mentions: list[dict] = []
    accounted_ids: set[str] = {branch_id}

    def record_neg(src: str, dst: str, cond: str, cl: str):
        rec = {
            'from': src,
            'to': dst,
            'polarity': 'NEGATIVE',
            'unconditional': not bool(cond),
            'condition': cond,
            'source': f"E03#{branch_id}",
            'clause': cl,
        }
        if not any(x['from'] == src and x['to'] == dst and x['clause'] == cl for x in negative_ev):
            negative_ev.append(rec)

    def record_unres(src: str, dst: str, cl: str):
        rec = {
            'from': src,
            'to': dst,
            'polarity': 'UNRESOLVED',
            'source': f"E03#{branch_id}",
            'clause': cl,
        }
        if not any(x['from'] == src and x['to'] == dst and x['clause'] == cl for x in unresolved_ev):
            unresolved_ev.append(rec)

    for cl in _split_clauses(text):
        cond = _extract_clause_condition(cl)
        if UNRESOLVED_OUTCOME_CLAUSE_RE.search(cl):
            record_unres(branch_id, '*OUT', cl)
        if UNRESOLVED_NEXT_STEP_CLAUSE_RE.search(cl):
            record_unres(branch_id, '*STP', cl)
        if STANDALONE_UNRESOLVED_CLAUSE_RE.match(cl):
            record_unres(branch_id, '*ANY', cl)

        if HISTORICAL_CLAUSE_RE.search(cl):
            for tok in FLOW_TOKEN_RE.findall(cl.upper()):
                accounted_ids.add(tok)
                if tok in (step_set | out_set):
                    record_neg(branch_id, tok, cond, cl)
            continue
        if REPLACEMENT_BETWEEN_RE.search(cl):
            for r_m in REPLACEMENT_BETWEEN_RE.finditer(cl):
                new_tok = r_m.group('new').upper()
                old_tok = r_m.group('old').upper()
                accounted_ids.update((new_tok, old_tok))
                if old_tok in (step_set | out_set):
                    record_neg(branch_id, old_tok, cond, cl)
                if not CUE_TO_OUT_RE.search(cl):
                    unverified_mentions.append({'target': new_tok, 'clause': cl})

        # Origin steps (`Tại STP02 hoặc STP03`, `Không đủ quyền tại STP01, STP02` -> positive origin; only `không áp dụng/xảy ra tại STP01` is negated!)
        origin_neg_re = re.compile(
            r'(?:không\s+(?:áp\s+dụng|xảy\s+ra|xuất\s+phát|rẽ(?:\s+nhánh)?|kích\s+hoạt|chạy)|ngoài|trừ)\s*$',
            re.I,
        )
        origin_unres_re = re.compile(
            r'(?:chưa\s+xác\s+định|chưa\s+rõ|chưa\s+chốt|cần\s+chốt)\s*(?:bước\s+)?$',
            re.I,
        )
        for om in CUE_FROM_STEP_IN_BRANCH_RE.finditer(cl):
            pre_origin = cl[:om.start()]
            frag = om.group(1)
            frag_before_arrow = CUE_TO_STP_RE.split(frag)[0]
            sids_found = re.findall(r'\b(STP\d{2,3})\b', frag_before_arrow.upper())
            if origin_neg_re.search(pre_origin):
                for sid in sids_found:
                    accounted_ids.add(sid)
                    if sid in step_set:
                        record_neg(sid, branch_id, cond, cl)
                continue
            if origin_unres_re.search(pre_origin):
                for sid in sids_found:
                    accounted_ids.add(sid)
                    if sid in step_set:
                        record_unres(sid, branch_id, cl)
                continue
            for sid in sids_found:
                accounted_ids.add(sid)
                if sid in step_set and sid not in from_stps:
                    from_stps.append(sid)

        # Loop / target steps (`quay lại STP01`)
        for m in CUE_TO_STP_RE.finditer(cl):
            t1 = m.group('id').upper()
            t2 = m.group('id2').upper() if m.group('id2') else None
            accounted_ids.add(t1)
            if t2:
                accounted_ids.add(t2)
            pol = _classify_prefix_polarity(cl, m.start())
            if pol == 'UNRESOLVED':
                for tx in (t1, t2):
                    if tx and tx in step_set:
                        record_unres(branch_id, tx, cl)
                continue
            if pol in {'NEGATIVE', 'HISTORICAL'}:
                for tx in (t1, t2):
                    if tx and tx in step_set:
                        record_neg(branch_id, tx, cond, cl)
                continue
            if t1 in step_set:
                to_stps.append({'to': t1, 'condition': cond, 'clause': cl})
            if t2 and t2 in step_set:
                to_stps.append({'to': t2, 'condition': cond, 'clause': cl})
                ambiguous.append({'targets': [t1, t2], 'clause': cl})

        # Outcomes (`dẫn tới OUT03`, `-> OUT02`, or trailing parenthetical `(OUT03)`)
        for m in CUE_TO_OUT_RE.finditer(cl):
            o1 = m.group('id').upper()
            o2 = m.group('id2').upper() if m.group('id2') else None
            accounted_ids.add(o1)
            if o2:
                accounted_ids.add(o2)
            pol = _classify_prefix_polarity(cl, m.start())
            if pol == 'UNRESOLVED':
                for ox in (o1, o2):
                    if ox and ox in out_set:
                        record_unres(branch_id, ox, cl)
                continue
            if pol in {'NEGATIVE', 'HISTORICAL'}:
                for ox in (o1, o2):
                    if ox and ox in out_set:
                        record_neg(branch_id, ox, cond, cl)
                continue
            if o1 in out_set and o1 not in to_outs:
                to_outs.append(o1)
            if o2 and o2 in out_set:
                if o2 not in to_outs:
                    to_outs.append(o2)
                ambiguous.append({'targets': [o1, o2], 'clause': cl})

        pm = PAREN_TRAILING_OUT_RE.search(cl)
        if pm:
            po = pm.group(1).upper()
            accounted_ids.add(po)
            near_prefix = cl[max(0, pm.start() - 24):pm.start()]
            if UNRESOLVED_PREFIX_RE.search(near_prefix):
                if po in out_set:
                    record_unres(branch_id, po, cl)
            elif NEGATION_PREFIX_RE.search(near_prefix):
                if po in out_set:
                    record_neg(branch_id, po, cond, cl)
            elif po in out_set and po not in to_outs:
                to_outs.append(po)

        for m_tok in FLOW_TOKEN_RE.finditer(cl.upper()):
            tok = m_tok.group(1)
            if tok in accounted_ids:
                continue
            accounted_ids.add(tok)
            if tok not in out_set and tok not in step_set:
                continue
            pol = _classify_prefix_polarity(cl, m_tok.start(), max_distance=48)
            if pol == 'UNRESOLVED':
                record_unres(branch_id, tok, cl)
            elif pol in {'NEGATIVE', 'HISTORICAL'}:
                record_neg(branch_id, tok, cond, cl)
            else:
                unverified_mentions.append({'target': tok, 'clause': cl})

    return {
        'from_stps': from_stps,
        'to_stps': to_stps,
        'to_outs': to_outs,
        'negative_evidence': negative_ev,
        'unresolved_evidence': unresolved_ev,
        'ambiguous': ambiguous,
        'unverified_mentions': unverified_mentions,
    }


def _strip_and_register_inline_mermaid_nodes(
    line: str,
    alias_info: dict[str, dict],
    mentioned_tokens: set[str],
    branch_labels: dict[str, str],
    branch_terminal_stadium: set[str],
    branch_colisted_stps: dict[str, set[str]],
) -> str:
    """Normalize inline Mermaid node declarations `S1["STP01"] --> S2["STP02"]` into `S1 --> S2`."""
    out_chars: list[str] = []
    n = len(line)
    i = 0
    reserved = {'flowchart', 'graph', 'classdef', 'class', 'subgraph', 'end', 'style', 'linkstyle', 'click', 'direction'}

    while i < n:
        if line[i] == '|':
            end_pipe = line.find('|', i + 1)
            if end_pipe != -1:
                out_chars.append(line[i:end_pipe + 1])
                i = end_pipe + 1
                continue

        m_id = re.match(r'([A-Za-z_][A-Za-z0-9_]*|[0-9]+[A-Za-z_][A-Za-z0-9_]*)', line[i:])
        if not m_id:
            out_chars.append(line[i])
            i += 1
            continue

        alias = m_id.group(1)
        after_id = i + len(alias)
        j = after_id
        while j < n and line[j] == ' ':
            j += 1

        if alias.lower() in reserved or j >= n or line[j] not in '([{':
            out_chars.append(alias)
            i = after_id
            continue

        shape = 'rect'
        if line.startswith('([', j):
            open_d, close_d, shape = '([', '])', 'stadium'
        elif line.startswith('[[', j):
            open_d, close_d, shape = '[[', ']]', 'subroutine'
        elif line.startswith('(((', j):
            open_d, close_d, shape = '(((', ')))', 'circle'
        elif line.startswith('((', j):
            open_d, close_d, shape = '((', '))', 'circle'
        elif line.startswith('{{', j):
            open_d, close_d, shape = '{{', '}}', 'hexagon'
        elif line[j] == '[':
            open_d, close_d, shape = '[', ']', 'rect'
        elif line[j] == '{':
            open_d, close_d, shape = '{', '}', 'diamond'
        else:
            open_d, close_d, shape = '(', ')', 'round'

        k = j + len(open_d)
        in_quote = False
        found_close = -1
        while k < n:
            ch = line[k]
            if ch == '"' and (k == 0 or line[k - 1] != '\\'):
                in_quote = not in_quote
                k += 1
                continue
            if not in_quote and line.startswith(close_d, k):
                found_close = k
                break
            k += 1

        if found_close == -1:
            out_chars.append(alias)
            i = after_id
            continue

        raw_lbl = line[j + len(open_d):found_close].strip()
        if len(raw_lbl) >= 2 and raw_lbl[0] == '"' and raw_lbl[-1] == '"':
            raw_lbl = raw_lbl[1:-1]

        toks = _expand_flow_ranges_in_label(raw_lbl)
        mentioned_tokens.update(toks)
        stps = [t for t in toks if t.startswith('STP')]
        bs = [t for t in toks if t.startswith('B')]
        outs = [t for t in toks if t.startswith('OUT')]
        clean_lbl = _clean(raw_lbl)
        is_gap = bool(OPEN_BRANCH_GAP_RE.search(clean_lbl) or re.search(r'\bgap\b', clean_lbl, flags=re.I)) and not outs and not stps
        for bid in bs:
            branch_labels[bid] = clean_lbl
            if shape == 'stadium' and not is_gap and not stps:
                branch_terminal_stadium.add(bid)
            if stps:
                branch_colisted_stps.setdefault(bid, set()).update(stps)
        alias_info[alias] = {'label': clean_lbl, 'stps': stps, 'bs': bs, 'outs': outs, 'is_gap': is_gap, 'shape': shape}

        out_chars.append(alias)
        i = found_close + len(close_d)

    return ''.join(out_chars)


MERMAID_ARROW_TOKEN_RE = re.compile(
    r'(?:'
    r'(?P<a1>-+\.->|-+>|==+>|--+[ox])\s*(?:\|\s*"?(?P<l1>[^"|]*)"?\s*\|)?'
    r'|(?P<p2>--+|-\.-*|==+)\s+"?(?P<l2>[^"\n|-]+?)"?\s*(?P<a2>\.->|-+>|==+>)'
    r')'
)


def _parse_e03_mermaid(e03_txt: str) -> dict:
    """Parse E03 Mermaid (`flowchart` / `graph` / `sequenceDiagram`), normalizing inline node+edge lines and reporting Group D parser limits."""
    blocks = re.findall(r'```mermaid\s*(.*?)```', e03_txt or '', flags=re.S)
    if not blocks:
        return {
            'present': False,
            'diagram_kind': None,
            'unsupported_syntax': None,
            'unparsed_lines': [],
            'mentioned_tokens': set(),
            'edges': [],
            'branch_from_steps': {},
            'branch_to_outcomes': {},
            'branch_to_gap': set(),
            'branch_terminal_stadium': set(),
            'branch_colisted_stps': {},
            'branch_labels': {},
            'step_to_outcomes': {},
        }

    mtxt = '\n'.join(blocks)
    edges: list[dict] = []
    branch_from_steps: dict[str, set[str]] = {}
    branch_to_outcomes: dict[str, set[str]] = {}
    branch_to_gap: set[str] = set()
    branch_terminal_stadium: set[str] = set()
    branch_colisted_stps: dict[str, set[str]] = {}
    branch_labels: dict[str, str] = {}
    step_to_outcomes: dict[str, set[str]] = {}
    mentioned_tokens: set[str] = set(_expand_flow_ranges_in_label(mtxt))
    unparsed_lines: list[str] = []

    header_line = ''
    for raw_ln in mtxt.splitlines():
        s = raw_ln.strip()
        if not s or s.startswith('%%'):
            continue
        header_line = s
        break

    h_low = header_line.lower()
    if not (h_low.startswith('flowchart') or h_low.startswith('graph') or h_low.startswith('sequencediagram')):
        return {
            'present': True,
            'diagram_kind': header_line.split()[0] if header_line else 'unknown',
            'unsupported_syntax': header_line or 'Empty mermaid fence',
            'unparsed_lines': [],
            'mentioned_tokens': mentioned_tokens,
            'edges': [],
            'branch_from_steps': {},
            'branch_to_outcomes': {},
            'branch_to_gap': set(),
            'branch_terminal_stadium': set(),
            'branch_colisted_stps': {},
            'branch_labels': {},
            'step_to_outcomes': {},
        }

    if h_low.startswith('sequencediagram'):
        active_stp: str | None = None
        seen_seq_stps: list[str] = []
        seq_ctrl_prefixes = (
            'sequencediagram', 'participant', 'actor', 'autonumber', 'alt', 'else', 'opt',
            'loop', 'par', 'and', 'critical', 'break', 'rect', 'end', 'note', 'title', 'activate', 'deactivate',
        )
        for raw_ln in mtxt.splitlines():
            ln = raw_ln.strip()
            if not ln or ln.startswith('%%'):
                continue
            toks = _expand_flow_ranges_in_label(ln)
            ln_stps = [t for t in toks if t.startswith('STP')]
            ln_bs = [t for t in toks if t.startswith('B')]
            ln_outs = [t for t in toks if t.startswith('OUT')]
            is_msg = bool(re.search(r'-+>>?|--+>>?|-+\)|--+\)', ln))
            if not is_msg and not ln.lower().startswith(seq_ctrl_prefixes):
                unparsed_lines.append(ln)
                continue
            if ln_stps:
                for s_tok in ln_stps:
                    if seen_seq_stps and seen_seq_stps[-1] != s_tok:
                        edges.append({
                            'from': seen_seq_stps[-1],
                            'to': s_tok,
                            'label': '',
                            'dashed': False,
                            'mapping': 'EXPLICIT',
                            'source': 'E03#mermaid',
                        })
                    if not seen_seq_stps or seen_seq_stps[-1] != s_tok:
                        seen_seq_stps.append(s_tok)
                    active_stp = s_tok
            if active_stp and ln_bs:
                for bid in ln_bs:
                    branch_from_steps.setdefault(bid, set()).add(active_stp)
                    branch_labels.setdefault(bid, _clean(ln))
                    for oid in ln_outs:
                        branch_to_outcomes.setdefault(bid, set()).add(oid)
            elif active_stp and ln_outs:
                for oid in ln_outs:
                    step_to_outcomes.setdefault(active_stp, set()).add(oid)
                    edges.append({
                        'from': active_stp,
                        'to': oid,
                        'label': '',
                        'dashed': False,
                        'mapping': 'EXPLICIT',
                        'source': 'E03#mermaid',
                    })
        return {
            'present': True,
            'diagram_kind': 'sequenceDiagram',
            'unsupported_syntax': None,
            'unparsed_lines': unparsed_lines,
            'mentioned_tokens': mentioned_tokens,
            'edges': edges,
            'branch_from_steps': branch_from_steps,
            'branch_to_outcomes': branch_to_outcomes,
            'branch_to_gap': branch_to_gap,
            'branch_terminal_stadium': branch_terminal_stadium,
            'branch_colisted_stps': branch_colisted_stps,
            'branch_labels': branch_labels,
            'step_to_outcomes': step_to_outcomes,
        }

    alias_info: dict[str, dict] = {}
    stripped_lines: list[tuple[str, str]] = []
    directive_prefixes = ('flowchart', 'graph', 'subgraph', 'end', 'classdef', 'class ', 'style ', 'linkstyle', 'click ', 'direction ')

    for raw_ln in mtxt.splitlines():
        s = raw_ln.strip()
        if not s or s.startswith('%%'):
            continue
        if s.lower().startswith(directive_prefixes) or s.lower() == 'end':
            continue
        norm_ln = _strip_and_register_inline_mermaid_nodes(
            s, alias_info, mentioned_tokens, branch_labels, branch_terminal_stadium, branch_colisted_stps
        )
        stripped_lines.append((s, norm_ln))

    for tok in list(mentioned_tokens):
        alias_info.setdefault(tok, {
            'label': tok,
            'stps': [tok] if tok.startswith('STP') else [],
            'bs': [tok] if tok.startswith('B') else [],
            'outs': [tok] if tok.startswith('OUT') else [],
            'is_gap': False,
            'shape': 'rect',
        })

    for ainfo in alias_info.values():
        if len(ainfo['stps']) >= 2:
            for idx in range(len(ainfo['stps']) - 1):
                edges.append({
                    'from': ainfo['stps'][idx],
                    'to': ainfo['stps'][idx + 1],
                    'label': '',
                    'dashed': False,
                    'mapping': 'EXPLICIT',
                    'source': 'E03#mermaid-range',
                })
        if ainfo['stps'] and ainfo['bs']:
            for bid in ainfo['bs']:
                for sid in ainfo['stps']:
                    branch_from_steps.setdefault(bid, set()).add(sid)
        if ainfo['bs'] and ainfo['outs']:
            for bid in ainfo['bs']:
                for oid in ainfo['outs']:
                    branch_to_outcomes.setdefault(bid, set()).add(oid)

    raw_edges: list[tuple[str, str, str, str]] = []
    arrow_hint_re = re.compile(r'-->|\.->|==>|<-|--[ox]|~~~')

    for orig_ln, norm_ln in stripped_lines:
        matches = list(MERMAID_ARROW_TOKEN_RE.finditer(norm_ln))
        if not matches:
            if arrow_hint_re.search(norm_ln):
                unparsed_lines.append(orig_ln)
            continue

        segments: list[str] = []
        arrows: list[tuple[str, str]] = []
        prev_end = 0
        for m_ar in matches:
            segments.append(norm_ln[prev_end:m_ar.start()].strip())
            ar_sym = m_ar.group('a1') or m_ar.group('a2') or '-->'
            ar_lbl = m_ar.group('l1') if m_ar.group('l1') is not None else (m_ar.group('l2') or '')
            if m_ar.group('p2') and '.' in m_ar.group('p2'):
                ar_sym = '-.->'
            arrows.append((ar_sym, ar_lbl.strip()))
            prev_end = m_ar.end()
        segments.append(norm_ln[prev_end:].strip())

        line_ok = True
        for idx_seg in range(len(arrows)):
            lhs_nodes = [x.strip().rstrip(';') for x in segments[idx_seg].split('&') if x.strip()]
            rhs_nodes = [x.strip().rstrip(';') for x in segments[idx_seg + 1].split('&') if x.strip()]
            if not lhs_nodes or not rhs_nodes or any(not re.match(r'^[A-Za-z0-9_]+$', x) for x in lhs_nodes + rhs_nodes):
                line_ok = False
                break
            ar_sym, ar_lbl = arrows[idx_seg]
            for ln_a in lhs_nodes:
                for rn_a in rhs_nodes:
                    alias_info.setdefault(ln_a, {'label': ln_a, 'stps': [], 'bs': [], 'outs': [], 'is_gap': False, 'shape': 'rect'})
                    alias_info.setdefault(rn_a, {'label': rn_a, 'stps': [], 'bs': [], 'outs': [], 'is_gap': False, 'shape': 'rect'})
                    raw_edges.append((ln_a, ar_sym, ar_lbl, rn_a))
        if not line_ok:
            unparsed_lines.append(orig_ln)

    out_producer_steps: dict[str, list[str]] = {}
    for src_raw, _arrow, lbl_raw, dst_raw in raw_edges:
        s_info = alias_info.get(src_raw) or alias_info.get(src_raw.upper())
        d_info = alias_info.get(dst_raw) or alias_info.get(dst_raw.upper())
        if not s_info or not d_info:
            continue
        lbl_bs = [t for t in _expand_flow_ranges_in_label(lbl_raw or '') if t.startswith('B')]
        if s_info['stps'] and d_info['outs'] and not lbl_bs and not (d_info['bs'] and not d_info['stps']):
            for oid in d_info['outs']:
                out_producer_steps.setdefault(oid, [])
                if s_info['stps'][-1] not in out_producer_steps[oid]:
                    out_producer_steps[oid].append(s_info['stps'][-1])

    for src_raw, arrow, lbl_raw, dst_raw in raw_edges:
        s_info = alias_info.get(src_raw) or alias_info.get(src_raw.upper())
        d_info = alias_info.get(dst_raw) or alias_info.get(dst_raw.upper())
        if not s_info or not d_info:
            continue
        lbl_clean = _clean(lbl_raw)[:36] if lbl_raw else ''
        lbl_toks = _expand_flow_ranges_in_label(lbl_raw or '')
        mentioned_tokens.update(lbl_toks)
        lbl_bs = [t for t in lbl_toks if t.startswith('B')]
        for bid in lbl_bs:
            branch_labels.setdefault(bid, lbl_clean)
        dashed = '.' in arrow

        src_exit_stp = s_info['stps'][-1] if s_info['stps'] else None
        dst_entry_stp = d_info['stps'][0] if d_info['stps'] else None
        dst_is_pure_branch = bool(d_info['bs']) and not dst_entry_stp
        src_is_pure_branch = bool(s_info['bs']) and not src_exit_stp

        if src_exit_stp and dst_entry_stp and not lbl_bs:
            edges.append({
                'from': src_exit_stp,
                'to': dst_entry_stp,
                'label': lbl_clean,
                'dashed': dashed,
                'mapping': 'EXPLICIT',
                'source': 'E03#mermaid',
            })
            continue

        active_bs = list(dict.fromkeys([*lbl_bs, *(d_info['bs'] if dst_is_pure_branch else [])]))
        if src_exit_stp and active_bs:
            for bid in active_bs:
                branch_from_steps.setdefault(bid, set()).add(src_exit_stp)
                if d_info.get('is_gap'):
                    branch_to_gap.add(bid)
                for oid in d_info['outs']:
                    branch_to_outcomes.setdefault(bid, set()).add(oid)
            if dst_entry_stp:
                for bid in active_bs:
                    edges.append({
                        'from': bid,
                        'to': dst_entry_stp,
                        'label': lbl_clean,
                        'dashed': True,
                        'mapping': 'EXPLICIT',
                        'source': 'E03#mermaid',
                    })
            continue

        if src_is_pure_branch:
            if lbl_bs:
                inherited_origins: set[str] = set()
                for s_bid in s_info['bs']:
                    inherited_origins.update(branch_from_steps.get(s_bid, set()))
                if not inherited_origins and dst_entry_stp:
                    inherited_origins.add(dst_entry_stp)
                for bid in lbl_bs:
                    branch_from_steps.setdefault(bid, set()).update(inherited_origins)
                    for oid in d_info['outs']:
                        branch_to_outcomes.setdefault(bid, set()).add(oid)
                    if dst_entry_stp:
                        edges.append({
                            'from': bid,
                            'to': dst_entry_stp,
                            'label': lbl_clean,
                            'dashed': True,
                            'mapping': 'EXPLICIT',
                            'source': 'E03#mermaid',
                        })
            for bid in s_info['bs']:
                if d_info.get('is_gap'):
                    branch_to_gap.add(bid)
                for oid in d_info['outs']:
                    branch_to_outcomes.setdefault(bid, set()).add(oid)
                if dst_entry_stp and not lbl_bs:
                    edges.append({
                        'from': bid,
                        'to': dst_entry_stp,
                        'label': lbl_clean,
                        'dashed': True,
                        'mapping': 'EXPLICIT',
                        'source': 'E03#mermaid',
                    })
            continue

        if src_exit_stp and d_info['outs'] and not active_bs:
            for oid in d_info['outs']:
                step_to_outcomes.setdefault(src_exit_stp, set()).add(oid)
                edges.append({
                    'from': src_exit_stp,
                    'to': oid,
                    'label': lbl_clean,
                    'dashed': dashed,
                    'mapping': 'EXPLICIT',
                    'source': 'E03#mermaid',
                })
            continue

        if s_info['outs'] and not src_exit_stp:
            producer_stps = [p for oid in s_info['outs'] for p in out_producer_steps.get(oid, [])]
            if active_bs:
                for bid in active_bs:
                    for ps in producer_stps:
                        branch_from_steps.setdefault(bid, set()).add(ps)
                    for oid in d_info['outs']:
                        branch_to_outcomes.setdefault(bid, set()).add(oid)
                    if dst_entry_stp:
                        edges.append({
                            'from': bid,
                            'to': dst_entry_stp,
                            'label': lbl_clean,
                            'dashed': True,
                            'mapping': 'EXPLICIT',
                            'source': 'E03#mermaid',
                        })
            elif dst_entry_stp:
                for oid in s_info['outs']:
                    edges.append({
                        'from': oid,
                        'to': dst_entry_stp,
                        'label': lbl_clean,
                        'dashed': dashed,
                        'mapping': 'EXPLICIT',
                        'source': 'E03#mermaid',
                    })
            elif d_info['outs']:
                for s_oid in s_info['outs']:
                    for d_oid in d_info['outs']:
                        if s_oid != d_oid:
                            edges.append({
                                'from': s_oid,
                                'to': d_oid,
                                'label': lbl_clean,
                                'dashed': dashed,
                                'mapping': 'EXPLICIT',
                                'source': 'E03#mermaid',
                            })

    return {
        'present': True,
        'diagram_kind': 'flowchart',
        'unsupported_syntax': None,
        'unparsed_lines': unparsed_lines,
        'mentioned_tokens': mentioned_tokens,
        'edges': edges,
        'branch_from_steps': branch_from_steps,
        'branch_to_outcomes': branch_to_outcomes,
        'branch_to_gap': branch_to_gap,
        'branch_terminal_stadium': branch_terminal_stadium,
        'branch_colisted_stps': branch_colisted_stps,
        'branch_labels': branch_labels,
        'step_to_outcomes': step_to_outcomes,
    }


def _scan_undefined_flow_refs(art_id: str, parsed: dict, known_flow_ids: set[str], sections_mod) -> list[dict]:
    """Find local `STPxx`/`Bxx`/`OUTxx` tokens referenced in the Epic body that are NOT defined in `E03`."""
    if not parsed:
        return []
    undef_map: dict[str, list[int]] = {}
    for ln_no, raw_ln in sections_mod.resolve_non_covered_lines(parsed, set()):
        if re.search(r'\bEPIC-[A-Z]+-\d+\b', raw_ln) and art_id not in raw_ln:
            continue
        cleaned_ln = re.sub(r'\[[^\]]*\]\([^)]*EPIC-[A-Z]+-\d+[^)]*\)', '', raw_ln)
        for tok in _expand_flow_ranges_in_label(cleaned_ln):
            if tok not in known_flow_ids:
                undef_map.setdefault(tok, [])
                if ln_no not in undef_map[tok]:
                    undef_map[tok].append(ln_no)
    return [{'id': k, 'lines': v} for k, v in sorted(undef_map.items(), key=lambda x: (x[0][:3], _id_num(x[0])))]


def _conditions_contradict(c1: str, c2: str) -> bool:
    """Detect direct polarity contradiction between two guard conditions on the exact same transition `(from, to)`."""
    if not c1 or not c2:
        return False
    a = c1.casefold().strip()
    b = c2.casefold().strip()
    if a == b:
        return False
    neg_a = bool(re.search(r'\b(?:không|chưa|sai|lỗi|thiếu|thất\s+bại|invalid)\b', a))
    neg_b = bool(re.search(r'\b(?:không|chưa|sai|lỗi|thiếu|thất\s+bại|invalid)\b', b))
    if neg_a == neg_b:
        return False
    strip_neg = lambda s: re.sub(r'\b(?:chỉ\s+khi|nếu|khi|không|chưa|bị)\b', '', s).strip()
    core_a = set(re.findall(r'[a-zA-ZÀ-ỹ0-9_]{3,}', strip_neg(a)))
    core_b = set(re.findall(r'[a-zA-ZÀ-ỹ0-9_]{3,}', strip_neg(b)))
    return bool(core_a and core_b and len(core_a & core_b) >= max(1, min(len(core_a), len(core_b)) - 1))


def _find_cycles_without_exit(nodes_set: set[str], adj: dict[str, list[str]], terminal_targets: set[str]) -> list[list[str]]:
    """Tarjan SCC to find directed cycles of `STPxx`/`Bxx` nodes that have ZERO outgoing path leaving the SCC toward any `OUTxx`/abort."""
    index_counter = [0]
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    sccs: list[list[str]] = []

    def strongconnect(v: str):
        indices[v] = index_counter[0]
        lowlink[v] = index_counter[0]
        index_counter[0] += 1
        stack.append(v)
        on_stack.add(v)
        for w in adj.get(v, []):
            if w not in nodes_set:
                continue
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            sccs.append(comp)

    for nd in sorted(nodes_set):
        if nd not in indices:
            strongconnect(nd)

    trapped: list[list[str]] = []
    for comp in sccs:
        comp_set = set(comp)
        has_cycle = len(comp) > 1 or (len(comp) == 1 and comp[0] in adj.get(comp[0], []))
        if not has_cycle:
            continue
        has_exit = False
        for u in comp:
            if u in terminal_targets:
                has_exit = True
                break
            for w in adj.get(u, []):
                if w not in comp_set or w in terminal_targets:
                    has_exit = True
                    break
            if has_exit:
                break
        if not has_exit:
            trapped.append(sorted(comp, key=lambda x: (x[:3], _id_num(x))))
    return trapped


def build_flow_centric_model(
    *,
    art_id: str,
    doc_kind: str = 'Epic',
    title: str,
    rev: str,
    verdict: str,
    semantic_review_status: str,
    parent_id: str | None,
    goal_line: str,
    body: str = '',
    parsed: dict | None = None,
    sections_mod=None,
    e02_txt: str,
    e03_txt: str,
    e04_txt: str,
    e12_txt: str,
    ac_eval: dict,
    epic_rules: list[dict],
    q_items: list[dict],
    red_findings: list[dict],
    unverified_refs: list[dict] | None = None,
    resolved_scoped_controls: list[dict],
    resolved_decs: list[dict],
    resolved_csts: list[dict],
    resolved_asms: list[dict],
    domain_files: list[str],
    own_mod,
    aliases: dict[str, set[str]],
) -> dict:
    """Execute the 4-stage pipeline: Extract Evidence -> Build Evidence Graph (6-Tier Priority) -> Validate Flow Integrity -> Review Model."""
    is_epic = (doc_kind == 'Epic')

    # =========================================================================
    # STAGE 1: EXTRACT FLOW EVIDENCE (POSITIVE, NEGATIVE & UNRESOLVED)
    # =========================================================================
    actor = (
        _extract_meta_line(e03_txt, r'^\s*[-*]?\s*\**(?:Actor(?:\s+chính)?|Tác\s+nhân)\**\s*:\**\s*([^\n]+)')
        or _extract_meta_line(e02_txt, r'^\|\s*`?([^|\n]{2,45})`?\s*\|')
    )
    raw_trigger = _extract_trigger_strict(e03_txt)
    precond = _extract_meta_line(
        e03_txt, r'^\s*[-*]?\s*\**(?:Preconditions?|Điều\s+kiện\s+tiên\s+quyết)\**\s*:\**\s*([^\n]+)'
    )

    steps, dup_steps = _extract_blocks_with_duplicates(e03_txt, STEP_HEADING_RE, STEP_BULLET_RE, STEP_TABLE_RE)
    branches, dup_branches = _extract_blocks_with_duplicates(e03_txt, BRANCH_HEADING_RE, BRANCH_BULLET_RE, BRANCH_TABLE_RE)
    outcomes, dup_outcomes = _extract_blocks_with_duplicates(e03_txt, OUT_HEADING_RE, OUT_BULLET_RE, OUT_TABLE_RE)
    duplicate_defs = [*dup_steps, *dup_branches, *dup_outcomes]

    step_ids = [s['id'] for s in steps]
    step_index = {sid: idx for idx, sid in enumerate(step_ids)}
    step_set = set(step_ids)
    branch_map = {b['id']: b for b in branches}
    branch_set = set(branch_map)
    outcome_map = {o['id']: o for o in outcomes}
    out_set = set(outcome_map)
    known_flow_ids = step_set | branch_set | out_set

    m_info = _parse_e03_mermaid(e03_txt)
    mermaid_edges = m_info['edges']

    negative_evidence: list[dict] = []
    unresolved_evidence: list[dict] = []

    step_prose_ev: dict[str, dict] = {}
    for s in steps:
        ev = _extract_step_prose_transitions(s['id'], _compose_item_prose(s), step_set, branch_set, out_set)
        step_prose_ev[s['id']] = ev
        negative_evidence.extend(ev['negative_evidence'])
        unresolved_evidence.extend(ev['unresolved_evidence'])

    branch_prose_ev: dict[str, dict] = {}
    for b in branches:
        ev = _extract_branch_prose_relations(b['id'], _compose_item_prose(b), step_set, out_set)
        branch_prose_ev[b['id']] = ev
        negative_evidence.extend(ev['negative_evidence'])
        unresolved_evidence.extend(ev['unresolved_evidence'])

    # Check outcomes that explicitly state `"từ nhánh B04 hoặc B05"` (rejecting negated mentions!)
    out_declared_branches: dict[str, list[str]] = {b['id']: [] for b in branches}
    for oid, o_obj in outcome_map.items():
        otxt = _compose_item_prose(o_obj)
        for cl in _split_clauses(otxt):
            for om in re.finditer(r'(?:từ|của|qua|sau)\s+(?:các\s+)?nhánh\s+([^.\n]{1,75})', cl, flags=re.I):
                if _is_negated_before(cl, om.start()):
                    for bid in branch_set:
                        if re.search(r'\b' + re.escape(bid) + r'\b', om.group(1)):
                            negative_evidence.append({
                                'from': bid,
                                'to': oid,
                                'polarity': 'NEGATIVE',
                                'unconditional': not bool(_extract_clause_condition(cl)),
                                'condition': _extract_clause_condition(cl),
                                'source': f"E03#{oid}",
                                'clause': cl,
                            })
                    continue
                for bid in branch_set:
                    if re.search(r'\b' + re.escape(bid) + r'\b', om.group(1)) and oid not in out_declared_branches[bid]:
                        out_declared_branches[bid].append(oid)

    # Index negative & unresolved evidence for O(1) 6-Tier Priority Ladder enforcement
    neg_by_pair: dict[tuple[str, str], list[dict]] = {}
    for nev in negative_evidence:
        neg_by_pair.setdefault((nev['from'], nev['to']), []).append(nev)

    unres_by_pair: dict[tuple[str, str], list[dict]] = {}
    for uev in unresolved_evidence:
        unres_by_pair.setdefault((uev['from'], uev['to']), []).append(uev)

    def _blocking_evidence_for_derived(src: str, dst: str) -> list[dict]:
        """Tier 2 (`NEGATIVE`) and Tier 3 (`UNRESOLVED`) always block Tier 5 (`DERIVED`) conventions!"""
        hits: list[dict] = []
        keys_to_check = [(src, dst), (src, '*ANY')]
        if dst in step_set:
            keys_to_check.append((src, '*STP'))
        elif dst in out_set:
            keys_to_check.append((src, '*OUT'))
        for k in keys_to_check:
            hits.extend(neg_by_pair.get(k, []))
            hits.extend(unres_by_pair.get(k, []))
        return hits

    def _is_negated_suggestion(src: str, dst: str) -> bool:
        """Tier 2 (`NEGATIVE`) also suppresses Tier 6 (`SUGGESTED`) proposals so forbidden transitions are never suggested."""
        keys_to_check = [(src, dst)]
        if dst in step_set:
            keys_to_check.append((src, '*STP'))
        elif dst in out_set:
            keys_to_check.append((src, '*OUT'))
        return any(k in neg_by_pair for k in keys_to_check)

    # =========================================================================
    # STAGE 2: BUILD DEDUPLICATED MULTI-EVIDENCE GRAPH (6-TIER PRIORITY LADDER)
    # =========================================================================
    flow_issues: list[dict] = []
    suggestions: list[dict] = []
    suppressed_derived_edges: list[dict] = []
    polarity_conflicts: list[dict] = []
    seen_polarity_conflicts: set[tuple[str, str]] = set()

    def add_issue(
        *,
        group: str,
        severity: str,
        code: str,
        alias_code: str | None = None,
        autonomy_level: int,
        loc_suffix: str,
        title_msg: str,
        statement: str,
        assessment: str,
        impact: str,
        recommendation: str,
        target_node_id: str = 'UNMAPPED',
        ai_suggestion: dict | None = None,
    ):
        issue = {
            'group': group,
            'severity': severity,
            'code': code,
            'alias_codes': [alias_code] if alias_code else [],
            'autonomy_level': autonomy_level,
            'autonomy_handler': AUTONOMY_HANDLERS[autonomy_level],
            'detection_origin': 'FLOW_INTEGRITY_VALIDATOR',
            'title': title_msg,
            'location': f"{art_id}:{loc_suffix}",
            'upstream_rule': 'Kiến trúc Toàn vẹn Luồng E03 (`Zero Fabrication` — không tự bịa/tự nối bù phần thiếu)',
            'epic_statement': statement,
            'assessment': assessment,
            'impact': impact,
            'recommendation': recommendation,
            'target_node_id': target_node_id,
        }
        flow_issues.append(issue)
        if ai_suggestion:
            sg_from = ai_suggestion.get('from', '')
            sg_to = ai_suggestion.get('to', '')
            if not _is_negated_suggestion(sg_from, sg_to):
                suggestions.append({**ai_suggestion, 'related_issue_code': code, 'autonomy_level': autonomy_level})

    edge_acc: dict[tuple[str, str], dict] = {}
    condition_conflicts: list[dict] = []

    def register_edge(
        src: str,
        dst: str,
        *,
        label: str = '',
        kind: str = 'main',
        is_loop: bool = False,
        mapping: str = 'EXPLICIT',
        evidence_ref: str,
        condition: str = '',
    ) -> bool:
        """Central 6-Tier Evidence Graph gatekeeper. Returns `True` iff edge is registered."""
        key = (src, dst)

        # Tier 5 (`DERIVED`) MUST yield to Tier 2 (`NEGATIVE`) and Tier 3 (`UNRESOLVED`)!
        if mapping == 'DERIVED':
            blockers = _blocking_evidence_for_derived(src, dst)
            if blockers:
                if not any(s['from'] == src and s['to'] == dst for s in suppressed_derived_edges):
                    suppressed_derived_edges.append({
                        'from': src,
                        'to': dst,
                        'attempted_convention': evidence_ref,
                        'blocked_by': [
                            {'polarity': b['polarity'], 'source': b['source'], 'clause': b['clause']}
                            for b in blockers
                        ],
                    })
                return False

        # Tier 4 (`EXPLICIT`) colliding with unconditional Tier 2 (`NEGATIVE`) -> Tier 1 (`CONFLICT`)!
        unconditional_negs = [n for n in neg_by_pair.get(key, []) if n.get('unconditional')]
        has_polarity_conflict = bool(mapping == 'EXPLICIT' and unconditional_negs and not condition)

        cond_val = (condition or label or '').strip()
        if key not in edge_acc:
            edge_acc[key] = {
                'from': src,
                'to': dst,
                'label': label,
                'kind': 'error' if has_polarity_conflict else kind,
                'is_loop': is_loop,
                'mapping': mapping,
                'source': evidence_ref,
                'evidence': [evidence_ref],
                'conditions': [cond_val] if cond_val and cond_val not in {src, dst} else [],
                'status': 'CONFLICT' if has_polarity_conflict else ('DERIVED_BY_CONVENTION' if mapping == 'DERIVED' else 'CONSISTENT'),
            }
        else:
            existing = edge_acc[key]
            if evidence_ref not in existing['evidence']:
                existing['evidence'].append(evidence_ref)
            if mapping == 'EXPLICIT' and existing['mapping'] != 'EXPLICIT':
                existing['mapping'] = 'EXPLICIT'
                existing['source'] = evidence_ref
                if existing['status'] == 'DERIVED_BY_CONVENTION':
                    existing['status'] = 'CONSISTENT'
            if has_polarity_conflict:
                existing['status'] = 'CONFLICT'
                existing['kind'] = 'error'
            if not existing['label'] and label:
                existing['label'] = label
            if is_loop:
                existing['is_loop'] = True
                if existing['kind'] == 'main':
                    existing['kind'] = 'loop'
            if cond_val and cond_val not in {src, dst}:
                for prev_c in existing['conditions']:
                    if _conditions_contradict(prev_c, cond_val):
                        existing['status'] = 'CONFLICT'
                        condition_conflicts.append({
                            'from': src,
                            'to': dst,
                            'cond_a': prev_c,
                            'cond_b': cond_val,
                            'evidence': list(existing['evidence']),
                        })
                if cond_val not in existing['conditions']:
                    existing['conditions'].append(cond_val)

        if has_polarity_conflict and key not in seen_polarity_conflicts:
            seen_polarity_conflicts.add(key)
            polarity_conflicts.append({
                'from': src,
                'to': dst,
                'positive_source': evidence_ref,
                'negative_source': unconditional_negs[0]['source'],
                'negative_clause': unconditional_negs[0]['clause'],
            })
        return True

    # Resolve Branch origin & target relations across Prose + Mermaid
    for b in branches:
        bid = b['id']
        b_ev = branch_prose_ev[bid]
        p_from: list[str] = []
        for s in steps:
            if bid in step_prose_ev[s['id']]['to_branches'] and s['id'] not in p_from:
                p_from.append(s['id'])
        for sid in b_ev['from_stps']:
            if sid not in p_from:
                p_from.append(sid)

        p_outs = list(dict.fromkeys([*b_ev['to_outs'], *out_declared_branches.get(bid, [])]))
        m_b_outs = sorted(m_info['branch_to_outcomes'].get(bid, set()) & out_set)

        if is_epic and m_info['present'] and m_b_outs and p_outs and not (set(m_b_outs) & set(p_outs)):
            add_issue(
                group='C_CROSS_SOURCE_CONFLICT',
                severity='RED',
                code='MERMAID_PROSE_CONFLICT',
                alias_code='FLOW_MERMAID_PROSE_CONFLICT',
                autonomy_level=4,
                loc_suffix=f"E03#{bid}",
                title_msg=f"Mâu thuẫn đích kết thúc của nhánh `{bid}` giữa sơ đồ Mermaid và lời văn `E03`",
                statement=f"Mermaid vẽ `{bid} -> {', '.join(m_b_outs)}`, nhưng lời văn `{bid}` ghi kết thúc tại `{', '.join(p_outs)}`.",
                assessment='Sơ đồ Mermaid và mô tả chi tiết ngay trong cùng mục `E03` chỉ định hai kết quả đầu ra trái ngược nhau.',
                impact='Dev và QA đọc sơ đồ với đọc chữ sẽ hiểu hai hành vi kết thúc hoàn toàn khác nhau.',
                recommendation=f"Đồng bộ lại sơ đồ Mermaid và lời văn của `{bid}` về cùng tập kết quả đích chính xác.",
                target_node_id=p_from[0] if p_from else 'UNMAPPED',
            )

        merged_from = list(p_from)
        for m_sid in sorted(m_info['branch_from_steps'].get(bid, set())):
            if m_sid in step_index and m_sid not in merged_from:
                merged_from.append(m_sid)

        merged_outs = list(dict.fromkeys([*p_outs, *m_b_outs]))
        b_to_stps = [x['to'] for x in b_ev['to_stps']]
        for me in mermaid_edges:
            if me['from'] == bid and me['to'] in step_index and me['to'] not in b_to_stps:
                b_to_stps.append(me['to'])
        for co_sid in sorted(m_info.get('branch_colisted_stps', {}).get(bid, set())):
            for me in mermaid_edges:
                if me['from'] == co_sid and me['to'] in step_index and me['to'] != co_sid and me['to'] not in b_to_stps:
                    b_to_stps.append(me['to'])
                elif me['from'] == co_sid and me['to'] in out_set and me['to'] not in merged_outs:
                    merged_outs.append(me['to'])

        btxt = _compose_item_prose(b)
        b_mermaid_lbl = m_info.get('branch_labels', {}).get(bid, '')
        is_marked_gap = (
            (bid in m_info.get('branch_to_gap', set()))
            or bool(OPEN_BRANCH_GAP_RE.search(btxt))
            or bool(b_ev['unresolved_evidence'])
        )
        is_stadium_terminal = bid in m_info.get('branch_terminal_stadium', set())

        b['from_steps'] = merged_from
        b['prose_from_steps'] = p_from
        b['mermaid_from_steps'] = sorted(m_info['branch_from_steps'].get(bid, set()) & step_set)
        b['mapping'] = 'EXPLICIT' if merged_from else 'UNRESOLVED'
        b['outcomes'] = merged_outs
        b['prose_outcomes'] = p_outs
        b['mermaid_outcomes'] = m_b_outs
        b['to_steps'] = list(dict.fromkeys(b_to_stps))
        b['prose_to_steps'] = b_ev['to_stps']
        b['is_marked_gap'] = is_marked_gap
        b['is_explicit_abort'] = (not is_marked_gap) and (is_stadium_terminal or bool(EXPLICIT_EXCEPTION_ABORT_RE.search(f"{btxt} {b_mermaid_lbl}")))
        b['target_mapping'] = 'EXPLICIT' if (b['outcomes'] or b['to_steps'] or b['is_explicit_abort']) else 'UNRESOLVED'
        b['cited_brs'] = sorted(set(re.findall(r'\bBR-[A-Z]+-\d+\b', btxt)))
        b['cited_qs'] = sorted(set(q['id'] for q in q_items if re.search(r'\b' + re.escape(q['id']) + r'\b', btxt)))

    # Populate Evidence Graph Edges
    step_direct_outs: dict[str, list[str]] = {s['id']: [] for s in steps}
    has_mermaid_step_graph = any(me['from'] in step_index or me['to'] in step_index for me in mermaid_edges)

    if steps:
        if raw_trigger:
            register_edge(
                'START',
                step_ids[0],
                label='Trigger',
                kind='main',
                is_loop=False,
                mapping='EXPLICIT',
                evidence_ref='E03#Trigger',
            )

        # 2a. Explicit Mermaid edges
        for me in mermaid_edges:
            src_m, dst_m = me['from'], me['to']
            is_loop = (src_m in step_index and dst_m in step_index and step_index[dst_m] <= step_index[src_m])
            e_kind = 'branch' if (src_m in branch_set or dst_m in branch_set) else ('loop' if is_loop else 'main')
            accepted = register_edge(
                src_m,
                dst_m,
                label=me['label'],
                kind=e_kind,
                is_loop=is_loop,
                mapping='EXPLICIT',
                evidence_ref=me['source'],
                condition=me['label'],
            )
            if accepted and src_m in step_index and dst_m in out_set and dst_m not in step_direct_outs[src_m]:
                step_direct_outs[src_m].append(dst_m)

        # 2b. Explicit Step prose transitions
        for i, s in enumerate(steps):
            sid = s['id']
            s_ev = step_prose_ev[sid]
            stxt = _compose_item_prose(s)

            for tr in s_ev['to_stps']:
                dst_stp = tr['to']
                is_loop = step_index[dst_stp] <= i
                register_edge(
                    sid,
                    dst_stp,
                    label='Lặp lại' if is_loop else '',
                    kind='loop' if is_loop else 'main',
                    is_loop=is_loop,
                    mapping='EXPLICIT',
                    evidence_ref=f"E03#{sid}",
                    condition=tr['condition'],
                )

            for tr_o in s_ev['to_outs']:
                oid = tr_o['to']
                accepted = register_edge(
                    sid,
                    oid,
                    label='',
                    kind='main',
                    is_loop=False,
                    mapping='EXPLICIT',
                    evidence_ref=f"E03#{sid}",
                    condition=tr_o['condition'],
                )
                if accepted and oid not in step_direct_outs[sid]:
                    step_direct_outs[sid].append(oid)

            # 2c. Official Convention `CONV-FLOW-SEQ-01` (centrally guarded by Tier 2 `NEGATIVE` & Tier 3 `UNRESOLVED` in `register_edge`!)
            if not has_mermaid_step_graph and i < len(steps) - 1:
                next_sid = steps[i + 1]['id']
                is_consecutive_num = (_id_num(next_sid) - _id_num(sid) == 1)
                has_forward_explicit = any(step_index[tr['to']] > i for tr in s_ev['to_stps'])
                is_explicit_terminal = bool(TERMINAL_STEP_CUE_RE.search(stxt)) or (
                    bool(s_ev['to_outs']) and not s_ev['to_stps'] and 'nếu' not in stxt.casefold()
                )
                if is_consecutive_num and not has_forward_explicit and not is_explicit_terminal:
                    if register_edge(
                        sid,
                        next_sid,
                        label='',
                        kind='derived_seq',
                        is_loop=False,
                        mapping='DERIVED',
                        evidence_ref='CRM-DECISION-REVIEW::CONV-FLOW-SEQ-01',
                    ):
                        register_edge(
                            sid,
                            next_sid,
                            mapping='DERIVED',
                            kind='derived_seq',
                            evidence_ref=f"E03#sequence:{sid}->{next_sid}",
                        )

        # 2d. Explicit Branch edges (`STP -> Bxx`, `Bxx -> OUTxx`, `Bxx -> STPxx`)
        for b in branches:
            bid = b['id']
            for sid in b['from_steps']:
                ev_list = []
                if sid in b['mermaid_from_steps']:
                    ev_list.append('E03#mermaid')
                if sid in b['prose_from_steps']:
                    ev_list.append(f"E03#{bid}")
                for ev_r in (ev_list or [f"E03#{bid}"]):
                    register_edge(
                        sid,
                        bid,
                        label=bid,
                        kind='branch',
                        is_loop=False,
                        mapping='EXPLICIT',
                        evidence_ref=ev_r,
                        condition=m_info.get('branch_labels', {}).get(bid, ''),
                    )

            for oid in b['outcomes']:
                ev_list = []
                if oid in b['mermaid_outcomes']:
                    ev_list.append('E03#mermaid')
                if oid in b['prose_outcomes']:
                    ev_list.append(f"E03#{bid}")
                for ev_r in (ev_list or [f"E03#{bid}"]):
                    register_edge(
                        bid,
                        oid,
                        label='',
                        kind='branch',
                        is_loop=False,
                        mapping='EXPLICIT',
                        evidence_ref=ev_r,
                    )

            prose_loop_conds = {x['to']: x['condition'] for x in b['prose_to_steps']}
            for dst_stp in b['to_steps']:
                is_back = (not b['from_steps']) or any(step_index[dst_stp] <= step_index[fs] for fs in b['from_steps'] if fs in step_index)
                if any(me['from'] == bid and me['to'] == dst_stp for me in mermaid_edges):
                    register_edge(
                        bid,
                        dst_stp,
                        label=f"Quay về {dst_stp}" if is_back else '',
                        kind='loop' if is_back else 'branch',
                        is_loop=is_back,
                        mapping='EXPLICIT',
                        evidence_ref='E03#mermaid',
                    )
                if dst_stp in prose_loop_conds:
                    register_edge(
                        bid,
                        dst_stp,
                        label=f"Quay về {dst_stp}" if is_back else '',
                        kind='loop' if is_back else 'branch',
                        is_loop=is_back,
                        mapping='EXPLICIT',
                        evidence_ref=f"E03#{bid}",
                        condition=prose_loop_conds[dst_stp],
                    )
                elif (bid, dst_stp) not in edge_acc:
                    register_edge(
                        bid,
                        dst_stp,
                        label=f"Quay về {dst_stp}" if is_back else '',
                        kind='loop' if is_back else 'branch',
                        is_loop=is_back,
                        mapping='EXPLICIT',
                        evidence_ref=f"E03#{bid}",
                    )

        # 2e. Official Convention `CONV-FLOW-SINGLE-OUT-02` (centrally guarded by Tier 2 `NEGATIVE` & Tier 3 `UNRESOLVED` in `register_edge`!)
        if not has_mermaid_step_graph and len(outcomes) == 1:
            only_out = outcomes[0]
            last_s = steps[-1]
            last_sid = last_s['id']
            last_txt = _compose_item_prose(last_s)
            has_non_branch_out = any(src == last_sid and dst not in branch_set for (src, dst) in edge_acc)
            is_err_out = bool(ERROR_OUTCOME_CUE_RE.search(_compose_item_prose(only_out)))
            is_gap_step = bool(OPEN_BRANCH_GAP_RE.search(last_txt))
            if not has_non_branch_out and not is_err_out and not is_gap_step:
                if register_edge(
                    last_sid,
                    only_out['id'],
                    label='',
                    kind='derived_seq',
                    is_loop=False,
                    mapping='DERIVED',
                    evidence_ref='CRM-DECISION-REVIEW::CONV-FLOW-SINGLE-OUT-02',
                ):
                    if only_out['id'] not in step_direct_outs[last_sid]:
                        step_direct_outs[last_sid].append(only_out['id'])
                    register_edge(
                        last_sid,
                        only_out['id'],
                        kind='derived_seq',
                        mapping='DERIVED',
                        evidence_ref=f"E03#single-outcome:{last_sid}->{only_out['id']}",
                    )

    edges: list[dict] = list(edge_acc.values())

    # =========================================================================
    # STAGE 3: FLOW INTEGRITY VALIDATOR (GROUPS A, B, C, D + LEVEL 1-4 TRIAGE)
    # =========================================================================
    undefined_flow_refs: list[dict] = []

    if not is_epic:
        flow_status = 'NOT_APPLICABLE_NON_EPIC'
    elif not steps:
        flow_status = 'MISSING_FLOW'
        if m_info.get('unsupported_syntax'):
            add_issue(
                group='D_VERIFICATION_LIMIT',
                severity='AMBER',
                code='UNSUPPORTED_FLOW_SYNTAX',
                autonomy_level=3,
                loc_suffix='E03#mermaid',
                title_msg=f"Khối Mermaid trong `E03` dùng loại biểu đồ `{m_info['diagram_kind']}` chưa được bộ trích xuất bước hỗ trợ",
                statement=f"Dòng khai báo Mermaid: `{m_info['unsupported_syntax']}`",
                assessment='Đây là giới hạn cú pháp của parser (chỉ hỗ trợ `flowchart`, `graph`, `sequenceDiagram`), không tự động kết luận Spec viết sai.',
                impact='Độ bao phủ (`Coverage`) chuyển về `PARTIAL`; chưa trích xuất được đồ thị bước tự động.',
                recommendation='Chuyển sang `flowchart TD` / `sequenceDiagram` kèm mã `STPxx`, hoặc dùng AI Semantic Review để kiểm tra.',
            )
        add_issue(
            group='A_STRUCTURAL_MISSING',
            severity='RED',
            code='MISSING_FLOW',
            alias_code='FLOW_MISSING_STEPS',
            autonomy_level=4 if not (e03_txt or '').strip() else 3,
            loc_suffix='E03',
            title_msg='Mục `E03` chưa khai báo luồng bước xử lý `STPxx` có cấu trúc',
            statement=_clean(e03_txt)[:220] or 'Mục E03 đang để trống hoặc chỉ viết văn xuôi tự do.',
            assessment='Không tìm thấy bất kỳ định nghĩa bước `STP01..STPn` nào ở tiêu đề, danh sách hoặc bảng trong `E03`; công cụ không tự bịa bước giả.',
            impact='Không thể dựng sơ đồ luồng tổng thể và không thể gắn quy tắc/câu hỏi mở vào từng bước.',
            recommendation='Khai báo tường minh `Trigger`, các bước `STP01..STPn`, nhánh `Bxx` và kết quả `OUTxx` tại mục `E03`.',
        )
    else:
        flow_status = 'EXTRACTED'

        # --- Tier 1 Polarity Conflicts (`POSITIVE` vs unconditional `NEGATIVE` inside `E03`) ---
        for pc in polarity_conflicts:
            is_mermaid_vs_prose = ('mermaid' in pc['positive_source']) != ('mermaid' in pc['negative_source'])
            c_code = 'MERMAID_PROSE_CONFLICT' if is_mermaid_vs_prose else 'TRANSITION_CONDITION_CONFLICT'
            add_issue(
                group='C_CROSS_SOURCE_CONFLICT',
                severity='RED',
                code=c_code,
                alias_code='FLOW_MERMAID_PROSE_CONFLICT' if is_mermaid_vs_prose else None,
                autonomy_level=4,
                loc_suffix=f"E03#{pc['from']}->{pc['to']}",
                title_msg=f"Mâu thuẫn trực tiếp giữa cạnh `{pc['from']} → {pc['to']}` và mệnh đề phủ định tại `{pc['negative_source']}`",
                statement=f"`{pc['positive_source']}` nối `{pc['from']} → {pc['to']}`, nhưng `{pc['negative_source']}` quy định: `{_clean(pc['negative_clause'])[:180]}`.",
                assessment='Bằng chứng khẳng định và bằng chứng phủ định vô điều kiện xung đột trực tiếp trên cùng một quan hệ chuyển bước.',
                impact='Gây mâu thuẫn hành vi luồng giữa các phần trong cùng mục `E03`.',
                recommendation=f"Xóa cạnh `{pc['from']} → {pc['to']}` hoặc điều chỉnh lại mệnh đề phủ định tại `{pc['negative_source']}`.",
                target_node_id=pc['from'] if pc['from'] in step_set else 'UNMAPPED',
            )

        # --- GROUP D: Parser Syntax & Partial Parse Limits ---
        if m_info.get('unsupported_syntax'):
            add_issue(
                group='D_VERIFICATION_LIMIT',
                severity='AMBER',
                code='UNSUPPORTED_FLOW_SYNTAX',
                autonomy_level=3,
                loc_suffix='E03#mermaid',
                title_msg=f"Khối Mermaid trong `E03` dùng cú pháp `{m_info['diagram_kind']}` chưa được hỗ trợ trích xuất cạnh",
                statement=f"Header Mermaid: `{m_info['unsupported_syntax']}`",
                assessment='Giới hạn của parser đối với loại sơ đồ này; công cụ chỉ đọc phần lời văn `E03` và hạ `Coverage` xuống `PARTIAL`.',
                impact='Các cạnh chỉ vẽ trong khối Mermaid loại này chưa được đối chiếu tự động.',
                recommendation='Sử dụng `flowchart TD` hoặc `sequenceDiagram` nếu muốn đối chiếu đồ thị tự động 2 chiều.',
            )
        if m_info.get('unparsed_lines'):
            sample_ln = '; '.join(m_info['unparsed_lines'][:2])
            add_issue(
                group='D_VERIFICATION_LIMIT',
                severity='AMBER',
                code='PARTIAL_FLOW_PARSE',
                autonomy_level=3,
                loc_suffix='E03#mermaid',
                title_msg=f"Parser chỉ đọc được một phần khối Mermaid (`{len(m_info['unparsed_lines'])}` dòng cạnh chưa phân tích được)",
                statement=f"Dòng chưa đọc được: `{sample_ln[:200]}`",
                assessment='Giới hạn parser trên cú pháp Mermaid phức tạp; công cụ tách biệt rõ cảnh báo này với lỗi nghiệp vụ của Spec.',
                impact='Độ bao phủ (`Coverage`) hạ xuống `PARTIAL` để tránh báo hoàn tất giả.',
                recommendation='Đơn giản hóa cú pháp dòng cạnh Mermaid trên hoặc chạy `--ai-review` để xác minh.',
            )

        # Unverified non-negated prose mentions (`UNVERIFIED_TRANSITION`)
        unverified_prose_pairs: list[tuple[str, str, str]] = []
        for sid, sev in step_prose_ev.items():
            for um in sev['unverified_mentions']:
                if (sid, um['target']) not in edge_acc:
                    unverified_prose_pairs.append((sid, um['target'], um['clause']))
        for bid, bev in branch_prose_ev.items():
            for um in bev['unverified_mentions']:
                if (bid, um['target']) not in edge_acc and (um['target'], bid) not in edge_acc:
                    unverified_prose_pairs.append((bid, um['target'], um['clause']))

        for u_src, u_dst, u_cl in unverified_prose_pairs[:4]:
            add_issue(
                group='D_VERIFICATION_LIMIT',
                severity='AMBER',
                code='UNVERIFIED_TRANSITION',
                autonomy_level=3,
                loc_suffix=f"E03#{u_src}",
                title_msg=f"Nhắc tới `{u_dst}` tại `{u_src}` nhưng chưa rõ quan hệ chuyển bước (`UNVERIFIED_TRANSITION`)",
                statement=f"`{u_src}`: {_clean(u_cl)[:180]}",
                assessment='Công cụ không đồng nhất sự xuất hiện của mã ID với cạnh chuyển bước `EXPLICIT` khi thiếu động từ điều hướng rõ ràng.',
                impact='Cạnh này không được tự vẽ lên sơ đồ chính cho tới khi được xác nhận.',
                recommendation=f"Ghi rõ động từ chuyển tiếp (ví dụ `dẫn tới {u_dst}` / `không áp dụng {u_dst}`) hoặc chạy `--ai-review`.",
                target_node_id=u_src if u_src in step_set else 'UNMAPPED',
                ai_suggestion={'from': u_src, 'to': u_dst, 'reason': f"Xuất hiện `{u_dst}` trong lời văn `{u_src}` nhưng chưa rõ chiều chuyển tiếp."},
            )

        if unverified_refs:
            add_issue(
                group='D_VERIFICATION_LIMIT',
                severity='AMBER',
                code='MISSING_FLOW_EVIDENCE',
                autonomy_level=1,
                loc_suffix='References',
                title_msg=f"Thiếu `{len(unverified_refs)}` tệp nguồn thẩm quyền để xác minh đầy đủ căn cứ luồng",
                statement=', '.join(f"`{r.get('reference_id') or r.get('id') or r.get('raw_id') or 'REF'}`" for r in unverified_refs[:5]),
                assessment='Một số mã quy tắc/ràng buộc được dẫn chiếu trong luồng chưa truy xuất được tệp nguồn.',
                impact='Trạng thái `Authority = UNVERIFIED` và `Coverage = PARTIAL`.',
                recommendation='Bổ sung tệp nguồn còn thiếu hoặc kiểm tra lại đường dẫn liên kết.',
            )

        # --- GROUP A: Structural Completeness Checks ---
        if not raw_trigger:
            add_issue(
                group='A_STRUCTURAL_MISSING',
                severity='RED',
                code='MISSING_TRIGGER',
                alias_code='FLOW_MISSING_TRIGGER',
                autonomy_level=3,
                loc_suffix='E03#Trigger',
                title_msg='Mục `E03` chưa khai báo `Trigger` (sự kiện kích hoạt luồng)',
                statement='Không tìm thấy dòng `Trigger:` / `Khởi đầu:` / `Sự kiện kích hoạt:` hoặc nút `START` trong `E03`.',
                assessment='Thiếu điều kiện kích hoạt Use Case; công cụ không tự lấy mục tiêu ở `E01` để đắp thay cho `Trigger`.',
                impact='Không xác định được ai/sự kiện nào khởi phát `STP01` và điều kiện biên đầu vào.',
                recommendation='Bổ sung dòng `- **Trigger:** ...` tường minh ở đầu mục `E03`.',
                target_node_id=step_ids[0],
            )

        if _id_num(step_ids[0]) != 1:
            add_issue(
                group='A_STRUCTURAL_MISSING',
                severity='RED',
                code='MISSING_ENTRY_STEP',
                autonomy_level=3,
                loc_suffix=f"E03#{step_ids[0]}",
                title_msg=f"Không tìm thấy bước bắt đầu `STP01` (luồng bắt đầu từ `{step_ids[0]}`)",
                statement=f"Danh sách bước hiện tại bắt đầu ở `{step_ids[0]}`: `{', '.join(step_ids)}`.",
                assessment='Bước khởi đầu chuẩn `STP01` bị thiếu nên điểm nhập luồng chưa được xác nhận.',
                impact='Nguy cơ bỏ sót bước kiểm quyền hoặc khởi tạo đầu luồng.',
                recommendation=f"Bổ sung `STP01` hoặc xác nhận lại mã bước bắt đầu của Use Case.",
                target_node_id=step_ids[0],
            )

        if not outcomes:
            add_issue(
                group='A_STRUCTURAL_MISSING',
                severity='RED',
                code='MISSING_OUTCOMES',
                alias_code='FLOW_MISSING_OUTCOMES',
                autonomy_level=4,
                loc_suffix='E03#Outcomes',
                title_msg='Mục `E03` chưa khai báo bất kỳ kết quả đầu ra `OUTxx` nào',
                statement=f"Đã khai báo {len(steps)} bước (`{', '.join(step_ids)}`) nhưng có `0` định nghĩa `OUT01..OUTk`.",
                assessment='Luồng xử lý có bước thực hiện nhưng không định nghĩa trạng thái kết thúc / Postconditions.',
                impact='Dev và QA không có căn cứ nghiệm thu đầu ra hợp lệ và đầu ra từ chối/lỗi.',
                recommendation='Định nghĩa đầy đủ các kết quả kết thúc `OUT01..OUTk` và nối rõ từ bước/nhánh tương ứng.',
                target_node_id=step_ids[-1],
            )

        # --- GROUP B: Duplicate Nodes, Sequence Gaps & Ambiguous Transitions ---
        for dup in duplicate_defs:
            add_issue(
                group='B_GRAPH_INTEGRITY',
                severity='RED',
                code='DUPLICATE_FLOW_NODE',
                autonomy_level=3,
                loc_suffix=f"E03#{dup['id']}",
                title_msg=f"Trùng mã định nghĩa `{dup['id']}` trong `E03` (dòng {dup['first_line']} và dòng {dup['dup_line']})",
                statement=f"`{dup['id']}` được định nghĩa lặp lại với tiêu đề `{dup['title']}`.",
                assessment='Hai nút luồng dùng chung một mã định danh khiến tham chiếu từ Rule/AC bị nhập nhằng.',
                impact='Làm sai lệch ánh xạ cạnh và truy vết quy tắc theo bước.',
                recommendation=f"Đánh số lại mã bị trùng `{dup['id']}` trong mục `E03`.",
                target_node_id=dup['id'] if dup['id'] in step_set else 'UNMAPPED',
            )

        gap_pairs: set[tuple[str, str]] = set()
        for idx_num in range(len(step_ids) - 1):
            cur_id, nxt_id = step_ids[idx_num], step_ids[idx_num + 1]
            n_cur, n_nxt = _id_num(cur_id), _id_num(nxt_id)
            if n_nxt - n_cur > 1:
                gap_pairs.add((cur_id, nxt_id))
                missing_span = ', '.join(f"STP{k:02d}" for k in range(n_cur + 1, n_nxt))
                add_issue(
                    group='B_GRAPH_INTEGRITY',
                    severity='AMBER',
                    code='STEP_SEQUENCE_GAP',
                    alias_code='FLOW_STEP_SEQUENCE_GAP',
                    autonomy_level=3,
                    loc_suffix=f"E03#{cur_id}->{nxt_id}",
                    title_msg=f"Cảnh báo khoảng trống số thứ tự giữa `{cur_id}` và `{nxt_id}` (khuyết `{missing_span}`)",
                    statement=f"Thứ tự bước trong `E03` nhảy từ `{cur_id}` sang `{nxt_id}`.",
                    assessment='Có thể bước cũ đã được xóa để giữ ID ổn định hoặc bị bỏ sót; công cụ không tự nối tắt qua khoảng trống nếu chưa khai báo chuyển bước.',
                    impact='Nếu chưa khai báo cạnh nối tường minh, luồng sẽ dừng kiểm tra tại điểm nhảy số.',
                    recommendation=f"Nếu cố ý giữ ID ổn định, khai báo rõ `{cur_id} -> {nxt_id}`; nếu bỏ sót thì bổ sung `{missing_span}`.",
                    target_node_id=cur_id,
                )

        for sid, sev in step_prose_ev.items():
            for amb in sev['ambiguous']:
                add_issue(
                    group='B_GRAPH_INTEGRITY',
                    severity='RED',
                    code='AMBIGUOUS_TRANSITION',
                    autonomy_level=4,
                    loc_suffix=f"E03#{sid}",
                    title_msg=f"Chuyển tiếp mơ hồ từ `{sid}` tới `{' hoặc '.join(amb['targets'])}` chưa tách điều kiện rẽ nhánh",
                    statement=_clean(amb['clause'])[:190],
                    assessment='Một mệnh đề nêu nhiều đích đến bằng `hoặc`/`hay` nhưng không gắn điều kiện phân nhánh rõ ràng.',
                    impact='Không xác định được khi nào hệ thống đi theo từng nhánh.',
                    recommendation=f"Tách điều kiện cụ thể (hoặc khai báo nhánh `Bxx`) cho từng đích `{' / '.join(amb['targets'])}`.",
                    target_node_id=sid,
                )
        for bid, bev in branch_prose_ev.items():
            for amb in bev['ambiguous']:
                add_issue(
                    group='B_GRAPH_INTEGRITY',
                    severity='RED',
                    code='AMBIGUOUS_TRANSITION',
                    autonomy_level=4,
                    loc_suffix=f"E03#{bid}",
                    title_msg=f"Nhánh `{bid}` nêu nhiều đích `{' hoặc '.join(amb['targets'])}` chưa tách điều kiện",
                    statement=_clean(amb['clause'])[:190],
                    assessment='Nhánh rẽ có nhiều kết quả/bước đích nhưng chưa chỉ rõ tiêu chí phân định.',
                    impact='Gây mơ hồ khi lập trình và viết test case cho nhánh ngoại lệ.',
                    recommendation=f"Nêu rõ điều kiện cho từng kết quả `{' / '.join(amb['targets'])}`.",
                    target_node_id=branch_map[bid]['from_steps'][0] if branch_map[bid]['from_steps'] else 'UNMAPPED',
                )

        # Dangling Branches
        for b in branches:
            bid = b['id']
            btxt_short = f"`{bid} — {b['title']}`: {b['summary'][:150]}"
            if not b['from_steps'] and not (b['outcomes'] or b['to_steps'] or b['is_explicit_abort']):
                add_issue(
                    group='A_STRUCTURAL_MISSING',
                    severity='RED',
                    code='DANGLING_BRANCH',
                    alias_code='FLOW_DANGLING_BRANCH',
                    autonomy_level=4,
                    loc_suffix=f"E03#{bid}",
                    title_msg=f"Nhánh `{bid}` bị treo cả hai đầu (thiếu bước nguồn `STPxx` và thiếu đích `OUTxx`/vòng lặp)",
                    statement=btxt_short,
                    assessment='Nhánh rẽ không chỉ rõ tách ra từ bước `STPxx` nào và cũng không có kết quả kết thúc hay bước quay lại.',
                    impact='Không thể xác định điểm kích hoạt và kết quả xử lý của nhánh ngoại lệ này.',
                    recommendation=f"Ghi rõ bước nguồn (`Tại STPxx...`) và kết quả đích (`dẫn tới OUTxx` hoặc `quay lại STPxx`) cho `{bid}`.",
                    target_node_id='UNMAPPED',
                )
            elif not b['from_steps']:
                add_issue(
                    group='A_STRUCTURAL_MISSING',
                    severity='RED',
                    code='DANGLING_BRANCH',
                    alias_code='FLOW_DANGLING_BRANCH',
                    autonomy_level=3,
                    loc_suffix=f"E03#{bid}",
                    title_msg=f"Nhánh `{bid}` chưa khai báo bước nguồn `STPxx` (`UNRESOLVED`)",
                    statement=btxt_short,
                    assessment='Nhánh rẽ được định nghĩa nhưng không có bước `STPxx` nào dẫn tới nó và bản thân nhánh không ghi bước gốc.',
                    impact='Không xác định được thời điểm kiểm tra/rẽ nhánh trong luồng xử lý.',
                    recommendation=f"Chỉ rõ `{bid}` rẽ ra từ bước `STPxx` nào trong `E03`.",
                    target_node_id='UNMAPPED',
                )
            elif not (b['outcomes'] or b['to_steps'] or b['is_explicit_abort']):
                lvl = 4 if (b['is_marked_gap'] or b['cited_qs']) else 3
                add_issue(
                    group='A_STRUCTURAL_MISSING',
                    severity='RED',
                    code='DANGLING_BRANCH',
                    alias_code='FLOW_DANGLING_BRANCH',
                    autonomy_level=lvl,
                    loc_suffix=f"E03#{bid}",
                    title_msg=f"Nhánh `{bid}` cụt đầu ra (chưa khai báo `OUTxx` hoặc bước quay lại)",
                    statement=f"`{bid} — {b['title']}` (từ `{', '.join(b['from_steps'])}`): {b['summary'][:150]}",
                    assessment='Nhánh rẽ có bước xuất phát nhưng chưa xác định kết quả đầu ra `OUTxx` hoặc bước lặp lại.',
                    impact='Hệ thống không rõ trạng thái kết thúc khi rơi vào nhánh này.',
                    recommendation=f"Chốt kết quả đích `OUTxx` hoặc bước quay lại `STPxx` cho `{bid}`.",
                    target_node_id=b['from_steps'][0],
                )

        # Missing Transitions, Dead-End Steps, Unreachable Steps & Orphan Outcomes
        outgoing_by_step: dict[str, list[dict]] = {sid: [] for sid in step_ids}
        incoming_by_step: dict[str, list[dict]] = {sid: [] for sid in step_ids}
        incoming_by_out: dict[str, list[dict]] = {oid: [] for oid in outcome_map}

        for e in edges:
            if e['from'] in outgoing_by_step:
                outgoing_by_step[e['from']].append(e)
            if e['to'] in incoming_by_step:
                incoming_by_step[e['to']].append(e)
            if e['to'] in incoming_by_out:
                incoming_by_out[e['to']].append(e)

        for idx_s, sid in enumerate(step_ids):
            outs_of_s = outgoing_by_step[sid]
            non_branch_outs = [e for e in outs_of_s if e['to'] not in branch_set]
            next_gap_stp = step_ids[idx_s + 1] if (idx_s < len(step_ids) - 1 and (sid, step_ids[idx_s + 1]) in gap_pairs) else None

            if next_gap_stp and not non_branch_outs:
                add_issue(
                    group='A_STRUCTURAL_MISSING',
                    severity='RED',
                    code='MISSING_TRANSITION',
                    autonomy_level=3,
                    loc_suffix=f"E03#{sid}",
                    title_msg=f"Thiếu quan hệ chuyển bước tiếp theo sau `{sid}` (trước khoảng nhảy số `{next_gap_stp}`)",
                    statement=f"`{sid} — {steps[idx_s]['title']}` chưa chỉ định chuyển sang `{next_gap_stp}` hay kết thúc tại `OUTxx`.",
                    assessment='Khi có khoảng nhảy số bước, quy ước tuần tự không tự động nối tắt nếu Spec chưa ghi rõ.',
                    impact=f"Đường đi từ `{sid}` tới `{next_gap_stp}` bị đứt trên sơ đồ luồng.",
                    recommendation=f"Khai báo tường minh chuyển tiếp từ `{sid}` sang `{next_gap_stp}` (hoặc bổ sung bước bị thiếu).",
                    target_node_id=sid,
                    ai_suggestion={'from': sid, 'to': next_gap_stp, 'reason': f"Đề xuất nối `{sid} -> {next_gap_stp}` nếu bước ở giữa đã bị lược bỏ có chủ đích."},
                )

            if not outs_of_s:
                cand_out = next(
                    (oid for oid in outcome_map if not incoming_by_out[oid] and not _is_negated_suggestion(sid, oid)),
                    None,
                )
                add_issue(
                    group='A_STRUCTURAL_MISSING',
                    severity='RED',
                    code='DEAD_END_STEP',
                    alias_code='FLOW_DEAD_END_STEP',
                    autonomy_level=4,
                    loc_suffix=f"E03#{sid}",
                    title_msg=f"Bước `{sid}` bị cụt đầu ra (không dẫn tới bước kế tiếp, nhánh rẽ hay kết quả `OUTxx`)",
                    statement=f"`{sid} — {steps[idx_s]['title']}`: {steps[idx_s]['summary'][:160]}",
                    assessment='Bước xử lý không có bất kỳ chuyển tiếp đầu ra hợp lệ nào; quy ước suy diễn đã dừng lại khi gặp phủ định hoặc chưa xác định.',
                    impact='Luồng xử lý bị treo tại bước này mà không xác định được kết quả hoàn tất.',
                    recommendation=f"Khai báo tường minh kết quả đầu ra (ví dụ `kết thúc tại OUT01`) hoặc bước tiếp theo cho `{sid}`.",
                    target_node_id=sid,
                    ai_suggestion={'from': sid, 'to': cand_out, 'reason': f"Ứng viên kết quả chưa được nối `{cand_out}` (chỉ hiển thị ở vùng đề xuất, cần xác nhận)."} if cand_out else None,
                )
            elif idx_s == len(step_ids) - 1 and outcomes and not non_branch_outs:
                cand_out = next(
                    (oid for oid in outcome_map if not incoming_by_out[oid] and not _is_negated_suggestion(sid, oid)),
                    None,
                )
                add_issue(
                    group='A_STRUCTURAL_MISSING',
                    severity='RED',
                    code='DEAD_END_STEP',
                    alias_code='FLOW_DEAD_END_STEP',
                    autonomy_level=4,
                    loc_suffix=f"E03#{sid}",
                    title_msg=f"Bước cuối `{sid}` chỉ có nhánh rẽ `{', '.join(e['to'] for e in outs_of_s)}`, thiếu đường dẫn tới kết quả hoàn tất `OUTxx`",
                    statement=f"`{sid} — {steps[idx_s]['title']}`: {steps[idx_s]['summary'][:160]}",
                    assessment='Bước cuối luồng chưa chỉ định kết quả `OUTxx` khi xử lý thành công hoặc đã bị chặn bởi phủ định/chưa xác định.',
                    impact='Nhánh thành công (Happy Path) bị đứt trước khi chạm tới Outcome.',
                    recommendation=f"Ghi rõ kết quả hoàn tất tại `{sid}` (ví dụ `trả kết quả theo OUT01`) hoặc cập nhật sơ đồ Mermaid trong `E03`.",
                    target_node_id=sid,
                    ai_suggestion={'from': sid, 'to': cand_out, 'reason': f"Ứng viên kết thúc `{cand_out}` cho Happy Path của `{sid}`."} if cand_out else None,
                )

        # True Graph Reachability BFS from Entry Step (`step_ids[0]`)
        adj_all: dict[str, list[str]] = {}
        for e in edges:
            adj_all.setdefault(e['from'], []).append(e['to'])

        reachable: set[str] = set()
        queue = [step_ids[0]]
        while queue:
            curr = queue.pop(0)
            if curr in reachable:
                continue
            reachable.add(curr)
            for nxt in adj_all.get(curr, []):
                if nxt not in reachable:
                    queue.append(nxt)

        for idx_s, sid in enumerate(step_ids):
            if idx_s > 0 and sid not in reachable:
                add_issue(
                    group='B_GRAPH_INTEGRITY',
                    severity='RED',
                    code='UNREACHABLE_STEP',
                    alias_code='FLOW_UNREACHABLE_STEP',
                    autonomy_level=4,
                    loc_suffix=f"E03#{sid}",
                    title_msg=f"Bước `{sid}` không thể đi tới từ điểm bắt đầu luồng (`UNREACHABLE_STEP`)",
                    statement=f"`{sid} — {steps[idx_s]['title']}` không nằm trên bất kỳ đường đi nào xuất phát từ `{step_ids[0]}`.",
                    assessment='Bước trước đó đã kết thúc luồng sớm, phủ định chuyển bước hoặc bị đứt chuyển tiếp khiến bước này bị cô lập.',
                    impact='Logic nghiệp vụ tại bước này trở thành dead-code trong thiết kế luồng.',
                    recommendation=f"Kiểm tra điều kiện rẽ nhánh ở các bước trước để nối đường đi hợp lệ tới `{sid}`.",
                    target_node_id=sid,
                )

        for oid, o_obj in outcome_map.items():
            if not incoming_by_out[oid]:
                add_issue(
                    group='A_STRUCTURAL_MISSING',
                    severity='RED',
                    code='ORPHAN_OUTCOME',
                    alias_code='FLOW_ORPHAN_OUTCOME',
                    autonomy_level=4,
                    loc_suffix=f"E03#{oid}",
                    title_msg=f"Kết quả đầu ra `{oid}` mồ côi (không có bước `STPxx` hay nhánh `Bxx` nào dẫn tới)",
                    statement=f"`{oid} — {o_obj['title']}`: {o_obj['summary'][:150]}",
                    assessment='Outcome được liệt kê ở cuối `E03` nhưng không được nối từ bất kỳ bước hoặc nhánh rẽ nào.',
                    impact='Tạo kết quả thừa hoặc bỏ sót đường dẫn lỗi/thành công trong luồng.',
                    recommendation=f"Gắn `{oid}` vào đúng bước `STPxx` hoặc nhánh `Bxx` tạo ra kết quả này.",
                    target_node_id='UNMAPPED',
                )

        # Check `LOOP_WITHOUT_EXIT` and `NO_TERMINAL_PATH`
        abort_branch_ids = {b['id'] for b in branches if b['is_explicit_abort']}
        terminal_targets = out_set | abort_branch_ids
        trapped_cycles = _find_cycles_without_exit(step_set | branch_set, adj_all, terminal_targets)
        for cyc in trapped_cycles:
            add_issue(
                group='B_GRAPH_INTEGRITY',
                severity='RED',
                code='LOOP_WITHOUT_EXIT',
                autonomy_level=4,
                loc_suffix=f"E03#{'->'.join(cyc)}",
                title_msg=f"Vòng lặp `{' → '.join(cyc)}` không có đường thoát ra kết quả kết thúc (`LOOP_WITHOUT_EXIT`)",
                statement=f"Chu trình khép kín giữa `{', '.join(cyc)}` không có bất kỳ cạnh nào dẫn ra `OUTxx` hoặc nhánh dừng hợp lệ.",
                assessment='Mọi đường đi trong chu trình đều quay vòng trở lại chính nó.',
                impact='Quy trình nghiệp vụ rơi vào vòng lặp vô hạn, không thể hoàn tất.',
                recommendation=f"Bổ sung điều kiện thoát vòng lặp (ví dụ đạt kết quả `OUTxx` hoặc vượt ngưỡng thử lại) cho `{cyc[-1]}`.",
                target_node_id=next((x for x in cyc if x in step_set), step_ids[0]),
            )

        if outcomes and not (reachable & terminal_targets):
            add_issue(
                group='B_GRAPH_INTEGRITY',
                severity='RED',
                code='NO_TERMINAL_PATH',
                autonomy_level=4,
                loc_suffix='E03',
                title_msg='Không tồn tại bất kỳ đường đi nào từ điểm bắt đầu tới kết quả đầu ra hợp lệ (`NO_TERMINAL_PATH`)',
                statement=f"Từ `{step_ids[0]}` có thể đi tới `{', '.join(sorted(reachable))}`, nhưng không chạm tới bất kỳ `OUTxx` nào.",
                assessment='Toàn bộ đường đi từ bước đầu đều bị đứt giữa chừng hoặc kẹt trong vòng lặp.',
                impact='Use Case không có kịch bản hoàn tất khả thi nào trên đồ thị luồng.',
                recommendation='Đảm bảo ít nhất một đường đi chính (Happy Path) nối liền từ `STP01` tới một `OUTxx` hợp lệ.',
                target_node_id=step_ids[-1],
            )

        # --- GROUP C: Cross-Source Conflicts (Mermaid vs Prose, Condition Conflicts, Flow vs E05 Rules, Flow vs E14 ACs) ---
        if m_info['present'] and not m_info.get('unsupported_syntax'):
            mermaid_stps = {t for t in m_info['mentioned_tokens'] if t.startswith('STP')}
            missing_in_mermaid = [sid for sid in step_ids if sid not in mermaid_stps]
            if mermaid_stps and missing_in_mermaid:
                add_issue(
                    group='C_CROSS_SOURCE_CONFLICT',
                    severity='RED',
                    code='MERMAID_PROSE_CONFLICT',
                    alias_code='FLOW_MERMAID_PROSE_CONFLICT',
                    autonomy_level=3,
                    loc_suffix='E03#mermaid',
                    title_msg=f"Sơ đồ Mermaid trong `E03` bỏ sót bước `{', '.join(missing_in_mermaid)}` đã định nghĩa ở lời văn",
                    statement=f"Lời văn `E03` định nghĩa `{', '.join(step_ids)}`, nhưng khối `mermaid` chỉ có `{', '.join(sorted(mermaid_stps))}`.",
                    assessment='Sơ đồ Mermaid nội bộ của Epic không khớp với danh sách bước xử lý bên dưới.',
                    impact='Gây hiểu nhầm luồng tổng thể khi đọc sơ đồ so với đọc chi tiết bước.',
                    recommendation=f"Cập nhật khối `mermaid` trong `E03` để bao phủ đầy đủ `{', '.join(missing_in_mermaid)}`.",
                    target_node_id=missing_in_mermaid[0],
                )

        for cc in condition_conflicts:
            add_issue(
                group='C_CROSS_SOURCE_CONFLICT',
                severity='RED',
                code='TRANSITION_CONDITION_CONFLICT',
                autonomy_level=4,
                loc_suffix=f"E03#{cc['from']}->{cc['to']}",
                title_msg=f"Mâu thuẫn điều kiện chuyển bước trên cạnh `{cc['from']} → {cc['to']}`",
                statement=f"Hai nguồn `{', '.join(cc['evidence'])}` ghi hai điều kiện trái chiều: `{cc['cond_a']}` vs `{cc['cond_b']}`.",
                assessment='Cùng một cạnh chuyển tiếp nhưng hai nơi quy định điều kiện kích hoạt ngược cực nhau.',
                impact='Không xác định được điều kiện đúng để thực hiện chuyển bước.',
                recommendation=f"Thống nhất điều kiện chuyển từ `{cc['from']}` sang `{cc['to']}` giữa sơ đồ và lời văn.",
                target_node_id=cc['from'] if cc['from'] in step_set else 'UNMAPPED',
            )

        # Check `FLOW_RULE_CONFLICT`: an `E05` rule explicitly prohibits a transition `(src -> dst)` drawn in `E03`
        for br in epic_rules:
            br_text = f"{br['title']}. {br['body']}"
            for cl in _split_clauses(br_text):
                referenced_srcs = [t for t in FLOW_TOKEN_RE.findall(cl.upper()) if t in (step_set | branch_set)]
                if not referenced_srcs:
                    continue
                for cue_re in (CUE_TO_OUT_RE, CUE_TO_STP_RE, CUE_TO_BRANCH_RE):
                    for m_c in cue_re.finditer(cl):
                        dst_tok = m_c.group('id').upper()
                        if _is_negated_before(cl, m_c.start()):
                            for src_tok in referenced_srcs:
                                if src_tok != dst_tok and (src_tok, dst_tok) in edge_acc:
                                    add_issue(
                                        group='C_CROSS_SOURCE_CONFLICT',
                                        severity='RED',
                                        code='FLOW_RULE_CONFLICT',
                                        autonomy_level=4,
                                        loc_suffix=f"{br['id']} vs E03#{src_tok}",
                                        title_msg=f"Luồng `E03` vẽ `{src_tok} → {dst_tok}` mâu thuẫn trực tiếp với quy tắc `{br['id']}` (`E05`)",
                                        statement=f"`{br['id']}` quy định: `{_clean(cl)[:180]}`, nhưng `E03` đang nối `{src_tok} → {dst_tok}` (`{', '.join(edge_acc[(src_tok, dst_tok)]['evidence'])}`).",
                                        assessment='Đồ thị luồng trong `E03` cho phép đường đi mà Business Rule tại `E05` đã cấm.',
                                        impact='Triển khai theo sơ đồ `E03` sẽ vi phạm trực tiếp Business Rule của chính Epic.',
                                        recommendation=f"Xóa/sửa cạnh `{src_tok} → {dst_tok}` tại `E03` hoặc hiệu chỉnh lại `{br['id']}`.",
                                        target_node_id=src_tok if src_tok in step_set else 'UNMAPPED',
                                    )

        # Check `FLOW_AC_CONFLICT`: an `E14` AC requires `src -> OUT_X` where `src` in `E03` exclusively transitions to `OUT_Y != OUT_X`
        for ac in (ac_eval.get('items') or []):
            for cl in _split_clauses(ac['raw']):
                ac_stps = [t for t in re.findall(r'\b(STP\d{2,3}|B\d{2,3})\b', cl.upper()) if t in (step_set | branch_set)]
                if len(ac_stps) != 1:
                    continue
                src_tok = ac_stps[0]
                actual_outs = {dst for (s_k, dst) in edge_acc if s_k == src_tok and dst in out_set}
                if not actual_outs:
                    continue
                for m_o in CUE_TO_OUT_RE.finditer(cl):
                    if _is_negated_before(cl, m_o.start()):
                        continue
                    exp_out = m_o.group('id').upper()
                    if exp_out in out_set and exp_out not in actual_outs:
                        add_issue(
                            group='C_CROSS_SOURCE_CONFLICT',
                            severity='RED',
                            code='FLOW_AC_CONFLICT',
                            autonomy_level=4,
                            loc_suffix=f"{ac['id']} vs E03#{src_tok}",
                            title_msg=f"Tiêu chí nghiệm thu `{ac['id']}` (`E14`) kỳ vọng `{src_tok} → {exp_out}` trái với luồng `E03` (`{', '.join(sorted(actual_outs))}`)",
                            statement=f"`{ac['id']}`: `{_clean(cl)[:180]}` (trong khi `E03` nối `{src_tok} → {', '.join(sorted(actual_outs))}`).",
                            assessment='Kết quả đầu ra kỳ vọng trong Acceptance Criteria không khớp với đường đi trên sơ đồ `E03`.',
                            impact='Test case QA viết từ `E14` sẽ fail so với code viết từ `E03`.',
                            recommendation=f"Đồng bộ kết quả đích của `{src_tok}` giữa `E03` và `{ac['id']}` (`E14`).",
                            target_node_id=src_tok if src_tok in step_set else 'UNMAPPED',
                        )

        # Undefined Flow Node References across the Epic (`UNDEFINED_FLOW_NODE_REF`)
        if parsed is not None and sections_mod is not None:
            undefined_flow_refs = _scan_undefined_flow_refs(art_id, parsed, known_flow_ids, sections_mod)
            for uref in undefined_flow_refs:
                lns_str = ', '.join(f"L{ln}" for ln in uref['lines'])
                add_issue(
                    group='B_GRAPH_INTEGRITY',
                    severity='RED',
                    code='UNDEFINED_FLOW_NODE_REF',
                    alias_code='FLOW_UNDEFINED_NODE_REF',
                    autonomy_level=3,
                    loc_suffix=lns_str,
                    title_msg=f"Tham chiếu mã luồng `{uref['id']}` không tồn tại trong định nghĩa `E03`",
                    statement=f"Hồ sơ nhắc tới `{uref['id']}` tại `{lns_str}`, nhưng `E03` chỉ định nghĩa `{', '.join(sorted(known_flow_ids)) or '0 mã'}`.",
                    assessment='Tham chiếu treo tới bước, nhánh hoặc kết quả chưa được khai báo trong danh sách định nghĩa của Use Case.',
                    impact='Đứt liên kết truy vết giữa sơ đồ / Business Rule / AC với định nghĩa bước/nhánh.',
                    recommendation=f"Định nghĩa `{uref['id']}` tại mục `E03` hoặc sửa lại mã tham chiếu tại `{lns_str}`.",
                    target_node_id='UNMAPPED',
                )

        has_group_d_ambiguity = any(iss['code'] in {'UNVERIFIED_TRANSITION', 'PARTIAL_FLOW_PARSE', 'UNSUPPORTED_FLOW_SYNTAX'} for iss in flow_issues)
        if has_group_d_ambiguity and semantic_review_status != 'AI_REVIEW_APPLIED':
            add_issue(
                group='D_VERIFICATION_LIMIT',
                severity='AMBER',
                code='SEMANTIC_REVIEW_REQUIRED',
                autonomy_level=2,
                loc_suffix='E03',
                title_msg='Cần chạy AI Semantic Review (`--ai-review`) để xác minh các mệnh đề luồng vượt khả năng phân tích cú pháp tĩnh',
                statement='Phát hiện tham chiếu chuyển tiếp hoặc dòng Mermaid chưa xác minh tất định bằng parser.',
                assessment='Parser tĩnh không tự đoán ngữ nghĩa tiếng Việt phức tạp để tránh vẽ cạnh sai.',
                impact='Trạng thái `Semantic Review = PENDING` và `Coverage = PARTIAL`.',
                recommendation='Chạy `kit.py view --emit-review-packet` và áp kết quả phân tích của Agent qua `--ai-review`.',
                target_node_id='UNMAPPED',
            )

    flow_red_errors = [iss for iss in flow_issues if iss['severity'] == 'RED']
    flow_amber_warnings = [iss for iss in flow_issues if iss['severity'] != 'RED']

    # =========================================================================
    # STAGE 4: ASSEMBLE REVIEW MODEL (NODES, BINDINGS, 5 AXES & TRIAGE MỨC 1-4)
    # =========================================================================
    step_tokens: dict[str, set[str]] = {}
    for s in steps:
        feats = own_mod.extract_concepts_and_actions(f"{s['title']} {s['summary']}")
        toks = set(feats.get('tokens') or ())
        for t in (feats.get('concept_terms') or feats.get('terms') or ()):
            al = aliases.get(t)
            if isinstance(al, str):
                toks.add(al)
            elif al:
                toks.update(al)
            toks.add(t)
        step_tokens[s['id']] = toks

    ac_items = ac_eval.get('items') or []

    def resolve_item_step_bindings(item_id: str, text_blob: str, extra_refs: list[str] | None = None) -> dict:
        if not steps:
            return {'applied': [], 'suggested': [], 'primary_mapping': 'UNRESOLVED'}
        explicit_steps: list[str] = []
        derived_steps: list[str] = []

        for sid in step_ids:
            if re.search(r'\b' + re.escape(sid) + r'\b', text_blob):
                if sid not in explicit_steps:
                    explicit_steps.append(sid)
        if item_id:
            for s in steps:
                if re.search(r'\b' + re.escape(item_id) + r'\b', f"{s['title']} {s['summary']}"):
                    if s['id'] not in explicit_steps:
                        explicit_steps.append(s['id'])

        check_tokens = [t for t in [item_id, *(extra_refs or [])] if t]
        for b in branches:
            btxt = f"{b['title']} {b['summary']}"
            cites_b = bool(re.search(r'\b' + re.escape(b['id']) + r'\b', text_blob))
            b_cites_item = any(re.search(r'\b' + re.escape(tok) + r'\b', btxt) for tok in check_tokens)
            if (cites_b or b_cites_item) and b['from_steps']:
                for sid in b['from_steps']:
                    if sid not in explicit_steps and sid not in derived_steps:
                        derived_steps.append(sid)

        for ac in ac_items:
            if any(re.search(r'\b' + re.escape(tok) + r'\b', ac['raw']) for tok in check_tokens):
                for sid in step_ids:
                    if re.search(r'\b' + re.escape(sid) + r'\b', ac['raw']):
                        if sid not in explicit_steps and sid not in derived_steps:
                            derived_steps.append(sid)

        applied = (
            [{'step': sid, 'mapping': 'EXPLICIT'} for sid in explicit_steps]
            + [{'step': sid, 'mapping': 'DERIVED'} for sid in derived_steps]
        )
        if applied:
            return {'applied': applied, 'suggested': [], 'primary_mapping': 'EXPLICIT' if explicit_steps else 'DERIVED'}

        it_feats = own_mod.extract_concepts_and_actions(text_blob)
        scored = [(len(it_feats['tokens'] & stoks), sid) for sid, stoks in step_tokens.items() if len(it_feats['tokens'] & stoks) >= 3]
        scored.sort(reverse=True)
        suggested = [sid for _, sid in scored[:2]]
        return {'applied': [], 'suggested': suggested, 'primary_mapping': 'SUGGESTED' if suggested else 'UNRESOLVED'}

    e04_clean = _clean(re.sub(r'^##\s+[^\n]+\n', '', e04_txt.strip()))[:240] if e04_txt else ''
    e12_clean = _clean(re.sub(r'^##\s+[^\n]+\n', '', e12_txt.strip()))[:240] if e12_txt else ''
    unmapped_summary = (
        ' · '.join(x for x in [e04_clean, e12_clean] if x)[:280]
        or 'Quy tắc xuyên bước (vòng đời, tích hợp) hoặc nội dung chưa khai báo mã bước `STPxx` tường minh trong Epic.'
    )

    nodes: list[dict] = []
    for s in steps:
        s_branches = [
            {
                'id': b['id'],
                'title': b['title'],
                'summary': b['summary'],
                'from_steps': b['from_steps'],
                'outcomes': b['outcomes'],
                'to_steps': b['to_steps'],
                'mapping': b['mapping'],
            }
            for b in branches
            if s['id'] in b['from_steps']
        ]
        nodes.append({
            'id': s['id'],
            'kind': 'step',
            'title': s['title'],
            'summary': s['summary'],
            'branches': s_branches,
            'outcomes': step_direct_outs.get(s['id'], []),
            'diagnostic_badges': [],
            'epic_rules': [],
            'inherited_rules': [],
            'acs': [],
            'red_findings': [],
            'flow_warnings': [],
            'open_questions': [],
        })

    unmapped_branches = [
        {
            'id': b['id'],
            'title': b['title'],
            'summary': b['summary'],
            'from_steps': b['from_steps'],
            'outcomes': b['outcomes'],
            'to_steps': b['to_steps'],
            'mapping': 'UNRESOLVED',
        }
        for b in branches
        if not b['from_steps']
    ]
    nodes.append({
        'id': 'UNMAPPED',
        'kind': 'cross',
        'title': 'Xuyên bước & Chưa gắn STP tường minh',
        'summary': unmapped_summary,
        'branches': unmapped_branches,
        'outcomes': [],
        'diagnostic_badges': [],
        'epic_rules': [],
        'inherited_rules': [],
        'acs': [],
        'red_findings': [],
        'flow_warnings': [],
        'open_questions': [],
    })
    node_map = {n['id']: n for n in nodes}

    enriched_upstream_reds: list[dict] = []
    for f in red_findings:
        fc = f.get('code', '')
        default_lvl = 1 if fc == 'UNVERIFIED_AUTHORITY_SOURCE' else (
            3 if fc in {'STALE_METADATA_PIN', 'UNPARSED_OPEN_DECISIONS', 'AI_CITATION_UNVERIFIED'} else 4
        )
        lvl = f.get('autonomy_level') or default_lvl
        enriched_upstream_reds.append({
            **f,
            'autonomy_level': lvl,
            'autonomy_handler': f.get('autonomy_handler') or AUTONOMY_HANDLERS[lvl],
        })

    combined_reds = list(enriched_upstream_reds)
    existing_keys = {(f['code'], f['location']) for f in combined_reds}
    for ferr in flow_red_errors:
        if (ferr['code'], ferr['location']) not in existing_keys:
            existing_keys.add((ferr['code'], ferr['location']))
            combined_reds.append(ferr)

    diag_labels = {
        'MISSING_TRANSITION': '⚠ Thiếu chuyển bước',
        'DEAD_END_STEP': '⚠ Chưa rõ kết quả',
        'UNREACHABLE_STEP': '⚠ Bước bị cô lập',
        'LOOP_WITHOUT_EXIT': '⚠ Lặp không lối thoát',
        'AMBIGUOUS_TRANSITION': '⚠ Chuyển bước mơ hồ',
        'MERMAID_PROSE_CONFLICT': '⚠ Xung đột Mermaid/Chữ',
        'TRANSITION_CONDITION_CONFLICT': '⚠ Xung đột điều kiện',
        'FLOW_RULE_CONFLICT': '⚠ Xung đột E03 vs BR',
        'FLOW_AC_CONFLICT': '⚠ Xung đột E03 vs AC',
        'STEP_SEQUENCE_GAP': '⚠ Nhảy số STP',
        'UNVERIFIED_TRANSITION': '⚠ Chưa xác minh cạnh',
    }
    for iss in flow_issues:
        tn = iss.get('target_node_id')
        lbl_d = diag_labels.get(iss['code'])
        if tn and tn in node_map and lbl_d and lbl_d not in node_map[tn]['diagnostic_badges']:
            node_map[tn]['diagnostic_badges'].append(lbl_d)
        if iss['severity'] != 'RED':
            dest_n = tn if (tn and tn in node_map) else 'UNMAPPED'
            node_map[dest_n]['flow_warnings'].append({k: v for k, v in iss.items() if k != 'target_node_id'})

    # Bind Epic Rules (`BR-*`)
    br_bindings: dict[str, list[dict]] = {}
    red_rule_ids = {f['location'].split(':')[-1].split()[0] for f in combined_reds}
    for br in epic_rules:
        blob = f"{br['id']} {br['title']} {br['body']}"
        bind = resolve_item_step_bindings(br['id'], blob)
        br_bindings[br['id']] = bind['applied']
        all_applied_ids = [x['step'] for x in bind['applied']]
        targets_for_br = bind['applied'] if bind['applied'] else [{'step': 'UNMAPPED', 'mapping': bind['primary_mapping']}]
        for tgt in targets_for_br:
            node_map[tgt['step']]['epic_rules'].append({
                'id': br['id'],
                'title': br['title'] or br['id'],
                'status': br['status'],
                'summary': _clean(br['body'])[:260],
                'has_red': br['id'] in red_rule_ids,
                'mapping': tgt['mapping'],
                'applied_steps': all_applied_ids,
                'suggested_steps': bind['suggested'],
            })

    # Bind Inherited Controls
    for crec in resolved_scoped_controls:
        stmt_c = _clean(crec.get('statement') or crec.get('summary') or '')
        bind = resolve_item_step_bindings(crec['id'], f"{crec['scoped_id']} {crec['title']} {stmt_c}")
        all_applied_ids = [x['step'] for x in bind['applied']]
        targets = bind['applied'] if bind['applied'] else [{'step': 'UNMAPPED', 'mapping': bind['primary_mapping']}]
        for tgt in targets:
            node_map[tgt['step']]['inherited_rules'].append({
                'id': crec['id'],
                'scoped_id': crec['scoped_id'],
                'owner_id': crec['owner_id'],
                'kind': 'CAP',
                'title': _clean(crec['title'])[:160],
                'summary': stmt_c[:240],
                'detail': stmt_c[:260],
                'mapping': tgt['mapping'],
                'applied_steps': all_applied_ids,
                'suggested_steps': bind['suggested'],
            })

    for kind_label, records in (('DEC', resolved_decs), ('CST', resolved_csts), ('ASM', resolved_asms)):
        for rec in records:
            stmt_r = _clean(rec.get('statement') or rec.get('summary') or '')
            bind = resolve_item_step_bindings(rec['id'], f"{rec['id']} {rec['title']} {stmt_r}")
            all_applied_ids = [x['step'] for x in bind['applied']]
            targets = bind['applied'] if bind['applied'] else [{'step': 'UNMAPPED', 'mapping': bind['primary_mapping']}]
            for tgt in targets:
                node_map[tgt['step']]['inherited_rules'].append({
                    'id': rec['id'],
                    'scoped_id': rec.get('scoped_id') or rec['id'],
                    'owner_id': rec['owner_id'],
                    'kind': kind_label,
                    'title': _clean(rec['title'])[:160],
                    'summary': stmt_r[:240],
                    'detail': stmt_r[:260],
                    'mapping': tgt['mapping'],
                    'applied_steps': all_applied_ids,
                    'suggested_steps': bind['suggested'],
                })

    # Bind Structured ACs
    for ac in ac_items:
        cites_brs = re.findall(r'\bBR-[A-Z]+-\d+\b', ac['raw'])
        bind = resolve_item_step_bindings(ac['id'], ac['raw'], extra_refs=cites_brs)
        targets = list(bind['applied'])
        if not targets:
            seen_s: set[str] = set()
            for cbr in cites_brs:
                for bt in br_bindings.get(cbr, []):
                    if bt['step'] not in seen_s:
                        seen_s.add(bt['step'])
                        targets.append({'step': bt['step'], 'mapping': 'DERIVED'})
        if not targets:
            targets = [{'step': 'UNMAPPED', 'mapping': bind['primary_mapping']}]
        all_applied_ids = [x['step'] for x in targets]
        ac_blocked = list(ac.get('blocked_by') or [q['id'] for q in q_items if re.search(r'\b' + re.escape(q['id']) + r'\b', ac['raw'])])
        for tgt in targets:
            node_map[tgt['step']]['acs'].append({
                'id': ac['id'],
                'title': ac.get('title') or ac['id'],
                'summary': _clean(ac['raw'])[:230],
                'blocked_by': ac_blocked,
                'mapping': tgt['mapping'],
                'applied_steps': all_applied_ids,
                'suggested_steps': bind['suggested'],
            })

    # Bind RED Findings (Upstream + Flow RED Errors)
    red_br_ids: set[str] = set()
    for idx_f, f in enumerate(combined_reds, 1):
        loc_tail = f['location'].split(':')[-1].split()[0]
        if loc_tail.startswith('BR-'):
            red_br_ids.add(loc_tail)
        preset_node = f.get('target_node_id')
        if preset_node and preset_node in node_map:
            targets = [{'step': preset_node, 'mapping': 'EXPLICIT' if preset_node != 'UNMAPPED' else 'UNRESOLVED'}]
            suggested_stps: list[str] = []
        elif loc_tail in br_bindings and br_bindings[loc_tail]:
            targets = br_bindings[loc_tail]
            suggested_stps = []
        else:
            blob = f"{f['location']} {f['title']} {f.get('epic_statement', '')} {f.get('upstream_rule', '')}"
            bind = resolve_item_step_bindings(loc_tail if loc_tail.startswith('BR-') else '', blob)
            targets = bind['applied'] if bind['applied'] else [{'step': 'UNMAPPED', 'mapping': bind['primary_mapping']}]
            suggested_stps = bind['suggested']

        all_applied_ids = [x['step'] for x in targets]
        clean_f = {k: v for k, v in f.items() if k != 'target_node_id'}
        for tgt in targets:
            node_map[tgt['step']]['red_findings'].append({
                'index': idx_f,
                **clean_f,
                'step_id': tgt['step'],
                'mapping': tgt['mapping'],
                'applied_steps': all_applied_ids,
                'suggested_steps': suggested_stps,
            })

    # Bind Open Questions (`E16`)
    for q in q_items:
        blob = f"{q['id']} {q['title']} {q.get('context', '')} {q.get('raw_text', '')}"
        cites_brs = re.findall(r'\bBR-[A-Z]+-\d+\b', blob)
        bind = resolve_item_step_bindings(q['id'], blob, extra_refs=cites_brs)
        targets = list(bind['applied'])
        if not targets:
            seen_s = set()
            for cbr in cites_brs:
                for bt in br_bindings.get(cbr, []):
                    if bt['step'] not in seen_s:
                        seen_s.add(bt['step'])
                        targets.append({'step': bt['step'], 'mapping': 'DERIVED'})
        if not targets:
            targets = [{'step': 'UNMAPPED', 'mapping': bind['primary_mapping']}]
        all_applied_ids = [x['step'] for x in targets]
        for tgt in targets:
            node_map[tgt['step']]['open_questions'].append({
                **q,
                'autonomy_level': 4,
                'autonomy_handler': AUTONOMY_HANDLERS[4],
                'step_id': tgt['step'],
                'mapping': tgt['mapping'],
                'applied_steps': all_applied_ids,
                'suggested_steps': bind['suggested'],
            })

    if not is_epic:
        flow_integrity = 'NOT_APPLICABLE'
    elif flow_status == 'MISSING_FLOW':
        flow_integrity = 'MISSING'
    elif flow_red_errors:
        flow_integrity = 'INVALID'
        flow_status = 'INCOMPLETE_OR_CONFLICTING_FLOW'
    elif flow_amber_warnings:
        flow_integrity = 'PARTIAL_OR_UNVERIFIED'
        flow_status = 'PARTIAL_OR_UNVERIFIED_FLOW'
    else:
        flow_integrity = 'VALID'

    dangling_branch_ids = {iss['location'].split('#')[-1] for iss in flow_red_errors if iss['code'] == 'DANGLING_BRANCH'}
    orphan_outcome_ids = {iss['location'].split('#')[-1] for iss in flow_red_errors if iss['code'] == 'ORPHAN_OUTCOME'}
    is_fully_confirmed = (
        verdict == 'Đạt'
        and semantic_review_status == 'AI_REVIEW_APPLIED'
        and flow_integrity == 'VALID'
        and not combined_reds
    )

    for b in branches:
        b['has_flow_error'] = (b['id'] in dangling_branch_ids) or (b['mapping'] == 'UNRESOLVED') or (b['target_mapping'] == 'UNRESOLVED')
        b['has_red'] = b['has_flow_error'] or any(rb in red_br_ids for rb in b.get('cited_brs', []))
        b['has_orange'] = bool(b.get('cited_qs'))
        if b['has_red']:
            b['status'] = 'RED'
        elif b['has_orange']:
            b['status'] = 'ORANGE'
        else:
            b['status'] = 'NEUTRAL'

    for o in outcomes:
        o['is_orphan'] = o['id'] in orphan_outcome_ids
        o['status'] = 'RED' if o['is_orphan'] else ('GREEN' if is_fully_confirmed else 'NEUTRAL')

    for e in edges:
        if e.get('status') == 'CONFLICT':
            e['kind'] = 'error'
        elif e['kind'] == 'branch':
            b_obj = branch_map.get(e['from']) or branch_map.get(e['to'])
            if b_obj:
                e['kind'] = 'error' if b_obj['status'] == 'RED' else ('open' if b_obj['status'] == 'ORANGE' else 'guard')

    for n in nodes:
        has_prop_rule = any('đề xuất' in (r.get('status') or '').casefold() for r in n['epic_rules'])
        if flow_status in {'MISSING_FLOW', 'NOT_APPLICABLE_NON_EPIC'}:
            n_cov = 'UNKNOWN'
        elif flow_integrity != 'VALID' or n['flow_warnings'] or (n['id'] == 'UNMAPPED' and (n['epic_rules'] or n['red_findings'] or n['open_questions'])):
            n_cov = 'PARTIAL'
        else:
            n_cov = 'COMPLETE'

        if n['red_findings']:
            n_find = 'CONFLICT'
            n_visual = 'RED'
        elif n['open_questions'] or n['flow_warnings']:
            n_find = 'OPEN_DECISION'
            n_visual = 'ORANGE'
        elif semantic_review_status != 'AI_REVIEW_APPLIED':
            n_find = 'UNCHECKED_SEMANTIC'
            n_visual = 'NEUTRAL'
        else:
            n_find = 'NO_FINDING'
            n_visual = 'GREEN' if is_fully_confirmed and not has_prop_rule else 'NEUTRAL'

        n_auth = 'CONFIRMED' if (is_fully_confirmed and not n['red_findings'] and not n['open_questions'] and not has_prop_rule) else ('PROPOSED' if (has_prop_rule or n['open_questions']) else 'UNKNOWN')
        n['status_axes'] = {'coverage': n_cov, 'finding': n_find, 'authority': n_auth}
        n['status'] = n_visual

    clean_combined_reds = [{k: v for k, v in f.items() if k != 'target_node_id'} for f in combined_reds]
    clean_flow_errors = [{k: v for k, v in fe.items() if k != 'target_node_id'} for fe in flow_red_errors]
    clean_flow_warnings = [{k: v for k, v in fw.items() if k != 'target_node_id'} for fw in flow_amber_warnings]

    triage_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    for item in [*clean_combined_reds, *clean_flow_warnings]:
        lvl = int(item.get('autonomy_level') or 4)
        triage_counts[lvl] = triage_counts.get(lvl, 0) + 1
    triage_counts[4] += len(q_items)

    triage_summary = {
        'total_items': sum(triage_counts.values()),
        'level_1_owner_retrievable': triage_counts[1],
        'level_2_standard_derivable': triage_counts[2],
        'level_3_technical_repairable': triage_counts[3],
        'level_1_to_3_ai_resolvable': triage_counts[1] + triage_counts[2] + triage_counts[3],
        'level_4_human_decision_required': triage_counts[4],
    }

    return {
        'flow_status': flow_status,
        'flow_integrity': flow_integrity,
        'flow_errors_count': len(clean_flow_errors),
        'flow_warnings_count': len(clean_flow_warnings),
        'flow_errors': clean_flow_errors,
        'flow_warnings': clean_flow_warnings,
        'negative_evidence': negative_evidence,
        'unresolved_evidence': unresolved_evidence,
        'suppressed_derived_edges': suppressed_derived_edges,
        'suggestions': suggestions,
        'triage_summary': triage_summary,
        'undefined_flow_refs': undefined_flow_refs,
        'combined_red_findings': clean_combined_reds,
        'artifact_id': art_id,
        'doc_kind': doc_kind,
        'title': title,
        'revision': rev,
        'verdict': verdict,
        'semantic_review_status': semantic_review_status,
        'parent_capability': parent_id or 'Chưa khai báo',
        'actor': actor or 'Chưa khai báo Actor tường minh tại E02/E03',
        'trigger': raw_trigger,
        'trigger_missing': is_epic and bool(steps) and not bool(raw_trigger),
        'precondition': precond,
        'goal': goal_line,
        'domains': domain_files,
        'nodes': nodes,
        'branches': branches,
        'outcomes': outcomes,
        'outcomes_total': len(outcomes),
        'outcomes_rendered': len(outcomes),
        'edges': edges,
    }


def render_flow_mermaid(flow: dict) -> list[str]:
    """Pure Renderer for Markdown Mermaid: displays ONLY the validated Review Model edges + explicit diagnostic callouts."""
    fstatus = flow.get('flow_status')
    if fstatus == 'NOT_APPLICABLE_NON_EPIC':
        return [
            f"> ℹ️ **Tài liệu cấp `{flow.get('doc_kind')}` (`NOT_APPLICABLE_NON_EPIC`):** Sơ đồ bước Use Case (`STPxx`/`Bxx`/`OUTxx`) chỉ áp dụng cho hồ sơ `Epic` (`E03`). Kết quả kiểm chứng quy tắc và quyết định mở của tài liệu này được trình bày bên dưới.",
        ]
    if fstatus == 'MISSING_FLOW':
        out_m = [
            '> 🔴 **LỖI THIẾU SƠ ĐỒ LUỒNG (`MISSING_FLOW` / `FLOW_MISSING_STEPS` · `Flow Integrity = MISSING` · `Coverage = UNKNOWN`):** Mục `E03` chưa khai báo các bước `STPxx` có cấu trúc. Công cụ tuyệt đối không tự bịa bước để vẽ sơ đồ.',
        ]
        for fw in flow.get('flow_warnings', []):
            out_m.append(f"> - 🟠 **`{fw['code']}`** ({fw['autonomy_handler']}): {fw['title']}")
        return out_m

    out_lines: list[str] = []
    if flow.get('flow_errors'):
        out_lines.append(f"> 🔴 **PHÁT HIỆN `{len(flow['flow_errors'])}` LỖI CẤU TRÚC / MÂU THUẪN FLOW TRONG `E03` (`Flow Integrity = {flow.get('flow_integrity')}` — Không tự nối bù):**")
        for fe in flow['flow_errors']:
            out_lines.append(f"> - 🔴 **`{fe['code']}`** (`{fe['location']}` · *{fe.get('autonomy_handler', '')}*): {fe['title']}")
        out_lines.append('')
    if flow.get('flow_warnings'):
        out_lines.append(f"> 🟠 **CẢNH BÁO KIỂM TRA & GIỚI HẠN XÁC MINH (`{len(flow['flow_warnings'])}` mục — Hạ `Coverage` về `PARTIAL`):**")
        for fw in flow['flow_warnings']:
            out_lines.append(f"> - 🟠 **`{fw['code']}`** (`{fw['location']}` · *{fw.get('autonomy_handler', '')}*): {fw['title']}")
        out_lines.append('')

    lines = [
        *out_lines,
        '```mermaid',
        '%%{init: {"flowchart": {"nodeSpacing": 24, "rankSpacing": 36, "curve": "basis"}}}%%',
        'flowchart TD',
    ]
    if flow.get('trigger_missing'):
        lines.append('    START(["🔴 THIẾU TRIGGER TẠI E03"])')
    else:
        trig_short = (flow['trigger'] or '')[:42].replace('"', "'")
        lines.append(f'    START(["Trigger · {trig_short}"])')

    step_nodes = [n for n in flow['nodes'] if n['kind'] == 'step']
    unmapped_node = next((n for n in flow['nodes'] if n['id'] == 'UNMAPPED'), None)

    for n in step_nodes:
        nid = n['id']
        r_cnt = len(n['red_findings'])
        q_cnt = len(n['open_questions'])
        w_cnt = len(n.get('flow_warnings') or [])
        badge = []
        if r_cnt:
            badge.append(f"🔴 {r_cnt} lỗi")
        if q_cnt:
            badge.append(f"🟠 {q_cnt} Q")
        if w_cnt and not r_cnt:
            badge.append(f"🟠 {w_cnt} lưu ý")
        if not badge:
            rc = len(n['epic_rules']) + len(n['inherited_rules'])
            icon = '🟢' if n['status'] == 'GREEN' else '🔵'
            badge.append(f"{icon} {rc} rule" if rc else f"{icon} Bước luồng")
        short_t = n['title'][:34].replace('"', "'")
        lines.append(f'    {nid}["{nid} · {short_t}<br/>({" · ".join(badge)})"]')
        for idx_d, db in enumerate(n.get('diagnostic_badges') or []):
            did = f"DIAG_{nid}_{idx_d}"
            lines.append(f'    {did}["{db}"]')
            lines.append(f'    {nid} -.- {did}')
            lines.append(f'    class {did} stpRed')

    for b in flow['branches']:
        bid = b['id']
        short_b = b['title'][:30].replace('"', "'")
        tag_b = ' · 🔴 Lỗi/Cụt' if b['status'] == 'RED' else (' · 🟠 Chờ Q' if b['status'] == 'ORANGE' else '')
        lines.append(f'    {bid}{{"{bid} · {short_b}{tag_b}"}}')

    for o in flow['outcomes']:
        oid = o['id']
        short_o = o['title'][:30].replace('"', "'")
        tag = ' · 🔴 Mồ côi' if o.get('is_orphan') else ''
        lines.append(f'    {oid}(["{oid} · {short_o}{tag}"])')

    for uref in flow.get('undefined_flow_refs', []):
        uref_id = uref['id']
        uid = f"UNDEF_{uref_id}"
        lines.append(f'    {uid}["🔴 {uref_id} · Chưa định nghĩa trong E03"]')

    has_unmapped = unmapped_node and (unmapped_node['red_findings'] or unmapped_node['open_questions'] or unmapped_node['epic_rules'])
    if has_unmapped:
        sr = len(unmapped_node['red_findings'])
        sq = len(unmapped_node['open_questions'])
        lines.append(f'    UNMAPPED["Xuyên bước & Chưa gắn STP<br/>(🔴 {sr} lỗi · 🟠 {sq} Q)"]')

    for e in flow['edges']:
        arrow = '-.->' if (e.get('is_loop') or e['kind'] in {'branch', 'error', 'open', 'guard', 'derived_seq'}) else '-->'
        lbl = e.get('label', '').replace('"', "'")
        if not lbl and e.get('mapping') == 'DERIVED':
            lbl = 'Chuẩn tuần tự'
        if lbl:
            lines.append(f'    {e["from"]} {arrow}|"{lbl}"| {e["to"]}')
        else:
            lines.append(f'    {e["from"]} {arrow} {e["to"]}')

    lines.extend([
        '    classDef stpRed fill:#fef2f2,stroke:#dc2626,stroke-width:2px,color:#7f1d1d',
        '    classDef stpOrange fill:#fffbeb,stroke:#d97706,stroke-width:2px,color:#78350f',
        '    classDef stpGreen fill:#f0fdf4,stroke:#16a34a,stroke-width:1.5px,color:#14532d',
        '    classDef stpNeutral fill:#f8fafc,stroke:#64748b,stroke-width:1.5px,color:#0f172a',
        '    classDef outNode fill:#eff6ff,stroke:#2563eb,stroke-width:1.5px,color:#1e3a8a',
        '    classDef outOrphan fill:#fef2f2,stroke:#dc2626,stroke-width:2px,stroke-dasharray:5 4,color:#7f1d1d',
    ])
    if flow.get('trigger_missing'):
        lines.append('    class START stpRed')
    for n in step_nodes:
        cls = {'RED': 'stpRed', 'ORANGE': 'stpOrange', 'GREEN': 'stpGreen'}.get(n['status'], 'stpNeutral')
        lines.append(f"    class {n['id']} {cls}")
    for b in flow['branches']:
        b_cls = {'RED': 'stpRed', 'ORANGE': 'stpOrange', 'GREEN': 'stpGreen'}.get(b['status'], 'stpNeutral')
        lines.append(f"    class {b['id']} {b_cls}")
    if has_unmapped and unmapped_node:
        scls = {'RED': 'stpRed', 'ORANGE': 'stpOrange', 'GREEN': 'stpGreen'}.get(unmapped_node['status'], 'stpNeutral')
        lines.append(f"    class UNMAPPED {scls}")
    for o in flow['outcomes']:
        lines.append(f"    class {o['id']} {'outOrphan' if o.get('is_orphan') else 'outNode'}")
    for uref in flow.get('undefined_flow_refs', []):
        lines.append(f"    class UNDEF_{uref['id']} outOrphan")

    lines.append('```')

    if flow.get('suggestions'):
        lines.append('')
        lines.append('> 💡 **Đề xuất hoàn thiện của AI / Kit (`SUGGESTED` — Chưa xác nhận, không vẽ lên sơ đồ nghiệp vụ chính):**')
        for sg in flow['suggestions']:
            lines.append(f"> - Đề xuất nối `{sg.get('from')} → {sg.get('to')}`: {sg.get('reason')}")
    return lines


def render_flow_decision_html(flow: dict, summary: dict, status_axes: dict) -> str:
    """Delegate pure Interactive HTML & Obstacle-Aware SVG rendering to `kit_flow_html`."""
    return _load_html_renderer().render_flow_decision_html(flow, summary, status_axes)
