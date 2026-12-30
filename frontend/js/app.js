// Neşeligelecek — Unified B2B/B2C Marketplace, AI Scope Engine & SaaS Application
const STATE = {
  lang: "tr",
  currency: "USD",
  rates: { USD: { s: "$", r: 1 }, EUR: { s: "€", r: 0.92 }, TRY: { s: "₺", r: 38.5 } },
  view: "dashboard",
  filters: { vertical: "all", region: "all", segment: "all", q: "" },
  listings: [],
  orders: [],
  proposals: [],
  currentProposal: null,
  settings: {},
};

const PRESETS = {
  trade_mp: {
    project_name: "EuroMENA B2B Export Marketplace & Trade Finance SaaS",
    client_name: "Anatolia Global Trade A.Ş.",
    business_model: "B2B/B2C Marketplace & SaaS",
    region_scope: "global",
    delivery_speed: "standard",
    platforms: ["web", "ai_agent", "admin_panel", "erp_api"],
    compliance: ["KVKK", "GDPR", "Multi-Currency"],
    description:
      "Türkiye, Almanya ve MENA bölgesi üreticilerini global B2B alıcılarla buluşturan; RFQ teklif akışı, GTİP gümrük ve lojistik maliyet hesaplama, çoklu para birimi ödeme ve AI tedarikçi eşleştirme içeren 4 dilli pazaryeri ve SaaS yönetim platformu.",
  },
  edu_crm: {
    project_name: "EduBridge Global Admissions, Visa & AI Scholarship Portal",
    client_name: "Neşeligelecek Education Group",
    business_model: "EdTech LMS & Admissions Portal",
    region_scope: "international",
    delivery_speed: "fast_mvp",
    platforms: ["web", "ai_agent", "admin_panel", "mobile"],
    compliance: ["KVKK", "GDPR"],
    description:
      "Yurt içi ve yurt dışı üniversite kabul, burs eşleştirme, vize evrak kontrolü, öğrenci/veli mobil uygulaması ve kurumsal eğitim akademileri için canlı LMS modülü içeren çok dilli EdTech SaaS platformu.",
  },
  ai_erp: {
    project_name: "Enterprise Autonomous AI Agent & Multi-ERP Orchestrator",
    client_name: "Bosphorus Industrial Holding",
    business_model: "AI Agent & Automation Platform",
    region_scope: "global",
    delivery_speed: "enterprise",
    platforms: ["web", "ai_agent", "admin_panel", "erp_api"],
    compliance: ["KVKK", "GDPR", "ISO 27001", "Multi-Currency"],
    description:
      "SAP, Logo ve Salesforce ile entegre çalışan; kurumsal bilgi bankasından RAG ile yanıt üreten, otomatik teklif ve tedarik siparişi oluşturan yüksek güvenlikli çok dilli AI ajan ve analitik yönetim platformu.",
  },
};

function t(key) {
  const dict = window.NESELIGELECEK_I18N[STATE.lang] || window.NESELIGELECEK_I18N.tr;
  return dict[key] || window.NESELIGELECEK_I18N.tr[key] || key;
}

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function fmtMoney(amountUsd, overrideCurrency = null) {
  const cur = overrideCurrency || STATE.currency;
  const cfg = STATE.rates[cur] || STATE.rates.USD;
  const val = Math.round((Number(amountUsd) || 0) * cfg.r);
  return `${cfg.s}${val.toLocaleString("en-US")}`;
}

function fmtRawCurrency(amount, currencyCode) {
  const cfg = STATE.rates[currencyCode] || STATE.rates.USD;
  return `${cfg.s}${Math.round(Number(amount) || 0).toLocaleString("en-US")}`;
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), 3400);
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `HTTP ${res.status}`);
  }
  return res.json();
}

// ---------- Language & Theme ----------
function applyTranslations() {
  const dict = window.NESELIGELECEK_I18N[STATE.lang] || window.NESELIGELECEK_I18N.tr;
  document.documentElement.lang = STATE.lang;
  document.documentElement.dir = dict.dir || "ltr";

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    if (dict[key]) el.textContent = dict[key];
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const key = el.getAttribute("data-i18n-placeholder");
    if (dict[key]) el.setAttribute("placeholder", dict[key]);
  });

  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.lang === STATE.lang);
  });

  updateRoleBadge();
  renderCurrentView();
}

function updateRoleBadge() {
  const role = STATE.settings.active_role || "super_admin";
  const map = {
    super_admin: { key: "role_super_admin", abbr: "SA" },
    b2b_buyer: { key: "role_b2b_buyer", abbr: "B2B" },
    b2c_user: { key: "role_b2c_user", abbr: "B2C" },
    supplier: { key: "role_supplier", abbr: "SP" },
  };
  const info = map[role] || map.super_admin;
  document.getElementById("activeRoleLabel").textContent = t(info.key);
  document.getElementById("roleAvatar").textContent = info.abbr;
}

// ---------- Navigation ----------
function switchView(viewName) {
  STATE.view = viewName;
  document.querySelectorAll(".view-panel").forEach((p) => p.classList.remove("active"));
  const target = document.getElementById(`view-${viewName}`);
  if (target) target.classList.add("active");

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });

  document.getElementById("sidebar").classList.remove("open");
  renderCurrentView();
}

function renderCurrentView() {
  if (STATE.view === "dashboard") loadDashboard();
  else if (STATE.view === "marketplace") loadMarketplace();
  else if (STATE.view === "ai-scope") loadProposalsHistory();
  else if (STATE.view === "orders") loadOrders();
  else if (STATE.view === "settings") loadSettings();
}

// ---------- 1. Executive SaaS Dashboard ----------
async function loadDashboard() {
  const data = await api("/api/dashboard/summary");
  const k = data.kpis;
  document.getElementById("kpiGrid").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-top">
        <span class="kpi-label">${esc(t("kpi_gmv"))}</span>
        <span class="kpi-icon" style="background:var(--primary-soft);color:var(--primary);">💎</span>
      </div>
      <div class="kpi-value">${fmtMoney(k.total_gmv_usd)}</div>
      <div class="kpi-foot">+24.8% YoY • Multi-Currency</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-top">
        <span class="kpi-label">${esc(t("kpi_listings"))}</span>
        <span class="kpi-icon" style="background:var(--cyan-soft);color:var(--cyan);">🌐</span>
      </div>
      <div class="kpi-value">${k.total_listings}</div>
      <div class="kpi-foot">${k.global_reach_pct}% ${esc(t("kpi_global_reach"))}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-top">
        <span class="kpi-label">${esc(t("kpi_active_orders"))}</span>
        <span class="kpi-icon" style="background:var(--emerald-soft);color:var(--emerald);">📦</span>
      </div>
      <div class="kpi-value">${k.active_orders} <span style="font-size:14px;color:var(--text-muted);">/ ${k.total_orders}</span></div>
      <div class="kpi-foot">B2B &amp; B2C Live Pipeline</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-top">
        <span class="kpi-label">${esc(t("kpi_proposals"))}</span>
        <span class="kpi-icon" style="background:var(--amber-soft);color:var(--amber);">⚡</span>
      </div>
      <div class="kpi-value">${k.total_proposals}</div>
      <div class="kpi-foot">AI Architecture &amp; Pricing</div>
    </div>
  `;

  // Vertical GMV bars
  const gmv = data.by_vertical.gmv_usd;
  const maxGmv = Math.max(1, gmv.education, gmv.trade, gmv.software);
  const verticals = [
    { key: "trade", label: t("vertical_trade"), color: "linear-gradient(90deg,#f59e0b,#ea580c)" },
    { key: "software", label: t("vertical_software"), color: "linear-gradient(90deg,#4f46e5,#06b6d4)" },
    { key: "education", label: t("vertical_education"), color: "linear-gradient(90deg,#10b981,#059669)" },
  ];
  document.getElementById("verticalGmvBars").innerHTML = verticals
    .map((v) => {
      const val = gmv[v.key] || 0;
      const pct = Math.max(8, Math.round((val / maxGmv) * 100));
      return `
        <div class="bar-row">
          <div class="bar-head">
            <span>${esc(v.label)}</span>
            <span>${fmtMoney(val)}</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%;background:${v.color};"></div></div>
        </div>`;
    })
    .join("");

  // Vertical Mix Stats
  const lst = data.by_vertical.listings;
  const ord = data.by_vertical.orders;
  document.getElementById("verticalMixStats").innerHTML = `
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;">
      <div class="arch-item" style="text-align:center;">
        <div class="badge badge-edu" style="margin-bottom:8px;">🎓 ${esc(t("short_education"))}</div>
        <div style="font-size:22px;font-weight:800;">${lst.education}</div>
        <div style="font-size:11.5px;color:var(--text-muted);">${ord.education} active reqs</div>
      </div>
      <div class="arch-item" style="text-align:center;">
        <div class="badge badge-trade" style="margin-bottom:8px;">🚢 ${esc(t("short_trade"))}</div>
        <div style="font-size:22px;font-weight:800;">${lst.trade}</div>
        <div style="font-size:11.5px;color:var(--text-muted);">${ord.trade} active RFQs</div>
      </div>
      <div class="arch-item" style="text-align:center;">
        <div class="badge badge-sw" style="margin-bottom:8px;">⚡ ${esc(t("short_software"))}</div>
        <div style="font-size:22px;font-weight:800;">${lst.software}</div>
        <div style="font-size:11.5px;color:var(--text-muted);">${ord.software} contracts</div>
      </div>
    </div>
    <div style="margin-top:14px;padding:12px;border-radius:10px;background:var(--primary-soft);font-size:12.5px;color:var(--primary);font-weight:600;">
      🌍 TR • EN • DE • AR (RTL) Multi-Region SaaS Active
    </div>
  `;

  // Recent Orders
  document.getElementById("dashRecentOrders").innerHTML = data.recent_orders
    .map(
      (o) => `
      <tr>
        <td>
          <div style="font-weight:700;">${esc(o.title)}</div>
          <div style="font-size:11.5px;color:var(--text-muted);">${esc(o.order_code)} • ${esc(o.customer_name)}</div>
        </td>
        <td style="font-weight:700;">${fmtMoney(o.amount_usd)}</td>
        <td><span class="badge badge-neutral">${esc(t("status_" + o.status))}</span></td>
      </tr>`
    )
    .join("");

  // Recent AI Proposals
  const propsEl = document.getElementById("dashRecentProposals");
  if (!data.recent_proposals.length) {
    propsEl.innerHTML = `<div style="padding:24px;text-align:center;color:var(--text-muted);font-size:13px;">
      ${esc(t("dash_no_proposals"))}<br/><br/>
      <button class="btn btn-primary btn-sm" onclick="switchView('ai-scope')">⚡ ${esc(t("cta_new_scope"))}</button>
    </div>`;
  } else {
    propsEl.innerHTML = data.recent_proposals
      .map(
        (p) => `
        <div class="arch-item" style="margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;cursor:pointer;" onclick="openSavedProposal(${p.id})">
          <div>
            <div style="font-weight:700;font-size:13.5px;">${esc(p.project_name)}</div>
            <div style="font-size:11.5px;color:var(--text-muted);">${esc(p.proposal_code)} • ${p.estimated_weeks} ${esc(t("weeks_label"))} • Score ${p.complexity_score}/100</div>
          </div>
          <div style="text-align:end;">
            <div style="font-weight:800;color:var(--primary);">${fmtRawCurrency(p.budget_optimal, p.currency)}</div>
            <span class="badge ${p.status === "converted" ? "badge-verified" : "badge-neutral"}">${esc(p.status)}</span>
          </div>
        </div>`
      )
      .join("");
  }
}

// ---------- 2. B2B / B2C Marketplace ----------
async function loadMarketplace() {
  const params = new URLSearchParams();
  if (STATE.filters.vertical !== "all") params.set("vertical", STATE.filters.vertical);
  if (STATE.filters.region !== "all") params.set("region_scope", STATE.filters.region);
  if (STATE.filters.segment !== "all") params.set("segment", STATE.filters.segment);
  if (STATE.filters.q.trim()) params.set("q", STATE.filters.q.trim());

  const data = await api(`/api/listings?${params.toString()}`);
  STATE.listings = data.items || [];
  renderMarketplaceCards();
}

function renderMarketplaceCards() {
  const grid = document.getElementById("marketplaceGrid");
  if (!STATE.listings.length) {
    grid.innerHTML = `<div class="card" style="grid-column:1/-1;text-align:center;padding:42px;color:var(--text-muted);">No matching listings found.</div>`;
    return;
  }

  const titleKey = `title_${STATE.lang}`;
  const sumKey = `summary_${STATE.lang}`;

  grid.innerHTML = STATE.listings
    .map((item) => {
      const vBadge =
        item.vertical === "education"
          ? `<span class="badge badge-edu">🎓 ${esc(t("short_education"))}</span>`
          : item.vertical === "trade"
          ? `<span class="badge badge-trade">🚢 ${esc(t("short_trade"))}</span>`
          : `<span class="badge badge-sw">⚡ ${esc(t("short_software"))}</span>`;

      const title = item[titleKey] || item.title_tr;
      const summary = item[sumKey] || item.summary_tr;
      const unitLabel = t(`unit_${item.pricing_unit}`) || `/ ${item.pricing_unit}`;

      return `
        <article class="listing-card">
          <div class="badge-row">
            <div style="display:flex;gap:6px;flex-wrap:wrap;">
              ${vBadge}
              <span class="badge badge-neutral">${esc(item.segment)}</span>
            </div>
            <div style="display:flex;gap:6px;">
              <span class="badge badge-verified">✓ ${esc(t("badge_verified"))}</span>
              <span class="badge badge-sw">${item.ai_match_score}% ${esc(t("badge_ai_match"))}</span>
            </div>
          </div>

          <h3 class="listing-title">${esc(title)}</h3>
          <p class="listing-summary">${esc(summary)}</p>

          <div class="tags-wrap">
            ${(item.tags || []).slice(0, 4).map((tg) => `<span class="tag-chip">${esc(tg)}</span>`).join("")}
          </div>

          <div class="listing-meta">
            <span>📍 ${esc(item.country)}</span>
            <span>🏢 ${esc(item.provider_name)}</span>
          </div>

          <div class="listing-footer">
            <div class="price-block">
              <span class="price-val">${fmtMoney(item.price_usd)}</span>
              <span class="price-unit">${esc(unitLabel)}</span>
            </div>
            <button class="btn btn-primary btn-sm" onclick="openRfqModal(${item.id})">${esc(t("btn_apply_rfq"))}</button>
          </div>
        </article>`;
    })
    .join("");
}

function openRfqModal(listingId) {
  const item = STATE.listings.find((l) => l.id === listingId);
  if (!item) return;
  const titleKey = `title_${STATE.lang}`;
  document.getElementById("rfqListingId").value = item.id;
  document.getElementById("rfqVertical").value = item.vertical;
  document.getElementById("rfqSegment").value = item.segment;
  document.getElementById("rfqRegion").value = item.region_scope;
  document.getElementById("rfqAmountUsd").value = item.price_usd;
  document.getElementById("rfqTitle").value = item[titleKey] || item.title_tr;
  document.getElementById("rfqModal").classList.add("open");
}

function closeModal(id) {
  document.getElementById(id).classList.remove("open");
}

// ---------- 3. AI Software Scope & Proposal Engine ----------
function applyPreset(key) {
  const p = PRESETS[key];
  if (!p) return;
  document.getElementById("scopeProjectName").value = p.project_name;
  document.getElementById("scopeClientName").value = p.client_name;
  document.getElementById("scopeModel").value = p.business_model;
  document.getElementById("scopeRegion").value = p.region_scope;
  document.getElementById("scopeSpeed").value = p.delivery_speed;
  document.getElementById("scopeDescription").value = p.description;

  document.querySelectorAll("#platformChips .select-chip").forEach((c) => {
    c.classList.toggle("selected", p.platforms.includes(c.dataset.val));
  });
  document.querySelectorAll("#complianceChips .select-chip").forEach((c) => {
    c.classList.toggle("selected", p.compliance.includes(c.dataset.val));
  });
}

function getSelectedChips(containerId) {
  return Array.from(document.querySelectorAll(`#${containerId} .select-chip.selected`)).map((el) => el.dataset.val);
}

async function handleGenerateScope(e) {
  e.preventDefault();
  const btn = document.getElementById("generateScopeBtn");
  const prevHtml = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = `⏳ ${esc(t("ai_btn_generating"))}`;

  try {
    const payload = {
      project_name: document.getElementById("scopeProjectName").value.trim(),
      client_name: document.getElementById("scopeClientName").value.trim(),
      business_model: document.getElementById("scopeModel").value,
      region_scope: document.getElementById("scopeRegion").value,
      delivery_speed: document.getElementById("scopeSpeed").value,
      platforms: getSelectedChips("platformChips"),
      compliance: getSelectedChips("complianceChips"),
      description: document.getElementById("scopeDescription").value.trim(),
      currency: STATE.currency,
      language: STATE.lang,
    };
    const data = await api("/api/ai/software-scope", { method: "POST", body: JSON.stringify(payload) });
    STATE.currentProposal = data.proposal;
    renderProposalResult(data.proposal);
    await loadProposalsHistory();
  } catch (err) {
    showToast("Error: " + err.message);
  } finally {
    btn.disabled = false;
    btn.innerHTML = prevHtml;
  }
}

function renderProposalResult(p) {
  const container = document.getElementById("proposalOutputContainer");
  const totalWeeks = Math.max(1, p.estimated_weeks || 8);
  const converted = p.status === "converted";

  container.innerHTML = `
    <div class="proposal-hero">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;">
        <div>
          <div style="display:flex;gap:8px;align-items:center;margin-bottom:6px;flex-wrap:wrap;">
            <span class="badge" style="background:rgba(6,182,212,0.22);color:#67e8f9;">${esc(p.proposal_code || "AI-SCOPE")}</span>
            <span class="badge" style="background:rgba(255,255,255,0.12);color:#e2e8f0;">${esc(p.region_display || p.region_scope)}</span>
            <span class="badge" style="background:rgba(16,185,129,0.22);color:#6ee7b7;">${esc(p.risk_label)}</span>
          </div>
          <h2 style="font-size:21px;font-weight:800;">${esc(p.project_name)}</h2>
          <div style="font-size:13px;color:#cbd5e1;margin-top:3px;">${esc(p.client_name)} • ${esc(p.business_model)}</div>
        </div>
        <div class="no-print" style="display:flex;gap:8px;flex-wrap:wrap;">
          <button class="btn btn-secondary btn-sm" onclick="window.print()">🖨 ${esc(t("ai_btn_print"))}</button>
          <button class="btn btn-success btn-sm" id="convertPropBtn" ${converted ? "disabled" : ""} onclick="convertProposal(${p.id})">
            ${converted ? "✓ Converted" : "🚀 " + esc(t("ai_btn_convert"))}
          </button>
        </div>
      </div>

      <div class="proposal-metrics">
        <div class="p-metric">
          <div class="p-metric-lbl">${esc(t("ai_res_complexity"))}</div>
          <div class="p-metric-val">${p.complexity_score} / 100</div>
        </div>
        <div class="p-metric">
          <div class="p-metric-lbl">${esc(t("ai_res_duration"))}</div>
          <div class="p-metric-val">${p.estimated_weeks} ${esc(t("weeks_label"))}</div>
        </div>
        <div class="p-metric">
          <div class="p-metric-lbl">${esc(t("ai_res_hours"))}</div>
          <div class="p-metric-val">${p.total_engineering_hours} ${esc(t("hours_label"))}</div>
        </div>
        <div class="p-metric">
          <div class="p-metric-lbl">${esc(t("ai_res_optimal"))}</div>
          <div class="p-metric-val" style="color:#67e8f9;">${fmtRawCurrency(p.budget.optimal, p.currency)}</div>
        </div>
        <div class="p-metric">
          <div class="p-metric-lbl">${esc(t("ai_res_opex"))}</div>
          <div class="p-metric-val">${fmtRawCurrency(p.budget.monthly_opex, p.currency)}/mo</div>
        </div>
      </div>
    </div>

    <div class="card" style="margin-bottom:16px;">
      <div class="card-title">${esc(t("ai_res_exec"))}</div>
      <p style="font-size:14px;color:var(--text-secondary);line-height:1.65;">${esc(p.executive_summary)}</p>
    </div>

    <div class="card" style="margin-bottom:16px;">
      <div class="card-title">${esc(t("ai_res_budget_tiers"))}</div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;">
        <div class="arch-item">
          <div class="arch-layer">${esc(t("ai_tier_min"))}</div>
          <div style="font-size:21px;font-weight:800;margin-top:4px;">${fmtRawCurrency(p.budget.min, p.currency)}</div>
        </div>
        <div class="arch-item" style="border-color:var(--primary);background:var(--primary-soft);">
          <div class="arch-layer">${esc(t("ai_tier_opt"))} ★</div>
          <div style="font-size:22px;font-weight:800;color:var(--primary);margin-top:4px;">${fmtRawCurrency(p.budget.optimal, p.currency)}</div>
        </div>
        <div class="arch-item">
          <div class="arch-layer">${esc(t("ai_tier_ent"))}</div>
          <div style="font-size:21px;font-weight:800;margin-top:4px;">${fmtRawCurrency(p.budget.enterprise, p.currency)}</div>
        </div>
      </div>
    </div>

    <div class="card" style="margin-bottom:16px;">
      <div class="card-title">${esc(t("ai_res_arch"))}</div>
      <div class="arch-grid">
        ${(p.architecture || [])
          .map(
            (a) => `
          <div class="arch-item">
            <div class="arch-layer">${esc(a.layer)}</div>
            <div class="arch-stack">${esc(a.stack)}</div>
            <div class="arch-reason">${esc(a.reason)}</div>
          </div>`
          )
          .join("")}
      </div>
    </div>

    <div class="card" style="margin-bottom:16px;">
      <div class="card-title">${esc(t("ai_res_roadmap"))}</div>
      ${(p.roadmap || [])
        .map((r) => {
          const leftPct = Math.round(((r.start_week - 1) / totalWeeks) * 100);
          const widthPct = Math.max(18, Math.round((r.duration_weeks / totalWeeks) * 100));
          const safeLeft = Math.min(leftPct, 100 - Math.min(100, widthPct));
          const barLabel =
            r.duration_weeks === 1
              ? `W${r.start_week} (1w)`
              : `W${r.start_week}-W${r.start_week + r.duration_weeks - 1} (${r.duration_weeks}w)`;
          return `
            <div class="gantt-row">
              <div>
                <div style="font-size:12.5px;font-weight:700;">${esc(r.phase)}</div>
                <div style="font-size:11px;color:var(--text-muted);">${esc(r.deliverable)}</div>
              </div>
              <div class="gantt-track">
                <div class="gantt-bar" style="inset-inline-start:${safeLeft}%;width:${Math.min(100 - safeLeft, widthPct)}%;">
                  ${barLabel}
                </div>
              </div>
            </div>`;
        })
        .join("")}
    </div>

    <div class="grid-equal-2">
      <div class="card">
        <div class="card-title">${esc(t("ai_res_wbs"))}</div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>${esc(t("col_module"))}</th><th>${esc(t("col_cat"))}</th><th>${esc(t("col_effort"))}</th></tr>
            </thead>
            <tbody>
              ${(p.modules || [])
                .map(
                  (m) => `
                <tr>
                  <td style="font-weight:600;">${esc(m.name)}</td>
                  <td><span class="badge badge-neutral">${esc(m.category)}</span></td>
                  <td style="font-weight:700;">${m.hours}h</td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-title">${esc(t("ai_res_team"))}</div>
        <div class="table-wrap" style="margin-bottom:16px;">
          <table>
            <thead><tr><th>${esc(t("col_role"))}</th><th>${esc(t("col_qty"))}</th><th>${esc(t("col_alloc"))}</th></tr></thead>
            <tbody>
              ${(p.team || [])
                .map(
                  (tm) => `
                <tr>
                  <td style="font-weight:600;">${esc(tm.role)}</td>
                  <td>${tm.count}</td>
                  <td><span class="badge badge-sw">${esc(tm.allocation)}</span></td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
        <div class="card-title">${esc(t("ai_res_recs"))}</div>
        <ul style="padding-inline-start:18px;font-size:13px;color:var(--text-secondary);display:flex;flex-direction:column;gap:7px;">
          ${(p.recommendations || []).map((rec) => `<li>${esc(rec)}</li>`).join("")}
        </ul>
      </div>
    </div>
  `;
}

async function loadProposalsHistory() {
  const data = await api("/api/proposals");
  STATE.proposals = data.items || [];
  const listEl = document.getElementById("savedProposalsList");
  if (!STATE.proposals.length) {
    listEl.innerHTML = `<div style="font-size:12px;color:var(--text-muted);">—</div>`;
    return;
  }
  listEl.innerHTML = STATE.proposals
    .slice(0, 6)
    .map(
      (p) => `
      <div class="arch-item" style="margin-bottom:8px;cursor:pointer;display:flex;justify-content:space-between;align-items:center;" onclick="openSavedProposal(${p.id})">
        <div>
          <div style="font-size:12.5px;font-weight:700;">${esc(p.project_name)}</div>
          <div style="font-size:11px;color:var(--text-muted);">${esc(p.proposal_code)} • ${p.estimated_weeks}w</div>
        </div>
        <span style="font-weight:800;font-size:12.5px;color:var(--primary);">${fmtRawCurrency(p.budget_optimal, p.currency)}</span>
      </div>`
    )
    .join("");
}

async function openSavedProposal(id) {
  if (!STATE.proposals.length) {
    const data = await api("/api/proposals");
    STATE.proposals = data.items || [];
  }
  const found = STATE.proposals.find((p) => p.id === id);
  if (found && found.result_payload) {
    const payload = { ...found.result_payload, id: found.id, proposal_code: found.proposal_code, status: found.status };
    STATE.currentProposal = payload;
    switchView("ai-scope");
    renderProposalResult(payload);
  }
}

async function convertProposal(id) {
  const btn = document.getElementById("convertPropBtn");
  if (btn) {
    if (btn.disabled) return;
    btn.disabled = true;
  }
  try {
    await api(`/api/proposals/${id}/convert`, { method: "POST" });
    showToast(t("toast_proposal_converted"));
    if (STATE.currentProposal && STATE.currentProposal.id === id) {
      STATE.currentProposal.status = "converted";
      renderProposalResult(STATE.currentProposal);
    }
    await loadProposalsHistory();
  } catch (err) {
    if (btn) btn.disabled = false;
    showToast("Error: " + err.message);
  }
}

// ---------- 4. Orders, Applications & RFQs ----------
async function loadOrders() {
  const v = document.getElementById("ordersVerticalFilter").value;
  const s = document.getElementById("ordersStatusFilter").value;
  const params = new URLSearchParams();
  if (v !== "all") params.set("vertical", v);
  if (s !== "all") params.set("status", s);
  const data = await api(`/api/orders?${params.toString()}`);
  STATE.orders = data.items || [];

  const statuses = ["pending", "reviewing", "approved", "in_progress", "completed"];
  document.getElementById("ordersTableBody").innerHTML = STATE.orders
    .map(
      (o) => `
      <tr>
        <td style="font-family:monospace;font-weight:700;">${esc(o.order_code)}</td>
        <td>
          <div style="font-weight:700;">${esc(o.title)}</div>
          <div style="font-size:11.5px;color:var(--text-muted);">${esc(o.notes || "")}</div>
        </td>
        <td>
          <div style="font-weight:600;">${esc(o.customer_name)}</div>
          <div style="font-size:11.5px;color:var(--text-muted);">${esc(o.company_name || o.customer_email)}</div>
        </td>
        <td><span class="badge ${o.vertical === "education" ? "badge-edu" : o.vertical === "trade" ? "badge-trade" : "badge-sw"}">${esc(t("short_" + o.vertical))}</span></td>
        <td style="font-weight:800;">${fmtMoney(o.amount_usd)}</td>
        <td>
          <select class="status-select" onchange="updateOrderStatus(${o.id}, this.value)">
            ${statuses.map((st) => `<option value="${st}" ${o.status === st ? "selected" : ""}>${esc(t("status_" + st))}</option>`).join("")}
          </select>
        </td>
      </tr>`
    )
    .join("");
}

async function updateOrderStatus(orderId, newStatus) {
  await api(`/api/orders/${orderId}`, { method: "PATCH", body: JSON.stringify({ status: newStatus }) });
  showToast(t("toast_status_updated"));
}

// ---------- 5. Multilingual AI Advisor ----------
function initAdvisorWelcome() {
  const box = document.getElementById("advisorMessages");
  if (box.children.length > 0) return;
  box.innerHTML = `
    <div class="chat-bubble ai">
      <strong>Neşeligelecek AI Concierge</strong><br/>
      ${esc(t("advisor_subtitle"))}
    </div>`;
}

async function sendAdvisorQuery(queryText) {
  const box = document.getElementById("advisorMessages");
  box.insertAdjacentHTML("beforeend", `<div class="chat-bubble user">${esc(queryText)}</div>`);
  box.scrollTop = box.scrollHeight;

  const data = await api("/api/ai/advisor", {
    method: "POST",
    body: JSON.stringify({ query: queryText, language: STATE.lang }),
  });

  const recsHtml = (data.recommended_listings || [])
    .map(
      (r) => `
      <div style="margin-top:8px;padding:10px;border-radius:10px;background:var(--bg-surface);border:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;gap:10px;">
        <div>
          <div style="font-weight:700;font-size:13px;">${esc(r.title)}</div>
          <div style="font-size:11.5px;color:var(--text-muted);">${esc(r.country)} • ${esc(r.segment)} • ${r.ai_match_score}% AI Match</div>
        </div>
        <div style="display:flex;align-items:center;gap:8px;">
          <strong>${fmtMoney(r.price_usd)}</strong>
          <button class="btn btn-primary btn-sm" onclick="jumpToMarketplaceAndRfq(${r.id})">→</button>
        </div>
      </div>`
    )
    .join("");

  const formattedReply = esc(data.reply).replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
  box.insertAdjacentHTML(
    "beforeend",
    `<div class="chat-bubble ai"><div>${formattedReply}</div>${recsHtml}</div>`
  );
  box.scrollTop = box.scrollHeight;
}

async function jumpToMarketplaceAndRfq(listingId) {
  switchView("marketplace");
  await loadMarketplace();
  openRfqModal(listingId);
}

// ---------- 6. Settings ----------
async function loadSettings() {
  const data = await api("/api/settings");
  STATE.settings = data.settings || {};
  document.getElementById("setWorkspaceName").value = STATE.settings.workspace_name || "Neşeligelecek";
  document.getElementById("setActiveRole").value = STATE.settings.active_role || "super_admin";
  document.getElementById("setDefaultCurrency").value = STATE.settings.default_currency || "USD";
  document.getElementById("setLlmModel").value = STATE.settings.llm_model || "gemini-2.5-flash";
  document.getElementById("brandNameDisplay").textContent = STATE.settings.workspace_name || "Neşeligelecek";

  const statusEl = document.getElementById("llmKeyStatus");
  statusEl.textContent = STATE.settings.llm_api_key_configured
    ? `✓ Live LLM Key configured (${STATE.settings.llm_api_key_masked})`
    : "ℹ Built-in Hybrid AI Engine active (Zero API key required; optional Gemini/OpenAI enhancement supported).";
  updateRoleBadge();
}

// ---------- Event Bindings & Boot ----------
document.addEventListener("DOMContentLoaded", async () => {
  // Navigation
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });
  document.getElementById("mobileMenuBtn").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("open");
  });

  // Topbar controls
  document.querySelectorAll(".lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      STATE.lang = btn.dataset.lang;
      applyTranslations();
    });
  });
  document.getElementById("currencySelect").addEventListener("change", (e) => {
    STATE.currency = e.target.value;
    renderCurrentView();
  });
  document.getElementById("themeToggle").addEventListener("click", () => {
    const html = document.documentElement;
    html.dataset.theme = html.dataset.theme === "dark" ? "light" : "dark";
  });
  document.getElementById("topbarNewScopeBtn").addEventListener("click", () => switchView("ai-scope"));
  document.getElementById("dashAiBtn").addEventListener("click", () => switchView("ai-scope"));
  document.getElementById("dashPublishBtn").addEventListener("click", () => document.getElementById("publishModal").classList.add("open"));
  document.getElementById("openPublishModalBtn").addEventListener("click", () => document.getElementById("publishModal").classList.add("open"));

  // Marketplace Filters
  document.querySelectorAll("#verticalTabs .pill-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll("#verticalTabs .pill-tab").forEach((x) => x.classList.remove("active"));
      tab.classList.add("active");
      STATE.filters.vertical = tab.dataset.vertical;
      loadMarketplace();
    });
  });
  document.getElementById("filterRegion").addEventListener("change", (e) => {
    STATE.filters.region = e.target.value;
    loadMarketplace();
  });
  document.getElementById("filterSegment").addEventListener("change", (e) => {
    STATE.filters.segment = e.target.value;
    loadMarketplace();
  });
  let searchTimer = null;
  document.getElementById("filterSearch").addEventListener("input", (e) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      STATE.filters.q = e.target.value;
      loadMarketplace();
    }, 220);
  });

  // AI Scope Chips & Presets
  document.querySelectorAll(".select-chip").forEach((chip) => {
    chip.addEventListener("click", () => chip.classList.toggle("selected"));
  });
  document.querySelectorAll(".preset-btn[data-preset]").forEach((btn) => {
    btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
  });
  document.getElementById("aiScopeForm").addEventListener("submit", handleGenerateScope);

  // Orders filters
  document.getElementById("ordersVerticalFilter").addEventListener("change", loadOrders);
  document.getElementById("ordersStatusFilter").addEventListener("change", loadOrders);

  // RFQ Modal Form
  document.getElementById("rfqForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const vertical = document.getElementById("rfqVertical").value;
    const orderType = vertical === "education" ? "application" : vertical === "trade" ? "rfq" : "contract";
    await api("/api/orders", {
      method: "POST",
      body: JSON.stringify({
        vertical,
        order_type: orderType,
        listing_id: Number(document.getElementById("rfqListingId").value) || null,
        title: document.getElementById("rfqTitle").value,
        customer_name: document.getElementById("rfqCustomerName").value.trim(),
        customer_email: document.getElementById("rfqCustomerEmail").value.trim(),
        company_name: document.getElementById("rfqCompanyName").value.trim(),
        segment: document.getElementById("rfqSegment").value,
        region_scope: document.getElementById("rfqRegion").value,
        amount_usd: Number(document.getElementById("rfqAmountUsd").value) || 0,
        notes: document.getElementById("rfqNotes").value.trim(),
      }),
    });
    closeModal("rfqModal");
    e.target.reset();
    showToast(t("toast_order_created"));
    loadDashboard();
  });

  // Publish Listing Modal Form
  document.getElementById("publishForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    await api("/api/listings", {
      method: "POST",
      body: JSON.stringify({
        vertical: document.getElementById("pubVertical").value,
        segment: document.getElementById("pubSegment").value,
        region_scope: document.getElementById("pubRegion").value,
        country: document.getElementById("pubCountry").value.trim(),
        title_tr: document.getElementById("pubTitleTr").value.trim(),
        title_en: document.getElementById("pubTitleEn").value.trim() || null,
        summary_tr: document.getElementById("pubSummaryTr").value.trim(),
        provider_name: document.getElementById("pubProvider").value.trim(),
        price_usd: Number(document.getElementById("pubPrice").value) || 0,
        pricing_unit: document.getElementById("pubUnit").value,
        delivery_time: document.getElementById("pubDelivery").value.trim(),
      }),
    });
    closeModal("publishModal");
    e.target.reset();
    showToast(t("toast_listing_created"));
    switchView("marketplace");
  });

  // Advisor
  initAdvisorWelcome();
  document.getElementById("advisorForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = document.getElementById("advisorInput");
    const q = input.value.trim();
    if (!q) return;
    input.value = "";
    await sendAdvisorQuery(q);
  });
  document.querySelectorAll("#advisorSuggestions .preset-btn").forEach((btn) => {
    btn.addEventListener("click", () => sendAdvisorQuery(btn.dataset.prompt));
  });

  // Settings
  document.getElementById("settingsForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      workspace_name: document.getElementById("setWorkspaceName").value.trim(),
      active_role: document.getElementById("setActiveRole").value,
      default_currency: document.getElementById("setDefaultCurrency").value,
      llm_model: document.getElementById("setLlmModel").value,
    };
    const keyVal = document.getElementById("setLlmKey").value.trim();
    if (keyVal) payload.llm_api_key = keyVal;
    await api("/api/settings", { method: "POST", body: JSON.stringify(payload) });
    document.getElementById("setLlmKey").value = "";
    STATE.currency = payload.default_currency;
    document.getElementById("currencySelect").value = STATE.currency;
    await loadSettings();
    showToast(t("settings_saved"));
  });

  // Initial Load
  await loadSettings();
  STATE.currency = STATE.settings.default_currency || "USD";
  document.getElementById("currencySelect").value = STATE.currency;
  applyPreset("trade_mp");
  applyTranslations();
});
