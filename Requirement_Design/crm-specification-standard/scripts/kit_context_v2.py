"""Generic Context Engine v2.1 (Experiment B+): Domain-agnostic 5-tier section locator,
1-hop intra-doc/parent rule closure, 2-hop anchored domain traversal, focus-aware tiering,
reference resolution verification, context budgeting, and --compact inline rendering.

Zero module names, zero artifact IDs, and zero magic line numbers hardcoded in core.
"""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit
import re

PURPOSES = {
    'discover': 'crm-setup-project', 'author': 'crm-specify-epic',
    'refine': 'crm-specify-epic', 'review': 'crm-review-specification',
    'implement': 'crm-design-solution', 'test': 'crm-review-specification',
    'impact': 'crm-assess-change',
}
SECTIONS = {
    'backend': '01 02 03 04 05 06 07 09 10 12 14 16',
    'frontend': '01 02 03 04 05 06 07 08 10 14 16',
    'test': '01 02 03 04 05 06 07 08 09 10 12 14 16',
    'implement': '01 02 03 04 05 06 07 08 09 10 12 14 16',
    'author': '01 02 03 04 05 06 07 08 09 10 12 14 16',
    'refine': '01 02 03 04 05 06 07 08 09 10 12 14 16',
    'review': '01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16',
    'impact': '01 03 05 06 07 09 14 16',
    'discover': '01 02 04 16',
    'open-decisions': '16',
}
KNOWN_STRUCTURAL_FOCUSES = {'backend', 'frontend', 'test', 'domain', 'open-decisions'}

MD_LINK_RE = re.compile(r'\[([^\]\n]+)\]\(([^)\n]+)\)')
GLOBAL_ID_RE = re.compile(
    r'\b(?:(?:CAP|EPIC|BR|AC|DEC|ASM|CST|REQ|MOD|Q)-CRM-\d{2,}|Q-CAP\d+-\d+|[A-Z]{2,8}\d*-Q\d+)\b'
)
SCOPED_SUB_ID_RE = re.compile(r'\b(?:CTL\d+|ACC\d+)\b')
QUESTION_HEAD_RE = re.compile(r'\b(?:Q-CAP\d+-\d+|[A-Z]{2,8}\d*-Q\d+|Q-CRM-\d+)\b')
ADJACENT_CAP_SUB_RE = re.compile(r'\b(CAP-CRM-\d{2,})\b[^\n]{0,40}?\b(CTL\d+|ACC\d+)\b')


def _estimate_tokens(chars: int) -> int:
    return max(1, round(chars / 3.6)) if chars > 0 else 0


def _render_slice_text(lines: list[str], start: int, end: int, compact: bool = False) -> str:
    start = max(1, start)
    end = min(len(lines), end)
    if not compact:
        return '\n'.join(f'{ln}: {lines[ln - 1]}' for ln in range(start, end + 1))
    out = []
    prev_blank = False
    for ln in range(start, end + 1):
        raw = lines[ln - 1].rstrip()
        is_blank = not raw.strip()
        if is_blank and prev_blank:
            continue
        out.append(raw)
        prev_blank = is_blank
    return '\n'.join(out).strip()


def _raw_slice_chars(lines: list[str], start: int, end: int) -> int:
    start = max(1, start)
    end = min(len(lines), end)
    return sum(len(lines[ln - 1]) + 1 for ln in range(start, end + 1))


def _normative_record_range(parsed: dict) -> tuple[int, int]:
    """Extract the normative decision/constraint clause from Schema 3 records structurally."""
    h2s = [n for n in parsed['nodes'] if n['level'] == 2]
    for node in h2s:
        if node['title'].startswith('1.') or node['slug'].startswith('1-'):
            return node['start'], node['end']
    if len(h2s) >= 2:
        return 1, max(1, h2s[1]['start'] - 1)
    return 1, parsed['max_line']


def _dynamic_when_clause(doc_label: str, kind: str, section_labels: list[str],
                         caller_sections: list[str], demoted_by_budget: bool = False) -> str:
    prefix = '[Demoted by --budget] ' if demoted_by_budget else ''
    clean_secs = [s for s in dict.fromkeys(section_labels) if s][:3]
    clean_callers = [c for c in dict.fromkeys(caller_sections) if c][:3]
    if clean_callers and all(c.startswith(('E08', 'E09', 'E11', 'E13', 'E15')) for c in clean_callers):
        return f"{prefix}When inspecting {', '.join(clean_callers)} requirements referencing {doc_label}"
    if clean_secs:
        return f"{prefix}When task logic touches {', '.join(clean_secs)} in {doc_label}"
    return f"{prefix}When task scope crosses {kind or 'document'} boundary of {doc_label}"


def _ranges_cover(slices: list[dict], start: int, end: int) -> bool:
    for sl in slices:
        if sl['start'] <= start and sl['end'] >= end:
            return True
    return False


def _ranges_overlap(slices: list[dict], start: int, end: int) -> bool:
    for sl in slices:
        if not (sl['end'] < start or sl['start'] > end):
            return True
    return False


def build_plan(api, repo: Path, ws: dict, raw_target: str, purpose: str, focus: str | None,
               depth: str, inline_required: bool = False, compact: bool = False,
               budget: int | None = None, query: str | None = None) -> dict:
    records = api['support']('records')
    sections_mod = api['support']('sections')
    layout_mod = api['support']('layout')
    layout_paths = layout_mod.resolved_layout_paths(repo, ws, api['KitError'])
    validator = api['load_validator']()
    root = api['relative'](repo, ws['spec_root'])
    domain_prefix = layout_paths['domain_prefix']
    shared_dom_prefix = layout_paths['shared_domain_prefix']

    targets = [t.strip() for t in (raw_target or '').split(',') if t.strip()]
    owners = defaultdict(set)
    docs, parsed_docs, issues = {}, {}, []
    global_id_nodes = {}  # globally unique ID -> (doc_path, node)

    for path in sorted(root.rglob('*.md')):
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
            continue
        name = path.relative_to(repo).as_posix()
        if Path(name).name in {'AGENTS.md', 'CLAUDE.md', 'AGENTS.override.md', 'README.md'} and not name.startswith(domain_prefix):
            continue
        try:
            body = path.read_text(encoding='utf-8')
            meta = api['metadata'](body) or {}
        except (api['KitError'], UnicodeError, OSError) as exc:
            issues.append(dict(path=name, problem=str(exc)))
            continue
        docs[name] = (meta, body)
        parsed = sections_mod.parse_document(validator, body)
        parsed_docs[name] = parsed

        rows = list(records.entries(meta))
        owned_ids = set(x for x in (meta.get('defined_ids') or []) if isinstance(x, str))
        if isinstance(meta.get('artifact_id'), str):
            owned_ids.add(meta['artifact_id'])
        for row in rows:
            if isinstance(row.get('id'), str):
                owned_ids.add(row['id'])

        for key in owned_ids:
            owners[key].add(name)

        if not layout_mod.is_prototype_rel(name, layout_paths):
            for tid, node in parsed['id_index'].items():
                if not GLOBAL_ID_RE.fullmatch(tid):
                    continue
                if tid in owned_ids or (
                    meta.get('kind') in ('Capability', 'Epic') and QUESTION_HEAD_RE.fullmatch(tid)
                ):
                    global_id_nodes.setdefault(tid, (name, node))

    def locate_path(artifact_id: str) -> str | None:
        paths = sorted(owners.get(artifact_id, ()))
        return paths[0] if len(paths) == 1 else None

    def doc_display_label(dpath: str) -> str:
        meta = docs.get(dpath, ({}, ''))[0]
        parsed = parsed_docs.get(dpath)
        aid = meta.get('artifact_id')
        h1 = parsed['h1_title'] if parsed else ''
        if aid and h1 and not h1.startswith(aid):
            return f'{aid} ({h1})'
        return h1 or aid or Path(dpath).name

    query_ranked = None
    query_top_sections_by_path = {}
    if query:
        query_mod = api['support']('query')
        query_ranked = query_mod.rank_documents_for_query(
            query, docs, parsed_docs, domain_prefix,
            layout_paths=layout_paths, is_proto_fn=layout_mod.is_prototype_rel,
        )
        for grp in ('domains', 'capabilities', 'records', 'epics'):
            for item in query_ranked[grp]:
                if item['top_sections']:
                    query_top_sections_by_path[item['path']] = item['top_sections']
        if not targets:
            auto_ids = []
            for item in query_ranked['capabilities'][:1] + query_ranked['epics']:
                if item.get('id') and item['id'] not in auto_ids:
                    auto_ids.append(item['id'])
            targets = auto_ids

    target_paths = {}
    missing_targets = []
    for tid in targets:
        p = locate_path(tid)
        if not p:
            missing_targets.append(tid)
        else:
            target_paths[tid] = p

    is_task_query_focus = bool(focus and focus not in KNOWN_STRUCTURAL_FOCUSES)
    if focus in SECTIONS:
        selected_codes = set(SECTIONS[focus].split())
    else:
        selected_codes = set(SECTIONS.get(purpose or 'implement', SECTIONS['implement']).split())

    # Track cycles and unresolved links/dependencies for explicit verification report
    cycles_detected = []
    visited_directed_edges = set()
    broken_links = []       # list of dict(ref, referenced_by, reason)
    missing_trace_deps = [] # list of dict(id, referenced_by, reason)

    signals = defaultdict(lambda: {
        'active_anchors': set(),
        'inactive_anchors': set(),
        'active_ids': set(),
        'inactive_ids': set(),
        'active_from_targets': set(),
        'active_non_summary_targets': set(),
        'inactive_from_targets': set(),
        'inactive_caller_sections': set(),
        'active_from_parent': set(),
        'from_2hop': set(),
        'relations': set(),
        'has_whole_doc_link': False,
        'hop': 99,
    })

    target_parent_cap = {}  # tid -> parent_cap_path
    parent_caps = set()

    for tid, tpath in target_paths.items():
        meta, _ = docs[tpath]
        for link in (meta.get('trace_links') or []):
            if not isinstance(link, dict) or not isinstance(link.get('id'), str):
                continue
            lid = link['id']
            rel = link.get('relation', '')
            lpath = locate_path(lid)
            if not lpath:
                missing_trace_deps.append({
                    'id': lid,
                    'referenced_by': tid,
                    'reason': 'missing_dependency_artifact',
                })
                continue
            if rel == 'parent':
                parent_caps.add(lid)
                target_parent_cap[tid] = lpath

    # 1. Select active vs inactive slices for each Target
    target_required_slices = {}
    target_inactive_slices = defaultdict(list)

    for tid, tpath in target_paths.items():
        meta, _ = docs[tpath]
        parsed = parsed_docs[tpath]
        t_ranges = []
        h2_nodes = [n for n in parsed['nodes'] if n['level'] == 2]
        if h2_nodes and h2_nodes[0]['start'] > 1:
            t_ranges.append((1, h2_nodes[0]['start'] - 1, f'{tid} header & scope summary', 0))

        if query and tpath in query_top_sections_by_path and depth != 'full':
            for n in query_top_sections_by_path[tpath]:
                t_ranges.append((n['start'], n['end'], f'{tid} query-match: {n["title"]}', 0))
            for n in h2_nodes:
                if any(c in n['covers'] for c in ('E01', 'E16', 'C04', 'C08')):
                    t_ranges.append((n['start'], n['end'], f'{tid} {n["title"]}', 1))
                elif not any(not (n['end'] < r[0] or n['start'] > r[1]) for r in t_ranges):
                    target_inactive_slices[tid].append(n)
        elif is_task_query_focus and depth != 'full':
            q_low = focus.casefold().strip()
            q_terms = [w for w in re.split(r'\s+', q_low) if len(w) >= 2]
            matched_nodes = []
            for n in parsed['nodes']:
                if n['level'] < 2:
                    continue
                hay = '\n'.join(parsed['lines'][n['start'] - 1:n['end']]).casefold()
                if q_low in hay:
                    matched_nodes.append(n)
            if not matched_nodes and q_terms:
                for n in parsed['nodes']:
                    if n['level'] < 2:
                        continue
                    hay = '\n'.join(parsed['lines'][n['start'] - 1:n['end']]).casefold()
                    if all(w in hay for w in q_terms):
                        matched_nodes.append(n)
            if matched_nodes:
                # Prefer specific subsections (level >= 3) when available so whole H2 isn't dumped unnecessarily
                specific = [n for n in matched_nodes if n['level'] >= 3]
                chosen_nodes = specific if specific else matched_nodes
                for n in chosen_nodes:
                    t_ranges.append((n['start'], n['end'], f'{tid} task-focus "{focus}": {n["title"]}', 0))
            else:
                # Fallback safely to structural sections if query matched nothing literally
                for n in h2_nodes:
                    cov_nums = {c[1:] for c in n['covers'] if c.startswith(('E', 'C'))}
                    if not n['covers'] or (cov_nums & selected_codes):
                        t_ranges.append((n['start'], n['end'], f'{tid} {n["title"]}', 0))
        elif meta.get('kind') == 'Epic' and selected_codes and depth != 'full':
            for n in h2_nodes:
                cov_nums = {c[1:] for c in n['covers'] if c.startswith('E')}
                if not n['covers'] or (cov_nums & selected_codes):
                    t_ranges.append((n['start'], n['end'], f'{tid} {n["title"]}', 0))
                else:
                    target_inactive_slices[tid].append(n)
        elif meta.get('kind') == 'Capability' and focus == 'open-decisions' and depth != 'full':
            for n in h2_nodes:
                if any(c in n['covers'] for c in ('C04', 'C08')):
                    t_ranges.append((n['start'], n['end'], f'{tid} {n["title"]}', 0))
        else:
            t_ranges.append((1, parsed['max_line'], f'{tid} body (excluding metadata)', 0))

        # 1-hop intra-target rule closure (pull local BR/AC/Q definitions cited inside active slices)
        merged_t = sections_mod.merge_ranges(t_ranges)
        if focus != 'open-decisions':
            closed_local = set()
            for _ in range(2):
                added_local = False
                for sl in list(merged_t):
                    chunk = '\n'.join(parsed['lines'][sl['start'] - 1:sl['end']])
                    for token in set(GLOBAL_ID_RE.findall(chunk)) | set(SCOPED_SUB_ID_RE.findall(chunk)):
                        if token in closed_local:
                            continue
                        closed_local.add(token)
                        lnode = parsed['id_index'].get(token)
                        if lnode and not _ranges_cover(merged_t, lnode['start'], lnode['end']):
                            t_ranges.append((lnode['start'], lnode['end'], f'{tid} local closure {token}', 0))
                            added_local = True
                if not added_local:
                    break
                merged_t = sections_mod.merge_ranges(t_ranges)

        target_required_slices[tid] = merged_t

        # If task focus excluded H2 sections, record uncovered H2 sections as inactive so they are discoverable in Conditional
        if query and tpath in query_top_sections_by_path and depth != 'full':
            for n in query_top_sections_by_path[tpath]:
                t_ranges.append((n['start'], n['end'], f'{tid} query-match: {n["title"]}', 0))
            for n in h2_nodes:
                if any(c in n['covers'] for c in ('E01', 'E16', 'C04', 'C08')):
                    t_ranges.append((n['start'], n['end'], f'{tid} {n["title"]}', 1))
                elif not any(not (n['end'] < r[0] or n['start'] > r[1]) for r in t_ranges):
                    target_inactive_slices[tid].append(n)
        elif is_task_query_focus and depth != 'full':
            for n in h2_nodes:
                if not _ranges_overlap(merged_t, n['start'], n['end']):
                    target_inactive_slices[tid].append(n)

    def scan_prose_signals(src_path: str, line_ranges: list[tuple[int, int]], origin_tag: str,
                           hop: int, is_active: bool = True, parent_cap_path: str | None = None,
                           caller_sec_label: str = '', domain_2hop_mode: bool = False):
        parsed = parsed_docs[src_path]
        lines = parsed['lines']
        h2s = [n for n in parsed['nodes'] if n['level'] == 2]

        def section_code_at(ln: int) -> str:
            for n in h2s:
                if n['start'] <= ln <= n['end']:
                    return n['covers'][0] if n['covers'] else n['title']
            return 'PREAMBLE'

        for s, e in line_ranges:
            for ln in range(max(1, s), min(len(lines), e) + 1):
                line = lines[ln - 1]
                sec_code = caller_sec_label or section_code_at(ln)
                is_summary_sec = sec_code in {'E16', 'C08', 'C10'}

                for _, href in MD_LINK_RE.findall(line):
                    url = urlsplit(href.strip('<>'))
                    if url.scheme or url.netloc:
                        continue
                    dest = ((repo / src_path).parent / unquote(url.path)).resolve() if url.path else (repo / src_path)
                    if not dest.is_relative_to(repo):
                        continue
                    if not dest.is_file():
                        if is_active and not domain_2hop_mode:
                            broken_links.append({
                                'ref': href,
                                'referenced_by': f'{origin_tag}:L{ln}',
                                'reason': 'missing_target_file',
                            })
                        continue
                    dkey = dest.relative_to(repo).as_posix()
                    frag = validator.normalize_fragment(url.fragment) if url.fragment else ''

                    if dkey == src_path:
                        if frag and is_active and frag not in parsed['anchor_index']:
                            broken_links.append({
                                'ref': f'#{frag}',
                                'referenced_by': f'{origin_tag}:L{ln}',
                                'reason': 'missing_anchor_fragment',
                            })
                        continue

                    edge_key = (src_path, dkey)
                    if (dkey, src_path) in visited_directed_edges and edge_key not in visited_directed_edges:
                        cyc = f'{Path(dkey).name} <-> {Path(src_path).name}'
                        if cyc not in cycles_detected and f'{Path(src_path).name} <-> {Path(dkey).name}' not in cycles_detected:
                            cycles_detected.append(cyc)
                    visited_directed_edges.add(edge_key)

                    if dkey in target_paths.values():
                        if frag and is_active and frag not in parsed_docs[dkey]['anchor_index']:
                            broken_links.append({
                                'ref': href,
                                'referenced_by': f'{origin_tag}:L{ln}',
                                'reason': 'missing_anchor_fragment',
                            })
                        continue

                    if domain_2hop_mode:
                        if not dkey.startswith(domain_prefix) or dkey not in parsed_docs:
                            continue
                        # Allow 2-hop into 00-shared/ OR 2-hop with explicit #anchor into another domain
                        if not dkey.startswith(shared_dom_prefix) and not frag:
                            continue

                    if dkey in parsed_docs:
                        if frag and frag not in parsed_docs[dkey]['anchor_index']:
                            if is_active:
                                broken_links.append({
                                    'ref': href,
                                    'referenced_by': f'{origin_tag}:L{ln}',
                                    'reason': 'missing_anchor_fragment',
                                })
                        entry = signals[dkey]
                        entry['hop'] = min(entry['hop'], hop)
                        if is_active:
                            if frag:
                                entry['active_anchors'].add(frag)
                            elif hop == 1 or origin_tag == 'ParentCAP':
                                entry['has_whole_doc_link'] = True
                            if origin_tag in target_paths:
                                entry['active_from_targets'].add(origin_tag)
                                if not is_summary_sec:
                                    entry['active_non_summary_targets'].add(origin_tag)
                            elif origin_tag == 'ParentCAP':
                                entry['active_from_parent'].add(origin_tag)
                            else:
                                entry['from_2hop'].add(origin_tag)
                        else:
                            if frag:
                                entry['inactive_anchors'].add(frag)
                            entry['inactive_from_targets'].add(origin_tag)
                            entry['inactive_caller_sections'].add(sec_code)
                    elif not domain_2hop_mode:
                        entry = signals[dkey]
                        entry['relations'].add('raw-source')
                        entry['active_from_targets'].add(origin_tag)

                if domain_2hop_mode:
                    continue

                # Explicit adjacent CAP + CTL/ACC pair on the same line (e.g. "CAP-CRM-NNN CTLNN")
                explicit_cap_subs = set()
                for adj_cap, sub_id in ADJACENT_CAP_SUB_RE.findall(line):
                    adj_path = locate_path(adj_cap)
                    if adj_path and adj_path in parsed_docs and sub_id in parsed_docs[adj_path]['id_index']:
                        explicit_cap_subs.add(sub_id)
                        if adj_path not in target_paths.values():
                            entry = signals[adj_path]
                            entry['hop'] = min(entry['hop'], hop)
                            if is_active:
                                entry['active_ids'].add(sub_id)
                                if origin_tag in target_paths:
                                    entry['active_from_targets'].add(origin_tag)
                                    if not is_summary_sec:
                                        entry['active_non_summary_targets'].add(origin_tag)
                                else:
                                    entry['active_from_parent'].add(origin_tag)
                            else:
                                entry['inactive_ids'].add(sub_id)
                                entry['inactive_caller_sections'].add(sec_code)

                # Scoped sub-IDs (CTLxx, ACCxx) resolve to current doc or target's Parent Capability
                for sub_id in SCOPED_SUB_ID_RE.findall(line):
                    if sub_id in explicit_cap_subs:
                        continue
                    if sub_id in parsed['id_index']:
                        continue
                    if parent_cap_path and parent_cap_path in parsed_docs:
                        if sub_id in parsed_docs[parent_cap_path]['id_index']:
                            entry = signals[parent_cap_path]
                            entry['hop'] = min(entry['hop'], hop)
                            if is_active:
                                entry['active_ids'].add(sub_id)
                                entry['active_from_targets'].add(origin_tag)
                            else:
                                entry['inactive_ids'].add(sub_id)
                                entry['inactive_caller_sections'].add(sec_code)

                # Globally unique IDs
                for token in GLOBAL_ID_RE.findall(line):
                    if token in target_paths or token in parsed['id_index']:
                        continue
                    dkey = None
                    if token in global_id_nodes:
                        dkey, _ = global_id_nodes[token]
                    else:
                        dkey = locate_path(token)
                    if dkey and dkey != src_path and dkey not in target_paths.values():
                        entry = signals[dkey]
                        entry['hop'] = min(entry['hop'], hop)
                        if is_active:
                            entry['active_ids'].add(token)
                            if origin_tag in target_paths:
                                entry['active_from_targets'].add(origin_tag)
                                if not is_summary_sec:
                                    entry['active_non_summary_targets'].add(origin_tag)
                            elif origin_tag == 'ParentCAP':
                                entry['active_from_parent'].add(origin_tag)
                            else:
                                entry['from_2hop'].add(origin_tag)
                        else:
                            entry['inactive_ids'].add(token)
                            entry['inactive_from_targets'].add(origin_tag)
                            entry['inactive_caller_sections'].add(sec_code)

    # Scan Target metadata trace_links, evidence, active slices, and inactive slices
    for tid, tpath in target_paths.items():
        meta, _ = docs[tpath]
        pcap = target_parent_cap.get(tid)
        scan_prose_signals(
            tpath,
            [(r['start'], r['end']) for r in target_required_slices[tid]],
            tid,
            hop=1,
            is_active=True,
            parent_cap_path=pcap,
        )
        for inode in target_inactive_slices.get(tid, []):
            sec_lbl = inode['covers'][0] if inode['covers'] else inode['title']
            scan_prose_signals(
                tpath,
                [(inode['start'], inode['end'])],
                tid,
                hop=1,
                is_active=False,
                parent_cap_path=pcap,
                caller_sec_label=sec_lbl,
            )

        if not is_task_query_focus and focus != 'open-decisions':
            for link in (meta.get('trace_links') or []):
                if not isinstance(link, dict) or not isinstance(link.get('id'), str):
                    continue
                lid = link['id']
                rel = link.get('relation', '')
                lpath = locate_path(lid)
                if not lpath or lpath in target_paths.values():
                    continue
                entry = signals[lpath]
                entry['relations'].add(rel or 'trace')
                entry['hop'] = min(entry['hop'], 1)
                ref = link.get('path') or ''
                frag = ''
                if '#' in ref:
                    frag = validator.normalize_fragment(ref.split('#', 1)[1])
                    if frag and lpath in parsed_docs and frag not in parsed_docs[lpath]['anchor_index']:
                        broken_links.append({
                            'ref': ref,
                            'referenced_by': f'{tid}:trace_links',
                            'reason': 'missing_anchor_fragment',
                        })
                # Only promote metadata trace_link as active if NOT localized exclusively to excluded target sections
                exclusively_inactive = (
                    bool(entry['inactive_from_targets'])
                    and not bool(entry['active_non_summary_targets'])
                    and rel != 'parent'
                )
                if not exclusively_inactive:
                    entry['active_from_targets'].add(tid)
                    if frag:
                        entry['active_anchors'].add(frag)
                else:
                    if frag:
                        entry['inactive_anchors'].add(frag)

        for ev in (meta.get('evidence') or []):
            if isinstance(ev, dict) and isinstance(ev.get('path'), str):
                url = urlsplit(ev['path'])
                if not url.scheme and not url.netloc:
                    dest = ((repo / tpath).parent / unquote(url.path)).resolve()
                    if dest.is_relative_to(repo) and dest.is_file():
                        ekey = dest.relative_to(repo).as_posix()
                        signals[ekey]['relations'].add('evidence')
                        signals[ekey]['active_from_targets'].add(tid)

    # 2. Resolve Parent Capability slices + 1-hop intra-CAP rule closure (fixes CTL01 -> CTL10 / Q-CAP*)
    parent_cap_paths = sorted({locate_path(cid) for cid in parent_caps if locate_path(cid)})
    parent_required_ranges = {}
    for cpath in parent_cap_paths:
        cparsed = parsed_docs[cpath]
        sig = signals[cpath]
        c_ranges = []
        h2s = [n for n in cparsed['nodes'] if n['level'] == 2]
        if h2s and h2s[0]['start'] > 1:
            c_ranges.append((1, h2s[0]['start'] - 1, 'Parent CAP header', 0))
        if not is_task_query_focus and focus != 'open-decisions':
            for n in cparsed['nodes']:
                if 'C04' in n['covers']:
                    c_ranges.append((n['start'], n['end'], 'Parent CAP C04 scope & boundaries', 0))

        matched_specific = False
        for rid in sorted(sig['active_ids']):
            if rid.startswith('ACC') and purpose != 'review' and focus != 'test' and not is_task_query_focus:
                continue
            if focus == 'open-decisions' and not QUESTION_HEAD_RE.fullmatch(rid):
                continue
            node = cparsed['id_index'].get(rid)
            if node:
                c_ranges.append((node['start'], node['end'], f'Referenced parent rule/question {rid}', 0))
                matched_specific = True

        for anc in sorted(sig['active_anchors']):
            node = cparsed['anchor_index'].get(anc)
            if node:
                if focus == 'open-decisions' and not any(QUESTION_HEAD_RE.fullmatch(x) for x in node['title_ids']):
                    continue
                if any(c in node['covers'] for c in ('C01', 'C02', 'C03', 'C05', 'C06', 'C07', 'C08')) and matched_specific:
                    continue
                if node['title_ids'] and all(x.startswith('ACC') for x in node['title_ids']) and purpose != 'review' and focus != 'test' and not is_task_query_focus:
                    continue
                c_ranges.append((node['start'], node['end'], f'Linked parent anchor #{anc}', 0))

        if not matched_specific and not is_task_query_focus and focus != 'open-decisions':
            for n in cparsed['nodes']:
                if 'C05' in n['covers']:
                    c_ranges.append((n['start'], n['end'], 'Parent CAP C05 shared controls', 0))

        # Bounded intra-CAP 1-hop closure: pull any CTL* or Q-CAP* referenced inside Parent CAP's Required slices
        merged_c = sections_mod.merge_ranges(c_ranges)
        closed_cap_ids = set()
        for _ in range(3):
            added = False
            for sl in list(merged_c):
                chunk = '\n'.join(cparsed['lines'][sl['start'] - 1:sl['end']])
                candidates = set(SCOPED_SUB_ID_RE.findall(chunk)) | set(GLOBAL_ID_RE.findall(chunk))
                for token in sorted(candidates):
                    if token in closed_cap_ids:
                        continue
                    closed_cap_ids.add(token)
                    if token.startswith('ACC') and purpose != 'review' and focus != 'test' and not is_task_query_focus:
                        continue
                    if focus == 'open-decisions' and not QUESTION_HEAD_RE.fullmatch(token):
                        continue
                    cnode = cparsed['id_index'].get(token)
                    if cnode and not _ranges_cover(merged_c, cnode['start'], cnode['end']):
                        c_ranges.append((cnode['start'], cnode['end'], f'Intra-CAP rule closure {token}', 0))
                        sig['active_ids'].add(token)
                        added = True
            if not added:
                break
            merged_c = sections_mod.merge_ranges(c_ranges)

        parent_required_ranges[cpath] = merged_c
        scan_prose_signals(
            cpath,
            [(r['start'], r['end']) for r in merged_c],
            'ParentCAP',
            hop=2,
            is_active=True,
            parent_cap_path=cpath,
        )

    # 3. Generic Domain Discovery & 2-Hop Traversal (Zero domain/path hardcoding!)
    # Identify primary bounded-context subfolders dynamically from 1-hop whole-doc Domain links
    home_domain_folders = set()
    for dpath, sig in list(signals.items()):
        if dpath.startswith(domain_prefix) and not dpath.startswith(shared_dom_prefix):
            if sig['has_whole_doc_link'] and (sig['active_from_targets'] or sig['active_from_parent']):
                rel_dom = dpath[len(domain_prefix):]
                if '/' in rel_dom:
                    home_domain_folders.add(domain_prefix + rel_dom.split('/', 1)[0] + '/')

    # Compute 1-hop Required Domain slices first, then traverse 2-hop ONLY from those Required slices
    domain_required_slices = {}
    domain_conditional_slices = defaultdict(list)

    for dpath in sorted(list(signals.keys())):
        if not dpath.startswith(domain_prefix) or dpath not in parsed_docs:
            continue
        sig = signals[dpath]
        dparsed = parsed_docs[dpath]
        in_home_folder = any(dpath.startswith(folder) for folder in home_domain_folders)
        is_1hop_required = (
            focus != 'open-decisions'
            and (
                bool(sig['active_from_targets'])
                or (bool(sig['active_from_parent']) and (sig['has_whole_doc_link'] or in_home_folder or dpath.startswith(shared_dom_prefix)))
            )
        )
        if not is_1hop_required:
            continue

        prio = 0 if (in_home_folder or sig['active_from_targets']) else 1
        h2s = [n for n in dparsed['nodes'] if n['level'] == 2]
        if sig['has_whole_doc_link'] or not sig['active_anchors']:
            # If linked directly without #fragment (or no specific anchor narrowed it), include full domain doc
            if sig['active_anchors'] and not sig['has_whole_doc_link']:
                pass
            else:
                domain_required_slices[dpath] = sections_mod.merge_ranges([
                    (1, dparsed['max_line'], 'Domain definition', prio)
                ])
                continue

        # Linked ONLY via explicit #fragment anchors: slice preamble + matched anchor nodes!
        d_ranges = []
        if h2s and h2s[0]['start'] > 1:
            d_ranges.append((1, h2s[0]['start'] - 1, 'Domain overview', prio))
        if dpath.startswith(shared_dom_prefix) and h2s:
            d_ranges.append((h2s[0]['start'], h2s[0]['end'], f'Foundational principle ({h2s[0]["title"]})', prio))
        matched_any = False
        for anc in sorted(sig['active_anchors']):
            node = dparsed['anchor_index'].get(anc)
            if node:
                d_ranges.append((node['start'], node['end'], f'Linked domain section #{anc}', prio))
                matched_any = True
        if not matched_any:
            d_ranges = [(1, dparsed['max_line'], 'Domain definition (fallback)', prio)]
        merged_d = sections_mod.merge_ranges(d_ranges)
        domain_required_slices[dpath] = merged_d

        # Register any unincluded H2 sections of this domain file in Conditional
        for n in h2s:
            if not _ranges_overlap(merged_d, n['start'], n['end']):
                domain_conditional_slices[dpath].append((n['start'], n['end'], n['title']))

    # Mine 2-hop Domain links strictly from 1-hop Required Domain slices
    for dpath, d_slices in list(domain_required_slices.items()):
        scan_prose_signals(
            dpath,
            [(r['start'], r['end']) for r in d_slices],
            f'2hop:{Path(dpath).stem}',
            hop=2,
            is_active=True,
            domain_2hop_mode=True,
        )

    # Resolve newly discovered 2-hop Domain docs
    for dpath in sorted(list(signals.keys())):
        if not dpath.startswith(domain_prefix) or dpath not in parsed_docs or dpath in domain_required_slices:
            continue
        sig = signals[dpath]
        dparsed = parsed_docs[dpath]
        h2s = [n for n in dparsed['nodes'] if n['level'] == 2]
        if dpath.startswith(shared_dom_prefix) and sig['active_anchors'] and not is_task_query_focus and focus != 'open-decisions':
            # Shared cross-domain policy with explicit 2-hop #anchor(s) -> slice preamble + first H2 + anchored sections into Required (Priority 1)
            d_ranges = []
            if h2s and h2s[0]['start'] > 1:
                d_ranges.append((1, h2s[0]['start'] - 1, 'Shared domain overview', 1))
            if h2s:
                d_ranges.append((h2s[0]['start'], h2s[0]['end'], f'Shared principle ({h2s[0]["title"]})', 1))
            matched_any = False
            for anc in sorted(sig['active_anchors']):
                node = dparsed['anchor_index'].get(anc)
                if node:
                    d_ranges.append((node['start'], node['end'], f'2-hop shared anchor #{anc}', 1))
                    matched_any = True
            if matched_any:
                merged_d = sections_mod.merge_ranges(d_ranges)
                domain_required_slices[dpath] = merged_d
                for n in h2s:
                    if not _ranges_overlap(merged_d, n['start'], n['end']):
                        domain_conditional_slices[dpath].append((n['start'], n['end'], n['title']))
                continue

        # Otherwise place exact anchored sections (or full note) into Conditional
        all_ancs = sorted(sig['active_anchors'] | sig['inactive_anchors'])
        matched = []
        for anc in all_ancs:
            node = dparsed['anchor_index'].get(anc)
            if node:
                matched.append((node['start'], node['end'], f"#{anc} ({node['title']})"))
        if matched:
            for r in sections_mod.merge_ranges(matched):
                domain_conditional_slices[dpath].append((r['start'], r['end'], '; '.join(r['reasons'])))
        else:
            domain_conditional_slices[dpath].append((1, dparsed['max_line'], dparsed['h1_title']))

    # 4. Assemble Required / Conditional / Reference collections
    required_common = []
    required_by_target = defaultdict(list)
    conditional_items = []
    reference_items = []

    # 4A. Parent Capability
    for cpath, merged_c in parent_required_ranges.items():
        cmeta, _ = docs[cpath]
        cparsed = parsed_docs[cpath]
        cid = cmeta.get('artifact_id')
        required_common.append({
            'id': cid,
            'path': cpath,
            'kind': 'Capability',
            'revision': cmeta.get('revision'),
            'slices': merged_c,
            'priority': 0,
            'why': f'Governing parent Capability controls & open CAP decisions for {", ".join(targets)}',
        })
        for n in cparsed['nodes']:
            if n['level'] == 2 and not _ranges_cover(merged_c, n['start'], n['end']):
                if any(c in n['covers'] for c in ('C05', 'C06', 'C07', 'C08', 'C09')):
                    conditional_items.append({
                        'id': cid,
                        'path': cpath,
                        'section': n['title'],
                        'lines': [n['start'], n['end']],
                        'when': _dynamic_when_clause(doc_display_label(cpath), 'Capability', [n['title']], []),
                        'why': f'Additional parent Capability section ({n["title"]})',
                    })

    # 4B. Target Epics / Capabilities (active slices in Required, excluded sections like E11/E13 in Conditional!)
    for tid in targets:
        tpath = target_paths.get(tid)
        if not tpath:
            continue
        tmeta, _ = docs[tpath]
        required_by_target[tid].append({
            'id': tid,
            'path': tpath,
            'kind': tmeta.get('kind', 'Epic'),
            'revision': tmeta.get('revision'),
            'slices': target_required_slices[tid],
            'priority': 0,
            'why': f'Target specification sections for purpose={purpose}' + (f', focus={focus}' if focus else ''),
        })
        for inode in target_inactive_slices.get(tid, []):
            sec_code = inode['covers'][0] if inode['covers'] else inode['title']
            conditional_items.append({
                'id': tid,
                'path': tpath,
                'section': inode['title'],
                'lines': [inode['start'], inode['end']],
                'when': _dynamic_when_clause(doc_display_label(tpath), tmeta.get('kind', 'Epic'), [inode['title']], [sec_code]),
                'why': f'Target section outside default {focus or purpose} slice',
            })

    if query_ranked:
        for ditem in query_ranked['domains']:
            dp = ditem['path']
            sig = signals[dp]
            sig['active_from_targets'].add('query')
            sig['hop'] = min(sig['hop'], 1)
            for n in ditem['top_sections'][:3]:
                if n.get('slug'):
                    sig['active_anchors'].add(n['slug'])
            if not ditem['top_sections']:
                sig['has_whole_doc_link'] = True
        for ritem in query_ranked['records']:
            rp = ritem['path']
            sig = signals[rp]
            sig['active_from_targets'].add('query')
            sig['active_non_summary_targets'].add('query')
            sig['hop'] = min(sig['hop'], 1)

    # 4C. Domain files
    for dpath, d_slices in sorted(domain_required_slices.items()):
        sig = signals[dpath]
        origins = sorted(sig['active_from_targets'] | sig['active_from_parent'] | sig['from_2hop'])
        min_prio = min((sl.get('priority', 1) for sl in d_slices), default=1)
        required_common.append({
            'id': docs[dpath][0].get('artifact_id'),
            'path': dpath,
            'kind': 'Domain',
            'revision': None,
            'slices': d_slices,
            'priority': min_prio,
            'why': f'Domain semantics & invariants linked by {", ".join(origins)}',
        })

    for dpath, c_list in sorted(domain_conditional_slices.items()):
        sig = signals[dpath]
        origins = sorted(sig['active_from_targets'] | sig['active_from_parent'] | sig['from_2hop'] | sig['inactive_from_targets'])
        for s_start, s_end, sec_lbl in c_list:
            conditional_items.append({
                'id': docs[dpath][0].get('artifact_id'),
                'path': dpath,
                'section': sec_lbl,
                'lines': [s_start, s_end],
                'when': _dynamic_when_clause(doc_display_label(dpath), 'Domain', [sec_lbl], sorted(sig['inactive_caller_sections'])),
                'why': f'Domain context linked via {", ".join(origins) or "graph"}',
            })

    # 4D. Remaining Signaled Artifacts (DEC / ASM / CST, Adjacent Capabilities, Sibling Epics, Raw Sources)
    for dpath in sorted(signals.keys()):
        if dpath in parent_cap_paths or dpath in target_paths.values() or dpath.startswith(domain_prefix):
            continue
        sig = signals[dpath]
        if dpath not in parsed_docs or 'evidence' in sig['relations'] or 'raw-source' in sig['relations']:
            reference_items.append({
                'path': dpath,
                'used_by': sorted(sig['active_from_targets'] | sig['inactive_from_targets']),
                'when': f'Only when auditing primary evidence or historical source {Path(dpath).name}',
            })
            continue

        dmeta, _ = docs[dpath]
        dparsed = parsed_docs[dpath]
        dkind = dmeta.get('kind') or 'Document'
        did = dmeta.get('artifact_id')
        dlabel = doc_display_label(dpath)

        # Knowledge Records: Decision / Assumption / Constraint
        if dkind in ('Decision', 'Assumption', 'Constraint'):
            s_line, e_line = _normative_record_range(dparsed)
            # Active if cited in active non-summary target prose, OR in active target without being exclusive to inactive sections
            exclusively_inactive = (
                bool(sig['inactive_caller_sections'])
                and not bool(sig['active_non_summary_targets'])
            )
            is_active_record = bool(sig['active_from_targets']) and not exclusively_inactive and focus != 'open-decisions'
            rec_prio = 1 if sig['active_non_summary_targets'] else 2
            origins = sorted(sig['active_from_targets'] | sig['active_from_parent'] | sig['inactive_from_targets'])

            if is_active_record:
                required_common.append({
                    'id': did,
                    'path': dpath,
                    'kind': dkind,
                    'revision': dmeta.get('revision'),
                    'slices': [{'start': s_line, 'end': e_line, 'reasons': [f'Normative clause of {did}'], 'priority': rec_prio}],
                    'priority': rec_prio,
                    'why': f'Active {dkind} referenced by {", ".join(origins)} (provenance & metadata stripped)',
                })
            else:
                conditional_items.append({
                    'id': did,
                    'path': dpath,
                    'section': f'Normative clause ({did or Path(dpath).stem})',
                    'lines': [s_line, e_line],
                    'when': _dynamic_when_clause(dlabel, dkind, [], sorted(sig['inactive_caller_sections'])),
                    'why': f'{dkind} linked by {", ".join(origins)}',
                })

            if e_line < dparsed['max_line']:
                reference_items.append({
                    'path': dpath,
                    'lines': [e_line + 1, dparsed['max_line']],
                    'used_by': origins,
                    'when': f'Only when auditing provenance or authority gap notes of {did}',
                })
            continue

        # Adjacent Capabilities & Non-Target Epics
        matched_ranges = []
        all_ids = sorted(sig['active_ids'] | sig['inactive_ids'])
        all_ancs = sorted(sig['active_anchors'] | sig['inactive_anchors'])
        for rid in all_ids:
            node = dparsed['id_index'].get(rid)
            if node:
                matched_ranges.append((node['start'], node['end'], f'{rid}: {node["title"]}'))
        for anc in all_ancs:
            node = dparsed['anchor_index'].get(anc)
            if node:
                matched_ranges.append((node['start'], node['end'], f'#{anc}: {node["title"]}'))

        origins = sorted(sig['active_from_targets'] | sig['active_from_parent'] | sig['inactive_from_targets'])
        if matched_ranges:
            for r in sections_mod.merge_ranges(matched_ranges):
                conditional_items.append({
                    'id': did,
                    'path': dpath,
                    'section': '; '.join(r['reasons']),
                    'lines': [r['start'], r['end']],
                    'when': _dynamic_when_clause(dlabel, dkind, r['reasons'], sorted(sig['inactive_caller_sections'])),
                    'why': f'Exact cross-{dkind.lower()} clause cited by {", ".join(origins)}',
                })
        else:
            contract_nodes = [
                n for n in dparsed['nodes']
                if n['level'] == 2 and any(c in n['covers'] for c in ('C04', 'C05', 'E05', 'E09'))
            ]
            if contract_nodes:
                for cn in contract_nodes[:2]:
                    conditional_items.append({
                        'id': did,
                        'path': dpath,
                        'section': cn['title'],
                        'lines': [cn['start'], cn['end']],
                        'when': _dynamic_when_clause(dlabel, dkind, [cn['title']], sorted(sig['inactive_caller_sections'])),
                        'why': f'Declared {dkind.lower()} dependency of {", ".join(origins)}',
                    })
            else:
                h2s = [n for n in dparsed['nodes'] if n['level'] == 2]
                s_end = h2s[0]['end'] if h2s else dparsed['max_line']
                conditional_items.append({
                    'id': did,
                    'path': dpath,
                    'section': dparsed['h1_title'],
                    'lines': [1, s_end],
                    'when': _dynamic_when_clause(dlabel, dkind, [], sorted(sig['inactive_caller_sections'])),
                    'why': f'Declared {dkind.lower()} dependency of {", ".join(origins)}',
                })

    # 5. Context Budgeting (--budget <tokens>) — Never silently drops Priority 0 essential rules!
    def calc_blocks_tokens(blocks_list: list[dict]) -> int:
        total_c = 0
        for blk in blocks_list:
            lines = parsed_docs[blk['path']]['lines']
            for sl in blk['slices']:
                if inline_required:
                    txt = _render_slice_text(lines, sl['start'], sl['end'], compact=compact)
                    total_c += len(txt) + 90
                else:
                    total_c += _raw_slice_chars(lines, sl['start'], sl['end'])
        return _estimate_tokens(total_c)

    budget_report = None
    if budget is not None and budget > 0:
        demoted_by_budget = []

        def current_total_tokens() -> int:
            blks = list(required_common)
            for t in targets:
                blks.extend(required_by_target.get(t, []))
            return calc_blocks_tokens(blks)

        initial_tokens = current_total_tokens()
        # Demote Priority 2 first, then Priority 1 (largest blocks first); NEVER demote Priority 0!
        for tier in (2, 1):
            if current_total_tokens() <= budget:
                break
            candidates = [
                (idx, blk, calc_blocks_tokens([blk]))
                for idx, blk in enumerate(required_common)
                if blk.get('priority', 0) == tier
            ]
            candidates.sort(key=lambda x: x[2], reverse=True)
            to_remove = set()
            for idx, blk, blk_tok in candidates:
                if current_total_tokens() - sum(x[2] for x in candidates if x[0] in to_remove) <= budget:
                    break
                to_remove.add(idx)
                for sl in blk['slices']:
                    conditional_items.insert(0, {
                        'id': blk.get('id'),
                        'path': blk['path'],
                        'section': '; '.join(sl.get('reasons') or [blk['kind']]),
                        'lines': [sl['start'], sl['end']],
                        'when': _dynamic_when_clause(doc_display_label(blk['path']), blk['kind'], sl.get('reasons') or [], [], demoted_by_budget=True),
                        'why': blk['why'],
                    })
                demoted_by_budget.append({
                    'id': blk.get('id') or Path(blk['path']).name,
                    'path': blk['path'],
                    'priority': tier,
                    'estimated_tokens': blk_tok,
                })
            if to_remove:
                required_common = [b for i, b in enumerate(required_common) if i not in to_remove]

        final_tokens = current_total_tokens()
        budget_report = {
            'requested_budget_tokens': budget,
            'initial_estimated_tokens': initial_tokens,
            'final_estimated_tokens': final_tokens,
            'within_budget': final_tokens <= budget,
            'essential_core_exceeded_warning': (
                f'Essential Priority-0 rules require ~{final_tokens} tokens (exceeds --budget {budget}); '
                'Priority-0 rules were preserved intact to prevent silent business rule loss. Use --focus <topic> to narrow task scope.'
                if final_tokens > budget else None
            ),
            'demoted_to_conditional': demoted_by_budget,
        }

    # 6. Collect Open Decisions blocking active scope
    open_decisions = []
    seen_q = set()
    for tid in targets:
        tpath = target_paths.get(tid)
        if not tpath:
            continue
        tparsed = parsed_docs[tpath]
        active_sl = target_required_slices[tid]
        for node in tparsed['nodes']:
            qm = QUESTION_HEAD_RE.search(node['title'])
            if qm and qm.group(0) not in seen_q:
                if is_task_query_focus and not _ranges_overlap(active_sl, node['start'], node['end']):
                    continue
                seen_q.add(qm.group(0))
                open_decisions.append({
                    'id': qm.group(0),
                    'owner': tid,
                    'path': tpath,
                    'title': node['title'],
                    'lines': [node['start'], node['end']],
                })
    for cpath in parent_cap_paths:
        cparsed = parsed_docs[cpath]
        cid = docs[cpath][0].get('artifact_id')
        active_c_sl = parent_required_ranges[cpath]
        for node in cparsed['nodes']:
            qm = QUESTION_HEAD_RE.search(node['title'])
            if qm and qm.group(0) not in seen_q and _ranges_overlap(active_c_sl, node['start'], node['end']):
                seen_q.add(qm.group(0))
                open_decisions.append({
                    'id': qm.group(0),
                    'owner': cid,
                    'path': cpath,
                    'title': node['title'],
                    'lines': [node['start'], node['end']],
                })

    # 7. Reference & Rule Resolution Verification Audit
    all_req_blocks = list(required_common)
    for tid in targets:
        all_req_blocks.extend(required_by_target.get(tid, []))

    req_ranges_by_path = defaultdict(list)
    for blk in all_req_blocks:
        req_ranges_by_path[blk['path']].extend(blk['slices'])

    cond_ranges_by_path = defaultdict(list)
    for c in conditional_items:
        cond_ranges_by_path[c['path']].append({'start': c['lines'][0], 'end': c['lines'][1]})

    ref_paths = {r['path'] for r in reference_items}

    resolved_req_ids = set()
    resolved_cond_ids = set()
    resolved_ref_ids = set()
    unresolved_items = list(missing_trace_deps) + list(broken_links)
    seen_unresolved_keys = {(u.get('id') or u.get('ref'), u.get('reason')) for u in unresolved_items}

    # Scan Target and governing Parent Capability Required slices to verify every referenced Rule/Question/Artifact ID has a resolved definition or locator.
    # (Skip reverse-consumer "Phạm vi áp dụng / Nơi sử dụng" lists inside DEC/ASM/CST records so unrelated sibling/module consumers are not pulled in.)
    for blk in all_req_blocks:
        if blk['kind'] in ('Decision', 'Assumption', 'Constraint'):
            continue
        is_domain_blk = (blk['kind'] == 'Domain')
        bpath = blk['path']
        bparsed = parsed_docs[bpath]
        blabel = blk.get('id') or Path(bpath).name
        # Determine parent CAP for scoped CTL/ACC lookup if blk is a Target Epic
        b_parent = target_parent_cap.get(blk.get('id', ''))
        if blk['kind'] == 'Capability':
            b_parent = bpath

        for sl in blk['slices']:
            for ln in range(max(1, sl['start']), min(len(bparsed['lines']), sl['end']) + 1):
                line = bparsed['lines'][ln - 1]
                if is_domain_blk:
                    # Domain files cross-link all modules in overview tables; only audit normative DEC/ASM/CST citations if any are unresolved
                    continue
                # Check explicit adjacent CAP + CTL/ACC
                explicit_subs = set()
                for adj_cap, sub_id in ADJACENT_CAP_SUB_RE.findall(line):
                    explicit_subs.add(sub_id)
                    adj_p = locate_path(adj_cap)
                    key_label = f'{adj_cap}:{sub_id}'
                    if adj_p and adj_p in parsed_docs and sub_id in parsed_docs[adj_p]['id_index']:
                        dnode = parsed_docs[adj_p]['id_index'][sub_id]
                        if _ranges_overlap(req_ranges_by_path.get(adj_p, []), dnode['start'], dnode['end']):
                            resolved_req_ids.add(key_label)
                        elif _ranges_overlap(cond_ranges_by_path.get(adj_p, []), dnode['start'], dnode['end']):
                            resolved_cond_ids.add(key_label)
                        else:
                            if (key_label, 'definition_not_in_context') not in seen_unresolved_keys:
                                seen_unresolved_keys.add((key_label, 'definition_not_in_context'))
                                unresolved_items.append({
                                    'id': key_label,
                                    'referenced_by': f'{blabel}:L{ln}',
                                    'reason': 'definition_not_in_context',
                                })

                # Check scoped CTL/ACC
                for sub_id in SCOPED_SUB_ID_RE.findall(line):
                    if sub_id in explicit_subs:
                        continue
                    def_path, def_node = None, None
                    if sub_id in bparsed['id_index']:
                        def_path, def_node = bpath, bparsed['id_index'][sub_id]
                    elif b_parent and b_parent in parsed_docs and sub_id in parsed_docs[b_parent]['id_index']:
                        def_path, def_node = b_parent, parsed_docs[b_parent]['id_index'][sub_id]

                    if def_path and def_node:
                        owner_lbl = docs[def_path][0].get('artifact_id') or Path(def_path).stem
                        key_label = f'{owner_lbl}:{sub_id}'
                        if _ranges_overlap(req_ranges_by_path.get(def_path, []), def_node['start'], def_node['end']):
                            resolved_req_ids.add(key_label)
                        elif _ranges_overlap(cond_ranges_by_path.get(def_path, []), def_node['start'], def_node['end']):
                            resolved_cond_ids.add(key_label)
                        else:
                            if (key_label, 'definition_not_in_context') not in seen_unresolved_keys:
                                seen_unresolved_keys.add((key_label, 'definition_not_in_context'))
                                unresolved_items.append({
                                    'id': key_label,
                                    'referenced_by': f'{blabel}:L{ln}',
                                    'reason': 'definition_not_in_context',
                                })

                # Check global IDs
                for gid in GLOBAL_ID_RE.findall(line):
                    def_path, def_node = None, None
                    if gid in bparsed['id_index']:
                        def_path, def_node = bpath, bparsed['id_index'][gid]
                    elif gid in global_id_nodes:
                        def_path, def_node = global_id_nodes[gid]
                    else:
                        owner_p = locate_path(gid)
                        if owner_p and owner_p in parsed_docs:
                            def_path = owner_p
                            def_node = parsed_docs[owner_p]['id_index'].get(gid)

                    if not def_path:
                        if (gid, 'unauthored_or_external_id') not in seen_unresolved_keys:
                            seen_unresolved_keys.add((gid, 'unauthored_or_external_id'))
                            unresolved_items.append({
                                'id': gid,
                                'referenced_by': f'{blabel}:L{ln}',
                                'reason': 'unauthored_or_external_id',
                            })
                        continue

                    if def_node:
                        s_chk, e_chk = def_node['start'], def_node['end']
                    else:
                        s_chk, e_chk = 1, parsed_docs[def_path]['max_line']

                    if _ranges_overlap(req_ranges_by_path.get(def_path, []), s_chk, e_chk):
                        resolved_req_ids.add(gid)
                    elif _ranges_overlap(cond_ranges_by_path.get(def_path, []), s_chk, e_chk) or (
                        not def_node and def_path in cond_ranges_by_path
                    ):
                        resolved_cond_ids.add(gid)
                    elif def_path in ref_paths:
                        resolved_ref_ids.add(gid)
                    else:
                        # Auto-register a safety-net Conditional locator if an existing artifact/rule in spec_root was mentioned in prose without a trace_link!
                        d_kind = docs[def_path][0].get('kind') or 'Document'
                        sec_title = def_node['title'] if def_node else parsed_docs[def_path]['h1_title']
                        if not def_node:
                            h2s = [n for n in parsed_docs[def_path]['nodes'] if n['level'] == 2]
                            s_chk, e_chk = 1, (h2s[0]['end'] if h2s else parsed_docs[def_path]['max_line'])
                        conditional_items.append({
                            'id': docs[def_path][0].get('artifact_id'),
                            'path': def_path,
                            'section': sec_title,
                            'lines': [s_chk, e_chk],
                            'when': _dynamic_when_clause(doc_display_label(def_path), d_kind, [sec_title], []),
                            'why': f'Prose reference {gid} discovered in {blabel}:L{ln}',
                        })
                        cond_ranges_by_path[def_path].append({'start': s_chk, 'end': e_chk})
                        resolved_cond_ids.add(gid)

    # 7B. Reverse Dependency, Protected Inbound Anchors & Pin Map (v2.2 for --query or --purpose impact)
    reverse_impact = None
    if query or purpose == 'impact':
        query_mod = api['support']('query')
        rev_idx = query_mod.build_reverse_index(repo, docs, parsed_docs, locate_path, validator)
        if query_ranked:
            impact_focus_paths = list(dict.fromkeys(
                [x['path'] for grp in ('domains', 'capabilities', 'records', 'epics') for x in query_ranked[grp]]
                + list(target_paths.values())
            ))
        else:
            impact_focus_paths = list(target_paths.values()) or [blk['path'] for blk in all_req_blocks]
        reverse_impact = query_mod.summarize_reverse_impact(impact_focus_paths, rev_idx)
        existing_cond_paths = {c['path'] for c in conditional_items}
        req_paths_set = {blk['path'] for blk in all_req_blocks}
        for pc in reverse_impact['pinned_consumers']:
            cpath = pc['caller_path']
            if cpath not in req_paths_set and cpath not in existing_cond_paths and cpath in parsed_docs:
                cparsed = parsed_docs[cpath]
                conditional_items.insert(0, {
                    'id': docs[cpath][0].get('artifact_id'),
                    'path': cpath,
                    'section': cparsed['h1_title'],
                    'lines': [1, min(60, cparsed['max_line'])],
                    'when': f"MUST re-verify pin: holds {pc['kind']} ({pc['binding']}) pin to {Path(pc['target_path']).name}",
                    'why': f"Reverse pin index detected incoming {pc['kind']} from {pc['caller']}",
                })
                existing_cond_paths.add(cpath)

    # 8. Materialize Required content & compute exact programmatic breakdown by kind
    req_lines_total = 0
    req_chars_total = 0
    rendered_inline_chars = 0
    breakdown_by_kind = defaultdict(lambda: {'files': 0, 'lines': 0})

    for block in all_req_blocks:
        lines = parsed_docs[block['path']]['lines']
        k_group = (
            'DEC/ASM/CST'
            if block['kind'] in ('Decision', 'Assumption', 'Constraint')
            else block['kind']
        )
        breakdown_by_kind[k_group]['files'] += 1
        for sl in block['slices']:
            line_cnt = sl['end'] - sl['start'] + 1
            req_lines_total += line_cnt
            breakdown_by_kind[k_group]['lines'] += line_cnt
            req_chars_total += _raw_slice_chars(lines, sl['start'], sl['end'])
            if inline_required:
                sl['content'] = _render_slice_text(lines, sl['start'], sl['end'], compact=compact)
                rendered_inline_chars += len(sl['content'])

    for k_group, info in breakdown_by_kind.items():
        info['line_share_pct'] = round((info['lines'] / req_lines_total) * 100.0, 1) if req_lines_total else 0.0

    cond_lines_total = sum(item['lines'][1] - item['lines'][0] + 1 for item in conditional_items)
    resolution_report = {
        'referenced_ids_total': len(resolved_req_ids | resolved_cond_ids | resolved_ref_ids) + len(unresolved_items),
        'resolved_required_count': len(resolved_req_ids),
        'resolved_conditional_count': len(resolved_cond_ids - resolved_req_ids),
        'resolved_reference_count': len(resolved_ref_ids - resolved_req_ids - resolved_cond_ids),
        'unresolved_count': len(unresolved_items),
        'cycles_detected': cycles_detected,
        'unresolved': unresolved_items,
    }

    mode_name = 'inline-required' if inline_required else 'context-map'
    if inline_required and compact:
        mode_name = 'inline-required-compact'

    return {
        'engine_version': '4.6.1',
        'workstream': ws['id'],
        'targets': targets,
        'query': query,
        'query_resolution': (
            {
                'phrases': query_ranked['phrases'][:10],
                'terms': query_ranked['terms'][:15],
                'matched_domains': [x['path'] for x in query_ranked['domains']],
                'matched_capabilities': [x['id'] or x['path'] for x in query_ranked['capabilities']],
                'matched_records': [x['id'] or x['path'] for x in query_ranked['records']],
                'matched_epics': [x['id'] or x['path'] for x in query_ranked['epics']],
            }
            if query_ranked else None
        ),
        'reverse_impact': reverse_impact,
        'missing_targets': missing_targets,
        'purpose': purpose,
        'focus': focus,
        'compact': compact,
        'budget': budget,
        'mode': mode_name,
        'summary': {
            'required_documents': len(all_req_blocks),
            'required_lines': req_lines_total,
            'required_raw_chars': req_chars_total,
            'required_rendered_chars': rendered_inline_chars if inline_required else req_chars_total,
            'required_estimated_tokens': _estimate_tokens(rendered_inline_chars if inline_required else req_chars_total),
            'token_estimation_method': 'chars_div_3.6_estimate',
            'measured_api_tokens': None,
            'breakdown_by_kind': dict(breakdown_by_kind),
            'conditional_slices': len(conditional_items),
            'conditional_lines_available': cond_lines_total,
            'open_decisions_count': len(open_decisions),
            'reference_sources_count': len(reference_items),
        },
        'resolution': resolution_report,
        'budget_report': budget_report,
        'required_common': required_common,
        'required_by_target': dict(required_by_target),
        'conditional': conditional_items,
        'open_decisions': open_decisions,
        'references': reference_items,
        'issues': issues,
    }


def format_plan_markdown(plan: dict, inline_required: bool = False, compact: bool = False) -> str:
    s = plan['summary']
    res = plan['resolution']
    b_rep = plan.get('budget_report')

    out = [
        f"# CRM Context Engine Plan ({plan['mode']})",
        '',
        '## 1. Context Summary & Resolution Verification',
        f"- **Targets:** `{', '.join(plan['targets'])}`" + (f" (MISSING: `{', '.join(plan['missing_targets'])}`)" if plan['missing_targets'] else ''),
        f"- **Purpose / Focus:** `{plan['purpose']}` / `{plan['focus'] or 'all'}`",
        f"- **Required Context Size:** `{s['required_documents']}` files · `{s['required_lines']}` lines · `~{s['required_estimated_tokens']}` est. tokens (`chars/3.6`, `{s['required_rendered_chars']}` chars; API-measured tokens: `N/A`)",
    ]
    if s.get('breakdown_by_kind'):
        parts = [
            f"{k}: `{v['files']}` files / `{v['lines']}` lines (`{v['line_share_pct']}%`)"
            for k, v in sorted(s['breakdown_by_kind'].items(), key=lambda x: -x[1]['lines'])
        ]
        out.append(f"- **Required Line Breakdown:** {' · '.join(parts)}")
    out.extend([
        f"- **Conditional Slices Available:** `{s['conditional_slices']}` slices (`{s['conditional_lines_available']}` lines — read ONLY if `when` applies)",
        f"- **Open Decisions Flagged (Level-4 Guardrail):** `{s['open_decisions_count']}`",
        f"- **Reference Verification:** `{res['resolved_required_count']}` in Required · `{res['resolved_conditional_count']}` in Conditional · `{res['unresolved_count']}` Unresolved/External" + (
            f" · Cycles safely broken: `{', '.join(res['cycles_detected'])}`" if res['cycles_detected'] else ''
        ),
    ])
    if b_rep:
        status_str = 'WITHIN BUDGET' if b_rep['within_budget'] else 'ESSENTIAL CORE EXCEEDS BUDGET (PRESERVED)'
        out.append(
            f"- **Context Budget (`--budget {b_rep['requested_budget_tokens']}`):** `{status_str}` "
            f"(`{b_rep['initial_estimated_tokens']}` -> `{b_rep['final_estimated_tokens']}` est. tokens; "
            f"`{len(b_rep['demoted_to_conditional'])}` blocks demoted to Conditional)"
        )
        if b_rep.get('essential_core_exceeded_warning'):
            out.append(f"  - **WARNING:** {b_rep['essential_core_exceeded_warning']}")
    if res['unresolved']:
        out.append('- **Unresolved / External References Detected:**')
        for u in res['unresolved']:
            ident = u.get('id') or u.get('ref')
            out.append(f"  - `{ident}` (referenced by `{u['referenced_by']}`) — reason: `{u['reason']}`")
    if plan.get('query_resolution'):
        qr = plan['query_resolution']
        out.extend([
            '',
            '## 1.5. Query Discovery & Reverse Pin / Anchor Guard (v2.2)',
            f"- **Query:** `{plan['query']}`",
            f"- **Canonical Owners Matched:** Domains: `{', '.join(Path(p).name for p in qr['matched_domains']) or 'none'}` · CAPs: `{', '.join(qr['matched_capabilities']) or 'none'}` · Records: `{', '.join(qr['matched_records']) or 'none'}`",
            f"- **Directly Impacted Epics:** `{', '.join(qr['matched_epics']) or 'none'}`",
        ])
    if plan.get('reverse_impact'):
        ri = plan['reverse_impact']
        if not plan.get('query_resolution'):
            out.extend(['', '## 1.5. Reverse Pin & Inbound Anchor Guard (v2.2)'])
        out.append(
            f"- **Incoming `sha256`/`snapshot` Pins to Required Files:** **`{ri['pinned_consumers_count']}`** "
            + ("(0 downstream hash pins broken by editing these files)" if ri['pinned_consumers_count'] == 0 else
               f"(`{', '.join(p['caller'] + '->' + Path(p['target_path']).name for p in ri['pinned_consumers'][:8])}`)")
        )
        out.append(
            f"- **Live-Inheriting Consumers (`0` edits needed unless Epic delta changes):** `{ri['live_inheriting_consumers_count']}` files "
            + (f"(`{', '.join(sorted({x['caller'] for x in ri['live_inheriting_consumers']})[:12])}`)" if ri['live_inheriting_consumers'] else '')
        )
        if ri['protected_inbound_anchors']:
            out.append('- **Protected Inbound `#anchor` Slugs (Do NOT rename headings without updating callers):**')
            for tpath, alist in sorted(ri['protected_inbound_anchors'].items()):
                anc_summary = ', '.join(f"`{a['anchor']}` (by {', '.join(a['referenced_by'][:3])})" for a in alist[:8])
                out.append(f"  - `{tpath}`: {anc_summary}")
    out.extend(['', '## 2. Required Context (Shared + Target Delta, Deduplicated & Metadata-Stripped)'])

    def render_req_list(blocks: list[dict], heading: str):
        if not blocks:
            return
        out.append(f'### {heading}')
        for b in blocks:
            label = f"`{b['id']}` ({b['path']})" if b.get('id') else f"`{b['path']}`"
            rev = f" · rev `{b['revision']}`" if b.get('revision') else ''
            ranges_str = ', '.join(f"L{sl['start']}–L{sl['end']}" for sl in b['slices'])
            if not (inline_required and compact):
                out.append(f"- {label}{rev} — **Lines:** `{ranges_str}` — *Why:* {b['why']}")
            if inline_required:
                for sl in b['slices']:
                    reasons_note = '; '.join(sl.get('reasons') or [])
                    out.append(f"\n#### [{b.get('id') or Path(b['path']).name}] `{b['path']}` (L{sl['start']}–L{sl['end']}) — {reasons_note}")
                    out.append('```markdown')
                    out.append(sl.get('content', ''))
                    out.append('```')
        out.append('')

    render_req_list(plan['required_common'], '2.1 Common Required Context (Read Once Across All Targets)')
    for tid in plan['targets']:
        render_req_list(plan['required_by_target'].get(tid, []), f'2.2 Target Delta Required Context — {tid}')

    out.append('## 3. Conditional Context (Read ONLY when your task hits the `when` condition)')
    for c in plan['conditional']:
        label = f"`{c['id']}` (`{c['path']}`)" if c.get('id') else f"`{c['path']}`"
        lrange = f"L{c['lines'][0]}–L{c['lines'][1]}"
        out.append(f"- {label} · **{lrange}** ({c['section']}) — **When:** *{c['when']}* — **Why:** {c['why']}")
    out.append('')

    out.append('## 4. Open Business Decisions Affecting Scope (Level-4 Guardrail: Do NOT Guess)')
    for q in plan['open_decisions']:
        out.append(f"- **`{q['id']}`** (Owner: `{q['owner']}`, `{q['path']}` L{q['lines'][0]}–L{q['lines'][1]}): {q['title']}")
    out.append('')

    if not compact:
        out.append('## 5. Reference Sources (Provenance only — Do NOT read unless resolving source conflict)')
        for r in plan['references']:
            lr = f" (L{r['lines'][0]}–L{r['lines'][1]})" if r.get('lines') else ''
            out.append(f"- `{r['path']}`{lr} — *{r['when']}*")
        out.append('')
    return '\n'.join(out)
