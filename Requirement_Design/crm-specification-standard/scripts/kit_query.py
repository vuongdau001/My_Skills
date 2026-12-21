"""Context Engine v2.2 Natural-Language Query Resolver & Reverse Dependency/Pin Index (`kit_query.py`).

Domain-agnostic BM25 length-normalized concept & section scorer + Parent-Capability graph
cohesion + reverse dependency, inbound `#anchor`, and incoming `sha256`/`snapshot` pin index
across `spec_root` (zero hardcoded module or artifact names).
"""
from __future__ import annotations
from collections import defaultdict
import math
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

MD_LINK_RE = re.compile(r'\[([^\]\n]+)\]\(([^)\n]+)\)')
BACKTICK_PHRASE_RE = re.compile(r'`([^`\n]{2,50})`')
TITLE_PHRASE_RE = re.compile(r'\b(?:[A-Z][a-zA-Z0-9_-]+(?:\s+[A-Z][a-zA-Z0-9_-]+)+|[A-Z]{2,}(?:-[A-Z0-9]+)*)\b')

# Topic-indexing stopwords exclude pure function words ONLY; negation and modality tokens are preserved in `query_semantics`!
STOPWORDS = {
    'cho', 'của', 'và', 'khi', 'các', 'trên', 'thành', 'một', 'như', 'với', 'trong', 'được',
    'hay', 'hoặc', 'theo', 'này', 'đến', 'từ', 'để', 'về', 'có', 'là', 'thì', 'nếu',
    'sau', 'trước', 'bằng', 'cùng', 'giống', 'mọi', 'phần', 'việc', 'bản', 'hồ', 'sơ', 'quy', 'tắc',
    'những', 'nào', 'bị', 'ảnh', 'hưởng', 'chuẩn', 'hóa', 'mô', 'hình', 'danh', 'sách',
    'kiểm', 'soát', 'chuyển', 'sang',
    'the', 'and', 'for', 'with', 'when', 'from', 'into', 'all', 'that', 'this', 'are',
}

NEGATION_TOKENS_RE = re.compile(r'\b(?:không|cấm|tuyệt\s+đối\s+không|bỏ|loại\s+bỏ|miễn|ngoại\s+trừ|not|never|without|prohibit)\b', re.I)
MODALITY_TOKENS_RE = re.compile(r'\b(?:bắt\s+buộc|phải|chỉ|tùy\s+chọn|cho\s+phép|tối\s+đa|tối\s+thiểu|must|only|optional|allow|max|min)\b', re.I)


def extract_query_semantics(query: str) -> dict:
    """Preserve verbatim query text, negation operators, and modality conditions separately from BM25 topic terms."""
    negations = [m.group(0).casefold() for m in NEGATION_TOKENS_RE.finditer(query or '')]
    modalities = [m.group(0).casefold() for m in MODALITY_TOKENS_RE.finditer(query or '')]
    return {
        'verbatim_query': (query or '').strip(),
        'has_negation': bool(negations),
        'negation_operators': list(dict.fromkeys(negations)),
        'modality_operators': list(dict.fromkeys(modalities)),
        'note': 'BM25 topic terms locate candidate documents only; AI/Engine must evaluate verbatim_query polarity.',
    }


def extract_query_features(query: str) -> tuple[list[str], list[str], set[str]]:
    """Extract high-signal domain phrases, content unigrams, and analogy-only nouns ('giống X' / 'như X')."""
    # Detect analogy references ("giống Customer", "tương tự Contact") so analogy nouns don't hijack primary subject!
    analogy_nouns = {
        m.group(1).casefold()
        for m in re.finditer(r'\b(?:giống|như|tương\s+tự)\s+`?([A-Za-z][A-Za-z0-9_-]+)`?', query, flags=re.I)
    }

    phrases: list[str] = []
    for m in BACKTICK_PHRASE_RE.finditer(query):
        p = re.sub(r'\s+', ' ', m.group(1).strip()).casefold()
        if len(p) >= 3 and p not in STOPWORDS and p not in phrases and p not in analogy_nouns:
            phrases.append(p)
    for m in TITLE_PHRASE_RE.finditer(query):
        p = re.sub(r'\s+', ' ', m.group(0).strip()).casefold()
        if len(p) >= 2 and p not in STOPWORDS and p not in phrases and p not in analogy_nouns:
            phrases.append(p)

    words = [
        w for w in re.findall(r'[0-9a-zA-ZÀ-ỹ_-]+', query.casefold())
        if len(w) >= 2 and w not in STOPWORDS and not w.isdigit()
    ]
    unique_words = [w for w in dict.fromkeys(words) if w not in analogy_nouns]
    return phrases, unique_words, analogy_nouns


def build_reverse_index(repo: Path, docs: dict, parsed_docs: dict, locate_path, validator) -> dict:
    """Build reverse trace_links, reverse sha256/snapshot pins, and inbound #anchor map across spec_root."""
    inbound_anchors = defaultdict(list)
    inbound_pins = defaultdict(list)
    inbound_live = defaultdict(list)

    for src_path, (meta, _) in docs.items():
        parsed = parsed_docs.get(src_path)
        if not parsed:
            continue
        caller_id = meta.get('artifact_id') or Path(src_path).stem

        for tl in (meta.get('trace_links') or []):
            if not isinstance(tl, dict):
                continue
            tid = tl.get('id')
            raw_p = tl.get('path') or ''
            tpath = None
            frag = ''
            if raw_p:
                ps = urlsplit(raw_p.strip())
                frag = validator.normalize_fragment(ps.fragment) if ps.fragment else ''
                if ps.path:
                    dest = ((repo / src_path).parent / unquote(ps.path)).resolve()
                    if dest.is_file() and dest.is_relative_to(repo):
                        tpath = dest.relative_to(repo).as_posix()
            if not tpath and isinstance(tid, str):
                tpath = locate_path(tid)
            if not tpath or tpath == src_path:
                continue

            binding = tl.get('binding') or 'live'
            rel = tl.get('relation') or 'depends-on'
            if frag:
                inbound_anchors[tpath].append({
                    'anchor': frag,
                    'caller': caller_id,
                    'caller_path': src_path,
                    'line': 0,
                })
            if binding == 'snapshot' or tl.get('sha256'):
                inbound_pins[tpath].append({
                    'caller': caller_id,
                    'caller_path': src_path,
                    'kind': 'trace_link',
                    'relation': rel,
                    'binding': binding,
                    'revision': tl.get('revision'),
                    'sha256': tl.get('sha256'),
                })
            else:
                inbound_live[tpath].append({
                    'caller': caller_id,
                    'caller_path': src_path,
                    'relation': rel,
                })

        for ev in (meta.get('evidence') or []):
            if not isinstance(ev, dict) or not isinstance(ev.get('path'), str):
                continue
            ps = urlsplit(ev['path'].strip())
            if not ps.path:
                continue
            dest = ((repo / src_path).parent / unquote(ps.path)).resolve()
            if dest.is_file() and dest.is_relative_to(repo):
                epath = dest.relative_to(repo).as_posix()
                inbound_pins[epath].append({
                    'caller': caller_id,
                    'caller_path': src_path,
                    'kind': 'evidence',
                    'relation': 'evidence',
                    'binding': 'pinned',
                    'revision': ev.get('revision'),
                    'sha256': ev.get('sha256'),
                })

        seen_md_edges = set()
        for ln, raw_ln in enumerate(parsed['lines'], 1):
            for _, href in MD_LINK_RE.findall(raw_ln):
                ps = urlsplit(href.strip('<>'))
                if ps.scheme or ps.netloc or not ps.path:
                    continue
                dest = ((repo / src_path).parent / unquote(ps.path)).resolve()
                if not dest.is_file() or not dest.is_relative_to(repo):
                    continue
                dpath = dest.relative_to(repo).as_posix()
                if dpath == src_path:
                    continue
                frag = validator.normalize_fragment(ps.fragment) if ps.fragment else ''
                if frag:
                    inbound_anchors[dpath].append({
                        'anchor': frag,
                        'caller': caller_id,
                        'caller_path': src_path,
                        'line': ln,
                    })
                if (src_path, dpath) not in seen_md_edges:
                    seen_md_edges.add((src_path, dpath))
                    if not any(x['caller_path'] == src_path for x in inbound_live[dpath]):
                        inbound_live[dpath].append({
                            'caller': caller_id,
                            'caller_path': src_path,
                            'relation': 'markdown-link',
                        })

    return {
        'inbound_anchors': inbound_anchors,
        'inbound_pins': inbound_pins,
        'inbound_live': inbound_live,
    }


def summarize_reverse_impact(selected_paths: list[str], reverse_index: dict) -> dict:
    """Summarize protected inbound #anchors, incoming sha256/snapshot pins, and live consumers for selected paths."""
    selected_set = set(selected_paths)
    protected_anchors = {}
    pinned_consumers = []
    live_consumers = []
    seen_pins = set()
    seen_live = set()

    for sp in sorted(selected_set):
        ancs = reverse_index['inbound_anchors'].get(sp, [])
        if ancs:
            by_slug = defaultdict(set)
            for a in ancs:
                by_slug[a['anchor']].add(a['caller'])
            protected_anchors[sp] = [
                {'anchor': '#' + slug, 'referenced_by': sorted(callers)}
                for slug, callers in sorted(by_slug.items())
            ]
        for pin in reverse_index['inbound_pins'].get(sp, []):
            k = (pin['caller_path'], sp, pin['kind'])
            if k not in seen_pins:
                seen_pins.add(k)
                pinned_consumers.append({**pin, 'target_path': sp})
        for lv in reverse_index['inbound_live'].get(sp, []):
            if lv['caller_path'] in selected_set:
                continue
            k = (lv['caller_path'], sp)
            if k not in seen_live:
                seen_live.add(k)
                live_consumers.append({**lv, 'target_path': sp})

    return {
        'protected_inbound_anchors': protected_anchors,
        'pinned_consumers': pinned_consumers,
        'pinned_consumers_count': len(pinned_consumers),
        'live_inheriting_consumers': live_consumers,
        'live_inheriting_consumers_count': len(live_consumers),
    }


def rank_documents_for_query(
    query: str,
    docs: dict,
    parsed_docs: dict,
    domain_prefix: str,
    layout_paths: dict | None = None,
    is_proto_fn=None,
) -> dict:
    """BM25 length-normalized ranking + Parent-Capability Graph Cohesion for natural-language queries."""
    phrases, terms, analogy_nouns = extract_query_features(query)
    semantics = extract_query_semantics(query)
    valid_docs = {
        dp: pr for dp, pr in parsed_docs.items()
        if not (is_proto_fn(dp, layout_paths) if (is_proto_fn and layout_paths) else dp.rstrip('/').endswith('/prototypes') or '/prototypes/' in dp or '/06-prototypes/' in dp or '/09-prototypes/' in dp)
    }
    total_docs = max(1, len(valid_docs))

    df_term = defaultdict(int)
    df_phrase = defaultdict(int)
    doc_low_cache = {}
    doc_word_len = {}
    for dpath, parsed in valid_docs.items():
        low = '\n'.join(parsed['lines']).casefold()
        doc_low_cache[dpath] = low
        doc_word_len[dpath] = max(40, len(low.split()))
        for t in terms:
            if re.search(r'\b' + re.escape(t) + r'\b', low):
                df_term[t] += 1
        for p in phrases:
            if p in low:
                df_phrase[p] += 1

    avg_dl = sum(doc_word_len.values()) / max(1, len(doc_word_len))
    idf_term = {t: math.log(1.0 + (total_docs - df_term[t] + 0.5) / (df_term[t] + 0.5)) for t in terms}
    idf_phrase = {p: 2.0 * math.log(1.0 + (total_docs - df_phrase[p] + 0.5) / (df_phrase[p] + 0.5)) for p in phrases}

    def bm25_score(txt_low: str, title_low: str, dl: int, k1: float = 1.5, b: float = 0.72) -> float:
        norm = k1 * (1.0 - b + b * (dl / max(1.0, avg_dl)))
        sc = 0.0
        for p, idf in idf_phrase.items():
            tf = txt_low.count(p)
            if p in title_low:
                tf += 3
            if tf > 0:
                sc += idf * ((tf * (k1 + 1.0)) / (tf + norm))
        for t, idf in idf_term.items():
            tf = len(re.findall(r'\b' + re.escape(t) + r'\b', txt_low))
            if re.search(r'\b' + re.escape(t) + r'\b', title_low):
                tf += 3
            if tf > 0:
                sc += idf * ((tf * (k1 + 1.0)) / (tf + norm))
        return sc

    ranked_domains = []
    ranked_caps = []
    ranked_records = []
    raw_epics = []

    for dpath, low in doc_low_cache.items():
        meta, _ = docs[dpath]
        parsed = parsed_docs[dpath]
        kind = meta.get('kind') or ('Domain' if dpath.startswith(domain_prefix) else 'Document')
        h1_low = (parsed.get('h1_title') or Path(dpath).stem).casefold() + ' ' + Path(dpath).stem.replace('-', ' ').casefold()
        doc_sc = bm25_score(low, h1_low, doc_word_len[dpath])
        if doc_sc <= 0.6:
            continue

        sec_scores = []
        for n in parsed['nodes']:
            if n['level'] not in (2, 3):
                continue
            s_low = '\n'.join(parsed['lines'][n['start'] - 1:n['end']]).casefold()
            s_dl = max(20, len(s_low.split()))
            n_sc = bm25_score(s_low, n['title'].casefold(), s_dl, k1=1.3, b=0.4)
            if n_sc > 0.8:
                sec_scores.append((n_sc, n))
        sec_scores.sort(key=lambda x: (-x[0], x[1]['start']))

        parents = {
            tl['id'] for tl in (meta.get('trace_links') or [])
            if isinstance(tl, dict) and tl.get('relation') == 'parent' and isinstance(tl.get('id'), str)
        }
        has_h1_entity_hit = any(
            (p in h1_low and len(p) >= 4)
            or (len(t) >= 5 and re.search(r'\b' + re.escape(t) + r'\b', h1_low))
            for p in phrases for t in terms
        ) or any(
            len(t) >= 5 and re.search(r'\b' + re.escape(t) + r'\b', h1_low)
            for t in terms
        )
        if has_h1_entity_hit:
            doc_sc *= 1.35

        item = {
            'path': dpath,
            'id': meta.get('artifact_id'),
            'kind': kind,
            'score': round(doc_sc, 3),
            'has_h1_hit': has_h1_entity_hit,
            'parents': parents,
            'top_sections': [x[1] for x in sec_scores[:4]],
        }
        if dpath.startswith(domain_prefix):
            ranked_domains.append(item)
        elif kind == 'Capability':
            ranked_caps.append(item)
        elif kind in ('Decision', 'Constraint', 'Assumption'):
            ranked_records.append(item)
        elif kind == 'Epic':
            raw_epics.append(item)

    ranked_domains.sort(key=lambda x: -x['score'])
    ranked_caps.sort(key=lambda x: -x['score'])
    ranked_records.sort(key=lambda x: -x['score'])

    def filter_top(items: list[dict], max_k: int, min_ratio: float = 0.48) -> list[dict]:
        if not items:
            return []
        top_s = items[0]['score']
        return [x for x in items[:max_k] if x['score'] >= top_s * min_ratio]

    selected_caps = filter_top(ranked_caps, max_k=2, min_ratio=0.72 if (ranked_caps and ranked_caps[0].get('has_h1_hit')) else 0.60)
    selected_cap_ids = {c['id'] for c in selected_caps if c.get('id')}

    # Apply Parent-Capability Graph Cohesion: boost Epics belonging to the matched Capability(ies)
    primary_cap_id = selected_caps[0]['id'] if selected_caps and selected_caps[0].get('id') else None
    for ep in raw_epics:
        if primary_cap_id and primary_cap_id in ep['parents']:
            ep['score'] = round(ep['score'] * 1.75, 3)
        elif ep['parents'] & selected_cap_ids:
            ep['score'] = round(ep['score'] * 1.35, 3)
    raw_epics.sort(key=lambda x: -x['score'])
    if selected_cap_ids:
        aligned_epics = [e for e in raw_epics if (e['parents'] & selected_cap_ids) or e.get('has_h1_hit')]
        candidate_epics = aligned_epics if aligned_epics else raw_epics
    else:
        candidate_epics = raw_epics

    return {
        'query_semantics': semantics,
        'phrases': phrases,
        'terms': terms,
        'analogy_excluded': sorted(analogy_nouns),
        'domains': filter_top(ranked_domains, max_k=4, min_ratio=0.45),
        'capabilities': selected_caps,
        'records': filter_top(ranked_records, max_k=4, min_ratio=0.58),
        'epics': filter_top(candidate_epics, max_k=4, min_ratio=0.46),
    }
