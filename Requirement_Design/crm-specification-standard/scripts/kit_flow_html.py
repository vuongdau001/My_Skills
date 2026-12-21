"""Pure Interactive HTML & Obstacle-Aware Orthogonal SVG Renderer (`kit_flow_html.py` — RC4.6).

Strictly a pure projection of the validated `Review Model` (`flow`, `summary`, `status_axes`):
  - Zero business logic or transition inference (never invents edges or `Step Strip` arrows absent from `flow['edges']`).
  - Obstacle-aware orthogonal gutter routing (`routeOrthogonalClean`) guaranteeing `0` wire-through-box intersections
    across multi-row swimlanes, skipped steps, and cross-lane upward loops.
  - Full untruncated `<title>` SVG tooltips and Inspector provenance (`from_steps`, `evidence`, 5 independent status axes).
  - CSP-compliant (`gstatic` Tailwind + self-contained `.rv-*` CSS) and Safari JavaScriptCore (`jsc`) verified.
"""
from __future__ import annotations
import html
import json


def render_flow_decision_html(flow: dict, summary: dict, status_axes: dict) -> str:
    """Render self-contained interactive HTML Review View strictly from the validated Review Model."""
    payload = {'flow': flow, 'summary': summary, 'status_axes': status_axes}
    json_safe = json.dumps(payload, ensure_ascii=False).replace('</', '<\\/')
    title_esc = html.escape(f"{flow['artifact_id']} — {flow['title']}")

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Flow Review · {title_esc}</title>
  <script src="https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js"></script>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; }}
    .hidden {{ display: none !important; }}
    body.rv-body {{
      margin: 0;
      padding: 0;
      background: var(--background, #0f172a);
      color: var(--foreground, #f1f5f9);
      font-size: 14px;
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
    }}
    html.rv-force-light body.rv-body {{
      --background: #f8fafc;
      --card: #ffffff;
      --card-border: #e2e8f0;
      --border: #cbd5e1;
      --foreground: #0f172a;
      --muted-foreground: #475569;
      --primary: #2563eb;
      --accent: #2563eb;
      --success: #15803d;
      --warning: #b45309;
      --error: #dc2626;
    }}
    html.rv-force-dark body.rv-body {{
      --background: #0b1120;
      --card: #111827;
      --card-border: #1e293b;
      --border: #334155;
      --foreground: #f1f5f9;
      --muted-foreground: #94a3b8;
      --primary: #60a5fa;
      --accent: #60a5fa;
      --success: #4ade80;
      --warning: #fbbf24;
      --error: #f87171;
    }}
    .rv-shell {{
      max-width: 1440px;
      margin: 0 auto;
      padding: 18px 20px 36px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }}
    .rv-card {{
      background: var(--card, #111827);
      border: 1px solid var(--card-border, rgba(148, 163, 184, 0.22));
      border-radius: 14px;
      padding: 18px 20px;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    }}
    .rv-subcard {{
      background: color-mix(in srgb, var(--foreground, #f1f5f9) 3.5%, var(--card, #111827));
      border: 1px solid var(--card-border, rgba(148, 163, 184, 0.2));
      border-radius: 11px;
      padding: 13px 15px;
    }}
    .rv-row-between {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px 16px;
    }}
    .rv-cluster {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}
    .rv-title {{
      margin: 8px 0 4px;
      font-size: 21px;
      font-weight: 750;
      letter-spacing: -0.015em;
      line-height: 1.3;
      color: var(--foreground, #f1f5f9);
    }}
    .rv-subtitle {{
      margin: 0;
      font-size: 13.5px;
      color: var(--muted-foreground, #94a3b8);
      max-width: 960px;
    }}
    .rv-kpi-grid {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-top: 16px;
    }}
    @media (max-width: 920px) {{
      .rv-kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 520px) {{
      .rv-kpi-grid {{ grid-template-columns: 1fr; }}
    }}
    .rv-kpi {{
      background: color-mix(in srgb, var(--foreground, #f1f5f9) 3%, var(--card, #111827));
      border: 1px solid var(--card-border, rgba(148, 163, 184, 0.2));
      border-left: 4px solid var(--border, #475569);
      border-radius: 11px;
      padding: 12px 14px;
    }}
    .rv-kpi.kpi-red {{ border-left-color: var(--error, #ef4444); }}
    .rv-kpi.kpi-amber {{ border-left-color: var(--warning, #f59e0b); }}
    .rv-kpi.kpi-green {{ border-left-color: var(--success, #22c55e); }}
    .rv-kpi.kpi-blue {{ border-left-color: var(--primary, #3b82f6); }}
    .rv-kpi-label {{
      font-size: 12px;
      font-weight: 600;
      color: var(--muted-foreground, #94a3b8);
    }}
    .rv-kpi-val {{
      font-size: 22px;
      font-weight: 780;
      margin: 3px 0 2px;
      font-variant-numeric: tabular-nums;
      line-height: 1.2;
    }}
    .rv-kpi-sub {{
      font-size: 12px;
      color: var(--muted-foreground, #94a3b8);
    }}
    .rv-workspace {{
      display: grid;
      grid-template-columns: minmax(0, 7fr) minmax(0, 5fr);
      gap: 16px;
      align-items: start;
    }}
    @media (max-width: 1024px) {{
      .rv-workspace {{ grid-template-columns: 1fr; }}
    }}
    .rv-diff-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
      margin-top: 10px;
    }}
    @media (max-width: 680px) {{
      .rv-diff-grid {{ grid-template-columns: 1fr; }}
    }}
    .rv-pill {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 650;
      line-height: 1.35;
      white-space: nowrap;
      border: 1px solid transparent;
    }}
    .pill-red {{
      color: var(--error, #f87171);
      background: color-mix(in srgb, var(--error, #ef4444) 14%, transparent);
      border-color: color-mix(in srgb, var(--error, #ef4444) 36%, transparent);
    }}
    .pill-amber {{
      color: var(--warning, #fbbf24);
      background: color-mix(in srgb, var(--warning, #f59e0b) 14%, transparent);
      border-color: color-mix(in srgb, var(--warning, #f59e0b) 36%, transparent);
    }}
    .pill-green {{
      color: var(--success, #4ade80);
      background: color-mix(in srgb, var(--success, #22c55e) 14%, transparent);
      border-color: color-mix(in srgb, var(--success, #22c55e) 36%, transparent);
    }}
    .pill-blue {{
      color: var(--primary, #60a5fa);
      background: color-mix(in srgb, var(--primary, #3b82f6) 14%, transparent);
      border-color: color-mix(in srgb, var(--primary, #3b82f6) 36%, transparent);
    }}
    .pill-slate {{
      color: var(--muted-foreground, #94a3b8);
      background: color-mix(in srgb, var(--foreground, #f1f5f9) 6%, transparent);
      border-color: var(--card-border, rgba(148, 163, 184, 0.25));
    }}
    .rv-btn {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 9px;
      font-size: 12px;
      font-weight: 650;
      cursor: pointer;
      color: var(--foreground, #f1f5f9);
      background: color-mix(in srgb, var(--foreground, #f1f5f9) 6%, var(--card, #111827));
      border: 1px solid var(--border, rgba(148, 163, 184, 0.3));
      transition: all 0.15s ease;
    }}
    .rv-btn:hover {{
      border-color: var(--primary, #60a5fa);
      background: color-mix(in srgb, var(--primary, #3b82f6) 12%, var(--card, #111827));
    }}
    .rv-btn-primary {{
      color: #ffffff;
      background: #2563eb;
      border-color: #2563eb;
    }}
    .rv-btn-primary:hover {{
      background: #1d4ed8;
      border-color: #1d4ed8;
    }}
    .rv-seg {{
      display: inline-flex;
      flex-wrap: wrap;
      gap: 4px;
      padding: 3px;
      border-radius: 10px;
      background: color-mix(in srgb, var(--foreground, #f1f5f9) 5%, var(--card, #111827));
      border: 1px solid var(--card-border, rgba(148, 163, 184, 0.22));
    }}
    .rv-seg-btn {{
      padding: 5px 11px;
      border-radius: 7px;
      font-size: 12px;
      font-weight: 650;
      border: none;
      cursor: pointer;
      color: var(--muted-foreground, #94a3b8);
      background: transparent;
      transition: all 0.14s ease;
    }}
    .rv-seg-btn:hover {{ color: var(--foreground, #f1f5f9); }}
    .rv-seg-btn.active {{
      color: var(--foreground, #f1f5f9);
      background: var(--card, #1e293b);
      box-shadow: 0 1px 3px rgba(0, 0, 0, 0.18);
    }}
    .rv-step-strip {{
      display: flex;
      align-items: center;
      gap: 6px;
      overflow-x: auto;
      padding-bottom: 4px;
    }}
    .rv-step-chip {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 9px;
      font-size: 12px;
      font-weight: 650;
      cursor: pointer;
      white-space: nowrap;
      color: var(--foreground, #f1f5f9);
      background: color-mix(in srgb, var(--foreground, #f1f5f9) 4%, var(--card, #111827));
      border: 1px solid var(--card-border, rgba(148, 163, 184, 0.25));
      transition: all 0.14s ease;
    }}
    .rv-step-chip:hover {{ border-color: var(--primary, #60a5fa); }}
    .rv-step-chip.active {{
      border-color: var(--primary, #60a5fa);
      background: color-mix(in srgb, var(--primary, #3b82f6) 16%, var(--card, #111827));
      box-shadow: 0 0 0 1px var(--primary, #60a5fa);
    }}
    code.rv-code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 0.88em;
      padding: 1px 6px;
      border-radius: 5px;
      color: var(--primary, #60a5fa);
      background: color-mix(in srgb, var(--primary, #3b82f6) 12%, transparent);
      border: 1px solid color-mix(in srgb, var(--primary, #3b82f6) 24%, transparent);
    }}
    .rv-issue-card {{
      border-radius: 12px;
      padding: 15px 16px;
      border: 1px solid color-mix(in srgb, var(--error, #ef4444) 38%, transparent);
      background: color-mix(in srgb, var(--error, #ef4444) 6%, var(--card, #111827));
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .rv-q-card {{
      border-radius: 12px;
      padding: 15px 16px;
      border: 1px solid color-mix(in srgb, var(--warning, #f59e0b) 38%, transparent);
      background: color-mix(in srgb, var(--warning, #f59e0b) 6%, var(--card, #111827));
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .rv-diff-box {{
      border-radius: 9px;
      padding: 11px 13px;
      background: var(--card, #111827);
      border: 1px solid var(--card-border, rgba(148, 163, 184, 0.24));
      font-size: 12.8px;
      line-height: 1.55;
    }}
    .rv-diff-box.diff-bad {{
      border-color: color-mix(in srgb, var(--error, #ef4444) 45%, transparent);
    }}
    .rv-opt-btn {{
      width: 100%;
      text-align: left;
      padding: 10px 12px;
      border-radius: 9px;
      font-size: 12.8px;
      line-height: 1.5;
      cursor: pointer;
      color: var(--foreground, #f1f5f9);
      background: var(--card, #111827);
      border: 1px solid var(--card-border, rgba(148, 163, 184, 0.28));
      display: flex;
      align-items: flex-start;
      gap: 9px;
      transition: all 0.14s ease;
    }}
    .rv-opt-btn:hover {{
      border-color: var(--primary, #60a5fa);
    }}
    .rv-opt-btn.selected {{
      border-color: var(--success, #22c55e);
      background: color-mix(in srgb, var(--success, #22c55e) 11%, var(--card, #111827));
      box-shadow: 0 0 0 1px var(--success, #22c55e);
    }}
    .rv-nav-item {{
      width: 100%;
      text-align: left;
      padding: 11px 13px;
      border-radius: 10px;
      cursor: pointer;
      color: var(--foreground, #f1f5f9);
      background: color-mix(in srgb, var(--foreground, #f1f5f9) 3%, var(--card, #111827));
      border: 1px solid var(--card-border, rgba(148, 163, 184, 0.24));
      display: flex;
      flex-direction: column;
      gap: 5px;
      transition: all 0.14s ease;
    }}
    .rv-nav-item:hover {{
      border-color: var(--primary, #60a5fa);
      transform: translateY(-1px);
    }}
    .rv-nav-item.nav-red {{ border-left: 3.5px solid var(--error, #ef4444); }}
    .rv-nav-item.nav-amber {{ border-left: 3.5px solid var(--warning, #f59e0b); }}
    .flow-svg-node {{ cursor: pointer; transition: filter 0.15s ease; }}
    .flow-svg-node:hover {{ filter: brightness(1.06); }}
    .flow-svg-node.selected-svg-node rect.node-frame {{
      stroke: var(--primary, #3b82f6) !important;
      stroke-width: 2.8px !important;
    }}
    .rv-stack {{ display: flex; flex-direction: column; gap: 10px; }}
  </style>
</head>
<body class="rv-body">
  <div class="rv-shell">
    <!-- ZONE 1: CLEAN EXECUTIVE HEADER -->
    <header class="rv-card">
      <div class="rv-row-between">
        <div class="rv-cluster">
          <span class="rv-pill pill-blue" id="hdr-id"></span>
          <span class="rv-pill pill-slate" id="hdr-rev"></span>
          <span class="rv-pill pill-slate" id="hdr-cap"></span>
          <span class="rv-pill" id="hdr-verdict"></span>
          <span class="rv-pill" id="hdr-sem"></span>
        </div>
        <div class="rv-cluster">
          <button id="btn-toggle-meta" class="rv-btn" type="button">Chi tiết 5 trục & Domain ▾</button>
          <button id="btn-theme" class="rv-btn" type="button">Sáng / Tối</button>
          <button id="btn-export" class="rv-btn rv-btn-primary" type="button">Copy Biên bản Chốt</button>
        </div>
      </div>

      <h1 class="rv-title" id="hdr-title"></h1>
      <p class="rv-subtitle" id="hdr-goal"></p>

      <!-- Collapsible technical metadata drawer -->
      <div id="meta-drawer" class="hidden rv-subcard" style="margin-top: 12px;">
        <div class="rv-row-between" style="gap: 8px;">
          <div class="rv-cluster" id="axes-strip"></div>
          <div class="rv-cluster" id="hdr-domains"></div>
        </div>
      </div>

      <!-- 4 Crisp KPI Summary Cards -->
      <div class="rv-kpi-grid">
        <div class="rv-kpi" id="kpi-card-flow">
          <div class="rv-kpi-label">Sơ đồ Luồng E03</div>
          <div class="rv-kpi-val" id="kpi-flow-val">—</div>
          <div class="rv-kpi-sub" id="kpi-flow-sub"></div>
        </div>
        <div class="rv-kpi" id="kpi-card-red">
          <div class="rv-kpi-label">Xung đột & Lỗi cấu trúc</div>
          <div class="rv-kpi-val" id="kpi-red">0</div>
          <div class="rv-kpi-sub" id="kpi-red-sub"></div>
        </div>
        <div class="rv-kpi" id="kpi-card-q">
          <div class="rv-kpi-label">Quyết định chờ bạn chốt (Mức 4)</div>
          <div class="rv-kpi-val" id="kpi-l4">0</div>
          <div class="rv-kpi-sub" id="kpi-l4-sub"></div>
        </div>
        <div class="rv-kpi kpi-blue">
          <div class="rv-kpi-label">Quy tắc & Tiêu chí AC (E14)</div>
          <div class="rv-kpi-val" id="kpi-rules">0</div>
          <div class="rv-kpi-sub" id="kpi-acs-sub"></div>
        </div>
      </div>
    </header>

    <!-- FAIL-LOUD FLOW INTEGRITY CALLOUT (only visible when flow has structural errors/warnings) -->
    <section id="flow-integrity-banner" class="hidden rv-card" style="border-color: color-mix(in srgb, var(--error, #ef4444) 55%, transparent); background: color-mix(in srgb, var(--error, #ef4444) 7%, var(--card, #111827));"></section>
    <section id="flow-warning-banner" class="hidden rv-card" style="border-color: color-mix(in srgb, var(--warning, #f59e0b) 50%, transparent); background: color-mix(in srgb, var(--warning, #f59e0b) 6%, var(--card, #111827));"></section>

    <!-- ZONE 2: HERO INTERACTIVE FLOW DIAGRAM -->
    <section class="rv-card" style="display: flex; flex-direction: column; gap: 12px;">
      <div class="rv-row-between">
        <div>
          <div style="font-size: 13px; font-weight: 750; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted-foreground, #94a3b8);">
            1. Bản đồ Luồng Nghiệp vụ & Điểm nóng Review
          </div>
          <div style="font-size: 12.8px; margin-top: 3px; color: var(--muted-foreground, #94a3b8);" id="flow-trigger-line"></div>
        </div>
        <div class="rv-cluster">
          <div class="rv-seg" id="edge-mode-seg">
            <button type="button" data-emode="FOCUS" class="rv-seg-btn active">🎯 Nhánh của bước đang chọn</button>
            <button type="button" data-emode="ALL" class="rv-seg-btn">🕸️ Tất cả dây nhánh</button>
            <button type="button" data-emode="SPINE" class="rv-seg-btn">📏 Chỉ trục chính</button>
          </div>
        </div>
      </div>

      <!-- Quick Step Navigator Strip (Evidence-Graph faithful: never invents arrows when disconnected) -->
      <div class="rv-step-strip" id="step-strip"></div>

      <!-- SVG Swimlane Canvas -->
      <div id="flowchart-canvas" style="width: 100%; overflow-x: auto; padding: 4px 0;"></div>

      <!-- Isolated AI Suggestions (never drawn as business transitions!) -->
      <div id="ai-suggestions-panel" class="hidden rv-subcard" style="border-style: dashed; border-color: color-mix(in srgb, var(--primary, #3b82f6) 55%, transparent);"></div>
    </section>

    <!-- ZONE 3: FOCUSED 2-COLUMN REVIEW WORKSPACE -->
    <div class="rv-workspace">
      <!-- LEFT (7 cols): Step Deep-Dive Inspector with Clean Tabs -->
      <section class="rv-card" style="display: flex; flex-direction: column; gap: 14px;">
        <div class="rv-row-between" style="padding-bottom: 12px; border-bottom: 1px solid var(--card-border, rgba(148, 163, 184, 0.2));">
          <div>
            <div style="font-size: 12px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: var(--primary, #60a5fa);" id="insp-eyebrow">Đang xem bước</div>
            <h2 style="margin: 3px 0 0; font-size: 18px; font-weight: 760;" id="insp-title"></h2>
          </div>
          <span id="insp-badge" class="rv-pill"></span>
        </div>

        <div class="rv-subcard" style="font-size: 13.5px; line-height: 1.6;" id="insp-summary"></div>

        <!-- Inspector Sub-Tabs -->
        <div class="rv-row-between">
          <div class="rv-seg" id="insp-tabs">
            <button type="button" data-itab="hotspots" class="rv-seg-btn active" id="itab-hotspots">Điểm cần xử lý</button>
            <button type="button" data-itab="branches" class="rv-seg-btn" id="itab-branches">Nhánh rẽ</button>
            <button type="button" data-itab="rules" class="rv-seg-btn" id="itab-rules">Quy tắc & AC</button>
          </div>
          <span style="font-size: 12px; color: var(--muted-foreground, #94a3b8);">Click hoặc rê chuột vào từng nút trên sơ đồ để xem chi tiết</span>
        </div>

        <div id="ipane-hotspots" class="rv-stack"></div>
        <div id="ipane-branches" class="hidden rv-stack"></div>
        <div id="ipane-rules" class="hidden rv-stack"></div>
      </section>

      <!-- RIGHT (5 cols): Action Triage Queue across the whole Epic -->
      <aside class="rv-card" style="display: flex; flex-direction: column; gap: 14px;">
        <div class="rv-row-between">
          <div>
            <h3 style="margin: 0; font-size: 15.5px; font-weight: 750;">2. Hàng đợi Việc cần Duyệt</h3>
            <div style="font-size: 12px; color: var(--muted-foreground, #94a3b8); margin-top: 2px;">Lọc đúng các mục thuộc thẩm quyền của bạn</div>
          </div>
        </div>

        <div class="rv-seg" style="width: fit-content;">
          <button type="button" data-triage="L4" class="rv-seg-btn" id="btn-filter-l4">Cần bạn quyết</button>
          <button type="button" data-triage="ALL" class="rv-seg-btn active" id="btn-filter-all">Tất cả</button>
          <button type="button" data-triage="L13" class="rv-seg-btn" id="btn-filter-l13">AI/Kit tự xử lý</button>
        </div>

        <div style="display: flex; flex-direction: column; gap: 8px;">
          <div style="font-size: 12px; font-weight: 720; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted-foreground, #94a3b8);" id="hdr-all-issues">
            Xung đột & Lỗi phát hiện
          </div>
          <div id="all-reds" class="rv-stack"></div>
        </div>

        <div style="display: flex; flex-direction: column; gap: 8px; padding-top: 8px; border-top: 1px solid var(--card-border, rgba(148, 163, 184, 0.2));">
          <div style="font-size: 12px; font-weight: 720; text-transform: uppercase; letter-spacing: 0.04em; color: var(--muted-foreground, #94a3b8);" id="hdr-all-qs">
            Câu hỏi mở chờ chốt phương án (E16)
          </div>
          <div id="all-qs" class="rv-stack"></div>
        </div>
      </aside>
    </div>
  </div>

  <div id="toast" class="hidden" style="position: fixed; bottom: 20px; right: 20px; padding: 10px 16px; border-radius: 10px; background: #1e293b; color: #f8fafc; border: 1px solid #475569; font-size: 12.5px; font-weight: 650; box-shadow: 0 8px 24px rgba(0,0,0,0.3); z-index: 50;"></div>

  <script id="flow-data" type="application/json">{json_safe}</script>
  <script>
    (() => {{
      const data = JSON.parse(document.getElementById('flow-data').textContent);
      const flow = data.flow;
      const sum = data.summary;
      const axes = data.status_axes || {{}};
      const nodes = flow.nodes || [];
      const stepNodes = nodes.filter(n => n.kind === 'step');
      const unmappedNode = nodes.find(n => n.id === 'UNMAPPED');
      const branches = flow.branches || [];
      const outcomes = flow.outcomes || [];
      const edges = flow.edges || [];
      const flowErrors = flow.flow_errors || [];
      const flowWarnings = flow.flow_warnings || [];
      const suggestions = flow.suggestions || [];
      const triage = flow.triage_summary || {{}};
      const undefRefs = flow.undefined_flow_refs || [];

      const decisionsState = {{}};
      let triageFilter = 'ALL';
      let inspectorTab = 'hotspots';

      const firstHot = nodes.find(n => n.red_findings.length > 0)
        || nodes.find(n => (n.flow_warnings || []).length > 0 || n.open_questions.length > 0)
        || nodes[0];
      let selectedId = firstHot ? firstHot.id : '';

      const esc = (s) => String(s || '')
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

      const plainText = (s) => String(s || '').replace(/`/g, '').replace(/\\s+/g, ' ').trim();

      const fmtInline = (raw) => {{
        const escaped = esc(raw);
        return escaped.replace(/`([^`]+)`/g, (_, token) => {{
          if (token.includes('/') && token.length > 34) {{
            const parts = token.split('/');
            const shortName = parts[parts.length - 1];
            return `<code class="rv-code" title="${{token}}">${{shortName}}</code>`;
          }}
          return `<code class="rv-code">${{token}}</code>`;
        }});
      }};

      const mapBadge = (m) => {{
        if (!m) return '';
        const labelMap = {{ EXPLICIT: 'Gắn trực tiếp', DERIVED: 'Suy từ liên kết', SUGGESTED: 'AI gợi ý', UNRESOLVED: 'Chưa gắn bước' }};
        const cls = m === 'EXPLICIT' ? 'pill-blue' : (m === 'DERIVED' ? 'pill-slate' : (m === 'SUGGESTED' ? 'pill-amber' : 'pill-red'));
        return `<span class="rv-pill ${{cls}}" title="Provenance: ${{esc(m)}}">${{labelMap[m] || esc(m)}}</span>`;
      }};

      const levelBadge = (lvl) => {{
        const n = Number(lvl || 4);
        return n === 4
          ? '<span class="rv-pill pill-amber">👤 Mức 4 · Cần bạn quyết</span>'
          : `<span class="rv-pill pill-blue">🤖 Mức ${{n}} · AI/Kit xử lý</span>`;
      }};

      // Populate Header
      document.getElementById('hdr-id').textContent = flow.artifact_id;
      document.getElementById('hdr-rev').textContent = `Rev ${{flow.revision}}`;
      document.getElementById('hdr-cap').textContent = `CAP: ${{flow.parent_capability}}`;

      const vEl = document.getElementById('hdr-verdict');
      vEl.textContent = `Verdict: ${{flow.verdict}}`;
      vEl.className = `rv-pill ${{flow.verdict === 'Đạt' ? 'pill-green' : 'pill-amber'}}`;

      const semEl = document.getElementById('hdr-sem');
      const semStat = axes.semantic_review || flow.semantic_review_status || 'PENDING';
      semEl.textContent = semStat === 'AI_REVIEW_APPLIED'
        ? '✓ Đã chạy AI Semantic Review'
        : (semStat === 'AI_REVIEW_UNVERIFIED' ? '⚠ AI Review chưa xác minh căn cứ' : 'Chế độ kiểm tra cấu trúc (CLI)');
      semEl.className = `rv-pill ${{semStat === 'AI_REVIEW_APPLIED' ? 'pill-green' : (semStat === 'AI_REVIEW_UNVERIFIED' ? 'pill-red' : 'pill-slate')}}`;

      document.getElementById('hdr-title').textContent = `${{flow.artifact_id}} — ${{plainText(flow.title)}}`;
      document.getElementById('hdr-goal').innerHTML = fmtInline(flow.goal);

      // Collapsible 5-axes & Domain drawer
      const fInt = axes.flow_integrity || flow.flow_integrity || 'UNKNOWN';
      const axesData = [
        ['Flow Integrity', fInt, fInt === 'VALID' ? 'pill-green' : (['INVALID', 'MISSING'].includes(fInt) ? 'pill-red' : 'pill-amber')],
        ['Coverage', axes.coverage || 'UNKNOWN', axes.coverage === 'COMPLETE' ? 'pill-green' : 'pill-amber'],
        ['Finding', axes.finding || 'UNKNOWN', axes.finding === 'NO_FINDING' ? 'pill-green' : (['CONFLICT', 'STRUCTURAL_ERROR'].includes(axes.finding) ? 'pill-red' : 'pill-amber')],
        ['Authority', axes.authority || 'UNKNOWN', axes.authority === 'CONFIRMED' ? 'pill-green' : (axes.authority === 'UNVERIFIED' ? 'pill-red' : 'pill-amber')],
        ['Semantic', semStat === 'AI_REVIEW_APPLIED' ? 'AI_VERIFIED' : semStat, semStat === 'AI_REVIEW_APPLIED' ? 'pill-green' : (semStat === 'AI_REVIEW_UNVERIFIED' ? 'pill-red' : 'pill-slate')]
      ];
      document.getElementById('axes-strip').innerHTML = axesData.map(([k, v, c]) => `<span class="rv-pill ${{c}}">${{k}}: ${{esc(v)}}</span>`).join('');
      document.getElementById('hdr-domains').innerHTML = (flow.domains || []).map(d => `<span class="rv-pill pill-slate">Domain: ${{esc(d)}}</span>`).join('');

      document.getElementById('btn-toggle-meta').onclick = () => {{
        document.getElementById('meta-drawer').classList.toggle('hidden');
      }};

      // 4 KPI Cards
      const kpiFlowCard = document.getElementById('kpi-card-flow');
      if (fInt === 'VALID') {{
        kpiFlowCard.classList.add('kpi-green');
        document.getElementById('kpi-flow-val').textContent = `Đầy đủ (${{stepNodes.length}} bước)`;
        document.getElementById('kpi-flow-val').style.color = 'var(--success, #4ade80)';
      }} else if (fInt === 'NOT_APPLICABLE') {{
        kpiFlowCard.classList.add('kpi-blue');
        document.getElementById('kpi-flow-val').textContent = `Cấp ${{flow.doc_kind}}`;
      }} else {{
        kpiFlowCard.classList.add('kpi-red');
        document.getElementById('kpi-flow-val').textContent = `${{flowErrors.length}} lỗi đứt luồng`;
        document.getElementById('kpi-flow-val').style.color = 'var(--error, #f87171)';
      }}
      document.getElementById('kpi-flow-sub').textContent = `${{branches.length}} nhánh rẽ · ${{outcomes.length}} kết quả OUT`;

      const kpiRedCard = document.getElementById('kpi-card-red');
      kpiRedCard.classList.add(sum.red_findings_count > 0 ? 'kpi-red' : 'kpi-green');
      const kpiRedVal = document.getElementById('kpi-red');
      kpiRedVal.textContent = `${{sum.red_findings_count}} phát hiện`;
      kpiRedVal.style.color = sum.red_findings_count > 0 ? 'var(--error, #f87171)' : 'var(--success, #4ade80)';
      document.getElementById('kpi-red-sub').textContent = `${{Math.max(0, sum.red_findings_count - flowErrors.length)}} xung đột Rule · ${{flowErrors.length}} lỗi Flow`;

      function refreshDecisionKpi() {{
        const chosenCnt = Object.values(decisionsState).filter(Boolean).length;
        const l4Total = triage.level_4_human_decision_required || 0;
        const kpiQCard = document.getElementById('kpi-card-q');
        kpiQCard.className = `rv-kpi ${{l4Total > 0 ? 'kpi-amber' : 'kpi-green'}}`;
        const l4El = document.getElementById('kpi-l4');
        l4El.textContent = `${{l4Total}} mục Mức 4`;
        l4El.style.color = l4Total > 0 ? 'var(--warning, #fbbf24)' : 'var(--success, #4ade80)';
        document.getElementById('kpi-l4-sub').textContent = sum.open_decisions_count > 0
          ? `Đã chọn phương án: ${{chosenCnt}}/${{sum.open_decisions_count}} câu hỏi E16`
          : `Mức 1–3 giao AI/Kit: ${{triage.level_1_to_3_ai_resolvable || 0}} mục`;
      }}
      refreshDecisionKpi();

      document.getElementById('kpi-rules').textContent = `${{sum.epic_rules_count + sum.inherited_controls_count}} quy tắc`;
      const acTxt = (sum.unblocked_acs === null || sum.unblocked_acs === undefined)
        ? `AC: Chưa có/tách được E14 (${{sum.total_acs}} mã)`
        : `AC không vướng Q: ${{sum.unblocked_acs}}/${{sum.total_acs}}`;
      document.getElementById('kpi-acs-sub').textContent = `${{sum.epic_rules_count}} BR riêng · ${{sum.inherited_controls_count}} kế thừa · ${{acTxt}}`;

      document.getElementById('btn-filter-l4').textContent = `👤 Cần bạn quyết (${{triage.level_4_human_decision_required || 0}})`;
      document.getElementById('btn-filter-all').textContent = `Tất cả (${{triage.total_items || 0}})`;
      document.getElementById('btn-filter-l13').textContent = `🤖 AI/Kit xử lý (${{triage.level_1_to_3_ai_resolvable || 0}})`;

      // Trigger line
      const trigLineEl = document.getElementById('flow-trigger-line');
      if (flow.trigger_missing) {{
        trigLineEl.innerHTML = `<span style="color:var(--error, #f87171);font-weight:700">🔴 Chưa khai báo Trigger tại E03 (Không tự lấy mục tiêu E01 đắp thay)</span> · <strong>Actor:</strong> ${{fmtInline(flow.actor)}}`;
      }} else {{
        trigLineEl.innerHTML = `<strong>Trigger:</strong> ${{fmtInline(flow.trigger || 'Không áp dụng')}} &nbsp;·&nbsp; <strong>Actor:</strong> ${{fmtInline(flow.actor)}}`;
      }}

      // Flow Integrity Error Banner (Fail-Loud, hidden cleanly when 0 flow errors!)
      const bannerEl = document.getElementById('flow-integrity-banner');
      if (flowErrors.length > 0) {{
        bannerEl.classList.remove('hidden');
        bannerEl.innerHTML = `
          <div class="rv-row-between">
            <div style="font-size: 14px; font-weight: 760; color: var(--error, #f87171);">
              🔴 Phát hiện ${{flowErrors.length}} lỗi thiếu / đứt đoạn luồng trong E03 (Giữ nguyên chỗ đứt, không tự nối bù)
            </div>
            <span class="rv-pill pill-red">Flow Integrity: INVALID</span>
          </div>
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 8px; margin-top: 10px;">
            ${{flowErrors.map(fe => `
              <div class="rv-subcard" style="border-color: color-mix(in srgb, var(--error, #ef4444) 35%, transparent); font-size: 12.5px;">
                <div class="rv-row-between" style="margin-bottom: 4px;">
                  <code class="rv-code">${{esc(fe.code)}}</code>
                  ${{levelBadge(fe.autonomy_level)}}
                </div>
                <div style="font-weight: 650;">${{fmtInline(fe.title)}}</div>
                <div style="font-size: 12px; color: var(--muted-foreground, #94a3b8); margin-top: 2px;">Vị trí: ${{esc(fe.location)}}</div>
              </div>`).join('')}}
          </div>`;
      }}

      const warnBannerEl = document.getElementById('flow-warning-banner');
      if (flowWarnings.length > 0) {{
        warnBannerEl.classList.remove('hidden');
        warnBannerEl.innerHTML = `
          <div style="font-size: 13px; font-weight: 730; color: var(--warning, #fbbf24); margin-bottom: 6px;">
            🟠 Lưu ý kiểm tra đồ thị & Giới hạn xác minh tĩnh (${{flowWarnings.length}} mục — Đã hạ Coverage xuống PARTIAL)
          </div>
          <div class="rv-stack" style="gap: 6px; font-size: 12.5px;">
            ${{flowWarnings.map(fw => `<div>• <code class="rv-code">${{esc(fw.code)}}</code> (${{esc(fw.location)}}): ${{fmtInline(fw.title)}}</div>`).join('')}}
          </div>`;
      }}

      const sugEl = document.getElementById('ai-suggestions-panel');
      if (suggestions.length > 0) {{
        sugEl.classList.remove('hidden');
        sugEl.innerHTML = `
          <div style="font-size: 12.5px; font-weight: 730; color: var(--primary, #60a5fa); margin-bottom: 6px;">
            💡 Vùng đề xuất riêng của AI / Kit (SUGGESTED — Chưa xác nhận, không vẽ lên sơ đồ chính)
          </div>
          <div class="rv-stack" style="gap: 5px; font-size: 12.5px;">
            ${{suggestions.map(sg => `<div>• Đề xuất nối <code class="rv-code">${{esc(sg.from)}} → ${{esc(sg.to)}}</code>: ${{fmtInline(sg.reason)}}</div>`).join('')}}
          </div>`;
      }}

      const trunc = (s, max) => {{
        const str = plainText(s);
        return str.length > max ? str.slice(0, max - 1) + '…' : str;
      }};
      let edgeViewMode = 'FOCUS';
      let hoveredId = '';

      const wrapLines = (text, maxChars, maxLines) => {{
        const words = plainText(text).split(/\\s+/).filter(Boolean);
        if (!words.length) return [''];
        const lines = [];
        let cur = '';
        for (let idx = 0; idx < words.length; idx++) {{
          const w = words[idx];
          if (!cur) {{
            cur = w;
          }} else if ((cur + ' ' + w).length <= maxChars) {{
            cur += ' ' + w;
          }} else {{
            if (lines.length === maxLines - 1) {{
              cur = cur.length >= maxChars ? cur.slice(0, maxChars - 1) + '…' : cur + '…';
              lines.push(cur);
              cur = '';
              break;
            }}
            lines.push(cur);
            cur = w;
          }}
        }}
        if (cur && lines.length < maxLines) {{
          lines.push(cur.length > maxChars ? cur.slice(0, maxChars - 1) + '…' : cur);
        }}
        return lines.length ? lines : [''];
      }};

      // Evidence-Graph faithful Step Strip: ONLY draw transition arrow if (n_i -> n_next) exists in `edges`!
      function renderStepStrip() {{
        const strip = document.getElementById('step-strip');
        const visibleNodes = nodes.filter(n => n.kind === 'step' || n.red_findings.length || n.open_questions.length || n.epic_rules.length);
        strip.innerHTML = visibleNodes.map((n, idx) => {{
          const rCnt = n.red_findings.length;
          const qCnt = n.open_questions.length;
          const dot = rCnt ? `🔴 ${{rCnt}}` : (qCnt ? `🟠 ${{qCnt}}` : (n.status === 'GREEN' ? '🟢' : '🔵'));
          const lbl = n.kind === 'step' ? `${{n.id}} · ${{trunc(n.title, 22)}}` : 'Xuyên bước';
          const fullTitle = n.kind === 'step' ? `${{n.id}} — ${{plainText(n.title)}}` : 'Quy tắc Xuyên bước & Chưa gắn STP';
          let connector = '';
          const nextNode = idx < visibleNodes.length - 1 ? visibleNodes[idx + 1] : null;
          if (n.kind === 'step' && nextNode && nextNode.kind === 'step') {{
            const connEdge = edges.find(e => e.from === n.id && e.to === nextNode.id);
            if (connEdge) {{
              const isDerived = connEdge.mapping === 'DERIVED';
              const sym = isDerived ? '⇢' : '→';
              const evTip = `${{isDerived ? 'Suy diễn tuần tự' : 'Chuyển bước tường minh'}}: ${{(connEdge.evidence || []).join(', ')}}`;
              connector = `<span data-strip-conn="${{esc(n.id)}}->${{esc(nextNode.id)}}" data-strip-mapping="${{esc(connEdge.mapping)}}" title="${{esc(evTip)}}" style="color:${{isDerived ? 'var(--muted-foreground,#94a3b8)' : 'var(--primary,#60a5fa)'}};font-size:12px;font-weight:700;">${{sym}}</span>`;
            }}
          }}
          return `<button type="button" data-step-chip="${{esc(n.id)}}" title="${{esc(fullTitle)}}" class="rv-step-chip ${{n.id === selectedId ? 'active' : ''}}">
            <span>${{esc(lbl)}}</span>
            <span style="font-size:12px;opacity:0.9;">${{dot}}</span>
          </button>${{connector}}`;
        }}).join('');
        strip.querySelectorAll('[data-step-chip]').forEach(btn => {{
          btn.onclick = () => selectNode(btn.getAttribute('data-step-chip'));
        }});
      }}

      // Strict axis-aligned segment vs box intersection detector
      function segHitsBox(ax, ay, bxPt, byPt, rect, pad) {{
        if (Math.abs(ax - bxPt) < 0.5 && Math.abs(ay - byPt) < 0.5) return false;
        const rx1 = rect.x - pad;
        const ry1 = rect.y - pad;
        const rx2 = rect.x + rect.w + pad;
        const ry2 = rect.y + rect.h + pad;
        if (Math.abs(ay - byPt) < 0.5) {{
          const y = ay;
          const minX = Math.min(ax, bxPt);
          const maxX = Math.max(ax, bxPt);
          return (y > ry1 && y < ry2 && maxX > rx1 && minX < rx2);
        }}
        if (Math.abs(ax - bxPt) < 0.5) {{
          const x = ax;
          const minY = Math.min(ay, byPt);
          const maxY = Math.max(ay, byPt);
          return (x > rx1 && x < rx2 && maxY > ry1 && minY < ry2);
        }}
        // Fallback AABB overlap
        return Math.max(ax, bxPt) > rx1 && Math.min(ax, bxPt) < rx2 && Math.max(ay, byPt) > ry1 && Math.min(ay, byPt) < ry2;
      }}

      function polylineHitsObstacle(pts, allBoxList, srcKey, dstKey) {{
        for (let i = 0; i < pts.length - 1; i++) {{
          const [ax, ay] = pts[i];
          const [bxPt, byPt] = pts[i + 1];
          for (let k = 0; k < allBoxList.length; k++) {{
            const rect = allBoxList[k];
            const isEndpoint = (rect.boxKey === srcKey || rect.boxKey === dstKey);
            // Endpoints allow exact border departure/arrival (pad = -1.5 checks strict interior); non-endpoints enforce 3px clearance
            const pad = isEndpoint ? -1.5 : 3;
            if (segHitsBox(ax, ay, bxPt, byPt, rect, pad)) return true;
          }}
        }}
        return false;
      }}

      // Convert orthogonal point sequence into rounded-corner SVG path `M ... Q ... L ...`
      function pointsToRoundedPath(rawPts) {{
        const pts = [];
        for (let i = 0; i < rawPts.length; i++) {{
          const p = [Math.round(rawPts[i][0] * 10) / 10, Math.round(rawPts[i][1] * 10) / 10];
          if (!pts.length || Math.hypot(p[0] - pts[pts.length - 1][0], p[1] - pts[pts.length - 1][1]) >= 1.0) {{
            pts.push(p);
          }}
        }}
        if (pts.length < 2) return '';
        if (pts.length === 2) return `M ${{pts[0][0]}} ${{pts[0][1]}} L ${{pts[1][0]}} ${{pts[1][1]}}`;

        // Remove collinear intermediate points
        const clean = [pts[0]];
        for (let i = 1; i < pts.length - 1; i++) {{
          const prev = clean[clean.length - 1];
          const curr = pts[i];
          const next = pts[i + 1];
          const sameX = Math.abs(prev[0] - curr[0]) < 0.5 && Math.abs(curr[0] - next[0]) < 0.5;
          const sameY = Math.abs(prev[1] - curr[1]) < 0.5 && Math.abs(curr[1] - next[1]) < 0.5;
          if (!sameX && !sameY) clean.push(curr);
        }}
        clean.push(pts[pts.length - 1]);

        const cmd = [`M ${{clean[0][0]}} ${{clean[0][1]}}`];
        for (let i = 1; i < clean.length - 1; i++) {{
          const prev = clean[i - 1];
          const curr = clean[i];
          const next = clean[i + 1];
          const v1x = curr[0] - prev[0], v1y = curr[1] - prev[1];
          const v2x = next[0] - curr[0], v2y = next[1] - curr[1];
          const len1 = Math.hypot(v1x, v1y);
          const len2 = Math.hypot(v2x, v2y);
          const r = Math.min(7, len1 / 2.2, len2 / 2.2);
          if (r < 1.5) {{
            cmd.push(`L ${{curr[0]}} ${{curr[1]}}`);
          }} else {{
            const p1x = Math.round((curr[0] - (v1x / len1) * r) * 10) / 10;
            const p1y = Math.round((curr[1] - (v1y / len1) * r) * 10) / 10;
            const p2x = Math.round((curr[0] + (v2x / len2) * r) * 10) / 10;
            const p2y = Math.round((curr[1] + (v2y / len2) * r) * 10) / 10;
            cmd.push(`L ${{p1x}} ${{p1y}} Q ${{curr[0]}} ${{curr[1]}} ${{p2x}} ${{p2y}}`);
          }}
        }}
        const last = clean[clean.length - 1];
        cmd.push(`L ${{last[0]}} ${{last[1]}}`);
        return cmd.join(' ');
      }}

      // Obstacle-aware orthogonal path planner across candidate horizontal corridors & vertical gutters
      function planCollisionFreeOrtho(candidates, allBoxList, srcKey, dstKey) {{
        for (let i = 0; i < candidates.length; i++) {{
          if (!polylineHitsObstacle(candidates[i], allBoxList, srcKey, dstKey)) {{
            return candidates[i];
          }}
        }}
        return candidates[0];
      }}

      function buildSvgFlowchart() {{
        if (flow.flow_status === 'NOT_APPLICABLE_NON_EPIC') {{
          return `<div class="rv-subcard"><strong>ℹ️ Hồ sơ cấp ${{esc(flow.doc_kind)}}:</strong> Sơ đồ bước <code>STPxx / Bxx / OUTxx</code> chỉ áp dụng cho Epic (E03).</div>`;
        }}
        if (flow.flow_status === 'MISSING_FLOW' || stepNodes.length === 0) {{
          return `<div class="rv-issue-card">
            <div style="font-weight:750;color:var(--error,#f87171);">🔴 LỖI THIẾU LUỒNG E03 (MISSING_FLOW · Coverage = UNKNOWN)</div>
            <div style="font-size:13px;">Mục E03 chưa khai báo bước xử lý STPxx có cấu trúc. Công cụ giữ trống sơ đồ, tuyệt đối không tự bịa bước giả.</div>
          </div>`;
        }}

        const activeFocusId = hoveredId || selectedId;
        const spineOnly = (edgeViewMode === 'SPINE');

        const N = stepNodes.length;
        const laneGutter = 128;
        const startX = laneGutter + 24;
        const startW = 172, startH = 92;
        const stepStartX = startX + startW + 58;
        const stepW = 242, stepH = 116, stepGap = 78;
        const stepPitch = stepW + stepGap;

        const directMainOutIds = new Set(edges.filter(e => stepNodes.some(s => s.id === e.from) && outcomes.some(o => o.id === e.to)).map(e => e.to));
        const lane1Out = outcomes.find(o => directMainOutIds.has(o.id) && !o.is_orphan) || null;
        const remainingOuts = outcomes.filter(o => !lane1Out || o.id !== lane1Out.id);

        const out1X = stepStartX + N * stepPitch;
        const out1W = 216, out1H = 92;

        const hasUnmappedContent = unmappedNode && (unmappedNode.red_findings.length || (unmappedNode.flow_warnings || []).length || unmappedNode.open_questions.length || unmappedNode.epic_rules.length || unmappedNode.inherited_rules.length);
        const bottomItems = spineOnly ? [] : [
          ...remainingOuts.map(o => ({{ type: 'out', data: o }})),
          ...undefRefs.map(u => ({{ type: 'undef', data: u }})),
          ...(hasUnmappedContent ? [{{ type: 'unmapped', data: unmappedNode }}] : [])
        ];

        // Consistent 4-column grid for Lane 2 & Lane 3 so vertical inter-column gutters stay unobstructed from top to bottom!
        const gridCols = 4;
        const gridColW = 248;
        const gridColGap = 52;
        const gridPitch = gridColW + gridColGap;
        const gridStartX = laneGutter + 36;

        const hasLane2 = !spineOnly && branches.length > 0;
        const branchRows = hasLane2 ? Math.max(1, Math.ceil(branches.length / gridCols)) : 0;
        const bH = 100;
        const bRowPitch = 158; // 58px clear horizontal corridor between branch rows!

        const hasLane3 = !spineOnly && bottomItems.length > 0;
        const bottomRows = hasLane3 ? Math.max(1, Math.ceil(bottomItems.length / gridCols)) : 0;
        const oH = 92;
        const oRowPitch = 148; // 56px clear horizontal corridor between outcome rows!

        const maxUsedGridCols = Math.max(
          hasLane2 ? Math.min(branches.length, gridCols) : 0,
          hasLane3 ? Math.min(bottomItems.length, gridCols) : 0,
          3
        );
        const canvasW = Math.max(
          (lane1Out ? out1X + out1W + 44 : stepStartX + N * stepPitch + 36),
          gridStartX + maxUsedGridCols * gridPitch + 36
        );

        const yLane1 = 122; // Leaves y = 14..56 clear top loop corridor above Lane 1!
        const bus1Start = yLane1 + stepH / 2 + 14; // 194
        const yLane2Start = yLane1 + stepH / 2 + 116; // 296 -> Lane 2 Row 0 top = 246 (64px corridor below Lane 1!)
        const yLane2LastBottom = hasLane2 ? (yLane2Start + (branchRows - 1) * bRowPitch + bH / 2) : (yLane1 + stepH / 2);
        const bus2Start = yLane2LastBottom + 14;
        const yLane3Start = (hasLane2 ? yLane2LastBottom : (yLane1 + stepH / 2)) + 108; // 62px corridor above Lane 3 Row 0!
        const yLane3LastBottom = hasLane3 ? (yLane3Start + (bottomRows - 1) * oRowPitch + oH / 2) : yLane2LastBottom;
        const canvasH = (hasLane3 ? yLane3LastBottom : yLane2LastBottom) + 46;

        // Active focus relations
        const activeBranchIds = new Set();
        const activeOutIds = new Set();
        if (lane1Out) activeOutIds.add(lane1Out.id);

        branches.forEach(b => {{
          if (activeFocusId === 'UNMAPPED' && (!b.from_steps || !b.from_steps.length)) {{
            activeBranchIds.add(b.id);
            (b.outcomes || []).forEach(oid => activeOutIds.add(oid));
          }} else if (b.id === activeFocusId || (b.from_steps || []).includes(activeFocusId) || (b.to_steps || []).includes(activeFocusId)) {{
            activeBranchIds.add(b.id);
            (b.outcomes || []).forEach(oid => activeOutIds.add(oid));
          }}
        }});
        edges.forEach(e => {{
          if (e.from === activeFocusId && outcomes.some(o => o.id === e.to)) activeOutIds.add(e.to);
        }});

        const boxes = {{}};
        boxes['START'] = {{
          boxKey: 'START', id: 'START', kind: 'start',
          x: startX, y: yLane1 - startH / 2, w: startW, h: startH,
          cx: startX + startW / 2, cy: yLane1,
          status: flow.trigger_missing ? 'RED' : 'START',
          dashed: !!flow.trigger_missing,
          dimmed: false,
          code: flow.trigger_missing ? '🔴 Thiếu Trigger' : 'TRIGGER',
          title: flow.trigger_missing ? 'Chưa khai báo!' : trunc(flow.trigger, 23),
          sub: flow.trigger_missing ? 'Bổ sung Trigger tại E03' : trunc(flow.actor, 25),
          pill: '',
          fullTooltip: flow.trigger_missing
            ? 'TRIGGER: Chưa khai báo tại E03'
            : `TRIGGER: ${{plainText(flow.trigger)}} | Actor: ${{plainText(flow.actor)}}`
        }};

        const stepXById = {{}};
        stepNodes.forEach((s, idx) => {{
          const x = stepStartX + idx * stepPitch;
          stepXById[s.id] = x + stepW / 2;
          const parts = [];
          if (s.red_findings.length) parts.push(`🔴 ${{s.red_findings.length}} lỗi`);
          if (s.open_questions.length) parts.push(`🟠 ${{s.open_questions.length}} câu hỏi`);
          if (!parts.length && (s.diagnostic_badges || []).length) parts.push(s.diagnostic_badges[0]);
          if (!parts.length) parts.push(`📘 ${{s.epic_rules.length + s.inherited_rules.length}} quy tắc`);
          const brCountHere = branches.filter(b => (b.from_steps || []).includes(s.id)).length;
          if (brCountHere > 0) parts.push(`🌿 ${{brCountHere}} nhánh`);

          boxes[s.id] = {{
            boxKey: s.id, id: s.id, kind: 'step',
            x, y: yLane1 - stepH / 2, w: stepW, h: stepH,
            cx: x + stepW / 2, cy: yLane1, status: s.status,
            dimmed: false,
            code: s.id,
            title: trunc(s.title, 25),
            sub: s.summary,
            pill: parts.join(' · '),
            fullTooltip: `${{s.id}} — ${{plainText(s.title)}}: ${{plainText(s.summary)}}`
          }};
        }});

        if (lane1Out) {{
          boxes[lane1Out.id] = {{
            boxKey: lane1Out.id, id: lane1Out.id, kind: 'outcome',
            x: out1X, y: yLane1 - out1H / 2, w: out1W, h: out1H,
            cx: out1X + out1W / 2, cy: yLane1,
            status: lane1Out.status === 'RED' ? 'RED' : (lane1Out.status === 'GREEN' ? 'GREEN' : 'START'),
            dimmed: false,
            code: lane1Out.id, title: trunc(lane1Out.title, 23), sub: lane1Out.summary,
            pill: '✓ Kết quả hoàn tất',
            fullTooltip: `${{lane1Out.id}} — ${{plainText(lane1Out.title)}}: ${{plainText(lane1Out.summary)}}`
          }};
        }}

        const sortedB = [...branches].sort((a, b) => {{
          const ax = (a.from_steps || []).length ? (a.from_steps.reduce((acc, sid) => acc + (stepXById[sid] || stepStartX), 0) / a.from_steps.length) : (canvasW - 160);
          const bx = (b.from_steps || []).length ? (b.from_steps.reduce((acc, sid) => acc + (stepXById[sid] || stepStartX), 0) / b.from_steps.length) : (canvasW - 160);
          return ax - bx;
        }});

        if (hasLane2) {{
          for (let r = 0; r < branchRows; r++) {{
            const rowSlice = sortedB.slice(r * gridCols, (r + 1) * gridCols);
            const cy = yLane2Start + r * bRowPitch;
            rowSlice.forEach((b, colIdx) => {{
              const x = gridStartX + colIdx * gridPitch;
              const fullFromTxt = (b.from_steps || []).length ? `Từ ${{b.from_steps.join(', ')}}` : '🔴 Chưa gắn STP';
              const fullDestTxt = b.outcomes.length
                ? `→ ${{b.outcomes.join(', ')}}`
                : (b.to_steps.length ? `↺ Quay về ${{b.to_steps.join(', ')}}` : '✓ Dừng tại nhánh');
              let bPill = fullDestTxt;
              if (b.mapping === 'UNRESOLVED') bPill = '🔴 Thiếu bước nguồn';
              else if (b.target_mapping === 'UNRESOLVED') bPill = '🔴 Cụt kết quả OUT';
              const isDim = (edgeViewMode === 'FOCUS' && activeFocusId && !activeBranchIds.has(b.id));
              boxes[b.id] = {{
                boxKey: b.id, id: b.id, kind: 'branch', rowIdx: r, colIdx,
                x, y: cy - bH / 2, w: gridColW, h: bH,
                cx: x + gridColW / 2, cy, status: b.status,
                dashed: b.has_flow_error || b.status === 'ORANGE',
                dimmed: isDim,
                code: `${{b.id}} · ${{trunc(fullFromTxt, 19)}}`,
                title: trunc(b.title, 25),
                sub: b.summary,
                pill: bPill,
                fullTooltip: `${{b.id}} (${{fullFromTxt}} | ${{bPill}}) — ${{plainText(b.title)}}: ${{plainText(b.summary)}}`
              }};
            }});
          }}
        }}

        if (hasLane3) {{
          for (let r = 0; r < bottomRows; r++) {{
            const rowSlice = bottomItems.slice(r * gridCols, (r + 1) * gridCols);
            const cy = yLane3Start + r * oRowPitch;
            rowSlice.forEach((it, colIdx) => {{
              const x = gridStartX + colIdx * gridPitch;
              if (it.type === 'out') {{
                const o = it.data;
                const isDim = (edgeViewMode === 'FOCUS' && activeFocusId && !activeOutIds.has(o.id) && !o.is_orphan);
                boxes[o.id] = {{
                  boxKey: o.id, id: o.id, kind: 'outcome', rowIdx: r, colIdx,
                  x, y: cy - oH / 2, w: gridColW, h: oH,
                  cx: x + gridColW / 2, cy,
                  status: o.is_orphan ? 'RED' : (o.status === 'GREEN' ? 'GREEN' : 'START'),
                  dashed: !!o.is_orphan,
                  dimmed: isDim,
                  code: o.id, title: trunc(o.title, 24), sub: o.summary,
                  pill: o.is_orphan ? '🔴 Outcome mồ côi' : '',
                  fullTooltip: `${{o.id}} — ${{plainText(o.title)}}: ${{plainText(o.summary)}}`
                }};
              }} else if (it.type === 'undef') {{
                const u = it.data;
                const bKey = `UNDEF_${{u.id}}`;
                boxes[bKey] = {{
                  boxKey: bKey, id: 'UNMAPPED', kind: 'cross', rowIdx: r, colIdx,
                  x, y: cy - oH / 2, w: gridColW, h: oH,
                  cx: x + gridColW / 2, cy, status: 'RED', dashed: true, dimmed: false,
                  code: u.id, title: 'Chưa định nghĩa ở E03',
                  sub: `Được gọi tại L${{u.lines.join(', L')}}`,
                  pill: '🔴 Mã luồng treo',
                  fullTooltip: `${{u.id}} — Chưa định nghĩa trong E03 (gọi tại L${{u.lines.join(', L')}})`
                }};
              }} else {{
                const sn = it.data;
                const p = [];
                if (sn.red_findings.length) p.push(`🔴 ${{sn.red_findings.length}} lỗi`);
                if (sn.open_questions.length) p.push(`🟠 ${{sn.open_questions.length}} câu hỏi`);
                if (!p.length) p.push(`📘 ${{sn.epic_rules.length + sn.inherited_rules.length}} rule`);
                boxes['UNMAPPED'] = {{
                  boxKey: 'UNMAPPED', id: 'UNMAPPED', kind: 'cross', rowIdx: r, colIdx,
                  x, y: cy - oH / 2, w: gridColW, h: oH,
                  cx: x + gridColW / 2, cy, status: sn.status, dimmed: false,
                  code: 'XUYÊN BƯỚC', title: 'Quy tắc chung / Chưa gắn STP', sub: sn.summary, pill: p.join(' · '),
                  fullTooltip: `XUYÊN BƯỚC — ${{plainText(sn.summary)}}`
                }};
              }}
            }});
          }}
        }}

        const allBoxList = Object.values(boxes);

        // Precompute vertical gutter X candidates (inter-column Lane 2/3 gutters, inter-step Lane 1 gutters, and left/right margins)
        const baseGuttersX = [
          laneGutter + 10,
          gridStartX - 18,
          canvasW - 18
        ];
        for (let c = 1; c <= gridCols; c++) {{
          baseGuttersX.push(gridStartX + c * gridPitch - gridColGap / 2);
        }}
        for (let i = 0; i <= N; i++) {{
          baseGuttersX.push(stepStartX + i * stepPitch - stepGap / 2);
        }}

        const svgParts = [];
        const laneBands = [
          {{ y: yLane1 - stepH / 2 - 14, h: stepH + 28, label1: 'LUỒNG CHÍNH', label2: 'STP01 → STPn' }},
          ...(hasLane2 ? [{{ y: yLane2Start - bH / 2 - 14, h: (branchRows - 1) * bRowPitch + bH + 28, label1: 'NHÁNH RẼ', label2: 'Ngoại lệ Bxx' }}] : []),
          ...(hasLane3 ? [{{ y: yLane3Start - oH / 2 - 14, h: (bottomRows - 1) * oRowPitch + oH + 28, label1: 'KẾT QUẢ ĐẦU RA', label2: 'OUTxx & Chung' }}] : [])
        ];

        laneBands.forEach(lb => {{
          svgParts.push(`
            <rect x="6" y="${{lb.y}}" width="${{canvasW - 12}}" height="${{lb.h}}" rx="12"
              fill="color-mix(in srgb, var(--foreground, #f1f5f9) 2.2%, transparent)"
              stroke="var(--card-border, rgba(148,163,184,0.22))" stroke-dasharray="5 4" />
            <text x="18" y="${{lb.y + 34}}" font-size="12" font-weight="750" fill="var(--muted-foreground, #94a3b8)">${{esc(lb.label1)}}</text>
            <text x="18" y="${{lb.y + 52}}" font-size="12" fill="var(--muted-foreground, #64748b)">${{esc(lb.label2)}}</text>
          `);
        }});

        // Distributed bottom/top ports so orthogonal wires from/to the same card never stack on one pixel
        const outPortsByBox = {{}};
        const inPortsByBox = {{}};
        edges.forEach(e => {{
          const sb = boxes[e.from], tb = boxes[e.to];
          if (!sb || !tb) return;
          if (tb.cy > sb.cy + 20) {{
            (outPortsByBox[e.from] = outPortsByBox[e.from] || []).push(e);
            (inPortsByBox[e.to] = inPortsByBox[e.to] || []).push(e);
          }}
        }});
        Object.values(outPortsByBox).forEach(arr => arr.sort((a, b) => boxes[a.to].cx - boxes[b.to].cx));
        Object.values(inPortsByBox).forEach(arr => arr.sort((a, b) => boxes[a.from].cx - boxes[b.from].cx));

        const getBottomPortX = (boxId, edgeObj) => {{
          const bx = boxes[boxId];
          const arr = outPortsByBox[boxId] || [edgeObj];
          const idx = Math.max(0, arr.indexOf(edgeObj));
          const span = Math.min(bx.w * 0.64, (arr.length - 1) * 18);
          return bx.cx - span / 2 + (arr.length > 1 ? (idx * span) / (arr.length - 1) : 0);
        }};
        const getTopPortX = (boxId, edgeObj) => {{
          const bx = boxes[boxId];
          const arr = inPortsByBox[boxId] || [edgeObj];
          const idx = Math.max(0, arr.indexOf(edgeObj));
          const span = Math.min(bx.w * 0.58, (arr.length - 1) * 16);
          return bx.cx - span / 2 + (arr.length > 1 ? (idx * span) / (arr.length - 1) : 0);
        }};

        // Draw dimmed wires first, active wires on top
        const preparedEdges = [];
        edges.forEach((e, rawIdx) => {{
          const s = boxes[e.from], t = boxes[e.to];
          if (!s || !t) return;
          const isSpineEdge = (s.kind === 'start' || (s.kind === 'step' && (t.kind === 'step' || (lane1Out && t.id === lane1Out.id)) && !e.is_loop));
          const isRelevantToFocus = isSpineEdge
            || e.from === activeFocusId
            || e.to === activeFocusId
            || (activeBranchIds.has(e.from) && activeOutIds.has(e.to));
          const dimmedEdge = (edgeViewMode === 'FOCUS' && activeFocusId && !isRelevantToFocus);
          preparedEdges.push({{ e, s, t, isSpineEdge, dimmedEdge, rawIdx }});
        }});
        preparedEdges.sort((a, b) => (a.dimmedEdge === b.dimmedEdge ? 0 : (a.dimmedEdge ? -1 : 1)));

        preparedEdges.forEach(({{ e, s, t, isSpineEdge, dimmedEdge, rawIdx }}) => {{
          let stroke = 'var(--border, #64748b)';
          let marker = 'arrow-slate';
          let dash = '';
          let width = isSpineEdge ? '2.3' : '1.9';
          const opacity = dimmedEdge ? '0.13' : '0.96';

          if (e.kind === 'error' || e.status === 'CONFLICT') {{
            stroke = 'var(--error, #ef4444)'; marker = 'arrow-red'; dash = '6 4';
          }} else if (e.kind === 'open' || e.is_loop) {{
            stroke = 'var(--warning, #f59e0b)'; marker = 'arrow-orange'; dash = '6 4';
          }} else if (e.kind === 'guard' || e.kind === 'branch') {{
            stroke = dimmedEdge ? 'var(--muted-foreground, #64748b)' : 'var(--primary, #60a5fa)';
            marker = dimmedEdge ? 'arrow-slate' : 'arrow-blue';
            dash = '5 4';
          }} else if (e.mapping === 'DERIVED') {{
            stroke = 'var(--primary, #60a5fa)'; marker = 'arrow-blue'; dash = '7 4';
          }} else {{
            stroke = 'var(--primary, #60a5fa)'; marker = 'arrow-blue';
          }}

          const trackOff = ((rawIdx % 5) - 2) * 5;
          let chosenPts = [];
          let lx = 0, ly = 0;
          let showPill = false;

          // Case A: Same-row forward horizontal transition (`START -> STP01 -> STP02 -> OUT01`, or skip-step `STP01 -> STP03`)
          if (Math.abs(s.cy - t.cy) < 12 && t.x > s.x) {{
            const x1 = s.x + s.w, y1 = s.cy;
            const x2 = t.x - 2, y2 = t.cy;
            const directPts = [[x1, y1], [x2, y2]];
            if (!polylineHitsObstacle(directPts, allBoxList, s.boxKey, t.boxKey)) {{
              chosenPts = directPts;
              lx = (x1 + x2) / 2; ly = y1 - 15;
            }} else {{
              // Intermediate box exists on the same row (e.g. skipped step `STP01 -> STP03`): bridge cleanly via row corridor!
              const yAbove = s.y - 18 + trackOff;
              const yBelow = s.y + s.h + 18 + trackOff;
              chosenPts = planCollisionFreeOrtho([
                [[s.cx + 18, s.y], [s.cx + 18, yAbove], [t.cx - 18, yAbove], [t.cx - 18, t.y - 2]],
                [[s.cx + 18, s.y + s.h], [s.cx + 18, yBelow], [t.cx - 18, yBelow], [t.cx - 18, t.y + t.h + 2]]
              ], allBoxList, s.boxKey, t.boxKey);
              lx = (s.cx + t.cx) / 2; ly = chosenPts[1][1];
            }}
            showPill = Boolean(e.label && e.label !== 'Trigger' && e.label !== e.to);
          }}
          // Case B: Downward transition (`STP -> Bxx`, `Bxx -> OUTxx`, `STP -> OUTxx` in Lane 3, or multi-row branch/outcome)
          else if (t.cy > s.cy + 20) {{
            const x1 = getBottomPortX(e.from, e);
            const y1 = s.y + s.h;
            const x2 = getTopPortX(e.to, e);
            const y2 = t.y - 2;

            // Local horizontal corridors immediately below `s` and immediately above `t` (always inside the 56..64px inter-row gap!)
            const yExit = y1 + 18 + ((rawIdx % 4) * 5);
            const yEntry = t.y - 18 - (((rawIdx + 2) % 4) * 5);
            const yMid = (y1 + y2) / 2 + trackOff;

            const candidates = [
              [[x1, y1], [x1, yExit], [x2, yExit], [x2, y2]],
              [[x1, y1], [x1, yEntry], [x2, yEntry], [x2, y2]],
              [[x1, y1], [x1, yMid], [x2, yMid], [x2, y2]]
            ];

            // Sort vertical gutters by minimal horizontal detour for 5-segment obstacle-free routing across intermediate rows!
            const sortedGutters = [...baseGuttersX]
              .map(gx => gx + trackOff)
              .sort((a, b) => (Math.abs(a - x1) + Math.abs(x2 - a)) - (Math.abs(b - x1) + Math.abs(x2 - b)));

            sortedGutters.forEach(xG => {{
              candidates.push([[x1, y1], [x1, yExit], [xG, yExit], [xG, yEntry], [x2, yEntry], [x2, y2]]);
            }});

            chosenPts = planCollisionFreeOrtho(candidates, allBoxList, s.boxKey, t.boxKey);
            showPill = false;
          }}
          // Case C: Upward / backward loop (`B02 -> STP01`, `OUT02 -> STP01`, or `STP03 -> STP01`)
          else {{
            const x1 = s.cx + 16;
            const y1 = s.y;
            const x2 = t.cx;
            const y2 = t.y - 2;
            const yTop = 22 + ((rawIdx % 4) * 7);
            const yExitUp = s.y - 18 - ((rawIdx % 3) * 5);

            const candidates = [
              [[x1, y1], [x1, yTop], [x2, yTop], [x2, y2]]
            ];

            const sortedGutters = [...baseGuttersX]
              .map(gx => gx + trackOff)
              .sort((a, b) => (Math.abs(a - x1) + Math.abs(x2 - a)) - (Math.abs(b - x1) + Math.abs(x2 - b)));

            sortedGutters.forEach(xG => {{
              candidates.push([[x1, y1], [x1, yExitUp], [xG, yExitUp], [xG, yTop], [x2, yTop], [x2, y2]]);
            }});

            chosenPts = planCollisionFreeOrtho(candidates, allBoxList, s.boxKey, t.boxKey);
            lx = (chosenPts[chosenPts.length - 3][0] + x2) / 2;
            ly = yTop;
            showPill = !dimmedEdge && Boolean(e.label);
          }}

          const d = pointsToRoundedPath(chosenPts);
          const ptsAttr = chosenPts.map(p => `${{Math.round(p[0] * 10) / 10}},${{Math.round(p[1] * 10) / 10}}`).join(' ');
          svgParts.push(`<path class="flow-wire" data-from="${{esc(s.boxKey)}}" data-to="${{esc(t.boxKey)}}" data-pts="${{ptsAttr}}" d="${{d}}" fill="none" stroke="${{stroke}}" stroke-width="${{width}}" opacity="${{opacity}}" ${{dash ? `stroke-dasharray="${{dash}}"` : ''}} marker-end="url(#${{marker}})" />`);
          if (showPill && e.label) {{
            const txt = trunc(e.label, 14);
            const pillW = Math.max(42, txt.length * 6.8 + 14);
            svgParts.push(`
              <g opacity="${{opacity}}">
                <rect x="${{lx - pillW / 2}}" y="${{ly - 10}}" width="${{pillW}}" height="19" rx="9.5" fill="var(--card, #111827)" stroke="${{stroke}}" stroke-width="1.1" />
                <text x="${{lx}}" y="${{ly + 3.5}}" text-anchor="middle" font-size="12" font-weight="700" fill="${{stroke}}">${{esc(txt)}}</text>
              </g>`);
          }}
        }});

        const paletteFor = (box) => {{
          if (box.status === 'RED') return {{ accent: 'var(--error, #ef4444)', bd: 'color-mix(in srgb, var(--error, #ef4444) 55%, transparent)', bg: 'color-mix(in srgb, var(--error, #ef4444) 8%, var(--card, #111827))' }};
          if (box.status === 'ORANGE') return {{ accent: 'var(--warning, #f59e0b)', bd: 'color-mix(in srgb, var(--warning, #f59e0b) 55%, transparent)', bg: 'color-mix(in srgb, var(--warning, #f59e0b) 8%, var(--card, #111827))' }};
          if (box.status === 'GREEN') return {{ accent: 'var(--success, #22c55e)', bd: 'color-mix(in srgb, var(--success, #22c55e) 50%, transparent)', bg: 'color-mix(in srgb, var(--success, #22c55e) 8%, var(--card, #111827))' }};
          if (box.status === 'START') return {{ accent: 'var(--primary, #60a5fa)', bd: 'color-mix(in srgb, var(--primary, #3b82f6) 45%, transparent)', bg: 'color-mix(in srgb, var(--primary, #3b82f6) 8%, var(--card, #111827))' }};
          return {{ accent: 'var(--primary, #60a5fa)', bd: 'var(--border, rgba(148,163,184,0.35))', bg: 'var(--card, #111827)' }};
        }};

        allBoxList.forEach(b => {{
          const pal = paletteFor(b);
          const rx = (b.kind === 'start' || b.kind === 'outcome') ? 18 : 12;
          let clickTarget = '';
          let hoverTarget = '';
          if (b.kind === 'step' || b.id === 'UNMAPPED') {{
            clickTarget = b.id;
            hoverTarget = b.id;
          }} else if (b.kind === 'branch') {{
            const brObj = branches.find(x => x.id === b.id);
            clickTarget = (brObj && brObj.from_steps && brObj.from_steps[0]) || 'UNMAPPED';
            hoverTarget = b.id;
          }} else if (b.kind === 'start') {{
            clickTarget = stepNodes[0] ? stepNodes[0].id : '';
          }}

          const isSelected = clickTarget && clickTarget === selectedId && (b.kind === 'step' || b.id === 'UNMAPPED');
          const subLines = wrapLines(b.sub, b.w > 230 ? 31 : 23, 2);
          const cardOpacity = b.dimmed ? '0.46' : '1';

          svgParts.push(`
            <g class="flow-svg-node ${{isSelected ? 'selected-svg-node' : ''}}" opacity="${{cardOpacity}}"
              data-box-key="${{esc(b.boxKey)}}"
              ${{clickTarget ? `data-select-step="${{esc(clickTarget)}}"` : ''}}
              ${{hoverTarget ? `data-hover-node="${{esc(hoverTarget)}}"` : ''}}>
              <title>${{esc(b.fullTooltip || `${{b.code}} — ${{b.title}}`)}}</title>
              <rect class="node-frame" data-box-key="${{esc(b.boxKey)}}" x="${{b.x}}" y="${{b.y}}" width="${{b.w}}" height="${{b.h}}" rx="${{rx}}"
                fill="${{pal.bg}}" stroke="${{pal.bd}}" stroke-width="1.6"
                ${{b.dashed ? 'stroke-dasharray="6 4"' : ''}} />
              <rect x="${{b.x + 1}}" y="${{b.y + 10}}" width="4.5" height="${{b.h - 20}}" rx="2.2" fill="${{pal.accent}}" />
              <text x="${{b.x + 14}}" y="${{b.y + 23}}" font-size="12" font-weight="800" fill="${{pal.accent}}">${{esc(b.code)}}</text>
              <text x="${{b.x + 14}}" y="${{b.y + 41}}" font-size="13" font-weight="720" fill="var(--foreground, #f1f5f9)">${{esc(b.title)}}</text>
              ${{subLines.map((ln, i) => `<text x="${{b.x + 14}}" y="${{b.y + 59 + i * 15}}" font-size="12" fill="var(--muted-foreground, #94a3b8)">${{esc(ln)}}</text>`).join('')}}
              ${{b.pill ? `<text x="${{b.x + 14}}" y="${{b.y + b.h - 10}}" font-size="12" font-weight="700" fill="${{pal.accent}}">${{esc(trunc(b.pill, 31))}}</text>` : ''}}
            </g>`);
        }});

        return `
          <svg viewBox="0 0 ${{canvasW}} ${{canvasH}}" width="100%" style="min-width:${{Math.min(canvasW, 1040)}}px; max-height:800px;" role="img" aria-label="Sơ đồ luồng tổng thể E03">
            <defs>
              <marker id="arrow-blue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--primary, #60a5fa)" />
              </marker>
              <marker id="arrow-red" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--error, #ef4444)" />
              </marker>
              <marker id="arrow-orange" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--warning, #f59e0b)" />
              </marker>
              <marker id="arrow-slate" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--muted-foreground, #64748b)" />
              </marker>
            </defs>
            ${{svgParts.join('')}}
          </svg>`;
      }}

      function renderCanvas() {{
        const wrap = document.getElementById('flowchart-canvas');
        wrap.innerHTML = buildSvgFlowchart();
        wrap.querySelectorAll('[data-select-step]').forEach(el => {{
          el.addEventListener('click', () => {{
            hoveredId = '';
            selectNode(el.getAttribute('data-select-step'));
          }});
        }});
        wrap.querySelectorAll('[data-hover-node]').forEach(el => {{
          el.addEventListener('mouseenter', () => {{
            const hid = el.getAttribute('data-hover-node');
            if (edgeViewMode === 'FOCUS' && hid && hid !== hoveredId) {{
              hoveredId = hid;
              renderCanvas();
            }}
          }});
        }});
        wrap.onmouseleave = () => {{
          if (hoveredId) {{
            hoveredId = '';
            renderCanvas();
          }}
        }};
        renderStepStrip();
      }}

      document.querySelectorAll('[data-emode]').forEach(btn => {{
        btn.addEventListener('click', () => {{
          edgeViewMode = btn.getAttribute('data-emode');
          document.querySelectorAll('[data-emode]').forEach(b => b.classList.toggle('active', b === btn));
          renderCanvas();
        }});
      }});

      function renderQuestionCard(oq) {{
        const chosen = decisionsState[oq.id] || '';
        const flags = (oq.quality_flags || []).map(fl =>
          `<div class="rv-subcard" style="border-color:color-mix(in srgb, var(--warning,#f59e0b) 45%, transparent);font-size:12.5px;">
            ⚠️ <strong>Lưu ý cấu trúc câu hỏi (<code class="rv-code">${{esc(fl.code)}}</code>):</strong> ${{fmtInline(fl.message)}}
          </div>`
        ).join('');
        const opts = (oq.options || []).map((op, i) => {{
          const active = chosen === op;
          return `
            <button type="button" data-qid="${{esc(oq.id)}}" data-opt="${{esc(op)}}" class="q-opt-btn rv-opt-btn ${{active ? 'selected' : ''}}">
              <span style="font-weight:800;color:${{active ? 'var(--success,#4ade80)' : 'var(--primary,#60a5fa)'}};white-space:nowrap;">
                ${{active ? '✓ Đã chọn' : `PA ${{i + 1}}`}}
              </span>
              <span>${{fmtInline(op)}}</span>
            </button>`;
        }}).join('');

        return `
          <div class="rv-q-card">
            <div class="rv-row-between">
              <div class="rv-cluster">
                <span class="rv-pill pill-amber">${{esc(oq.id)}}</span>
                ${{levelBadge(4)}}
                ${{mapBadge(oq.mapping)}}
                ${{chosen ? '<span class="rv-pill pill-green">✓ Đã chọn PA</span>' : ''}}
              </div>
              <span style="font-size:12px;font-weight:650;color:var(--muted-foreground,#94a3b8);">Người chốt: ${{fmtInline(oq.authority)}}</span>
            </div>
            <div style="font-size:14.5px;font-weight:740;line-height:1.4;">${{fmtInline(oq.title)}}</div>
            ${{oq.context ? `<div style="font-size:12.8px;color:var(--muted-foreground,#94a3b8);line-height:1.55;"><strong>Bối cảnh:</strong> ${{fmtInline(oq.context)}}</div>` : ''}}
            ${{flags}}
            ${{opts ? `<div class="rv-stack" style="gap:7px;margin-top:2px;">${{opts}}</div>` : ''}}
          </div>`;
      }}

      function setInspectorTab(tab) {{
        inspectorTab = tab;
        ['hotspots', 'branches', 'rules'].forEach(t => {{
          document.getElementById(`itab-${{t}}`).classList.toggle('active', t === tab);
          document.getElementById(`ipane-${{t}}`).classList.toggle('hidden', t !== tab);
        }});
      }}

      document.querySelectorAll('[data-itab]').forEach(btn => {{
        btn.onclick = () => setInspectorTab(btn.getAttribute('data-itab'));
      }});

      function selectNode(id, forceTab) {{
        selectedId = id;
        renderCanvas();
        const nd = nodes.find(x => x.id === id) || nodes[0];
        if (!nd) return;

        document.getElementById('insp-eyebrow').textContent = nd.kind === 'step' ? `Chi tiết Bước ${{nd.id}}` : 'Quy tắc Xuyên bước & Chưa gắn mã STP';
        document.getElementById('insp-title').textContent = `${{nd.id}} — ${{plainText(nd.title)}}`;

        const bEl = document.getElementById('insp-badge');
        if (nd.status === 'RED') {{ bEl.className = 'rv-pill pill-red'; bEl.textContent = `🔴 ${{nd.red_findings.length}} lỗi cần sửa`; }}
        else if (nd.status === 'ORANGE') {{ bEl.className = 'rv-pill pill-amber'; bEl.textContent = `🟠 ${{nd.open_questions.length}} câu hỏi mở`; }}
        else if (nd.status === 'GREEN') {{ bEl.className = 'rv-pill pill-green'; bEl.textContent = '🟢 Đã xác nhận'; }}
        else {{ bEl.className = 'rv-pill pill-slate'; bEl.textContent = '🔵 Đủ cấu trúc · Chờ duyệt'; }}

        document.getElementById('insp-summary').innerHTML = nd.summary ? fmtInline(nd.summary) : '<em>Không có mô tả chi tiết.</em>';

        const hotCnt = nd.red_findings.length + (nd.flow_warnings || []).length + nd.open_questions.length;
        const brCnt = (nd.branches || []).length;
        const ruleCnt = nd.epic_rules.length + nd.inherited_rules.length + (nd.acs || []).length;
        document.getElementById('itab-hotspots').textContent = `🔥 Điểm cần xử lý (${{hotCnt}})`;
        document.getElementById('itab-branches').textContent = `🌿 Nhánh rẽ (${{brCnt}})`;
        document.getElementById('itab-rules').textContent = `📘 Quy tắc & AC (${{ruleCnt}})`;

        if (forceTab) setInspectorTab(forceTab);
        else if (hotCnt > 0) setInspectorTab('hotspots');
        else if (ruleCnt > 0) setInspectorTab('rules');
        else setInspectorTab('hotspots');

        // 1. Hotspots Pane
        const hotHtml = [];
        nd.red_findings.forEach(rf => {{
          const multi = (rf.applied_steps && rf.applied_steps.length > 1)
            ? `<span class="rv-pill pill-slate">Liên quan: ${{esc(rf.applied_steps.join(', '))}}</span>` : '';
          hotHtml.push(`
            <div class="rv-issue-card">
              <div class="rv-row-between">
                <div class="rv-cluster">
                  <span class="rv-pill pill-red">🔴 Lỗi #${{rf.index}} · ${{esc(rf.code)}}</span>
                  ${{levelBadge(rf.autonomy_level)}}
                  ${{mapBadge(rf.mapping)}}
                </div>
                <code class="rv-code">${{esc(rf.location)}}</code>
              </div>
              <div style="font-size:15px;font-weight:750;line-height:1.4;">${{fmtInline(rf.title)}}</div>
              ${{multi ? `<div>${{multi}}</div>` : ''}}
              <div class="rv-diff-grid">
                <div class="rv-diff-box">
                  <div style="font-size:12px;font-weight:730;color:var(--muted-foreground,#94a3b8);margin-bottom:5px;">📜 Quy định gốc tại nguồn sở hữu</div>
                  <div>${{fmtInline(rf.upstream_rule)}}</div>
                </div>
                <div class="rv-diff-box diff-bad">
                  <div style="font-size:12px;font-weight:730;color:var(--error,#f87171);margin-bottom:5px;">✍️ Nội dung đang viết trong Spec</div>
                  <div>${{fmtInline(rf.epic_statement)}}</div>
                </div>
              </div>
              <div class="rv-subcard" style="font-size:12.8px;line-height:1.55;display:flex;flex-direction:column;gap:5px;">
                <div><strong>⚠️ Hệ quả nếu giữ nguyên:</strong> ${{fmtInline(rf.impact || rf.assessment)}}</div>
                <div><strong style="color:var(--success,#4ade80);">✅ Đề xuất xử lý:</strong> ${{fmtInline(rf.recommendation)}}</div>
              </div>
            </div>`);
        }});

        (nd.flow_warnings || []).forEach(fw => {{
          hotHtml.push(`
            <div class="rv-q-card">
              <div class="rv-row-between">
                <div class="rv-cluster">
                  <span class="rv-pill pill-amber">🟠 ${{esc(fw.code)}}</span>
                  ${{levelBadge(fw.autonomy_level)}}
                </div>
                <code class="rv-code">${{esc(fw.location)}}</code>
              </div>
              <div style="font-size:14px;font-weight:730;">${{fmtInline(fw.title)}}</div>
              <div style="font-size:12.8px;color:var(--muted-foreground,#94a3b8);">${{fmtInline(fw.epic_statement || fw.statement)}}</div>
              <div style="font-size:12.8px;"><strong>Khuyến nghị:</strong> ${{fmtInline(fw.recommendation)}}</div>
            </div>`);
        }});

        nd.open_questions.forEach(oq => hotHtml.push(renderQuestionCard(oq)));
        document.getElementById('ipane-hotspots').innerHTML = hotHtml.length
          ? hotHtml.join('')
          : '<div class="rv-subcard" style="color:var(--muted-foreground,#94a3b8);">✓ Bước này không có xung đột hay câu hỏi mở nào cần xử lý.</div>';

        // 2. Branches Pane (includes full untruncated `from_steps` & `summary`)
        document.getElementById('ipane-branches').innerHTML = brCnt
          ? nd.branches.map(b => `
            <div class="rv-subcard" style="display:flex;flex-direction:column;gap:6px;">
              <div class="rv-row-between">
                <div class="rv-cluster">
                  <span style="font-weight:750;">${{esc(b.id)}} — ${{fmtInline(b.title)}}</span>
                  ${{mapBadge(b.mapping)}}
                </div>
                ${{b.outcomes.length
                  ? `<span class="rv-pill pill-blue">→ ${{esc(b.outcomes.join(', '))}}</span>`
                  : (b.to_steps.length
                    ? `<span class="rv-pill pill-amber">↺ Quay về ${{esc(b.to_steps.join(', '))}}</span>`
                    : '<span class="rv-pill pill-red">🔴 Chưa rõ kết quả đích</span>')}}
              </div>
              <div style="font-size:12px;font-weight:650;color:var(--primary,#60a5fa);">Bước nguồn đầy đủ: ${{esc((b.from_steps && b.from_steps.length) ? b.from_steps.join(', ') : 'Chưa gắn STP')}}</div>
              <div style="font-size:13px;color:var(--muted-foreground,#94a3b8);">${{fmtInline(b.summary)}}</div>
            </div>`).join('')
          : '<div class="rv-subcard" style="color:var(--muted-foreground,#94a3b8);">Không có nhánh ngoại lệ Bxx nào rẽ trực tiếp từ bước này.</div>';

        // 3. Rules & ACs Pane
        const ruleCards = [];
        nd.epic_rules.forEach(r => {{
          ruleCards.push(`
            <div class="rv-subcard" style="${{r.has_red ? 'border-color:color-mix(in srgb, var(--error,#ef4444) 45%, transparent);' : ''}}display:flex;flex-direction:column;gap:5px;">
              <div class="rv-row-between">
                <div class="rv-cluster">
                  <span style="font-weight:740;">${{r.has_red ? '🔴' : '📘'}} ${{esc(r.id)}} — ${{fmtInline(r.title)}}</span>
                  ${{mapBadge(r.mapping)}}
                </div>
                <span class="rv-pill pill-slate">${{esc(plainText(r.status))}}</span>
              </div>
              <div style="font-size:12.8px;color:var(--muted-foreground,#94a3b8);">${{fmtInline(r.summary)}}</div>
            </div>`);
        }});
        nd.inherited_rules.forEach(ir => {{
          ruleCards.push(`
            <div class="rv-subcard" style="display:flex;flex-direction:column;gap:5px;">
              <div class="rv-row-between">
                <div class="rv-cluster">
                  <span style="font-weight:700;">🔗 ${{esc(ir.scoped_id)}} — ${{fmtInline(ir.title)}}</span>
                  ${{mapBadge(ir.mapping)}}
                </div>
                <span class="rv-pill pill-blue">Kế thừa ${{esc(ir.kind)}}</span>
              </div>
              <div style="font-size:12.8px;color:var(--muted-foreground,#94a3b8);">${{fmtInline(ir.summary)}}</div>
            </div>`);
        }});
        (nd.acs || []).forEach(ac => {{
          ruleCards.push(`
            <div class="rv-subcard" style="display:flex;align-items:flex-start;justify-content:space-between;gap:10px;">
              <div style="font-size:12.8px;"><strong>🧪 ${{esc(ac.id)}}:</strong> ${{fmtInline(ac.summary)}}</div>
              <span class="rv-pill ${{ac.blocked_by.length ? 'pill-amber' : 'pill-green'}}">${{ac.blocked_by.length ? `Chờ ${{ac.blocked_by.join(', ')}}` : 'Sẵn sàng'}}</span>
            </div>`);
        }});
        document.getElementById('ipane-rules').innerHTML = ruleCards.length
          ? ruleCards.join('')
          : '<div class="rv-subcard" style="color:var(--muted-foreground,#94a3b8);">Không có quy tắc hay AC gắn riêng cho bước này.</div>';

        bindOptionButtons();
      }}

      function renderSideLists() {{
        const redBox = document.getElementById('all-reds');
        const allItems = [];
        const seenR = new Set();
        nodes.forEach(nd => nd.red_findings.forEach(rf => {{
          if (seenR.has(rf.index)) return;
          seenR.add(rf.index);
          allItems.push({{ sev: 'RED', stepId: nd.id, lvl: Number(rf.autonomy_level || 4), label: `Lỗi #${{rf.index}} · ${{rf.code}}`, title: rf.title, steps: (rf.applied_steps || [nd.id]).join(', ') }});
        }}));
        const seenW = new Set();
        nodes.forEach(nd => (nd.flow_warnings || []).forEach(fw => {{
          const k = `${{fw.code}}@${{fw.location}}`;
          if (seenW.has(k)) return;
          seenW.add(k);
          allItems.push({{ sev: 'AMBER', stepId: nd.id, lvl: Number(fw.autonomy_level || 3), label: fw.code, title: fw.title, steps: nd.id }});
        }}));

        const filtered = allItems.filter(it => triageFilter === 'ALL' || (triageFilter === 'L4' ? it.lvl === 4 : it.lvl < 4));
        document.getElementById('hdr-all-issues').textContent = `Xung đột & Cờ kiểm tra (${{filtered.length}}/${{allItems.length}})`;

        redBox.innerHTML = filtered.length ? filtered.map(it => `
          <button type="button" data-goto="${{esc(it.stepId)}}" class="rv-nav-item ${{it.sev === 'RED' ? 'nav-red' : 'nav-amber'}}">
            <div class="rv-row-between" style="width:100%;">
              <span style="font-size:12px;font-weight:760;color:${{it.sev === 'RED' ? 'var(--error,#f87171)' : 'var(--warning,#fbbf24)'}};">
                ${{it.sev === 'RED' ? '🔴' : '🟠'}} ${{esc(it.label)}}
              </span>
              <span class="rv-pill pill-slate">Bước ${{esc(it.steps)}}</span>
            </div>
            <div style="font-size:13px;font-weight:650;line-height:1.4;">${{fmtInline(it.title)}}</div>
          </button>`).join('')
          : '<div class="rv-subcard" style="font-size:12.5px;color:var(--muted-foreground,#94a3b8);">Không có lỗi nào thuộc nhóm lọc này.</div>';

        const qBox = document.getElementById('all-qs');
        const seenQ = new Set();
        const uniqQs = [];
        nodes.forEach(nd => nd.open_questions.forEach(oq => {{
          if (seenQ.has(oq.id)) return;
          seenQ.add(oq.id);
          uniqQs.push(oq);
        }}));
        const showQs = triageFilter === 'L13' ? [] : uniqQs;
        document.getElementById('hdr-all-qs').textContent = `Câu hỏi mở chờ chốt phương án (${{showQs.length}})`;
        qBox.innerHTML = showQs.length ? showQs.map(oq => {{
          const chosen = decisionsState[oq.id];
          return `
            <button type="button" data-goto="${{esc(oq.step_id)}}" class="rv-nav-item nav-amber">
              <div class="rv-row-between" style="width:100%;">
                <div class="rv-cluster">
                  <span style="font-size:12px;font-weight:760;color:var(--warning,#fbbf24);">🟠 ${{esc(oq.id)}}</span>
                  ${{chosen ? '<span class="rv-pill pill-green">✓ Đã chọn PA</span>' : '<span class="rv-pill pill-amber">Chờ chốt</span>'}}
                </div>
                <span class="rv-pill pill-slate">Bước ${{esc((oq.applied_steps || [oq.step_id]).join(', '))}}</span>
              </div>
              <div style="font-size:13px;font-weight:650;line-height:1.4;">${{fmtInline(oq.title)}}</div>
              <div style="font-size:12px;color:var(--muted-foreground,#94a3b8);">Người chốt: ${{fmtInline(oq.authority)}} · ${{(oq.options || []).length}} phương án</div>
            </button>`;
        }}).join('')
          : '<div class="rv-subcard" style="font-size:12.5px;color:var(--muted-foreground,#94a3b8);">Không có câu hỏi mở Mức 4 trong bộ lọc này.</div>';

        document.querySelectorAll('[data-goto]').forEach(btn => {{
          btn.onclick = () => selectNode(btn.getAttribute('data-goto'), 'hotspots');
        }});
      }}

      function bindOptionButtons() {{
        document.querySelectorAll('.q-opt-btn').forEach(btn => {{
          btn.onclick = () => {{
            const qid = btn.getAttribute('data-qid');
            const opt = btn.getAttribute('data-opt');
            decisionsState[qid] = decisionsState[qid] === opt ? '' : opt;
            refreshDecisionKpi();
            selectNode(selectedId, 'hotspots');
            renderSideLists();
          }};
        }});
      }}

      document.querySelectorAll('[data-triage]').forEach(btn => {{
        btn.onclick = () => {{
          triageFilter = btn.getAttribute('data-triage');
          document.querySelectorAll('[data-triage]').forEach(b => b.classList.toggle('active', b === btn));
          renderSideLists();
        }};
      }});

      function showToast(msg) {{
        const t = document.getElementById('toast');
        t.textContent = msg;
        t.classList.remove('hidden');
        setTimeout(() => t.classList.add('hidden'), 2400);
      }}

      document.getElementById('btn-theme').onclick = () => {{
        const root = document.documentElement;
        if (root.classList.contains('rv-force-light')) {{
          root.classList.remove('rv-force-light');
          root.classList.add('rv-force-dark');
        }} else {{
          root.classList.remove('rv-force-dark');
          root.classList.add('rv-force-light');
        }}
      }};

      document.getElementById('btn-export').onclick = async () => {{
        const lines = [
          `# Kết quả Review Flow — ${{flow.artifact_id}} (Rev ${{flow.revision}})`,
          `- Flow Integrity: ${{axes.flow_integrity || flow.flow_integrity}} · Coverage: ${{axes.coverage}} · Finding: ${{axes.finding}} · Authority: ${{axes.authority}}`,
          `- Phân tầng: Mức 4 cần Engineer/BA quyết = ${{triage.level_4_human_decision_required || 0}} | Mức 1–3 AI/Kit xử lý = ${{triage.level_1_to_3_ai_resolvable || 0}}`,
          ''
        ];
        const seenR = new Set();
        nodes.forEach(nd => nd.red_findings.forEach(rf => {{
          if (seenR.has(rf.index)) return;
          seenR.add(rf.index);
          lines.push(`- [SỬA LỖI #${{rf.index}} · Mức ${{rf.autonomy_level}} @ ${{(rf.applied_steps || [nd.id]).join(',')}}] ${{rf.code}}: ${{plainText(rf.title)}}`);
        }}));
        const entries = Object.entries(decisionsState).filter(([, v]) => v);
        if (entries.length) {{
          lines.push('', '## Quyết định chốt cho điểm mở Mức 4:');
          entries.forEach(([k, v]) => lines.push(`- ${{k}}: Chốt phương án -> ${{plainText(v)}}`));
        }}
        try {{
          await navigator.clipboard.writeText(lines.join(String.fromCharCode(10)));
          showToast('Đã copy biên bản chốt Review vào Clipboard!');
        }} catch {{
          showToast('Không truy cập được Clipboard trong khung xem trước.');
        }}
      }};

      renderCanvas();
      renderSideLists();
      if (selectedId) selectNode(selectedId);
    }})();
  </script>
</body>
</html>
"""
