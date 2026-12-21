"""Generic section, anchor & rule-ID structural parser for CRM Spec Kit (v2.1 / B+).

Supports backward-compatible headings (`## E01..E16`, `## C01..C10`), HTML locator comments
(`<!-- crm:covers E05,E07 -->`), explicit `<a id="...">` anchors (before, on, or inside sections),
and rule/question definitions in headings, Markdown table key columns, and bold bullets.
Note: `covers` is strictly a content locator tag; it never proves criterion satisfaction.
"""
from __future__ import annotations
import re

HEADING_RE = re.compile(r'^ {0,3}(#{1,6})[ \t]+(.+?)\s*$')
CODE_PREFIX_RE = re.compile(r'^\**([CE]\d{2})\b')
COVERS_COMMENT_RE = re.compile(r'<!--\s*crm:covers\s+([CE0-9,\s]+?)\s*-->', re.I)
EXPLICIT_ANCHOR_RE = re.compile(r'<a\s+id=["\']([^"\']+)["\']', re.I)

GLOBAL_ID_RE = re.compile(
    r'\b(?:(?:CAP|EPIC|BR|AC|DEC|ASM|CST|REQ|MOD|Q)-CRM-\d{2,}|Q-CAP\d+-\d+|BL-\d+|Q-[A-Z]{2,8}\d*(?:-\d+)?|[A-Z]{2,8}\d*-Q\d+)\b'
)
SCOPED_SUB_ID_RE = re.compile(r'\b(?:CTL\d+|ACC\d+)\b')
ANY_RULE_ID_RE = re.compile(
    r'\b(?:(?:CAP|EPIC|BR|AC|DEC|ASM|CST|REQ|MOD|Q)-CRM-\d{2,}|CTL\d+|ACC\d+|Q-CAP\d+-\d+|BL-\d+|Q-[A-Z]{2,8}\d*(?:-\d+)?|[A-Z]{2,8}\d*-Q\d+)\b'
)
TABLE_DEF_RE = re.compile(
    r'^\s*\|\s*[`*_]*((?:(?:BR|AC|REQ|MOD|Q)-CRM-\d{2,}|CTL\d+|ACC\d+|Q-CAP\d+-\d+|[A-Z]{2,8}\d*-Q\d+))[`*_]*\s*\|'
)
BULLET_DEF_RE = re.compile(
    r'^\s*(?:[-*+]|\d+\.)\s+\*\*((?:(?:BR|AC|REQ|MOD|Q)-CRM-\d{2,}|CTL\d+|ACC\d+|Q-CAP\d+-\d+|[A-Z]{2,8}\d*-Q\d+))\b'
)


def body_end_line(lines: list[str]) -> int:
    """Return 1-based inclusive end line excluding trailing Metadata block."""
    fence = ''
    for idx, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if stripped.startswith(('```', '~~~')):
            marker = stripped[:3]
            if not fence:
                if stripped.startswith('```crm-spec-kit'):
                    return max(1, idx - 1)
                fence = marker
            elif marker == fence:
                fence = ''
            continue
        if not fence:
            if stripped == '<details>' and idx > len(lines) // 2:
                tail = '\n'.join(lines[idx - 1:min(len(lines), idx + 6)])
                if 'Metadata' in tail or 'crm-spec-kit' in tail:
                    return max(1, idx - 1)
            if re.match(r'^##\s+Metadata\s*$', stripped):
                return max(1, idx - 1)
    return len(lines)


def parse_document(validator, text: str) -> dict:
    """Parse H1 title, nested section ranges, anchors, crm:covers locators, and defined IDs."""
    lines = text.splitlines()
    max_line = body_end_line(lines)
    while max_line > 1 and not lines[max_line - 1].strip():
        max_line -= 1

    clean_text = '\n'.join(lines[:max_line])
    slug_rows = validator.heading_anchors(clean_text)
    slug_by_line = {line_zero + 1: (slug, level) for slug, level, line_zero in slug_rows}

    h1_title = ''
    nodes = []
    fence = ''
    pending_anchors: list[str] = []

    for ln in range(1, max_line + 1):
        line = lines[ln - 1]
        stripped = line.strip()
        if stripped.startswith(('```', '~~~')):
            marker = stripped[:3]
            fence = '' if fence == marker else (fence or marker)
            continue
        if fence:
            continue

        found_anchors = [validator.normalize_fragment(a) for a in EXPLICIT_ANCHOR_RE.findall(line)]
        m = HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            title = re.sub(r'[ \t]+#+[ \t]*$', '', m.group(2)).strip()
            slug, _ = slug_by_line.get(ln, (validator.heading_slug(title), level))
            if level == 1 and not h1_title:
                h1_title = re.sub(r'[*_`]', '', title).strip()

            covers = []
            pm = CODE_PREFIX_RE.match(title)
            if pm:
                covers.append(pm.group(1))

            extra_anchors = list(pending_anchors) + found_anchors
            pending_anchors.clear()
            for look in range(ln + 1, min(max_line + 1, ln + 5)):
                nxt = lines[look - 1].strip()
                if not nxt:
                    continue
                cm = COVERS_COMMENT_RE.search(nxt)
                if cm:
                    for token in re.findall(r'\b[CE]\d{2}\b', cm.group(1).upper()):
                        if token not in covers:
                            covers.append(token)
                    continue
                am = EXPLICIT_ANCHOR_RE.findall(nxt)
                if am and nxt.startswith('<a '):
                    for a in am:
                        norm = validator.normalize_fragment(a)
                        if norm not in extra_anchors:
                            extra_anchors.append(norm)
                    continue
                break

            title_ids = list(dict.fromkeys(ANY_RULE_ID_RE.findall(title))) if level >= 2 else []
            nodes.append({
                'level': level,
                'title': title,
                'start': ln,
                'end': max_line,
                'slug': slug,
                'anchors': list(dict.fromkeys([slug, *extra_anchors])),
                'covers': covers,
                'title_ids': title_ids,
            })
        elif found_anchors:
            # Attach standalone <a id="..."> above an upcoming heading (within 3 blank/anchor lines)
            look_heading = False
            for look in range(ln + 1, min(max_line + 1, ln + 4)):
                nxt = lines[look - 1].strip()
                if not nxt or EXPLICIT_ANCHOR_RE.fullmatch(nxt):
                    continue
                if HEADING_RE.match(lines[look - 1]):
                    look_heading = True
                break
            if look_heading:
                pending_anchors.extend(found_anchors)

    # Resolve nested end lines: a heading ends right before the next heading of <= level
    for i, node in enumerate(nodes):
        for j in range(i + 1, len(nodes)):
            if nodes[j]['level'] <= node['level']:
                node['end'] = nodes[j]['start'] - 1
                break
        while node['end'] > node['start'] and not lines[node['end'] - 1].strip():
            node['end'] -= 1

    anchor_index = {}
    id_index = {}
    criteria_index = {}
    for node in nodes:
        for anc in node['anchors']:
            if anc:
                anchor_index.setdefault(anc, node)
        for tid in node['title_ids']:
            id_index.setdefault(tid, node)
        for cov in node['covers']:
            criteria_index.setdefault(cov, []).append(node)

    # Second pass: index in-body explicit <a id="..."> anchors and table/bullet rule definitions
    fence = ''
    for ln in range(1, max_line + 1):
        line = lines[ln - 1]
        stripped = line.strip()
        if stripped.startswith(('```', '~~~')):
            marker = stripped[:3]
            fence = '' if fence == marker else (fence or marker)
            continue
        if fence:
            continue

        enclosing = [n for n in nodes if n['level'] >= 2 and n['start'] <= ln <= n['end']]
        inner = enclosing[-1] if enclosing else None

        for a in EXPLICIT_ANCHOR_RE.findall(line):
            norm = validator.normalize_fragment(a)
            if norm and norm not in anchor_index and inner is not None:
                anchor_index[norm] = inner

        tm = TABLE_DEF_RE.match(line) or BULLET_DEF_RE.match(line)
        if tm:
            rid = tm.group(1)
            if rid not in id_index:
                # Expand around the row/bullet block within the enclosing section
                b_start = ln
                b_end = ln
                if TABLE_DEF_RE.match(line):
                    # Include table header if within 25 lines above
                    scan = ln - 1
                    while scan >= max(1, ln - 25) and lines[scan - 1].strip().startswith('|'):
                        scan -= 1
                    hdr = scan + 1
                    if hdr < ln and hdr + 1 <= max_line and lines[hdr].strip().startswith('|'):
                        # Keep compact: just this row (and continuation) if table is huge, or enclosing if small
                        b_start = ln
                        b_end = ln
                else:
                    while b_end + 1 <= max_line:
                        nxt = lines[b_end]
                        if not nxt.strip() or HEADING_RE.match(nxt) or BULLET_DEF_RE.match(nxt):
                            break
                        b_end += 1
                if inner is not None and (inner['end'] - inner['start'] <= 25):
                    id_index[rid] = inner
                else:
                    sec_label = inner['title'] if inner else 'body'
                    id_index[rid] = {
                        'level': (inner['level'] + 1) if inner else 3,
                        'title': f'{rid} ({sec_label})',
                        'start': b_start,
                        'end': b_end,
                        'slug': rid.lower(),
                        'anchors': [rid.lower()],
                        'covers': list(inner['covers']) if inner else [],
                        'title_ids': [rid],
                    }

    if not h1_title:
        for raw in lines[:min(10, len(lines))]:
            if raw.strip():
                h1_title = raw.strip().lstrip('#').strip()
                break

    return {
        'h1_title': h1_title,
        'max_line': max_line,
        'total_lines': len(lines),
        'nodes': nodes,
        'anchor_index': anchor_index,
        'id_index': id_index,
        'criteria_index': criteria_index,
        'lines': lines,
    }


def merge_ranges(ranges: list[tuple]) -> list[dict]:
    """Merge overlapping or adjacent (within 2 lines) slices while preserving reasons & min priority.

    Accepts 3-tuples `(start, end, reason)` or 4-tuples `(start, end, reason, priority)`.
    """
    if not ranges:
        return []
    norm_ranges = []
    for item in ranges:
        if len(item) >= 4:
            norm_ranges.append((item[0], item[1], item[2], int(item[3])))
        else:
            norm_ranges.append((item[0], item[1], item[2], 0))
    ordered = sorted(norm_ranges, key=lambda x: (x[0], x[1], x[3]))
    merged = []
    for start, end, reason, prio in ordered:
        if start > end:
            continue
        if not merged or start > merged[-1]['end'] + 2:
            merged.append({
                'start': start,
                'end': end,
                'reasons': [reason] if reason else [],
                'priority': prio,
            })
        else:
            merged[-1]['end'] = max(merged[-1]['end'], end)
            merged[-1]['priority'] = min(merged[-1]['priority'], prio)
            if reason and reason not in merged[-1]['reasons']:
                merged[-1]['reasons'].append(reason)
    return merged


def resolve_sections(parsed: dict, covers: str) -> list[dict]:
    """Return ALL H2 section nodes covering `covers` (prefix or <!-- crm:covers ... -->), in document order."""
    code = covers.strip().upper()
    return [n for n in parsed.get('nodes', []) if n.get('level') == 2 and code in (n.get('covers') or [])]


def resolve_section_text(parsed: dict, covers: str) -> str:
    """Concatenate text of ALL H2 sections covering `covers` regardless of document position."""
    nodes = resolve_sections(parsed, covers)
    if not nodes:
        return ''
    lines = parsed.get('lines', [])
    chunks = ['\n'.join(lines[max(0, n['start'] - 1):min(len(lines), n['end'])]) for n in nodes]
    return '\n\n'.join(c for c in chunks if c.strip())


def resolve_non_covered_lines(parsed: dict, exclude_covers: set[str]) -> list[tuple[int, str]]:
    """Return (1-based line_no, text) for all body lines outside sections covering `exclude_covers`."""
    excl = {c.upper() for c in exclude_covers}
    excluded_ranges = [
        (n['start'], n['end'])
        for n in parsed.get('nodes', [])
        if n.get('level') == 2 and (set(n.get('covers') or []) & excl)
    ]
    out = []
    max_ln = parsed.get('max_line', len(parsed.get('lines', [])))
    for ln_no, raw in enumerate(parsed.get('lines', [])[:max_ln], 1):
        if any(s <= ln_no <= e for s, e in excluded_ranges):
            continue
        out.append((ln_no, raw))
    return out


def resolve_normative_content(parsed: dict, meta: dict | None = None) -> str:
    """Extract full normative clause text of a Decision/Assumption/Constraint without arbitrary line-count caps."""
    lines = parsed.get('lines', [])[:parsed.get('max_line', len(parsed.get('lines', [])))]
    h2s = [n for n in parsed.get('nodes', []) if n.get('level') == 2]
    primary_lines: list[str] = []
    secondary_lines: list[str] = []

    if h2s:
        for node in h2s:
            if re.search(r'\b(?:lịch\s+sử|changelog|tham\s+khảo\s+phụ|nhật\s+ký)\b', node['title'], flags=re.I):
                continue
            chunk = lines[node['start']:min(len(lines), node['end'])]
            if re.search(r'\b(?:quyết\s+định|nội\s+dung\s+chốt|ràng\s+buộc|chính\s+sách|quy\s+tắc|kết\s+luận|giả\s+định|decision|constraint|policy|rule)\b', node['title'], flags=re.I):
                primary_lines.extend(chunk)
            else:
                secondary_lines.extend(chunk)
    selected_lines = [*primary_lines, *secondary_lines]
    if not selected_lines:
        selected_lines = lines[1:]

    cleaned = []
    for ln in selected_lines:
        s = ln.strip()
        if not s or s.startswith(('#', '|---', '```', '<!--')) or re.match(r'^(?:ID|Trạng\s+thái|Revision)\s*:', s, flags=re.I):
            continue
        cleaned.append(s)

    prose = ' '.join(cleaned)
    rec = (meta or {}).get('record') if isinstance(meta, dict) else None
    if not prose and isinstance(rec, dict) and isinstance(rec.get('statement'), str):
        prose = rec['statement'].strip()
    return prose.strip()
