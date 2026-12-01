(() => {
  "use strict";

  const state = {
    lang: localStorage.getItem("uno_lang") || "en",
    user: null,
    rules: [],
    settings: {},
    activeTab: "dashboard",
    stats: null,
    vehiclesPage: 1,
    vehiclesQuery: "",
    vehiclesCategory: "",
    vehiclesStatus: "",
    callView: "call_list",
    callDate: defaultTomorrowISO(),
    callStatus: "",
    callCategory: "",
    presets: [
      { id: "oil_change", en: "Engine Oil Change", fr: "Vidange Huile Moteur" },
      { id: "oil_filter", en: "Oil Filter Replacement", fr: "Remplacement Filtre à Huile" },
      { id: "fuel_filter", en: "Fuel Filter / Separator", fr: "Filtre à Gasoil / Séparateur" },
      { id: "air_filter", en: "Air Filter Cleaning/Change", fr: "Filtre à Air" },
      { id: "brakes", en: "Brake Pads / Lining Service", fr: "Révision Freins / Garnitures" },
      { id: "clutch", en: "Clutch / Cable Check", fr: "Embrayage / Câble" },
      { id: "greasing", en: "Chassis Greasing & Suspension", fr: "Graissage & Suspension" },
      { id: "electrical", en: "Battery / Electrical Check", fr: "Batterie & Électricité" },
    ],
  };

  const T = {
    en: {
      app_subtitle: "Pointe-Noire Workshop & Fleet Service Reminder System",
      username: "Username",
      password: "Password",
      sign_in: "Sign In",
      logout: "Logout",
      quick_role_fill: "Quick Role Access (Demo Credentials)",
      tab_dashboard: "Dashboard",
      tab_garage: "Garage Bay",
      tab_call_list: "Evening Call List",
      tab_vehicles: "Fleet Database",
      tab_approvals: "Approvals",
      tab_admin: "Admin & Rules",
      total_fleet: "Active Registered Fleet",
      in_garage: "Inside Garage Now",
      overdue: "Overdue Service",
      due_soon: "Due Soon",
      tomorrow_calls: "Tomorrow's Call List",
      confirmed_appts: "Confirmed Appointments",
      pending_approvals: "Pending Approvals",
      revenue_lifetime: "Total Workshop Volume",
      revenue_month: "Current Month Volume",
      parts_price: "Parts Price",
      oil_price: "Oil Price",
      fitting_charges: "Fitting Charges",
      total_amount: "Total (FCFA)",
      monthly_trend: "12-Month Workshop Trend",
      category_health: "Fleet Health by Category",
      top_customers: "Top Fleet Customers",
      reminder_roi: "Reminder & Call Conversion",
      export_fleet: "Export Fleet CSV",
      export_visits: "Export Visits CSV",
      gate_in_btn: "+ Check-In Vehicle (Gate In)",
      gate_out_btn: "Complete & Gate Out",
      print_jc: "Print Job Card",
      search_placeholder: "Search plate, customer, chassis, phone, model...",
      all_categories: "All Categories",
      all_statuses: "All Statuses",
      reg_no: "Plate No.",
      customer: "Customer",
      phone: "Phone",
      driver: "Driver",
      category: "Category",
      model: "Model",
      chassis: "Chassis / VIN",
      last_service: "Last Service",
      next_due: "Next Service Due",
      status: "Status",
      actions: "Actions",
      request_vehicle: "+ Request New Vehicle",
      request_phone_change: "Edit #",
      request_phone_title: "Request Phone Number Change",
      add_vehicle: "+ Add Vehicle",
      merge_dups: "Merge Duplicates",
      refresh_calls: "Generate / Refresh Tomorrow's List",
      log_call: "Log Call",
      whatsapp: "WhatsApp",
      call_now: "Call",
      approve: "Approve",
      reject: "Reject",
      save: "Save",
      cancel: "Cancel",
      status_overdue: "Overdue",
      status_due_soon: "Due Soon",
      status_ok: "Up to Date",
      status_in_garage: "In Garage",
      status_snoozed: "Snoozed",
      call_pending: "Pending Call",
      call_confirmed: "Confirmed",
      call_no_answer: "No Answer",
      call_snoozed: "Out of Town / Snoozed",
      call_already_serviced: "Already Serviced",
      call_wrong_number: "Wrong Number / Sold",
      recent_visits: "Recent Completed Visits",
      currently_in_garage: "Currently Inside Garage",
      expected_arrivals: "Confirmed Appointments (Expected)",
      service_rules_title: "Service Interval Rules (Editable)",
      users_title: "User Accounts & Roles",
      audit_title: "Recent Activity Log",
      view_dossier: "Dossier",
      import_data: "↑ Import CSV / Excel",
      no_data: "No matching records found.",
    },
    fr: {
      app_subtitle: "Système de Suivi Atelier & Rappels d'Entretien — Pointe-Noire",
      username: "Identifiant",
      password: "Mot de passe",
      sign_in: "Connexion",
      logout: "Déconnexion",
      quick_role_fill: "Accès Rapide par Rôle (Démo)",
      tab_dashboard: "Tableau de Bord",
      tab_garage: "Atelier (Entrée/Sortie)",
      tab_call_list: "Liste d'Appels du Soir",
      tab_vehicles: "Base Véhicules",
      tab_approvals: "Demandes & Validation",
      tab_admin: "Admin & Règles",
      total_fleet: "Flotte Active Enregistrée",
      in_garage: "Dans le Garage Actuellement",
      overdue: "Entretien en Retard",
      due_soon: "Entretien Proche",
      tomorrow_calls: "Appels de Demain",
      confirmed_appts: "Rendez-vous Confirmés",
      pending_approvals: "Demandes en Attente",
      revenue_lifetime: "Volume Total Atelier",
      revenue_month: "Volume du Mois en Cours",
      parts_price: "Prix Pièces",
      oil_price: "Prix Huile",
      fitting_charges: "Main-d'œuvre / Pose",
      total_amount: "Total (FCFA)",
      monthly_trend: "Tendance sur 12 Mois",
      category_health: "État de la Flotte par Catégorie",
      top_customers: "Principaux Clients Flotte",
      reminder_roi: "Performance des Rappels",
      export_fleet: "Exporter Flotte CSV",
      export_visits: "Exporter Passages CSV",
      gate_in_btn: "+ Entrée Véhicule (Gate In)",
      gate_out_btn: "Clôturer & Sortie",
      print_jc: "Imprimer Fiche (Job Card)",
      search_placeholder: "Rechercher immatriculation, client, châssis, téléphone...",
      all_categories: "Toutes Catégories",
      all_statuses: "Tous Statuts",
      reg_no: "Immatriculation",
      customer: "Client",
      phone: "Téléphone",
      driver: "Chauffeur",
      category: "Catégorie",
      model: "Modèle",
      chassis: "N° Châssis",
      last_service: "Dernier Entretien",
      next_due: "Prochain Entretien",
      status: "Statut",
      actions: "Actions",
      request_vehicle: "+ Demander Ajout Véhicule",
      request_phone_change: "Modifier N°",
      request_phone_title: "Demander Changement de Numéro",
      add_vehicle: "+ Ajouter Véhicule",
      merge_dups: "Fusionner Doublons",
      refresh_calls: "Générer / Actualiser Liste de Demain",
      log_call: "Noter Appel",
      whatsapp: "WhatsApp",
      call_now: "Appeler",
      approve: "Valider",
      reject: "Refuser",
      save: "Enregistrer",
      cancel: "Annuler",
      status_overdue: "En Retard",
      status_due_soon: "À Prévoir",
      status_ok: "À Jour",
      status_in_garage: "Au Garage",
      status_snoozed: "Reporté",
      call_pending: "À Appeler",
      call_confirmed: "Confirmé",
      call_no_answer: "Pas de Réponse",
      call_snoozed: "En Voyage / Reporté",
      call_already_serviced: "Déjà Entretenu",
      call_wrong_number: "Faux Numéro / Vendu",
      recent_visits: "Derniers Passages Clôturés",
      currently_in_garage: "Véhicules Actuellement au Garage",
      expected_arrivals: "Rendez-vous Confirmés (Attendus)",
      service_rules_title: "Règles d'Intervalles d'Entretien (Modifiables)",
      users_title: "Comptes Utilisateurs & Rôles",
      audit_title: "Journal d'Activité Récent",
      view_dossier: "Dossier",
      import_data: "↑ Importer CSV / Excel",
      no_data: "Aucun enregistrement trouvé.",
    },
  };

  function t(key) {
    return (T[state.lang] && T[state.lang][key]) || T.en[key] || key;
  }

  function defaultTomorrowISO() {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    return d.toISOString().slice(0, 10);
  }

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function fmtNum(n) {
    return Number(n || 0).toLocaleString("en-US");
  }

  function normalizeCongoPhoneClient(raw) {
    let d = String(raw || "").replace(/\D/g, "");
    if (d.startsWith("00242")) d = d.slice(5);
    else if (d.startsWith("242") && (d.length === 11 || d.length === 12)) d = d.slice(3);
    if (d.length === 8 && ["4", "5", "6"].includes(d[0])) d = "0" + d;
    return d;
  }

  function formatCongoPhone(raw) {
    const d = normalizeCongoPhoneClient(raw);
    if (/^0[456]\d{7}$/.test(d)) {
      return `${d.slice(0, 2)} ${d.slice(2, 5)} ${d.slice(5, 7)} ${d.slice(7, 9)}`;
    }
    return raw || "";
  }

  function toCongoWhatsApp(raw) {
    const d = normalizeCongoPhoneClient(raw);
    if (!d) return "";
    return d.startsWith("242") ? d : "242" + d;
  }

  function formatCongoPlate(raw) {
    const cleaned = String(raw || "").trim().toUpperCase().replace(/[\s\-]+/g, " ");
    const m = cleaned.match(/^(\d{3})\s*([A-Z]{2})\s*([A-Z0-9])$/);
    if (m) return `${m[1]} ${m[2]} ${m[3]}`;
    return cleaned;
  }

  function catLabel(code) {
    const r = state.rules.find((x) => x.category_code === code);
    if (!r) return code || "truck";
    return state.lang === "fr" ? r.name_fr : r.name_en;
  }

  function statusBadge(st) {
    const label = t("status_" + (st || "ok"));
    return `<span class="badge badge-${esc(st || "ok")}">${esc(label)}</span>`;
  }

  function callStatusBadge(st) {
    const label = t("call_" + (st || "pending"));
    return `<span class="badge badge-${esc(st || "pending")}">${esc(label)}</span>`;
  }

  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(el._timer);
    el._timer = setTimeout(() => el.classList.add("hidden"), 3200);
  }

  function openModal(title, htmlContent) {
    document.getElementById("modal-title").textContent = title;
    document.getElementById("modal-body").innerHTML = htmlContent;
    document.getElementById("modal-overlay").classList.remove("hidden");
  }

  function closeModal() {
    document.getElementById("modal-overlay").classList.add("hidden");
    document.getElementById("modal-body").innerHTML = "";
  }

  async function api(url, opts = {}) {
    const res = await fetch(url, {
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
      ...opts,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok && res.status !== 422) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    return { status: res.status, data };
  }

  function applyStaticI18n() {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.getAttribute("data-i18n"));
    });
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.getAttribute("data-lang") === state.lang);
    });
  }

  function setLang(lang) {
    state.lang = lang;
    localStorage.setItem("uno_lang", lang);
    applyStaticI18n();
    if (state.user) renderApp();
  }

  // =========================================================================
  // AUTH & BOOTSTRAP
  // =========================================================================
  async function bootstrap() {
    applyStaticI18n();
    try {
      const { data } = await api("/api/me");
      state.rules = data.rules || [];
      state.settings = data.settings || {};
      state.user = data.user || null;
      if (state.user) {
        showShell();
      } else {
        showLogin();
      }
    } catch (e) {
      showLogin();
    }
  }

  function showLogin() {
    document.getElementById("login-screen").classList.remove("hidden");
    document.getElementById("app-shell").classList.add("hidden");
  }

  async function showShell() {
    document.getElementById("login-screen").classList.add("hidden");
    document.getElementById("app-shell").classList.remove("hidden");
    document.getElementById("user-name-label").textContent = state.user.full_name;
    document.getElementById("user-role-badge").textContent = state.user.role;
    const tabs = getAllowedTabs();
    if (!tabs.some((tb) => tb.id === state.activeTab)) {
      state.activeTab = tabs[0].id;
    }
    await refreshStats();
    renderApp();
  }

  function getAllowedTabs() {
    const r = state.user.role;
    const pend = state.stats?.operational?.pending_requests || 0;
    const calls = state.stats?.operational?.call_tomorrow_pending || 0;
    const inGar = state.stats?.operational?.in_garage || 0;

    const list = [{ id: "dashboard", label: t("tab_dashboard") }];
    if (r === "admin" || r === "garage") {
      list.push({ id: "garage", label: t("tab_garage"), badge: inGar });
    }
    list.push({ id: "call_list", label: t("tab_call_list"), badge: calls });
    list.push({ id: "vehicles", label: t("tab_vehicles") });
    if (r === "admin" || r === "helper") {
      list.push({ id: "approvals", label: t("tab_approvals"), badge: pend });
    }
    if (r === "admin" || r === "boss") {
      list.push({ id: "admin_panel", label: r === "admin" ? t("tab_admin") : t("audit_title") });
    }
    return list;
  }

  async function refreshStats() {
    try {
      const { data } = await api("/api/stats");
      state.stats = data;
    } catch (e) {
      console.error(e);
    }
  }

  function renderNav() {
    const nav = document.getElementById("main-nav");
    const tabs = getAllowedTabs();
    nav.innerHTML = tabs
      .map(
        (tb) => `
      <button type="button" class="nav-tab ${state.activeTab === tb.id ? "active" : ""}" data-tab="${tb.id}">
        ${esc(tb.label)}
        ${tb.badge > 0 ? `<span class="tab-badge">${tb.badge}</span>` : ""}
      </button>`
      )
      .join("");
    nav.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeTab = btn.getAttribute("data-tab");
        renderApp();
      });
    });
  }

  function renderApp() {
    applyStaticI18n();
    renderNav();
    const tab = state.activeTab;
    if (tab === "dashboard") renderDashboard();
    else if (tab === "garage") renderGarageBay();
    else if (tab === "call_list") renderCallList();
    else if (tab === "vehicles") renderVehicles();
    else if (tab === "approvals") renderApprovals();
    else if (tab === "admin_panel") renderAdminPanel();
  }

  // =========================================================================
  // 1. DASHBOARD VIEW
  // =========================================================================
  async function renderDashboard() {
    await refreshStats();
    renderNav();
    const s = state.stats || { operational: {}, categories: [] };
    const op = s.operational;
    const ex = s.executive || null;
    const main = document.getElementById("main-content");

    let html = `
      <div class="section-header">
        <div>
          <h2>${esc(t("tab_dashboard"))}</h2>
          <div class="section-sub">${esc(state.user.full_name)} · ${esc(new Date().toLocaleDateString())}</div>
        </div>
        <div class="toolbar" style="margin:0">
          ${state.user.role === "garage" || state.user.role === "admin" ? `<button class="btn btn-primary btn-sm" id="dash-gate-in-btn">${esc(t("gate_in_btn"))}</button>` : ""}
          ${state.user.role === "helper" ? `<button class="btn btn-primary btn-sm" id="dash-req-veh-btn">${esc(t("request_vehicle"))}</button>` : ""}
          ${state.user.role === "admin" || state.user.role === "boss" ? `
            <a class="btn btn-outline btn-sm" href="/api/export/csv?scope=vehicles">${esc(t("export_fleet"))}</a>
            <a class="btn btn-outline btn-sm" href="/api/export/csv?scope=visits">${esc(t("export_visits"))}</a>
          ` : ""}
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">${esc(t("total_fleet"))}</div>
          <div class="kpi-val">${fmtNum(op.total_fleet)}</div>
          <div class="kpi-foot">${fmtNum(op.total_records)} total DB records</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">${esc(t("in_garage"))}</div>
          <div class="kpi-val" style="color:var(--uno-teal)">${fmtNum(op.in_garage)}</div>
          <div class="kpi-foot">${fmtNum(op.confirmed_upcoming)} ${esc(t("confirmed_appts"))}</div>
        </div>
        <div class="kpi-card red">
          <div class="kpi-label">${esc(t("overdue"))}</div>
          <div class="kpi-val" style="color:var(--uno-red)">${fmtNum(op.overdue)}</div>
          <div class="kpi-foot">${fmtNum(op.due_soon)} ${esc(t("due_soon"))}</div>
        </div>
        <div class="kpi-card warn">
          <div class="kpi-label">${esc(t("tomorrow_calls"))}</div>
          <div class="kpi-val">${fmtNum(op.call_tomorrow_pending)} <span style="font-size:14px;color:var(--muted)">/ ${fmtNum(op.call_tomorrow_total)}</span></div>
          <div class="kpi-foot">${esc(op.tomorrow_date || "")}</div>
        </div>
      </div>
    `;

    if (ex) {
      const life = ex.lifetime || {};
      const mon = ex.current_month || {};
      const cs = ex.call_stats || {};
      const maxTrend = Math.max(1, ...((ex.monthly_trend || []).map((m) => Number(m.total || 0))));
      const convRate = cs.total_calls > 0 ? Math.round(((cs.confirmed || 0) / cs.total_calls) * 100) : 0;

      html += `
        <div class="kpi-grid">
          <div class="kpi-card green">
            <div class="kpi-label">${esc(t("revenue_lifetime"))}</div>
            <div class="kpi-val">${fmtNum(life.grand_total)} <span style="font-size:13px">FCFA</span></div>
            <div class="kpi-foot">${fmtNum(life.total_visits)} visits</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">${esc(t("parts_price"))}</div>
            <div class="kpi-val">${fmtNum(life.parts_total)} <span style="font-size:13px">FCFA</span></div>
            <div class="kpi-foot">This month: ${fmtNum(mon.parts)} FCFA</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">${esc(t("oil_price"))}</div>
            <div class="kpi-val">${fmtNum(life.oil_total)} <span style="font-size:13px">FCFA</span></div>
            <div class="kpi-foot">This month: ${fmtNum(mon.oil)} FCFA</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">${esc(t("fitting_charges"))}</div>
            <div class="kpi-val">${fmtNum(life.fitting_total)} <span style="font-size:13px">FCFA</span></div>
            <div class="kpi-foot">This month: ${fmtNum(mon.fitting)} FCFA</div>
          </div>
        </div>

        <div class="grid-2">
          <div class="card">
            <h3 class="card-title">${esc(t("monthly_trend"))} (FCFA)</h3>
            <div class="bar-chart">
              ${(ex.monthly_trend || [])
                .map((m) => {
                  const pct = Math.max(4, Math.round((Number(m.total || 0) / maxTrend) * 100));
                  const shortM = Math.round(Number(m.total || 0) / 1000000) + "M";
                  return `
                    <div class="bar-col" title="${esc(m.ym)}: ${fmtNum(m.total)} FCFA (${m.visits} visits)">
                      <span class="bar-val">${esc(shortM)}</span>
                      <div class="bar-fill" style="height:${pct}%"></div>
                      <span class="bar-lbl">${esc(m.ym.slice(2))}</span>
                    </div>`;
                })
                .join("")}
            </div>
          </div>

          <div class="card">
            <h3 class="card-title">${esc(t("category_health"))}</h3>
            <div class="table-wrap">
              <table>
                <thead><tr><th>${esc(t("category"))}</th><th>Total</th><th>${esc(t("overdue"))}</th><th>${esc(t("due_soon"))}</th></tr></thead>
                <tbody>
                  ${(s.categories || [])
                    .map(
                      (c) => `
                    <tr>
                      <td><strong>${esc(state.lang === "fr" ? c.name_fr : c.name_en)}</strong></td>
                      <td>${fmtNum(c.count)}</td>
                      <td><span class="badge badge-overdue">${fmtNum(c.overdue)}</span></td>
                      <td><span class="badge badge-due_soon">${fmtNum(c.due_soon)}</span></td>
                    </tr>`
                    )
                    .join("")}
                </tbody>
              </table>
            </div>
            <div class="alert alert-info" style="margin-top:12px">
              <strong>${esc(t("reminder_roi"))}:</strong>
              ${fmtNum(cs.confirmed || 0)} confirmed / ${fmtNum(cs.total_calls || 0)} logged calls (${convRate}%) ·
              ${fmtNum(cs.no_answer || 0)} no answer · ${fmtNum(cs.snoozed || 0)} snoozed
            </div>
          </div>
        </div>

        <div class="card">
          <h3 class="card-title">${esc(t("top_customers"))}</h3>
          <div class="table-wrap">
            <table>
              <thead><tr><th>#</th><th>${esc(t("customer"))}</th><th>Vehicles</th><th>Visits</th><th>${esc(t("total_amount"))}</th></tr></thead>
              <tbody>
                ${(ex.top_customers || [])
                  .map(
                    (cu, idx) => `
                  <tr>
                    <td>${idx + 1}</td>
                    <td><strong>${esc(cu.customer_name)}</strong></td>
                    <td>${fmtNum(cu.trucks)}</td>
                    <td>${fmtNum(cu.visits)}</td>
                    <td><strong>${fmtNum(cu.spend)} FCFA</strong></td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
      `;
    } else {
      html += `
        <div class="card">
          <h3 class="card-title">${esc(t("category_health"))}</h3>
          <div class="table-wrap">
            <table>
              <thead><tr><th>${esc(t("category"))}</th><th>Total</th><th>${esc(t("overdue"))}</th><th>${esc(t("due_soon"))}</th></tr></thead>
              <tbody>
                ${(s.categories || [])
                  .map(
                    (c) => `
                  <tr>
                    <td><strong>${esc(state.lang === "fr" ? c.name_fr : c.name_en)}</strong></td>
                    <td>${fmtNum(c.count)}</td>
                    <td><span class="badge badge-overdue">${fmtNum(c.overdue)}</span></td>
                    <td><span class="badge badge-due_soon">${fmtNum(c.due_soon)}</span></td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
      `;
    }

    main.innerHTML = html;

    const giBtn = document.getElementById("dash-gate-in-btn");
    if (giBtn) giBtn.addEventListener("click", () => openGateInModal());
    const reqBtn = document.getElementById("dash-req-veh-btn");
    if (reqBtn) reqBtn.addEventListener("click", () => openRequestVehicleModal());
  }

  // =========================================================================
  // 2. GARAGE BAY (IN-CHARGE CHECK-IN / CHECK-OUT)
  // =========================================================================
  async function renderGarageBay() {
    const main = document.getElementById("main-content");
    main.innerHTML = `<div class="card">${esc("Loading...")}</div>`;

    const [{ data: activeData }, { data: recentData }, { data: apptData }] = await Promise.all([
      api("/api/visits?status=active&limit=100"),
      api("/api/visits?status=completed&limit=25"),
      api("/api/call-list?view=appointments"),
    ]);

    const activeVisits = activeData.visits || [];
    const recentVisits = recentData.visits || [];
    const appts = apptData.items || [];

    main.innerHTML = `
      <div class="section-header">
        <div>
          <h2>${esc(t("tab_garage"))}</h2>
          <div class="section-sub">${fmtNum(activeVisits.length)} ${esc(t("currently_in_garage"))}</div>
        </div>
        <button class="btn btn-primary" id="garage-gate-in-btn">${esc(t("gate_in_btn"))}</button>
      </div>

      <div class="card">
        <h3 class="card-title">${esc(t("currently_in_garage"))} <span class="badge badge-in_garage">${activeVisits.length}</span></h3>
        ${
          activeVisits.length === 0
            ? `<div class="alert alert-info">${esc(t("no_data"))}</div>`
            : `<div class="grid-3">
              ${activeVisits
                .map((v) => {
                  const hours = v.gate_in_at
                    ? Math.max(0, Math.round(((Date.now() - new Date(v.gate_in_at).getTime()) / 36e5) * 10) / 10)
                    : 0;
                  return `
                  <div class="card" style="margin:0;border-left:4px solid var(--uno-teal)">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px">
                      <strong style="font-size:16px">${esc(v.reg_no)}</strong>
                      <span class="badge badge-in_garage">${esc(v.jc_no)} · ${hours}h</span>
                    </div>
                    <div style="font-size:12px;color:var(--muted);margin:4px 0">
                      ${esc(v.customer_name)} · ${esc(v.model)} · ${fmtNum(v.kms)} km
                    </div>
                    <div style="font-size:12px;margin:6px 0">
                      <strong>Voice:</strong> ${esc(v.customer_voice || "-")}<br/>
                      <strong>Tech:</strong> ${esc(v.technician || "-")}
                    </div>
                    <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px">
                      <button class="btn btn-success btn-sm" data-gateout="${v.id}">${esc(t("gate_out_btn"))}</button>
                      <button class="btn btn-outline btn-sm" data-printjc="${v.id}">${esc(t("print_jc"))}</button>
                    </div>
                  </div>`;
                })
                .join("")}
            </div>`
        }
      </div>

      ${
        appts.length > 0
          ? `<div class="card">
              <h3 class="card-title">${esc(t("expected_arrivals"))} <span class="badge badge-confirmed">${appts.length}</span></h3>
              <div class="table-wrap">
                <table>
                  <thead><tr><th>Date</th><th>${esc(t("reg_no"))}</th><th>${esc(t("customer"))}</th><th>${esc(t("phone"))}</th><th>Notes</th><th>${esc(t("actions"))}</th></tr></thead>
                  <tbody>
                    ${appts
                      .map(
                        (a) => `
                      <tr>
                        <td><strong>${esc(a.appointment_date)}</strong></td>
                        <td><strong>${esc(a.reg_no)}</strong> (${esc(a.model)})</td>
                        <td>${esc(a.customer_name)}</td>
                        <td>${esc(a.phone || "-")}</td>
                        <td>${esc(a.notes || "-")}</td>
                        <td><button class="btn btn-primary btn-xs" data-quickin="${a.vehicle_id}">${esc(t("gate_in_btn"))}</button></td>
                      </tr>`
                      )
                      .join("")}
                  </tbody>
                </table>
              </div>
            </div>`
          : ""
      }

      <div class="card">
        <h3 class="card-title">${esc(t("recent_visits"))}</h3>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>JC #</th><th>Date</th><th>${esc(t("reg_no"))}</th><th>${esc(t("customer"))}</th>
                <th>KM</th><th>${esc(t("parts_price"))}</th><th>${esc(t("oil_price"))}</th>
                <th>${esc(t("fitting_charges"))}</th><th>${esc(t("total_amount"))}</th><th>${esc(t("actions"))}</th>
              </tr>
            </thead>
            <tbody>
              ${recentVisits
                .map(
                  (v) => `
                <tr>
                  <td><strong>${esc(v.jc_no)}</strong></td>
                  <td>${esc(v.service_date)}</td>
                  <td><strong>${esc(v.reg_no)}</strong></td>
                  <td>${esc(v.customer_name)}</td>
                  <td>${fmtNum(v.kms)}</td>
                  <td>${fmtNum(v.parts_price)}</td>
                  <td>${fmtNum(v.oil_price)}</td>
                  <td>${fmtNum(v.fitting_charges)}</td>
                  <td><strong>${fmtNum(v.total_amount)}</strong></td>
                  <td><button class="btn btn-outline btn-xs" data-printjc="${v.id}">${esc(t("print_jc"))}</button></td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    document.getElementById("garage-gate-in-btn").addEventListener("click", () => openGateInModal());
    main.querySelectorAll("[data-gateout]").forEach((b) =>
      b.addEventListener("click", () => {
        const vis = activeVisits.find((x) => x.id === Number(b.getAttribute("data-gateout")));
        if (vis) openGateOutModal(vis);
      })
    );
    main.querySelectorAll("[data-quickin]").forEach((b) =>
      b.addEventListener("click", () => openGateInModal(Number(b.getAttribute("data-quickin"))))
    );
    main.querySelectorAll("[data-printjc]").forEach((b) =>
      b.addEventListener("click", () => printJobCard(Number(b.getAttribute("data-printjc"))))
    );
  }

  async function openGateInModal(preselectVehicleId = null) {
    let preVeh = null;
    if (preselectVehicleId) {
      const { data } = await api(`/api/vehicles/${preselectVehicleId}`);
      preVeh = data.vehicle;
    }

    openModal(
      t("gate_in_btn"),
      `
      <form id="gate-in-form" class="form-stack">
        <div class="field">
          <label>${esc(t("reg_no"))} / ${esc(t("customer"))}</label>
          <input id="gi-search" type="text" placeholder="Type plate number e.g. 311 AP 5..." value="${preVeh ? esc(preVeh.reg_no + " - " + preVeh.customer_name) : ""}" autocomplete="off" />
          <div id="gi-results" style="display:flex;flex-direction:column;gap:4px;margin-top:4px"></div>
          <input id="gi-vehicle-id" type="hidden" value="${preVeh ? preVeh.id : ""}" />
          <div id="gi-selected-info" class="alert alert-info ${preVeh ? "" : "hidden"}" style="margin-top:6px">
            ${preVeh ? `<strong>${esc(preVeh.reg_no)}</strong> · ${esc(preVeh.customer_name)} · Last: ${esc(preVeh.last_service_date)} (${fmtNum(preVeh.last_km)} km)` : ""}
          </div>
        </div>
        <div class="grid-2">
          <div class="field">
            <label>Current Mileage / KM</label>
            <input id="gi-kms" type="number" min="0" value="${preVeh ? preVeh.last_km : ""}" placeholder="e.g. 45200" />
          </div>
          <div class="field">
            <label>Service Type</label>
            <select id="gi-type">
              <option value="routine">Routine / Oil &amp; Filter</option>
              <option value="major">Major Service</option>
              <option value="repair">Breakdown / Repair</option>
              <option value="pdi">PDI / New Inspection</option>
            </select>
          </div>
        </div>
        <div class="field">
          <label>Quick-Tap Service Presets</label>
          <div class="preset-grid">
            ${state.presets
              .map(
                (p) => `
              <label class="preset-pill">
                <input type="checkbox" name="gi_preset" value="${esc(p.id)}" />
                <span>${esc(state.lang === "fr" ? p.fr : p.en)}</span>
              </label>`
              )
              .join("")}
          </div>
        </div>
        <div class="field">
          <label>Customer Voice / Complaint</label>
          <textarea id="gi-voice" rows="2" placeholder="Reported issue or requested service..."></textarea>
        </div>
        <div class="grid-3">
          <div class="field">
            <label>Technician</label>
            <input id="gi-tech" type="text" placeholder="Mechanic name" />
          </div>
          <div class="field">
            <label>${esc(t("driver"))}</label>
            <input id="gi-driver" type="text" value="${preVeh ? esc(preVeh.driver_name || "") : ""}" />
          </div>
          <div class="field">
            <label>${esc(t("phone"))}</label>
            <input id="gi-phone" type="text" value="${preVeh ? esc(preVeh.phone || "") : ""}" placeholder="05 / 06..." />
          </div>
        </div>
        <div class="field">
          <label>Workshop Observations</label>
          <input id="gi-obs" type="text" />
        </div>
        <div id="gi-err" class="alert alert-danger hidden"></div>
        <div style="display:flex;gap:10px;justify-content:flex-end">
          <button type="button" class="btn btn-outline" id="gi-cancel">${esc(t("cancel"))}</button>
          <button type="submit" class="btn btn-primary">${esc(t("gate_in_btn"))}</button>
        </div>
      </form>
    `
    );

    const searchInp = document.getElementById("gi-search");
    const resBox = document.getElementById("gi-results");
    const vidInp = document.getElementById("gi-vehicle-id");
    const infoBox = document.getElementById("gi-selected-info");

    let searchTimer = null;
    searchInp.addEventListener("input", () => {
      clearTimeout(searchTimer);
      const q = searchInp.value.trim();
      if (q.length < 2) {
        resBox.innerHTML = "";
        return;
      }
      searchTimer = setTimeout(async () => {
        const { data } = await api(`/api/vehicles?q=${encodeURIComponent(q)}&limit=6`);
        resBox.innerHTML = (data.vehicles || [])
          .map(
            (v) => `
          <button type="button" class="demo-chip" data-pick="${v.id}">
            <strong>${esc(v.reg_no)} — ${esc(v.customer_name)}</strong>
            <span>${esc(v.model)} · Last: ${esc(v.last_service_date)} (${fmtNum(v.last_km)} km)</span>
          </button>`
          )
          .join("");
        resBox.querySelectorAll("[data-pick]").forEach((b) => {
          b.addEventListener("click", () => {
            const picked = data.vehicles.find((x) => x.id === Number(b.getAttribute("data-pick")));
            if (!picked) return;
            vidInp.value = picked.id;
            searchInp.value = `${picked.reg_no} - ${picked.customer_name}`;
            resBox.innerHTML = "";
            infoBox.classList.remove("hidden");
            infoBox.innerHTML = `<strong>${esc(picked.reg_no)}</strong> · ${esc(picked.customer_name)} · Last: ${esc(picked.last_service_date)} (${fmtNum(picked.last_km)} km)`;
            if (picked.phone) document.getElementById("gi-phone").value = picked.phone;
            if (picked.driver_name) document.getElementById("gi-driver").value = picked.driver_name;
          });
        });
      }, 220);
    });

    document.getElementById("gi-cancel").addEventListener("click", closeModal);
    document.getElementById("gate-in-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const errBox = document.getElementById("gi-err");
      errBox.classList.add("hidden");
      const vehicle_id = Number(vidInp.value);
      if (!vehicle_id) {
        errBox.textContent = "Please select a vehicle from the search dropdown.";
        errBox.classList.remove("hidden");
        return;
      }
      const presets = Array.from(document.querySelectorAll("input[name='gi_preset']:checked")).map((c) => c.value);
      const payload = {
        vehicle_id,
        kms: Number(document.getElementById("gi-kms").value || 0),
        service_type: document.getElementById("gi-type").value,
        presets,
        customer_voice: document.getElementById("gi-voice").value,
        technician: document.getElementById("gi-tech").value,
        driver_name: document.getElementById("gi-driver").value,
        driver_contact: document.getElementById("gi-phone").value,
        observations: document.getElementById("gi-obs").value,
      };
      try {
        let resp = await api("/api/visits/gate-in", { method: "POST", body: JSON.stringify(payload) });
        if (resp.status === 422 && resp.data.warning === "lower_km") {
          if (confirm(`${resp.data.message}\n\nProceed anyway?`)) {
            payload.confirm_lower_km = true;
            resp = await api("/api/visits/gate-in", { method: "POST", body: JSON.stringify(payload) });
          } else {
            return;
          }
        }
        closeModal();
        showToast("Vehicle checked into garage!");
        await refreshStats();
        renderApp();
      } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove("hidden");
      }
    });
  }

  function openGateOutModal(vis) {
    let existingPresets = [];
    try {
      existingPresets = JSON.parse(vis.presets_json || "[]");
    } catch (e) {}

    openModal(
      `${t("gate_out_btn")} — ${vis.reg_no} (${vis.jc_no})`,
      `
      <form id="gate-out-form" class="form-stack">
        <div class="grid-2">
          <div class="field">
            <label>Final Mileage / KM</label>
            <input id="go-kms" type="number" min="0" value="${vis.kms || 0}" />
          </div>
          <div class="field">
            <label>Technician</label>
            <input id="go-tech" type="text" value="${esc(vis.technician || "")}" />
          </div>
        </div>
        <div class="field">
          <label>Completed Service Items</label>
          <div class="preset-grid">
            ${state.presets
              .map(
                (p) => `
              <label class="preset-pill">
                <input type="checkbox" name="go_preset" value="${esc(p.id)}" ${existingPresets.includes(p.id) ? "checked" : ""} />
                <span>${esc(state.lang === "fr" ? p.fr : p.en)}</span>
              </label>`
              )
              .join("")}
          </div>
        </div>
        <div class="field">
          <label>Action Taken / Repairs Performed</label>
          <textarea id="go-action" rows="2" placeholder="Describe work completed...">${esc(vis.action_taken || "")}</textarea>
        </div>
        <div class="grid-3">
          <div class="field">
            <label>${esc(t("parts_price"))} (FCFA)</label>
            <input id="go-parts" type="number" min="0" value="${vis.parts_price || 0}" />
          </div>
          <div class="field">
            <label>${esc(t("oil_price"))} (FCFA)</label>
            <input id="go-oil" type="number" min="0" value="${vis.oil_price || 0}" />
          </div>
          <div class="field">
            <label>${esc(t("fitting_charges"))} (FCFA)</label>
            <input id="go-fitting" type="number" min="0" value="${vis.fitting_charges || 0}" />
          </div>
        </div>
        <div class="alert alert-info" style="display:flex;justify-content:space-between;align-items:center">
          <span>${esc(t("total_amount"))}</span>
          <strong id="go-total-lbl" style="font-size:18px">${fmtNum(vis.total_amount || 0)} FCFA</strong>
        </div>
        <div style="display:flex;gap:10px;justify-content:flex-end">
          <button type="button" class="btn btn-outline" id="go-cancel">${esc(t("cancel"))}</button>
          <button type="submit" class="btn btn-success">${esc(t("gate_out_btn"))}</button>
        </div>
      </form>
    `
    );

    const updateTotal = () => {
      const sum =
        Number(document.getElementById("go-parts").value || 0) +
        Number(document.getElementById("go-oil").value || 0) +
        Number(document.getElementById("go-fitting").value || 0);
      document.getElementById("go-total-lbl").textContent = `${fmtNum(sum)} FCFA`;
    };
    ["go-parts", "go-oil", "go-fitting"].forEach((id) => document.getElementById(id).addEventListener("input", updateTotal));
    document.getElementById("go-cancel").addEventListener("click", closeModal);

    document.getElementById("gate-out-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const presets = Array.from(document.querySelectorAll("input[name='go_preset']:checked")).map((c) => c.value);
      try {
        await api(`/api/visits/${vis.id}/gate-out`, {
          method: "POST",
          body: JSON.stringify({
            kms: Number(document.getElementById("go-kms").value || 0),
            technician: document.getElementById("go-tech").value,
            presets,
            action_taken: document.getElementById("go-action").value,
            parts_price: Number(document.getElementById("go-parts").value || 0),
            oil_price: Number(document.getElementById("go-oil").value || 0),
            fitting_charges: Number(document.getElementById("go-fitting").value || 0),
          }),
        });
        closeModal();
        showToast("Service completed & next reminder scheduled!");
        await refreshStats();
        renderApp();
      } catch (err) {
        alert(err.message);
      }
    });
  }

  async function printJobCard(visitId) {
    try {
      const { data } = await api(`/api/visits/${visitId}/jobcard`);
      const jc = data.jobcard;
      const box = document.getElementById("print-jobcard");
      box.innerHTML = `
        <div class="jc-sheet">
          <div class="jc-top">
            <div>
              <img src="/uno-logo.png" style="height:56px" />
              <div style="font-weight:700;font-size:13px;margin-top:4px">ORDRE DE RÉPARATION / JOB CARD</div>
            </div>
            <div class="jc-agencies">
              <div><strong>AGENCE 1:</strong> Situé en ville après la Station Afric', Pointe-Noire · Tél: 05-330-25-25</div>
              <div><strong>AGENCE 2:</strong> Grand Marché, Ligne 1 vers Grande Mosquée · Tél: 05-314-71-93</div>
              <div><strong>AGENCE 3:</strong> Avant commune de Mvoumvou, côté Stade · Tél: 05-697-66-51</div>
              <div><strong>AGENCE 4:</strong> Rond Point VON-VON Arrêt policier · Tél: 05-613-79-03</div>
            </div>
          </div>

          <table class="jc-table">
            <tr>
              <td><strong>NAME / NOM:</strong> ${esc(jc.customer_name)}</td>
              <td><strong>JOB CARD NO / N° FICHE:</strong> ${esc(jc.jc_no)}</td>
            </tr>
            <tr>
              <td><strong>CLIENT PHONE / TÉLÉPHONE:</strong> ${esc(jc.phone || jc.driver_contact || "-")}</td>
              <td><strong>DATE:</strong> ${esc(jc.service_date)}</td>
            </tr>
            <tr>
              <td><strong>GATE IN / ENTRÉE:</strong> ${esc(jc.gate_in_at || "-")}</td>
              <td><strong>PLATE NO / IMMATRICULATION:</strong> <strong>${esc(jc.reg_no)}</strong></td>
            </tr>
            <tr>
              <td><strong>CHASSIS NO / N° CHÂSSIS:</strong> ${esc(jc.chassis_no || "-")}</td>
              <td><strong>MODEL / MODÈLE:</strong> ${esc(jc.model)}</td>
            </tr>
            <tr>
              <td><strong>KILOMETER / KILOMÉTRAGE:</strong> ${fmtNum(jc.kms)} km</td>
              <td><strong>COLOUR / COULEUR:</strong> ${esc(jc.colour || "-")}</td>
            </tr>
            <tr>
              <td><strong>TECHNICIAN / TECHNICIEN:</strong> ${esc(jc.technician || "-")}</td>
              <td><strong>NEXT DUE / PROCHAIN ENTRETIEN:</strong> ${esc(jc.next_due_date || "-")} (${fmtNum(jc.next_due_km)} km)</td>
            </tr>
          </table>

          <table class="jc-table">
            <tr>
              <th style="width:50%">SERVICE REQUIRED / SERVICE REQUIS</th>
              <th style="width:50%">OBSERVATIONS &amp; REPAIRS / REMARQUES</th>
            </tr>
            <tr>
              <td style="height:95px;vertical-align:top">${esc(jc.customer_voice || "-")}</td>
              <td style="height:95px;vertical-align:top">${esc(jc.observations || "")} ${esc(jc.action_taken || "")}</td>
            </tr>
          </table>

          <table class="jc-table">
            <tr>
              <th>PARTS PRICE / PRIX PIÈCES</th>
              <th>OIL PRICE / PRIX HUILE</th>
              <th>FITTING CHARGES / MAIN-D'ŒUVRE</th>
              <th>TOTAL (FCFA)</th>
            </tr>
            <tr>
              <td>${fmtNum(jc.parts_price)} FCFA</td>
              <td>${fmtNum(jc.oil_price)} FCFA</td>
              <td>${fmtNum(jc.fitting_charges)} FCFA</td>
              <td><strong>${fmtNum(jc.total_amount)} FCFA</strong></td>
            </tr>
          </table>

          <div class="jc-sig-grid">
            <div class="jc-sig-box">Signature du Mécanicien / Mechanic</div>
            <div class="jc-sig-box">Signature du Superviseur / Supervisor</div>
            <div class="jc-sig-box">Inspection Finale / Final Inspection</div>
            <div class="jc-sig-box">Signature Client / Client Signature</div>
          </div>

          <div class="jc-tear">
            <div style="text-align:center;font-weight:800;font-size:13px;margin-bottom:6px">BILLET D'EMBARQUEMENT / GATE PASS</div>
            <table class="jc-table">
              <tr>
                <td><strong>NAME / NOM:</strong> ${esc(jc.customer_name)}</td>
                <td><strong>JOB CARD NO:</strong> ${esc(jc.jc_no)}</td>
              </tr>
              <tr>
                <td><strong>CHASSIS NO:</strong> ${esc(jc.chassis_no || "-")}</td>
                <td><strong>PLATE NO:</strong> ${esc(jc.reg_no)}</td>
              </tr>
            </table>
            <p style="font-size:9px;margin:4px 0">
              <strong>Autorisation client (AUCUNE GARANTIE):</strong> J'autorise la Société <strong>UNO MOTORS</strong> à effectuer les travaux ci-dessus.
              En cas d'abandon de véhicule, je ne tiendrai pas la société responsable de toute perte ou dommage pouvant survenir pendant le stockage, le service ou les essais.
            </p>
            <div style="text-align:right;margin-top:22px;font-size:10px">Signature Client: _______________________________</div>
          </div>
        </div>
      `;
      setTimeout(() => window.print(), 150);
    } catch (e) {
      alert(e.message);
    }
  }

  // =========================================================================
  // 3. EVENING CALL LIST & CONGOLESE CALLER WORKFLOW
  // =========================================================================
  async function renderCallList() {
    const main = document.getElementById("main-content");
    const qs = new URLSearchParams({
      view: state.callView,
      date: state.callDate,
      status: state.callStatus,
      category: state.callCategory,
    });
    const { data } = await api(`/api/call-list?${qs.toString()}`);
    const items = data.items || [];

    main.innerHTML = `
      <div class="section-header">
        <div>
          <h2>${esc(t("tab_call_list"))}</h2>
          <div class="section-sub">${fmtNum(items.length)} vehicles (${esc(state.callView === "appointments" ? t("confirmed_appts") : state.callDate)})</div>
        </div>
        <div class="toolbar" style="margin:0">
          <button class="btn btn-sm ${state.callView === "call_list" ? "btn-primary" : "btn-outline"}" id="cl-view-list">${esc(t("tab_call_list"))}</button>
          <button class="btn btn-sm ${state.callView === "appointments" ? "btn-primary" : "btn-outline"}" id="cl-view-appts">${esc(t("confirmed_appts"))}</button>
          ${state.callView === "call_list" ? `<button class="btn btn-danger btn-sm" id="cl-refresh-btn">${esc(t("refresh_calls"))}</button>` : ""}
        </div>
      </div>

      ${
        state.callView === "call_list"
          ? `<div class="toolbar">
              <input type="date" id="cl-date" value="${esc(state.callDate)}" />
              <select id="cl-status">
                <option value="">${esc(t("all_statuses"))}</option>
                <option value="pending" ${state.callStatus === "pending" ? "selected" : ""}>${esc(t("call_pending"))}</option>
                <option value="no_answer" ${state.callStatus === "no_answer" ? "selected" : ""}>${esc(t("call_no_answer"))}</option>
                <option value="confirmed" ${state.callStatus === "confirmed" ? "selected" : ""}>${esc(t("call_confirmed"))}</option>
                <option value="snoozed" ${state.callStatus === "snoozed" ? "selected" : ""}>${esc(t("call_snoozed"))}</option>
              </select>
              <select id="cl-cat">
                <option value="">${esc(t("all_categories"))}</option>
                ${state.rules.map((r) => `<option value="${r.category_code}" ${state.callCategory === r.category_code ? "selected" : ""}>${esc(state.lang === "fr" ? r.name_fr : r.name_en)}</option>`).join("")}
              </select>
            </div>`
          : ""
      }

      <div class="card">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>${esc(t("reg_no"))}</th>
                <th>${esc(t("customer"))} / ${esc(t("driver"))}</th>
                <th>${esc(t("phone"))}</th>
                <th>${esc(t("category"))}</th>
                <th>${esc(t("last_service"))}</th>
                <th>${esc(state.callView === "appointments" ? "Appointment" : "Reason")}</th>
                <th>${esc(t("status"))}</th>
                <th>${esc(t("actions"))}</th>
              </tr>
            </thead>
            <tbody>
              ${
                items.length === 0
                  ? `<tr><td colspan="8" style="text-align:center;color:var(--muted);padding:24px">${esc(t("no_data"))}</td></tr>`
                  : items
                      .map((it) => {
                        const cleanPhone = normalizeCongoPhoneClient(it.phone);
                        const dispPhone = formatCongoPhone(it.phone);
                        const waPhone = toCongoWhatsApp(it.phone);
                        const waMsg =
                          state.lang === "fr"
                            ? `Bonjour, ici UNO MOTORS Pointe-Noire. Votre véhicule ${it.reg_no} (${it.model}) est attendu pour sa révision périodique (échéance: ${it.next_due_date}). Merci de nous confirmer votre passage.`
                            : `Hello from UNO MOTORS Pointe-Noire. Your vehicle ${it.reg_no} (${it.model}) is due for maintenance (due date: ${it.next_due_date}). Please let us know when you can visit.`;
                        return `
                        <tr>
                          <td>
                            <strong>${esc(it.reg_no)}</strong><br/>
                            <span style="font-size:11px;color:var(--muted)">${esc(it.model)}</span>
                          </td>
                          <td>
                            <strong>${esc(it.customer_name)}</strong><br/>
                            <span style="font-size:11px;color:var(--muted)">${esc(it.driver_name || "-")}</span>
                          </td>
                          <td>
                            ${
                              cleanPhone
                                ? `<div style="display:flex;gap:4px;flex-wrap:wrap;align-items:center">
                                     <a href="tel:${esc(cleanPhone)}" class="btn btn-outline btn-xs">📞 ${esc(dispPhone)}</a>
                                     <a href="https://wa.me/${esc(waPhone)}?text=${encodeURIComponent(waMsg)}" target="_blank" rel="noopener" class="btn btn-whatsapp btn-xs">${esc(t("whatsapp"))}</a>
                                   </div>`
                                : `<span style="color:var(--muted);font-size:12px">No phone</span>`
                            }
                          </td>
                          <td><span class="badge badge-cat">${esc(catLabel(it.category).split(" ")[0])}</span></td>
                          <td>${esc(it.last_service_date)}<br/><span style="font-size:11px;color:var(--muted)">${fmtNum(it.last_km)} km</span></td>
                          <td style="font-size:12px">${esc(state.callView === "appointments" ? it.appointment_date : it.reason_detail)}${it.notes ? `<br/><em style="color:var(--muted)">${esc(it.notes)}</em>` : ""}</td>
                          <td>${callStatusBadge(it.status)}</td>
                          <td>
                            <div style="display:flex;gap:5px;flex-wrap:wrap">
                              <button class="btn btn-primary btn-xs" data-logcall="${it.id}">${esc(t("log_call"))}</button>
                              ${state.user.role === "helper" ? `<button class="btn btn-outline btn-xs" data-clphone="${it.vehicle_id}" data-clplate="${esc(it.reg_no)}" data-clcust="${esc(it.customer_name)}" data-clcur="${esc(it.phone || "")}">${esc(t("request_phone_change"))}</button>` : ""}
                            </div>
                          </td>
                        </tr>`;
                      })
                      .join("")
              }
            </tbody>
          </table>
        </div>
      </div>
    `;

    document.getElementById("cl-view-list").addEventListener("click", () => {
      state.callView = "call_list";
      renderCallList();
    });
    document.getElementById("cl-view-appts").addEventListener("click", () => {
      state.callView = "appointments";
      renderCallList();
    });
    const refBtn = document.getElementById("cl-refresh-btn");
    if (refBtn) {
      refBtn.addEventListener("click", async () => {
        const { data: g } = await api("/api/call-list/generate", {
          method: "POST",
          body: JSON.stringify({ date: state.callDate }),
        });
        showToast(`Call list updated (+${g.added} vehicles)`);
        await refreshStats();
        renderCallList();
      });
    }
    const dInp = document.getElementById("cl-date");
    if (dInp) dInp.addEventListener("change", () => { state.callDate = dInp.value; renderCallList(); });
    const sInp = document.getElementById("cl-status");
    if (sInp) sInp.addEventListener("change", () => { state.callStatus = sInp.value; renderCallList(); });
    const cInp = document.getElementById("cl-cat");
    if (cInp) cInp.addEventListener("change", () => { state.callCategory = cInp.value; renderCallList(); });

    main.querySelectorAll("[data-logcall]").forEach((b) => {
      b.addEventListener("click", () => {
        const item = items.find((x) => x.id === Number(b.getAttribute("data-logcall")));
        if (item) openLogCallModal(item);
      });
    });
    main.querySelectorAll("[data-clphone]").forEach((b) => {
      b.addEventListener("click", () => {
        openPhoneChangeRequestModal({
          id: Number(b.getAttribute("data-clphone")),
          reg_no: b.getAttribute("data-clplate"),
          customer_name: b.getAttribute("data-clcust"),
          phone: b.getAttribute("data-clcur"),
        }, renderCallList);
      });
    });
  }

  function openLogCallModal(item) {
    openModal(
      `${t("log_call")} — ${item.reg_no}`,
      `
      <form id="log-call-form" class="form-stack">
        <div class="alert alert-info">
          <strong>${esc(item.customer_name)}</strong> · ${esc(item.phone || "No phone")} · Due: ${esc(item.next_due_date)}
        </div>
        <div class="field">
          <label>Call Outcome</label>
          <select id="lc-status">
            <option value="confirmed">${esc(t("call_confirmed"))}</option>
            <option value="no_answer">${esc(t("call_no_answer"))} (Auto-retry tomorrow)</option>
            <option value="snoozed">${esc(t("call_snoozed"))}</option>
            <option value="already_serviced">${esc(t("call_already_serviced"))}</option>
            <option value="wrong_number">${esc(t("call_wrong_number"))}</option>
          </select>
        </div>
        <div class="field" id="lc-appt-wrap">
          <label>Confirmed Appointment Date</label>
          <input id="lc-appt-date" type="date" value="${esc(state.callDate)}" />
        </div>
        <div class="field hidden" id="lc-snooze-wrap">
          <label>Snooze Duration</label>
          <select id="lc-snooze-days">
            <option value="7">7 Days</option>
            <option value="14">14 Days</option>
            <option value="30">30 Days</option>
          </select>
        </div>
        <div class="field">
          <label>Notes</label>
          <textarea id="lc-notes" rows="2" placeholder="Spoke with fleet manager / driver...">${esc(item.notes || "")}</textarea>
        </div>
        <div style="display:flex;gap:10px;justify-content:flex-end">
          <button type="button" class="btn btn-outline" id="lc-cancel">${esc(t("cancel"))}</button>
          <button type="submit" class="btn btn-primary">${esc(t("save"))}</button>
        </div>
      </form>
    `
    );

    const stSel = document.getElementById("lc-status");
    const apptWrap = document.getElementById("lc-appt-wrap");
    const snzWrap = document.getElementById("lc-snooze-wrap");
    stSel.addEventListener("change", () => {
      apptWrap.classList.toggle("hidden", stSel.value !== "confirmed");
      snzWrap.classList.toggle("hidden", stSel.value !== "snoozed");
    });

    document.getElementById("lc-cancel").addEventListener("click", closeModal);
    document.getElementById("log-call-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api(`/api/call-list/${item.id}/log`, {
          method: "POST",
          body: JSON.stringify({
            status: stSel.value,
            appointment_date: stSel.value === "confirmed" ? document.getElementById("lc-appt-date").value : "",
            snooze_days: Number(document.getElementById("lc-snooze-days").value || 7),
            notes: document.getElementById("lc-notes").value,
          }),
        });
        closeModal();
        showToast("Call logged!");
        await refreshStats();
        renderCallList();
      } catch (err) {
        alert(err.message);
      }
    });
  }

  // =========================================================================
  // 4. FLEET DATABASE & 360 DOSSIER
  // =========================================================================
  async function renderVehicles() {
    const main = document.getElementById("main-content");
    const qs = new URLSearchParams({
      page: String(state.vehiclesPage),
      limit: "40",
      q: state.vehiclesQuery,
      category: state.vehiclesCategory,
      status: state.vehiclesStatus,
    });
    const { data } = await api(`/api/vehicles?${qs.toString()}`);
    const vehicles = data.vehicles || [];
    const total = data.total || 0;
    const totalPages = Math.max(1, Math.ceil(total / 40));

    main.innerHTML = `
      <div class="section-header">
        <div>
          <h2>${esc(t("tab_vehicles"))}</h2>
          <div class="section-sub">${fmtNum(total)} vehicles</div>
        </div>
        <div class="toolbar" style="margin:0">
          ${state.user.role === "helper" ? `<button class="btn btn-primary btn-sm" id="veh-req-btn">${esc(t("request_vehicle"))}</button>` : ""}
          ${state.user.role === "admin" ? `
            <button class="btn btn-primary btn-sm" id="veh-add-btn">${esc(t("add_vehicle"))}</button>
            <button class="btn btn-outline btn-sm" id="veh-import-btn">${esc(t("import_data"))}</button>
            <button class="btn btn-outline btn-sm" id="veh-merge-btn">${esc(t("merge_dups"))}</button>
          ` : ""}
        </div>
      </div>

      <div class="toolbar">
        <input type="search" id="veh-q" class="search-box" placeholder="${esc(t("search_placeholder"))}" value="${esc(state.vehiclesQuery)}" />
        <select id="veh-cat">
          <option value="">${esc(t("all_categories"))}</option>
          ${state.rules.map((r) => `<option value="${r.category_code}" ${state.vehiclesCategory === r.category_code ? "selected" : ""}>${esc(state.lang === "fr" ? r.name_fr : r.name_en)}</option>`).join("")}
        </select>
        <select id="veh-st">
          <option value="">${esc(t("all_statuses"))}</option>
          <option value="overdue" ${state.vehiclesStatus === "overdue" ? "selected" : ""}>${esc(t("status_overdue"))}</option>
          <option value="due_soon" ${state.vehiclesStatus === "due_soon" ? "selected" : ""}>${esc(t("status_due_soon"))}</option>
          <option value="ok" ${state.vehiclesStatus === "ok" ? "selected" : ""}>${esc(t("status_ok"))}</option>
          <option value="in_garage" ${state.vehiclesStatus === "in_garage" ? "selected" : ""}>${esc(t("status_in_garage"))}</option>
          <option value="snoozed" ${state.vehiclesStatus === "snoozed" ? "selected" : ""}>${esc(t("status_snoozed"))}</option>
        </select>
      </div>

      <div class="card">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>${esc(t("reg_no"))}</th>
                <th>${esc(t("customer"))}</th>
                <th>${esc(t("phone"))}</th>
                <th>${esc(t("model"))}</th>
                <th>${esc(t("last_service"))}</th>
                <th>${esc(t("next_due"))}</th>
                <th>${esc(t("status"))}</th>
                <th>${esc(t("actions"))}</th>
              </tr>
            </thead>
            <tbody>
              ${
                vehicles.length === 0
                  ? `<tr><td colspan="8" style="text-align:center;color:var(--muted);padding:24px">${esc(t("no_data"))}</td></tr>`
                  : vehicles
                      .map(
                        (v) => `
                      <tr>
                        <td><strong>${esc(v.reg_no)}</strong><br/><span style="font-size:11px;color:var(--muted)">${esc(v.chassis_no || "-")}</span></td>
                        <td>${esc(v.customer_name)}<br/><span style="font-size:11px;color:var(--muted)">${esc(v.driver_name || "")}</span></td>
                        <td>${esc(v.phone ? formatCongoPhone(v.phone) : "-")}</td>
                        <td>${esc(v.model)}<br/><span class="badge badge-cat">${esc(catLabel(v.category).split(" ")[0])}</span></td>
                        <td>${esc(v.last_service_date)}<br/><span style="font-size:11px;color:var(--muted)">${fmtNum(v.last_km)} km (${v.total_visits}v)</span></td>
                        <td><strong>${esc(v.next_due_date)}</strong><br/><span style="font-size:11px;color:var(--muted)">${v.next_due_km > 0 ? fmtNum(v.next_due_km) + " km" : "Time-based"}</span></td>
                        <td>${statusBadge(v.reminder_status)}</td>
                        <td>
                          <div style="display:flex;gap:5px">
                            <button class="btn btn-outline btn-xs" data-dossier="${v.id}">${esc(t("view_dossier"))}</button>
                            ${state.user.role === "helper" ? `<button class="btn btn-outline btn-xs" data-vreqphone="${v.id}">${esc(t("request_phone_change"))}</button>` : ""}
                            ${state.user.role === "garage" || state.user.role === "admin" ? `<button class="btn btn-primary btn-xs" data-vgatein="${v.id}">In</button>` : ""}
                          </div>
                        </td>
                      </tr>`
                      )
                      .join("")
              }
            </tbody>
          </table>
        </div>
        <div class="pagination">
          <span style="font-size:12px;color:var(--muted)">Page ${state.vehiclesPage} / ${totalPages}</span>
          <div style="display:flex;gap:6px">
            <button class="btn btn-outline btn-sm" id="vp-prev" ${state.vehiclesPage <= 1 ? "disabled" : ""}>← Prev</button>
            <button class="btn btn-outline btn-sm" id="vp-next" ${state.vehiclesPage >= totalPages ? "disabled" : ""}>Next →</button>
          </div>
        </div>
      </div>
    `;

    let qt = null;
    document.getElementById("veh-q").addEventListener("input", (e) => {
      clearTimeout(qt);
      qt = setTimeout(() => {
        state.vehiclesQuery = e.target.value;
        state.vehiclesPage = 1;
        renderVehicles();
      }, 280);
    });
    document.getElementById("veh-cat").addEventListener("change", (e) => {
      state.vehiclesCategory = e.target.value;
      state.vehiclesPage = 1;
      renderVehicles();
    });
    document.getElementById("veh-st").addEventListener("change", (e) => {
      state.vehiclesStatus = e.target.value;
      state.vehiclesPage = 1;
      renderVehicles();
    });
    document.getElementById("vp-prev").addEventListener("click", () => {
      if (state.vehiclesPage > 1) { state.vehiclesPage--; renderVehicles(); }
    });
    document.getElementById("vp-next").addEventListener("click", () => {
      if (state.vehiclesPage < totalPages) { state.vehiclesPage++; renderVehicles(); }
    });

    const reqBtn = document.getElementById("veh-req-btn");
    if (reqBtn) reqBtn.addEventListener("click", () => openRequestVehicleModal());
    const addBtn = document.getElementById("veh-add-btn");
    if (addBtn) addBtn.addEventListener("click", () => openAdminAddVehicleModal());
    const impBtn = document.getElementById("veh-import-btn");
    if (impBtn) impBtn.addEventListener("click", () => openImportDataModal());
    const mergeBtn = document.getElementById("veh-merge-btn");
    if (mergeBtn) mergeBtn.addEventListener("click", () => openMergeModal());

    main.querySelectorAll("[data-dossier]").forEach((b) =>
      b.addEventListener("click", () => openVehicleDossierModal(Number(b.getAttribute("data-dossier"))))
    );
    main.querySelectorAll("[data-vreqphone]").forEach((b) =>
      b.addEventListener("click", () => {
        const veh = vehicles.find((x) => x.id === Number(b.getAttribute("data-vreqphone")));
        if (veh) openPhoneChangeRequestModal(veh, renderVehicles);
      })
    );
    main.querySelectorAll("[data-vgatein]").forEach((b) =>
      b.addEventListener("click", () => openGateInModal(Number(b.getAttribute("data-vgatein"))))
    );
  }

  function openPhoneChangeRequestModal(v, onDone) {
    openModal(
      `${t("request_phone_title")} — ${v.reg_no}`,
      `
      <form id="req-phone-modal-form" class="form-stack">
        <div class="alert alert-info">
          This change will only take effect after <strong>Admin</strong> approves it.
        </div>
        <div class="grid-2">
          <div class="field">
            <label>${esc(t("reg_no"))}</label>
            <input value="${esc(v.reg_no)}" disabled />
          </div>
          <div class="field">
            <label>${esc(t("customer"))}</label>
            <input value="${esc(v.customer_name || "")}" disabled />
          </div>
        </div>
        <div class="grid-2">
          <div class="field">
            <label>Current Phone</label>
            <input value="${esc(v.phone ? formatCongoPhone(v.phone) : "None")}" disabled />
          </div>
          <div class="field">
            <label>New Phone * <span style="color:var(--muted);font-weight:400">(9 digits: 04 / 05 / 06)</span></label>
            <input id="rpc-phone" required placeholder="e.g. 05 330 25 25" />
          </div>
        </div>
        <div class="field">
          <label>Reason / Notes</label>
          <input id="rpc-notes" placeholder="e.g. Customer updated Airtel/MTN number" />
        </div>
        <div style="display:flex;gap:10px;justify-content:flex-end">
          <button type="button" class="btn btn-outline" id="rpc-cancel">${esc(t("cancel"))}</button>
          <button type="submit" class="btn btn-primary">Send for Admin Approval</button>
        </div>
      </form>
    `
    );
    const pInp = document.getElementById("rpc-phone");
    pInp.addEventListener("blur", () => {
      if (pInp.value.trim()) pInp.value = formatCongoPhone(pInp.value);
    });
    document.getElementById("rpc-cancel").addEventListener("click", closeModal);
    document.getElementById("req-phone-modal-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api("/api/vehicle-requests", {
          method: "POST",
          body: JSON.stringify({
            request_type: "phone_change",
            vehicle_id: v.id,
            phone: normalizeCongoPhoneClient(pInp.value),
            notes: document.getElementById("rpc-notes").value,
          }),
        });
        showToast("Phone change request sent for Admin approval!");
        closeModal();
        await refreshStats();
        renderNav();
        if (onDone) onDone();
      } catch (err) {
        alert(err.message);
      }
    });
  }

  async function openVehicleDossierModal(vid) {
    const { data } = await api(`/api/vehicles/${vid}`);
    const v = data.vehicle;
    const visits = data.visits || [];
    const pendingReqs = data.pending_phone_requests || [];
    const canEdit = state.user.role === "admin" || state.user.role === "garage";
    const isHelper = state.user.role === "helper";

    openModal(
      `${v.reg_no} — ${v.customer_name}`,
      `
      <div class="grid-2" style="margin-bottom:14px">
        <div class="card" style="margin:0;padding:12px">
          <div><strong>Model:</strong> ${esc(v.model)} (${esc(catLabel(v.category))})</div>
          <div><strong>Chassis:</strong> ${esc(v.chassis_no || "-")}</div>
          <div><strong>Phone / Driver:</strong> ${esc(v.phone ? formatCongoPhone(v.phone) : "-")} · ${esc(v.driver_name || "-")}</div>
          ${v.total_spend !== undefined ? `<div><strong>Total Lifetime Spend:</strong> ${fmtNum(v.total_spend)} FCFA</div>` : ""}
        </div>
        <div class="card" style="margin:0;padding:12px">
          <div><strong>Status:</strong> ${statusBadge(v.reminder_status)}</div>
          <div><strong>Last Service:</strong> ${esc(v.last_service_date)} (${fmtNum(v.last_km)} km)</div>
          <div><strong>Next Due Date:</strong> <span style="color:var(--uno-red);font-weight:700">${esc(v.next_due_date)}</span></div>
          <div><strong>Next Due KM:</strong> ${v.next_due_km > 0 ? fmtNum(v.next_due_km) + " km" : "Time-based"}</div>
        </div>
      </div>

      ${
        pendingReqs.length
          ? `<div class="alert alert-warn" style="margin-bottom:14px">
               <div><strong>Pending Phone Change Approval:</strong>
                 ${esc(pendingReqs[0].old_phone ? formatCongoPhone(pendingReqs[0].old_phone) : "None")}
                 → <strong>${esc(formatCongoPhone(pendingReqs[0].phone))}</strong>
                 (by ${esc(pendingReqs[0].requested_by)}${pendingReqs[0].notes ? ` · ${esc(pendingReqs[0].notes)}` : ""})
               </div>
               ${
                 state.user.role === "admin"
                   ? `<div style="margin-top:8px;display:flex;gap:8px">
                        <button type="button" class="btn btn-success btn-xs" id="dos-approve-phone" data-rid="${pendingReqs[0].id}">${esc(t("approve"))}</button>
                        <button type="button" class="btn btn-danger btn-xs" id="dos-reject-phone" data-rid="${pendingReqs[0].id}">${esc(t("reject"))}</button>
                      </div>`
                   : ""
               }
             </div>`
          : ""
      }

      ${
        canEdit
          ? `<form id="edit-veh-form" class="card" style="margin-bottom:14px;padding:12px;background:#F8FAFC">
              <div style="font-weight:700;font-size:12px;margin-bottom:8px">Quick Update Info</div>
              <div class="grid-3">
                <div class="field"><label>${esc(t("phone"))}</label><input id="ev-phone" value="${esc(v.phone ? formatCongoPhone(v.phone) : "")}" /></div>
                <div class="field"><label>${esc(t("driver"))}</label><input id="ev-driver" value="${esc(v.driver_name || "")}" /></div>
                <div class="field"><label>${esc(t("category"))}</label>
                  <select id="ev-cat">${state.rules.map((r) => `<option value="${r.category_code}" ${v.category === r.category_code ? "selected" : ""}>${esc(r.name_en)}</option>`).join("")}</select>
                </div>
              </div>
              <div style="margin-top:8px;text-align:right">
                <button type="submit" class="btn btn-primary btn-xs">${esc(t("save"))}</button>
              </div>
            </form>`
          : isHelper
            ? `<form id="req-phone-form" class="card" style="margin-bottom:14px;padding:12px;background:#F8FAFC">
                 <div style="font-weight:700;font-size:12px;margin-bottom:8px">Request Phone Number Change (Requires Admin Approval)</div>
                 <div class="grid-2">
                   <div class="field"><label>New Phone * (04 / 05 / 06)</label><input id="rp-phone" required placeholder="e.g. 05 330 25 25" /></div>
                   <div class="field"><label>Reason / Notes</label><input id="rp-notes" placeholder="e.g. Customer updated number" /></div>
                 </div>
                 <div style="margin-top:8px;text-align:right">
                   <button type="submit" class="btn btn-primary btn-xs" ${pendingReqs.length ? "disabled" : ""}>${pendingReqs.length ? "Pending Admin Approval" : "Submit Phone Change"}</button>
                 </div>
               </form>`
            : ""
      }

      <h4 style="margin:0 0 8px">Service History (${visits.length})</h4>
      <div class="table-wrap" style="max-height:260px;overflow-y:auto">
        <table>
          <thead><tr><th>Date</th><th>JC #</th><th>KM</th><th>Complaint / Action</th>${state.user.role !== "helper" ? "<th>Total</th>" : ""}</tr></thead>
          <tbody>
            ${visits
              .map(
                (vi) => `
              <tr>
                <td>${esc(vi.service_date)}</td>
                <td><strong>${esc(vi.jc_no)}</strong></td>
                <td>${fmtNum(vi.kms)}</td>
                <td style="font-size:12px">${esc(vi.customer_voice || "")} ${vi.action_taken ? "→ " + esc(vi.action_taken) : ""}</td>
                ${state.user.role !== "helper" ? `<td>${fmtNum(vi.total_amount)}</td>` : ""}
              </tr>`
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `
    );

    const evPhoneEl = document.getElementById("ev-phone");
    if (evPhoneEl) {
      evPhoneEl.addEventListener("blur", () => {
        if (evPhoneEl.value.trim()) evPhoneEl.value = formatCongoPhone(evPhoneEl.value);
      });
    }
    const ef = document.getElementById("edit-veh-form");
    if (ef) {
      ef.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await api(`/api/vehicles/${vid}`, {
            method: "PUT",
            body: JSON.stringify({
              phone: normalizeCongoPhoneClient(document.getElementById("ev-phone").value),
              driver_name: document.getElementById("ev-driver").value,
              category: document.getElementById("ev-cat").value,
            }),
          });
          showToast("Vehicle updated!");
          closeModal();
          renderVehicles();
        } catch (err) {
          alert(err.message);
        }
      });
    }

    const rpPhoneEl = document.getElementById("rp-phone");
    if (rpPhoneEl) {
      rpPhoneEl.addEventListener("blur", () => {
        if (rpPhoneEl.value.trim()) rpPhoneEl.value = formatCongoPhone(rpPhoneEl.value);
      });
    }
    const rpf = document.getElementById("req-phone-form");
    if (rpf) {
      rpf.addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
          await api("/api/vehicle-requests", {
            method: "POST",
            body: JSON.stringify({
              request_type: "phone_change",
              vehicle_id: vid,
              phone: normalizeCongoPhoneClient(document.getElementById("rp-phone").value),
              notes: document.getElementById("rp-notes").value,
            }),
          });
          showToast("Phone change request sent for Admin approval!");
          await refreshStats();
          renderNav();
          openVehicleDossierModal(vid);
        } catch (err) {
          alert(err.message);
        }
      });
    }

    const dosApp = document.getElementById("dos-approve-phone");
    if (dosApp) {
      dosApp.addEventListener("click", async () => {
        try {
          const rid = Number(dosApp.getAttribute("data-rid"));
          await api(`/api/vehicle-requests/${rid}/review`, {
            method: "POST",
            body: JSON.stringify({ action: "approve" }),
          });
          showToast("Phone number updated & approved!");
          await refreshStats();
          renderNav();
          openVehicleDossierModal(vid);
        } catch (err) {
          alert(err.message);
        }
      });
    }
    const dosRej = document.getElementById("dos-reject-phone");
    if (dosRej) {
      dosRej.addEventListener("click", async () => {
        try {
          const rid = Number(dosRej.getAttribute("data-rid"));
          await api(`/api/vehicle-requests/${rid}/review`, {
            method: "POST",
            body: JSON.stringify({ action: "reject" }),
          });
          showToast("Phone change request rejected.");
          await refreshStats();
          renderNav();
          openVehicleDossierModal(vid);
        } catch (err) {
          alert(err.message);
        }
      });
    }
  }

  function openRequestVehicleModal() {
    openModal(
      t("request_vehicle"),
      `
      <form id="req-veh-form" class="form-stack">
        <div class="alert alert-info">New vehicle additions are sent to the <strong>Admin</strong> for approval before entering the master fleet database.</div>
        <div class="grid-2">
          <div class="field">
            <label>${esc(t("reg_no"))} * <span style="color:var(--muted);font-weight:400">(3 digits, 2 letters, 1 letter/digit)</span></label>
            <input id="rv-reg" required placeholder="e.g. 311 AP 5" />
          </div>
          <div class="field"><label>${esc(t("customer"))} *</label><input id="rv-cust" required /></div>
        </div>
        <div class="grid-2">
          <div class="field">
            <label>${esc(t("phone"))} <span style="color:var(--muted);font-weight:400">(9 digits: 04 / 05 / 06)</span></label>
            <input id="rv-phone" placeholder="e.g. 05 330 25 25" />
          </div>
          <div class="field"><label>${esc(t("driver"))}</label><input id="rv-driver" /></div>
        </div>
        <div class="grid-3">
          <div class="field"><label>${esc(t("category"))}</label>
            <select id="rv-cat">${state.rules.map((r) => `<option value="${r.category_code}">${esc(state.lang === "fr" ? r.name_fr : r.name_en)}</option>`).join("")}</select>
          </div>
          <div class="field"><label>${esc(t("model"))}</label><input id="rv-model" placeholder="PHOENIX / TVS HLX..." /></div>
          <div class="field"><label>Current KM</label><input id="rv-km" type="number" min="0" value="0" /></div>
        </div>
        <div class="field"><label>${esc(t("chassis"))}</label><input id="rv-chassis" /></div>
        <div class="field"><label>Notes</label><textarea id="rv-notes" rows="2"></textarea></div>
        <label style="display:flex;align-items:center;gap:8px;font-size:12px;cursor:pointer">
          <input id="rv-special" type="checkbox" style="width:auto" />
          <span>Special / non-standard temporary plate</span>
        </label>
        <div style="display:flex;gap:10px;justify-content:flex-end">
          <button type="button" class="btn btn-outline" id="rv-cancel">${esc(t("cancel"))}</button>
          <button type="submit" class="btn btn-primary">Submit for Admin Approval</button>
        </div>
      </form>
    `
    );
    document.getElementById("rv-reg").addEventListener("blur", (e) => { e.target.value = formatCongoPlate(e.target.value); });
    document.getElementById("rv-phone").addEventListener("blur", (e) => { e.target.value = formatCongoPhone(e.target.value); });
    document.getElementById("rv-cancel").addEventListener("click", closeModal);
    document.getElementById("req-veh-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api("/api/vehicle-requests", {
          method: "POST",
          body: JSON.stringify({
            reg_no: formatCongoPlate(document.getElementById("rv-reg").value),
            customer_name: document.getElementById("rv-cust").value,
            phone: normalizeCongoPhoneClient(document.getElementById("rv-phone").value),
            driver_name: document.getElementById("rv-driver").value,
            category: document.getElementById("rv-cat").value,
            model: document.getElementById("rv-model").value,
            current_km: Number(document.getElementById("rv-km").value || 0),
            chassis_no: document.getElementById("rv-chassis").value,
            notes: document.getElementById("rv-notes").value,
            allow_special_plate: document.getElementById("rv-special").checked,
          }),
        });
        closeModal();
        showToast("Vehicle request submitted to Admin!");
        await refreshStats();
        renderApp();
      } catch (err) {
        alert(err.message);
      }
    });
  }

  function openAdminAddVehicleModal() {
    openModal(
      t("add_vehicle"),
      `
      <form id="add-veh-form" class="form-stack">
        <div class="grid-2">
          <div class="field">
            <label>${esc(t("reg_no"))} * <span style="color:var(--muted);font-weight:400">(3 digits, 2 letters, 1 letter/digit)</span></label>
            <input id="av-reg" required placeholder="e.g. 311 AP 5" />
          </div>
          <div class="field"><label>${esc(t("customer"))} *</label><input id="av-cust" required /></div>
        </div>
        <div class="grid-2">
          <div class="field">
            <label>${esc(t("phone"))} <span style="color:var(--muted);font-weight:400">(9 digits: 04 / 05 / 06)</span></label>
            <input id="av-phone" placeholder="e.g. 05 330 25 25" />
          </div>
          <div class="field"><label>${esc(t("driver"))}</label><input id="av-driver" /></div>
        </div>
        <div class="grid-3">
          <div class="field"><label>${esc(t("category"))}</label>
            <select id="av-cat">${state.rules.map((r) => `<option value="${r.category_code}">${esc(r.name_en)}</option>`).join("")}</select>
          </div>
          <div class="field"><label>${esc(t("model"))}</label><input id="av-model" /></div>
          <div class="field"><label>Last KM</label><input id="av-km" type="number" min="0" value="0" /></div>
        </div>
        <div class="grid-2">
          <div class="field"><label>${esc(t("chassis"))}</label><input id="av-chassis" /></div>
          <div class="field"><label>Last Service Date</label><input id="av-date" type="date" value="${new Date().toISOString().slice(0, 10)}" /></div>
        </div>
        <label style="display:flex;align-items:center;gap:8px;font-size:12px;cursor:pointer">
          <input id="av-special" type="checkbox" style="width:auto" />
          <span>Special / non-standard temporary plate</span>
        </label>
        <div style="display:flex;gap:10px;justify-content:flex-end">
          <button type="button" class="btn btn-outline" id="av-cancel">${esc(t("cancel"))}</button>
          <button type="submit" class="btn btn-primary">${esc(t("save"))}</button>
        </div>
      </form>
    `
    );
    document.getElementById("av-reg").addEventListener("blur", (e) => { e.target.value = formatCongoPlate(e.target.value); });
    document.getElementById("av-phone").addEventListener("blur", (e) => { e.target.value = formatCongoPhone(e.target.value); });
    document.getElementById("av-cancel").addEventListener("click", closeModal);
    document.getElementById("add-veh-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api("/api/vehicles", {
          method: "POST",
          body: JSON.stringify({
            reg_no: formatCongoPlate(document.getElementById("av-reg").value),
            customer_name: document.getElementById("av-cust").value,
            phone: normalizeCongoPhoneClient(document.getElementById("av-phone").value),
            driver_name: document.getElementById("av-driver").value,
            category: document.getElementById("av-cat").value,
            model: document.getElementById("av-model").value,
            last_km: Number(document.getElementById("av-km").value || 0),
            chassis_no: document.getElementById("av-chassis").value,
            last_service_date: document.getElementById("av-date").value,
            allow_special_plate: document.getElementById("av-special").checked,
          }),
        });
        closeModal();
        showToast("Vehicle added!");
        await refreshStats();
        renderVehicles();
      } catch (err) {
        alert(err.message);
      }
    });
  }

  function openMergeModal() {
    openModal(
      t("merge_dups"),
      `
      <form id="merge-form" class="form-stack">
        <div class="alert alert-warn">Moves all historical visits and call logs from <strong>Source Vehicle ID</strong> into <strong>Target Vehicle ID</strong>, then deletes the duplicate source record.</div>
        <div class="grid-2">
          <div class="field"><label>Source Vehicle ID (Duplicate to remove)</label><input id="mg-src" type="number" required /></div>
          <div class="field"><label>Target Vehicle ID (Keep)</label><input id="mg-tgt" type="number" required /></div>
        </div>
        <div style="display:flex;gap:10px;justify-content:flex-end">
          <button type="button" class="btn btn-outline" id="mg-cancel">${esc(t("cancel"))}</button>
          <button type="submit" class="btn btn-danger">${esc(t("merge_dups"))}</button>
        </div>
      </form>
    `
    );
    document.getElementById("mg-cancel").addEventListener("click", closeModal);
    document.getElementById("merge-form").addEventListener("submit", async (e) => {
      e.preventDefault();
      try {
        await api("/api/vehicles/merge", {
          method: "POST",
          body: JSON.stringify({
            source_id: Number(document.getElementById("mg-src").value),
            target_id: Number(document.getElementById("mg-tgt").value),
          }),
        });
        closeModal();
        showToast("Vehicles merged!");
        renderVehicles();
      } catch (err) {
        alert(err.message);
      }
    });
  }

  function openImportDataModal() {
    openModal(
      t("import_data"),
      `
      <form id="import-form" class="form-stack">
        <div class="alert alert-info">
          Upload any <strong>.CSV</strong> or <strong>.XLSX</strong> file to import vehicles, customer phone numbers, or service visit records.
          Reminder dates and Tomorrow's Call List update automatically.
        </div>
        <div class="grid-2">
          <div class="field">
            <label>Import Type</label>
            <select id="imp-mode">
              <option value="vehicles">Vehicles &amp; Customer Contacts (Upsert)</option>
              <option value="visits">Service Visits / Workshop History</option>
            </select>
          </div>
          <div class="field">
            <label>Download Sample Template</label>
            <div style="display:flex;gap:8px;padding-top:4px">
              <a class="btn btn-outline btn-sm" href="/api/import/template?mode=vehicles">Vehicles CSV</a>
              <a class="btn btn-outline btn-sm" href="/api/import/template?mode=visits">Visits CSV</a>
            </div>
          </div>
        </div>
        <div class="field">
          <label>Select File (.csv, .xlsx, .xlsm)</label>
          <input id="imp-file" type="file" accept=".csv,.xlsx,.xlsm" required />
        </div>
        <label style="display:flex;align-items:center;gap:8px;font-size:13px;cursor:pointer">
          <input id="imp-update" type="checkbox" checked style="width:auto" />
          <span>Update missing phone, driver, chassis, or mileage on existing vehicles</span>
        </label>
        <div id="imp-result" class="hidden"></div>
        <div style="display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap">
          <button type="button" class="btn btn-outline" id="imp-cancel">${esc(t("cancel"))}</button>
          <button type="button" class="btn btn-outline" id="imp-preview-btn">Preview (Dry Run)</button>
          <button type="submit" class="btn btn-primary">Import Now</button>
        </div>
      </form>
    `
    );

    const readFileBase64 = (file) =>
      new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result || ""));
        reader.onerror = () => reject(new Error("Failed to read file"));
        reader.readAsDataURL(file);
      });

    const executeImport = async (dryRun) => {
      const fileInput = document.getElementById("imp-file");
      const resBox = document.getElementById("imp-result");
      const file = fileInput.files && fileInput.files[0];
      if (!file) {
        resBox.className = "alert alert-danger";
        resBox.textContent = "Please choose a CSV or Excel file first.";
        resBox.classList.remove("hidden");
        return;
      }
      resBox.className = "alert alert-info";
      resBox.textContent = dryRun ? "Analyzing file..." : "Importing records...";
      resBox.classList.remove("hidden");

      try {
        const b64 = await readFileBase64(file);
        const { data } = await api("/api/import", {
          method: "POST",
          body: JSON.stringify({
            mode: document.getElementById("imp-mode").value,
            filename: file.name,
            content_base64: b64,
            update_existing: document.getElementById("imp-update").checked,
            dry_run: dryRun,
          }),
        });
        const s = data.stats;
        resBox.className = dryRun ? "alert alert-warn" : "alert alert-info";
        resBox.innerHTML = `
          <div><strong>${dryRun ? "PREVIEW (Not Saved Yet)" : "IMPORT COMPLETE"}</strong> — ${esc(file.name)}</div>
          <div style="margin-top:6px;font-size:12px">
            Total Rows: <strong>${s.total_rows}</strong> ·
            New Vehicles: <strong>${s.inserted_vehicles}</strong> ·
            Updated Vehicles: <strong>${s.updated_vehicles}</strong> ·
            New Visits: <strong>${s.inserted_visits}</strong> ·
            Skipped Duplicates: <strong>${s.skipped_duplicates}</strong> ·
            Invalid/Blank Plate: <strong>${s.skipped_invalid}</strong> ·
            Call List Added: <strong>${s.call_list_added || 0}</strong>
          </div>
          ${s.errors && s.errors.length ? `<div style="margin-top:6px;font-size:11px;color:var(--uno-red-dark)">${s.errors.map((e) => esc(e)).join("<br/>")}</div>` : ""}
        `;
        if (!dryRun) {
          showToast("Data imported successfully!");
          await refreshStats();
          renderApp();
        }
      } catch (err) {
        resBox.className = "alert alert-danger";
        resBox.textContent = err.message;
      }
    };

    document.getElementById("imp-cancel").addEventListener("click", closeModal);
    document.getElementById("imp-preview-btn").addEventListener("click", () => executeImport(true));
    document.getElementById("import-form").addEventListener("submit", (e) => {
      e.preventDefault();
      executeImport(false);
    });
  }

  // =========================================================================
  // 5. APPROVALS QUEUE (ADMIN & SHOP HELPER)
  // =========================================================================
  async function renderApprovals() {
    const main = document.getElementById("main-content");
    const { data } = await api("/api/vehicle-requests");
    const reqs = data.requests || [];

    main.innerHTML = `
      <div class="section-header">
        <div>
          <h2>${esc(t("tab_approvals"))}</h2>
          <div class="section-sub">Shop Helper requests → Admin approval</div>
        </div>
        ${state.user.role === "helper" || state.user.role === "admin" ? `<button class="btn btn-primary btn-sm" id="app-new-req">${esc(t("request_vehicle"))}</button>` : ""}
      </div>

      <div class="card">
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th><th>Type</th><th>${esc(t("reg_no"))}</th><th>${esc(t("customer"))}</th>
                <th>${esc(t("phone"))}</th><th>${esc(t("category"))} / Details</th>
                <th>Requested By</th><th>${esc(t("status"))}</th>
                ${state.user.role === "admin" ? `<th>${esc(t("actions"))}</th>` : ""}
              </tr>
            </thead>
            <tbody>
              ${
                reqs.length === 0
                  ? `<tr><td colspan="9" style="text-align:center;color:var(--muted);padding:24px">${esc(t("no_data"))}</td></tr>`
                  : reqs
                      .map(
                        (r) => {
                          const isPhone = r.request_type === "phone_change";
                          const phoneHtml = isPhone
                            ? `<span style="color:var(--muted);text-decoration:line-through;font-size:11px">${esc(r.old_phone ? formatCongoPhone(r.old_phone) : "None")}</span>
                               <br/><strong style="color:var(--uno-teal)">→ ${esc(r.phone ? formatCongoPhone(r.phone) : "-")}</strong>`
                            : esc(r.phone ? formatCongoPhone(r.phone) : "-");
                          return `
                      <tr>
                        <td>${esc(r.created_at.slice(0, 10))}</td>
                        <td><span class="badge ${isPhone ? "badge-due_soon" : "badge-cat"}">${isPhone ? "Phone Change" : "New Vehicle"}</span></td>
                        <td><strong>${esc(r.reg_no)}</strong><br/><span style="font-size:11px;color:var(--muted)">${esc(r.chassis_no || "")}</span></td>
                        <td>${esc(r.customer_name)}</td>
                        <td>${phoneHtml}</td>
                        <td>${esc(catLabel(r.category).split(" ")[0])} · ${esc(r.model || "-")}${r.notes ? `<br/><span style="font-size:11px;color:var(--muted)">${esc(r.notes)}</span>` : ""}</td>
                        <td>${esc(r.requested_by)}</td>
                        <td><span class="badge badge-${r.status === "approved" ? "confirmed" : r.status === "rejected" ? "overdue" : "pending"}">${esc(r.status)}</span></td>
                        ${
                          state.user.role === "admin"
                            ? `<td>${
                                r.status === "pending"
                                  ? `<div style="display:flex;gap:5px">
                                       <button class="btn btn-success btn-xs" data-rev="${r.id}" data-rtype="${esc(r.request_type || "add_vehicle")}" data-act="approve">${esc(t("approve"))}</button>
                                       <button class="btn btn-danger btn-xs" data-rev="${r.id}" data-rtype="${esc(r.request_type || "add_vehicle")}" data-act="reject">${esc(t("reject"))}</button>
                                     </div>`
                                  : `<span style="font-size:11px;color:var(--muted)">By ${esc(r.reviewed_by)}</span>`
                              }</td>`
                            : ""
                        }
                      </tr>`;
                        }
                      )
                      .join("")
              }
            </tbody>
          </table>
        </div>
      </div>
    `;

    const newBtn = document.getElementById("app-new-req");
    if (newBtn) newBtn.addEventListener("click", () => openRequestVehicleModal());

    main.querySelectorAll("[data-rev]").forEach((b) => {
      b.addEventListener("click", async () => {
        const rid = Number(b.getAttribute("data-rev"));
        const act = b.getAttribute("data-act");
        const rtype = b.getAttribute("data-rtype");
        try {
          await api(`/api/vehicle-requests/${rid}/review`, {
            method: "POST",
            body: JSON.stringify({ action: act }),
          });
          showToast(
            act === "approve"
              ? rtype === "phone_change"
                ? "Phone number updated & approved!"
                : "Vehicle approved & added to fleet!"
              : "Request rejected."
          );
          await refreshStats();
          renderNav();
          renderApprovals();
        } catch (err) {
          alert(err.message);
        }
      });
    });
  }

  // =========================================================================
  // 6. ADMIN & AUDIT PANEL
  // =========================================================================
  async function renderAdminPanel() {
    const main = document.getElementById("main-content");
    const isAdmin = state.user.role === "admin";
    const reqs = [api("/api/rules"), api("/api/audit-logs")];
    if (isAdmin) reqs.push(api("/api/users"));
    const results = await Promise.all(reqs);
    state.rules = results[0].data.rules || [];
    const logs = results[1].data.logs || [];
    const users = isAdmin ? results[2].data.users || [] : [];

    let html = `<div class="section-header"><h2>${esc(isAdmin ? t("tab_admin") : t("audit_title"))}</h2></div>`;

    if (isAdmin) {
      html += `
        <div class="card">
          <h3 class="card-title">
            <span>${esc(t("import_data"))}</span>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <a class="btn btn-outline btn-xs" href="/api/import/template?mode=vehicles">Vehicles Template CSV</a>
              <a class="btn btn-outline btn-xs" href="/api/import/template?mode=visits">Visits Template CSV</a>
              <button class="btn btn-primary btn-sm" id="admin-import-btn">${esc(t("import_data"))}</button>
            </div>
          </h3>
          <div style="font-size:13px;color:var(--muted)">
            Import bulk customer contacts, new trucks/bikes/cars, or Excel/CSV service history files. Duplicate plates are merged automatically and reminder dates recalculate immediately.
          </div>
        </div>

        <div class="card">
          <h3 class="card-title">${esc(t("service_rules_title"))}</h3>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>${esc(t("category"))}</th>
                  <th>Interval (KM)</th>
                  <th>Interval (Months)</th>
                  <th>Warn (Days)</th>
                  <th>Est. Daily KM</th>
                  <th>Use Daily Est.</th>
                  <th>${esc(t("actions"))}</th>
                </tr>
              </thead>
              <tbody>
                ${state.rules
                  .map(
                    (r) => `
                  <tr data-rule-row="${r.category_code}">
                    <td><strong>${esc(state.lang === "fr" ? r.name_fr : r.name_en)}</strong></td>
                    <td><input type="number" class="r-km" value="${r.interval_km}" style="width:90px;padding:5px" /></td>
                    <td><input type="number" class="r-mo" value="${r.interval_months}" style="width:70px;padding:5px" /></td>
                    <td><input type="number" class="r-wd" value="${r.warn_days}" style="width:70px;padding:5px" /></td>
                    <td><input type="number" class="r-dk" value="${r.default_daily_km}" style="width:70px;padding:5px" /></td>
                    <td><input type="checkbox" class="r-est" ${r.use_daily_estimate ? "checked" : ""} /></td>
                    <td><button class="btn btn-primary btn-xs" data-saverule="${r.category_code}">${esc(t("save"))}</button></td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <h3 class="card-title">${esc(t("users_title"))}</h3>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Username</th><th>Full Name</th><th>Role</th><th>Phone</th><th>Active</th></tr></thead>
              <tbody>
                ${users
                  .map(
                    (u) => `
                  <tr>
                    <td><strong>${esc(u.username)}</strong></td>
                    <td>${esc(u.full_name)}</td>
                    <td><span class="role-badge">${esc(u.role)}</span></td>
                    <td>${esc(u.phone || "-")}</td>
                    <td>${u.active ? "✅" : "❌"}</td>
                  </tr>`
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        </div>
      `;
    }

    html += `
      <div class="card">
        <h3 class="card-title">${esc(t("audit_title"))}</h3>
        <div class="table-wrap" style="max-height:360px;overflow-y:auto">
          <table>
            <thead><tr><th>Time</th><th>User</th><th>Role</th><th>Action</th><th>Details</th></tr></thead>
            <tbody>
              ${logs
                .map(
                  (l) => `
                <tr>
                  <td style="white-space:nowrap">${esc(l.created_at)}</td>
                  <td><strong>${esc(l.username)}</strong></td>
                  <td>${esc(l.role)}</td>
                  <td><span class="badge badge-cat">${esc(l.action)}</span></td>
                  <td style="font-size:12px">${esc(l.details)}</td>
                </tr>`
                )
                .join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;

    main.innerHTML = html;

    if (isAdmin) {
      const admImpBtn = document.getElementById("admin-import-btn");
      if (admImpBtn) admImpBtn.addEventListener("click", () => openImportDataModal());
      main.querySelectorAll("[data-saverule]").forEach((b) => {
        b.addEventListener("click", async () => {
          const cat = b.getAttribute("data-saverule");
          const tr = main.querySelector(`tr[data-rule-row='${cat}']`);
          try {
            const { data } = await api(`/api/rules/${cat}`, {
              method: "PUT",
              body: JSON.stringify({
                interval_km: Number(tr.querySelector(".r-km").value),
                interval_months: Number(tr.querySelector(".r-mo").value),
                warn_days: Number(tr.querySelector(".r-wd").value),
                default_daily_km: Number(tr.querySelector(".r-dk").value),
                use_daily_estimate: tr.querySelector(".r-est").checked,
              }),
            });
            showToast(`Rule updated! (${data.recomputed_vehicles} vehicles recalculated)`);
            await refreshStats();
          } catch (err) {
            alert(err.message);
          }
        });
      });
    }
  }

  // =========================================================================
  // GLOBAL EVENT WIRING
  // =========================================================================
  document.querySelectorAll(".lang-btn").forEach((b) => {
    b.addEventListener("click", () => setLang(b.getAttribute("data-lang")));
  });

  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const err = document.getElementById("login-error");
    err.classList.add("hidden");
    try {
      const { data } = await api("/api/login", {
        method: "POST",
        body: JSON.stringify({
          username: document.getElementById("login-username").value,
          password: document.getElementById("login-password").value,
        }),
      });
      state.user = data.user;
      await bootstrap();
    } catch (ex) {
      err.textContent = ex.message;
      err.classList.remove("hidden");
    }
  });

  document.getElementById("logout-btn").addEventListener("click", async () => {
    await api("/api/logout", { method: "POST" });
    state.user = null;
    showLogin();
  });

  document.getElementById("modal-close-btn").addEventListener("click", closeModal);
  document.getElementById("modal-overlay").addEventListener("click", (e) => {
    if (e.target.id === "modal-overlay") closeModal();
  });

  bootstrap();
})();
