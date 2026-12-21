"""Shared Project Knowledge, Scoped Ownership (`Owner::LocalID`), Dynamic Role & Clause Indexer (`kit_ownership.py`).

Enforces CRM Spec Kit architectural boundary:
- Kit owns methodology & structural/provenance verification mechanisms.
- Project documents own all domain entities, business rules, roles, authorities, and exceptions.
- Never fabricates fallback policy statements when a referenced source is missing (`UNVERIFIED`).
- Never resolves scoped local IDs (`CTL*`, `ACC*`) via arbitrary first-file fallback (`Owner::LocalID`).
"""
from __future__ import annotations
from collections import defaultdict
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

LINK_RE = re.compile(r'\[([^\]\n]+)\]\(([^)\n]+)\)')
BACKTICK_RE = re.compile(r'`([^`\n]{2,60})`')
TITLE_TERM_RE = re.compile(r'\b(?:[A-Z][a-zA-Z0-9_-]+(?:\s+[A-Z][a-zA-Z0-9_-]+)*)\b')
SCOPED_LOCAL_ID_RE = re.compile(r'^(?:CTL|ACC)\d+$')
GLOBAL_REF_ID_RE = re.compile(
    r'^(?:(?:CAP|EPIC|BR|AC|DEC|ASM|CST|REQ|MOD|Q)-CRM-\d{2,}|[A-Z]+-[A-Z]+-\d{2,}|Q-CAP\d+-\d+|Q-[A-Z]{2,8}\d*(?:-\d+)?|BL-\d+)$'
)

# Pure linguistic/grammatical stopwords & polarity markers (domain-independent Vietnamese + English)
GRAMMAR_STOPWORDS = {
    'cho', 'của', 'và', 'khi', 'các', 'trên', 'thành', 'một', 'như', 'với', 'trong', 'được',
    'hay', 'hoặc', 'theo', 'này', 'đến', 'từ', 'để', 'về', 'có', 'là', 'thì', 'nếu', 'sau',
    'trước', 'bằng', 'cùng', 'mọi', 'phần', 'việc', 'bản', 'hồ', 'sơ', 'quy', 'tắc', 'định',
    'những', 'nào', 'bị', 'ảnh', 'hưởng', 'mô', 'hình', 'danh', 'sách', 'trường', 'hợp', 'người',
    'dùng', 'hệ', 'thống', 'thực', 'hiện', 'thông', 'tin', 'dữ', 'liệu', 'bước', 'mục', 'tại',
    'the', 'and', 'for', 'with', 'when', 'from', 'into', 'that', 'this', 'are', 'is', 'be', 'to', 'of', 'in', 'on',
}

PROHIBIT_RE = re.compile(
    r'\b(?:'
    r'tuyệt\s+đối\s+không|không\s+được(?:\s+phép)?|không\s+cho\s+phép|cấm|nghiêm\s+cấm|'
    r'không\s+tự\s+động|không\s+tự\b|không\s+thể|không\s+mở\s+lại|không\s+kích\s+hoạt\s+lại|'
    r'không\s+xóa|khóa\s+cứng|khóa\s+chỉnh\s+sửa|khóa\s+sửa|khóa\s+thao\s+tác|chỉ\s+đọc|'
    r'đã\s+bãi\s+bỏ|bãi\s+bỏ\s+hoàn\s+toàn|loại\s+bỏ\s+hoàn\s+toàn|'
    r'must\s+not|never|prohibited|forbidden|read-only|cannot\s+be\s+reopened'
    r')\b',
    re.I,
)

ALLOW_OR_AUTO_RE = re.compile(
    r'\b(?:'
    r'ngoại\s+lệ[^\n,;]{0,45}cho\s+phép|cho\s+phép|được\s+phép|hỗ\s+trợ|'
    r'tự\s+động\s+\w+|được\s+\w+\s+tự\s+động|\w+\s+tự\s+động\b|'
    r'bật\s+nút|hiển\s+thị\s+nút|ghi\s+[^\n,;]{1,50}\s+vào\s+(?:application\s+)?log|'
    r'allows?|permitted\s+to|automatically'
    r')\b',
    re.I,
)

LOCAL_NEGATION_NEAR_ALLOW_RE = re.compile(
    r'\b(?:không\s+cho\s+phép|tuyệt\s+đối\s+không|cấm|không\s+được|không\s+tự(?:\s+động)?|không\s+hỗ\s+trợ|không\s+ghi)\b',
    re.I,
)

# Canonical linguistic action families (word-order independent, zero business entity names!)
ACTION_FAMILIES = {
    'REOPEN': re.compile(r'\b(?:reopen|mở\s+lại|khôi\s+phục|kích\s+hoạt\s+lại)\b', re.I),
    'DELETE': re.compile(r'\b(?:hard\s+delete|xóa\s+vật\s+lý|xóa\s+vĩnh\s+viễn|xóa\s+cứng|xóa\s+bản\s+ghi|xóa)\b', re.I),
    'TRANSFER': re.compile(r'\b(?:chuyển|gán|bàn\s+giao|transfer|reassign)\b', re.I),
    'MUTATE': re.compile(r'\b(?:sửa|chỉnh\s+sửa|cập\s+nhật|ghi\s+đè|đổi|thay\s+đổi|chuyển\s+tay|chuyển\s+thủ\s+công|modify|update|edit)\b', re.I),
    'LOG_PLAINTEXT': re.compile(r'\b(?:log|application\s+log|audit\s+log|plaintext|giải\s+mã|không\s+mã\s+hóa)\b', re.I),
    'CASCADE': re.compile(r'\b(?:cascade|dây\s+chuyền|hàng\s+loạt)\b', re.I),
    'INHERIT_SYNC': re.compile(r'\b(?:kế\s+thừa|đồng\s+bộ|recalculate|tính\s+lại|giữ\s+cố\s+định)\b', re.I),
    'UI_EXPOSE': re.compile(r'\b(?:hiển\s+thị|bật|che\b|masking|ẩn)\b', re.I),
}

DOMAIN_OPEN_MARKER_RE = re.compile(r'(?:\*\*Cần\s+xác\s+nhận\*\*|Cần\s+xác\s+nhận\s*[·:-]|Chưa\s+chốt\s*[·:-])', re.I)
CLOSED_MARKER_RE = re.compile(r'\b(?:đã\s+đóng|đã\s+chốt\s+theo|đã\s+bãi\s+bỏ\s+theo)\b', re.I)


def clean_inline(text: str) -> str:
    txt = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text or '')
    txt = re.sub(r'<br\s*/?>', ' · ', txt, flags=re.I)
    return re.sub(r'\s+', ' ', txt).strip()


def extract_concepts_and_actions(text: str) -> dict:
    """Extract order-independent domain concepts & linguistic actions from any clause without hardcoded entity lists."""
    clean = clean_inline(text)
    low = clean.casefold()

    explicit_terms = set()
    for m in BACKTICK_RE.finditer(text or ''):
        t = re.sub(r'\s+', ' ', m.group(1).strip()).casefold()
        if len(t) >= 2 and not re.fullmatch(r'[ce]\d{2}|stp\d+|b\d+|out\d+', t):
            explicit_terms.add(t)
    for m in TITLE_TERM_RE.finditer(clean):
        t = re.sub(r'\s+', ' ', m.group(0).strip()).casefold()
        if len(t) >= 2 and t not in GRAMMAR_STOPWORDS and not re.fullmatch(r'(?:rule|step|flow|option|phương|bước|mục)', t):
            explicit_terms.add(t)

    tokens = {
        w for w in re.findall(r'[0-9a-zA-ZÀ-ỹ_]{2,}', low)
        if w not in GRAMMAR_STOPWORDS
        and not w.isdigit()
        and not re.fullmatch(r'(?:br|ac|ctl|acc|stp|out|dec|cst|asm|cap|epic|req|mod)\d*', w)
    }
    for et in list(explicit_terms):
        for sub_w in re.findall(r'[0-9a-zA-ZÀ-ỹ_]{2,}', et):
            if sub_w not in GRAMMAR_STOPWORDS:
                tokens.add(sub_w)

    actions = {act for act, pat in ACTION_FAMILIES.items() if pat.search(clean)}
    has_auto = bool(re.search(r'\btự\s+động\b|\bautomatically\b', low))
    has_prohibit = bool(PROHIBIT_RE.search(clean))
    has_allow = bool(ALLOW_OR_AUTO_RE.search(clean)) and not bool(LOCAL_NEGATION_NEAR_ALLOW_RE.search(clean))

    if has_prohibit and not ( re.search(r'\bngoại\s+lệ[^\n,;]{0,40}cho\s+phép\b', low) ):
        polarity = 'PROHIBIT'
    elif has_allow or (has_auto and not has_prohibit):
        polarity = 'ALLOW_AUTO'
    else:
        polarity = 'NEUTRAL'

    # Detect quantitative cardinality statements generically: ("một X ... nhiều Y" vs "mỗi X ... một Y" / "tối đa 1")
    card_many = None
    m_many = re.search(
        r'\b(?:một|1)\s+`?([a-zA-ZÀ-ỹ][a-zA-Z0-9À-ỹ_\s-]{0,30}?)`?\s+(?:có\s+thể\s+)?(?:gắn|liên\s+kết|thuộc|có|chứa)\s+(?:với\s+|tới\s+)?nhiều\s+`?([a-zA-ZÀ-ỹ][a-zA-Z0-9À-ỹ_\s-]{0,30}?)`?(?=$|[.,;)\s`])',
        clean,
        flags=re.I,
    )
    if m_many:
        card_many = (m_many.group(1).strip().casefold(), m_many.group(2).strip().casefold())
    m_multi_single = re.search(
        r'\bnhiều\s+`?([a-zA-ZÀ-ỹ][a-zA-Z0-9À-ỹ_\s-]{1,30}?)`?\s+(?:cùng\s+lúc\s+)?cho\s+cùng\s+(?:một\s+|1\s+)?`?([a-zA-ZÀ-ỹ][a-zA-Z0-9À-ỹ_\s-]{0,30}?)`?(?=$|[.,;)\s`])',
        clean,
        flags=re.I,
    )
    if m_multi_single:
        card_many = (m_multi_single.group(1).strip().casefold(), m_multi_single.group(2).strip().casefold())

    card_single = None
    m_single = re.search(
        r'\bmỗi\s+`?([a-zA-ZÀ-ỹ][a-zA-Z0-9À-ỹ_\s-]{0,30}?)`?\s+(?:chỉ\s+)?(?:thuộc|gắn|liên\s+kết|có)\s+(?:với\s+)?(?:đúng\s+|tối\s+đa\s+|duy\s+nhất\s+)?(?:một|1)\s+`?([a-zA-ZÀ-ỹ][a-zA-Z0-9À-ỹ_\s-]{0,30}?)`?(?=$|[.,;)\s`])',
        clean,
        flags=re.I,
    )
    if m_single:
        card_single = (m_single.group(1).strip().casefold(), m_single.group(2).strip().casefold())
    if not card_single:
        m_max_one = re.search(
            r'\bmỗi\s+`?([a-zA-ZÀ-ỹ][a-zA-Z0-9À-ỹ_\s-]{0,30}?)`?\s+(?:có\s+)?tối\s+đa\s+(?:một|1)\s+`?([a-zA-ZÀ-ỹ][a-zA-Z0-9À-ỹ_\s-]{1,30}?)`?(?=$|[.,;)\s`])',
            clean,
            flags=re.I,
        )
        if m_max_one:
            # "Mỗi Container tối đa 1 Item" means multiple Items for the same Container is prohibited: (item, container)
            card_single = (m_max_one.group(2).strip().casefold(), m_max_one.group(1).strip().casefold())

    return {
        'explicit_terms': explicit_terms,
        'tokens': tokens,
        'actions': actions,
        'has_auto': has_auto,
        'polarity': polarity,
        'card_many': card_many,
        'card_single': card_single,
    }


def _extract_roles_from_domain_tables(lines: list[str]) -> set[str]:
    """Dynamically extract project roles from Domain Markdown tables with a Role/Vai trò header column."""
    roles: set[str] = set()
    in_role_table = False
    for raw in lines:
        s = raw.strip()
        if not s.startswith('|'):
            in_role_table = False
            continue
        cells = [c.strip().strip('*` ') for c in s.strip('|').split('|')]
        if not cells:
            continue
        first_low = cells[0].casefold()
        if first_low in {'vai trò', 'role', 'mã vai trò', 'system role', 'record role'}:
            in_role_table = True
            continue
        if all(set(c) <= {'-', ':'} for c in cells if c):
            continue
        if in_role_table and cells[0]:
            for part in re.split(r'[,/·()]', cells[0]):
                tok = part.strip().strip('`* ').casefold()
                if 2 <= len(tok) <= 24:
                    roles.add(tok)
                    for sub in tok.split():
                        if len(sub) >= 2:
                            roles.add(sub)
    return roles


def build_knowledge_index(api, repo: Path, ws: dict, open_q_extractor=None) -> dict:
    """Build unified, zero-hardcode knowledge index across `spec_root`."""
    layout_mod = api['support']('layout')
    sections_mod = api['support']('sections')
    sync_mod = api['support']('sync_meta')
    validator = api['load_validator']()

    layout_paths = layout_mod.resolved_layout_paths(repo, ws, api['KitError'])
    spec_root = api['relative'](repo, ws['spec_root'])

    docs: dict[str, dict] = {}
    by_id: dict[str, str] = {}
    global_defs: dict[str, dict] = {}
    scoped_defs: dict[str, dict] = {}
    local_id_owners: dict[str, list[str]] = defaultdict(list)
    project_roles: set[str] = {'author', 'reviewer', 'approver'}  # pure methodology roles only
    term_aliases: dict[str, str] = {}  # learned purely from project headings/definitions like `Term Name (ACR)`
    upstream_clauses: list[dict] = []
    upstream_open_items: list[dict] = []
    closed_upstream_items: dict[str, dict] = {}

    if not spec_root.is_dir():
        return {
            'spec_root': spec_root,
            'layout_paths': layout_paths,
            'docs': docs,
            'by_id': by_id,
            'global_defs': global_defs,
            'scoped_defs': scoped_defs,
            'local_id_owners': dict(local_id_owners),
            'project_roles': project_roles,
            'term_aliases': term_aliases,
            'upstream_clauses': upstream_clauses,
            'upstream_open_items': upstream_open_items,
            'closed_upstream_items': closed_upstream_items,
        }

    for p in sorted(spec_root.rglob('*.md')):
        if not p.is_file() or p.is_symlink() or p.name in {'AGENTS.md', 'AGENTS.override.md', 'CLAUDE.md'}:
            continue
        rel = p.relative_to(repo).as_posix()
        raw = p.read_text(encoding='utf-8')
        body, raw_meta, _ = sync_mod.split_body_meta(raw)
        try:
            meta = json.loads(raw_meta) if raw_meta else {}
        except ValueError:
            meta = {}
        parsed = sections_mod.parse_document(validator, raw)
        is_proto = layout_mod.is_prototype_rel(rel, layout_paths)
        is_dom = layout_mod.is_domain_rel(rel, layout_paths)
        aid = meta.get('artifact_id') if isinstance(meta.get('artifact_id'), str) else None
        kind = meta.get('kind') or ('Domain' if is_dom else ('Prototype' if is_proto else None))

        docs[rel] = {
            'path': p,
            'rel': rel,
            'raw': raw,
            'body': body,
            'meta': meta,
            'parsed': parsed,
            'is_prototype': is_proto,
            'is_domain': is_dom,
            'kind': kind,
        }

        if is_dom:
            project_roles.update(_extract_roles_from_domain_tables(parsed['lines']))

        if not is_proto:
            # Learn parenthetical acronyms defined in project prose/headings: e.g. `Full Concept Name` (`FCN`)
            for m_al in re.finditer(r'`?([A-Z][a-zA-Z0-9]+(?:\s+[A-Z][a-zA-Z0-9]+)+)`?\s*\(\s*`?([A-Z]{2,6})`?\s*\)', body):
                full_t = re.sub(r'\s+', ' ', m_al.group(1).strip()).casefold()
                short_t = m_al.group(2).strip().casefold()
                if len(short_t) >= 2 and full_t != short_t:
                    term_aliases.setdefault(short_t, full_t)

        if is_proto:
            # Prototypes are companion artifacts, never canonical owners of Domain/CAP/DEC/CST rules (T08)
            continue

        lines = parsed['lines']
        if aid:
            by_id[aid] = rel
            h1 = parsed.get('h1_title') or aid
            clean_h1 = re.sub(r'^' + re.escape(aid) + r'\s*[—–:-]?\s*', '', h1).strip() or h1
            norm_stmt = (
                clean_inline(sections_mod.resolve_normative_content(parsed, meta))
                if kind in {'Decision', 'Assumption', 'Constraint'}
                else clean_h1
            )
            rec_obj = meta.get('record') if isinstance(meta.get('record'), dict) else {}
            global_defs[aid] = {
                'id': aid,
                'owner_id': aid,
                'kind': kind or 'Artifact',
                'title': clean_h1,
                'statement': norm_stmt or clean_h1,
                'scope': rec_obj.get('scope') or '',
                'authority': rec_obj.get('authority') or rec_obj.get('owner') or '',
                'path': rel,
                'start_line': 1,
                'end_line': parsed['max_line'],
            }

        defined_set = set(x for x in (meta.get('defined_ids') or []) if isinstance(x, str))
        for rid, node in parsed['id_index'].items():
            # Prevent incidental cross-references in headings from stealing ownership
            if rid.startswith(('DEC-', 'CST-', 'ASM-', 'CAP-', 'EPIC-')) and rid != aid:
                continue
            if rid.startswith(('BR-', 'AC-', 'REQ-', 'MOD-')) and defined_set and rid not in defined_set:
                continue

            snippet_txt = clean_inline(' '.join(lines[max(0, node['start'] - 1):min(len(lines), node['end'])]))
            title_clean = clean_inline(node['title'])
            title_clean = re.sub(r'^`?' + re.escape(rid) + r'`?\s*[—–:-]?\s*', '', title_clean).strip(' |*')
            if not title_clean or title_clean == rid:
                title_clean = snippet_txt[:160]

            if SCOPED_LOCAL_ID_RE.match(rid):
                if aid and kind == 'Capability':
                    skey = f"{aid}::{rid}"
                    scoped_defs[skey] = {
                        'id': rid,
                        'scoped_id': skey,
                        'owner_id': aid,
                        'kind': 'CapabilityControl',
                        'title': title_clean,
                        'statement': snippet_txt,
                        'path': rel,
                        'start_line': node['start'],
                        'end_line': node['end'],
                    }
                    if aid not in local_id_owners[rid]:
                        local_id_owners[rid].append(aid)
            else:
                if rid not in global_defs or rid in defined_set or rid == aid:
                    global_defs[rid] = {
                        'id': rid,
                        'owner_id': aid or Path(rel).stem,
                        'kind': kind or 'Rule',
                        'title': title_clean,
                        'statement': snippet_txt,
                        'scope': '',
                        'authority': '',
                        'path': rel,
                        'start_line': node['start'],
                        'end_line': node['end'],
                    }

        # Index upstream normative clauses & open questions from Domain, Capability, Decision, Constraint, Assumption
        if is_dom or kind in {'Capability', 'Decision', 'Constraint', 'Assumption'}:
            source_label = aid or f"Domain `{Path(rel).name}`"
            c08_ranges = [
                (n['start'], n['end']) for n in sections_mod.resolve_sections(parsed, 'C08')
            ] if kind == 'Capability' else []

            if kind == 'Capability' and open_q_extractor is not None:
                c08_txt = sections_mod.resolve_section_text(parsed, 'C08')
                if c08_txt:
                    for qitem in open_q_extractor(c08_txt, owner_id=aid or '', is_cap_c08=True)['questions']:
                        feats = extract_concepts_and_actions(f"{qitem['title']} {qitem['raw_text']}")
                        if CLOSED_MARKER_RE.search(qitem['raw_text']):
                            closed_upstream_items[qitem['id']] = {
                                **qitem, 'owner_id': aid, 'path': rel, 'features': feats,
                            }
                        else:
                            upstream_open_items.append({
                                'id': qitem['id'],
                                'owner_id': aid or source_label,
                                'kind': 'CAP_OPEN_QUESTION',
                                'title': qitem['title'],
                                'text': clean_inline(qitem['raw_text']),
                                'authority': qitem.get('authority') or '',
                                'path': rel,
                                'features': feats,
                            })

            for ln_no in range(1, parsed['max_line'] + 1):
                if any(s <= ln_no <= e for s, e in c08_ranges):
                    continue
                raw_ln = lines[ln_no - 1].strip()
                if not raw_ln or raw_ln.startswith(('#', '|---', '```', '<!--', '<details', '</details', '<summary')):
                    continue
                if DOMAIN_OPEN_MARKER_RE.search(raw_ln):
                    clean_open = clean_inline(raw_ln)
                    upstream_open_items.append({
                        'id': f"{Path(rel).stem}:L{ln_no}",
                        'owner_id': source_label,
                        'kind': 'DOMAIN_OPEN_CONFIRMATION',
                        'title': clean_open[:110],
                        'text': clean_open,
                        'authority': '',
                        'path': rel,
                        'line': ln_no,
                        'features': extract_concepts_and_actions(raw_ln),
                    })
                    continue

                # Split multi-sentence normative paragraphs into clauses for precise source-driven comparison
                enclosing_ctl = None
                enclosing_title = parsed.get('h1_title') or ''
                if kind == 'Capability':
                    for rid, node in parsed['id_index'].items():
                        if SCOPED_LOCAL_ID_RE.match(rid) and node['start'] <= ln_no <= node['end']:
                            enclosing_ctl = f"{aid}::{rid}"
                            enclosing_title = f"{enclosing_title} {node['title']}"
                            break
                ctx_feats = extract_concepts_and_actions(enclosing_title)

                for sent in re.split(r'(?<=[.!?])\s+|\s+;\s+', raw_ln):
                    s_clean = clean_inline(sent)
                    if len(s_clean) < 15:
                        continue
                    feats = extract_concepts_and_actions(sent)
                    if feats['polarity'] != 'NEUTRAL' or feats['card_single'] is not None:
                        feats['tokens'] = set(feats['tokens']) | set(ctx_feats['tokens'])
                        upstream_clauses.append({
                            'owner_id': enclosing_ctl or source_label,
                            'artifact_id': aid,
                            'kind': kind or 'Domain',
                            'path': rel,
                            'line': ln_no,
                            'text': s_clean,
                            'features': feats,
                        })

    return {
        'spec_root': spec_root,
        'layout_paths': layout_paths,
        'docs': docs,
        'by_id': by_id,
        'global_defs': global_defs,
        'scoped_defs': scoped_defs,
        'local_id_owners': dict(local_id_owners),
        'project_roles': project_roles,
        'term_aliases': term_aliases,
        'upstream_clauses': upstream_clauses,
        'upstream_open_items': upstream_open_items,
        'closed_upstream_items': closed_upstream_items,
    }


def resolve_reference(
    index: dict,
    ref_id: str,
    *,
    default_owner: str | None = None,
    line_text: str = '',
    doc_path: Path | None = None,
    repo: Path | None = None,
) -> dict:
    """Resolve any global ID or scoped local ID (`Owner::CTLxx`) without fallback fabrication or cross-CAP guessing."""
    token = ref_id.strip()
    if '::' in token:
        owner_part, local_part = token.split('::', 1)
        skey = f"{owner_part}::{local_part}"
        if skey in index['scoped_defs']:
            return {'status': 'RESOLVED', 'scoped_id': skey, 'record': index['scoped_defs'][skey]}
        return {
            'status': 'UNVERIFIED',
            'reason': 'MISSING_AUTHORITY_SOURCE',
            'requested_reference': skey,
            'evidence': [],
            'requires_review': True,
        }

    if SCOPED_LOCAL_ID_RE.match(token):
        # Honor explicit owners even when the referenced file or control is missing.
        owners = set()
        for label, href in LINK_RE.findall(line_text):
            ps = urlsplit(href.strip())
            if ps.scheme or not ps.path:
                continue
            if re.search(r'\b' + re.escape(token) + r'\b', label + ' ' + ps.fragment, re.I):
                if doc_path is not None and repo is not None:
                    dest = (doc_path.parent / unquote(ps.path)).resolve()
                    info = index['docs'].get(dest.relative_to(repo).as_posix()) if dest.is_relative_to(repo) else None
                    owner = info['meta'].get('artifact_id') if info and info.get('kind') == 'Capability' else None
                    if not owner:
                        return {'status': 'UNVERIFIED', 'reason': 'MISSING_AUTHORITY_SOURCE',
                                'requested_reference': f'{href}::{token}', 'requires_review': True}
                    owners.add(owner)
        plain = LINK_RE.sub(r'\1', line_text).replace('`', '').replace('*', '')
        for m in re.finditer(r'\b(CAP-[A-Z0-9]+-\d+)\b(?=[^|\n;]*\b' + re.escape(token) + r'\b)', plain):
            owners.add(m.group(1))
        if len(owners) > 1:
            return {'status': 'AMBIGUOUS', 'reason': 'MULTIPLE_EXPLICIT_OWNERS',
                    'requested_reference': token, 'candidate_owners': sorted(f'{o}::{token}' for o in owners),
                    'requires_review': True}
        if owners:
            return resolve_reference(index, f'{owners.pop()}::{token}')

        # 3. Default parent Capability owner
        if default_owner:
            skey = f"{default_owner}::{token}"
            if skey in index['scoped_defs']:
                return {'status': 'RESOLVED', 'scoped_id': skey, 'record': index['scoped_defs'][skey]}
            # Do NOT silently fall back to another Capability's CTL01 when default_owner does not define it!
            candidates = index['local_id_owners'].get(token, [])
            if candidates:
                return {
                    'status': 'AMBIGUOUS' if len(candidates) > 1 else 'UNQUALIFIED_CROSS_OWNER',
                    'reason': 'UNQUALIFIED_SCOPED_REFERENCE',
                    'requested_reference': token,
                    'expected_owner': default_owner,
                    'candidate_owners': [f"{c}::{token}" for c in candidates],
                    'evidence': [],
                    'requires_review': True,
                }
            return {
                'status': 'UNVERIFIED',
                'reason': 'MISSING_AUTHORITY_SOURCE',
                'requested_reference': f"{default_owner}::{token}",
                'evidence': [],
                'requires_review': True,
            }

        # 4. No default owner declared: NEVER silently guess a single CAP from elsewhere in the repo for an unqualified local ID!
        candidates = index['local_id_owners'].get(token, [])
        if len(candidates) > 1:
            return {
                'status': 'AMBIGUOUS',
                'reason': 'MULTIPLE_CANDIDATE_OWNERS',
                'requested_reference': token,
                'candidate_owners': [f"{c}::{token}" for c in candidates],
                'evidence': [],
                'requires_review': True,
            }
        if len(candidates) == 1:
            return {
                'status': 'UNQUALIFIED_CROSS_OWNER',
                'reason': 'MISSING_OWNER_FOR_SCOPED_REFERENCE',
                'requested_reference': token,
                'candidate_owners': [f"{candidates[0]}::{token}"],
                'evidence': [],
                'requires_review': True,
            }
        return {
            'status': 'UNVERIFIED',
            'reason': 'MISSING_AUTHORITY_SOURCE',
            'requested_reference': token,
            'evidence': [],
            'requires_review': True,
        }

    # Global reference ID
    if token in index['global_defs']:
        return {'status': 'RESOLVED', 'scoped_id': token, 'record': index['global_defs'][token]}
    return {
        'status': 'UNVERIFIED',
        'reason': 'MISSING_AUTHORITY_SOURCE',
        'requested_reference': token,
        'evidence': [],
        'requires_review': True,
    }
