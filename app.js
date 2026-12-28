/* ==========================================================================
   Panel de Mercados v2.0 — Lógica de Interfaz, Gráficos y Estado
   ========================================================================== */

const state = {
  theme: localStorage.getItem("pm_theme") || "dark",
  activeView: "inicio",
  resumen: null,
  signalCategory: "Acciones",
  scannerFilter: "Todas",
  universo: "S&P 500",
  agrupacion: "Lista completa",
  temporalidad: "1 día",
  groupType: "Sectores",
  groupPeriod: "Semana",
  selectedTicker: "NVDA",
  selectedName: "Nvidia",
  chartInstance: null,
  candleSeries: null,
};

function fmtNum(val) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "-";
  const num = Number(val);
  return num.toLocaleString("es-CO", {
    minimumFractionDigits: num < 10 ? 3 : 2,
    maximumFractionDigits: num < 10 ? 4 : 2,
  });
}

function fmtDelta(val) {
  const n = Number(val || 0);
  const sign = n > 0 ? "+" : "";
  return `${sign}${n.toFixed(2)}%`;
}

function applyTheme(theme) {
  state.theme = theme;
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("pm_theme", theme);
  const icon = document.getElementById("themeIcon");
  const label = document.getElementById("themeLabel");
  if (theme === "dark") {
    icon.textContent = "🌙";
    label.textContent = "Terminal Pro";
  } else {
    icon.textContent = "☀️";
    label.textContent = "Papel Claro";
  }
  if (state.chartInstance) {
    renderChart(state.selectedTicker, state.selectedName);
  }
}

function switchView(viewName) {
  state.activeView = viewName;
  document.querySelectorAll(".view-panel").forEach((el) => {
    el.classList.toggle("active", el.id === `view-${viewName}`);
  });
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === viewName);
  });
  if (viewName === "grafico") {
    renderChart(state.selectedTicker, state.selectedName);
  }
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function openAssetChart(ticker, nombre) {
  state.selectedTicker = ticker;
  state.selectedName = nombre || ticker;
  switchView("grafico");
}

function renderIndices(indices) {
  const strip = document.getElementById("tickerStrip");
  strip.innerHTML = indices
    .map((item) => {
      const cls = item.variacion >= 0 ? "up" : "down";
      return `
        <div class="ticker-card" onclick="openAssetChart('${item.ticker}', '${item.nombre}')">
          <div class="ticker-name">${item.nombre}</div>
          <div class="ticker-price">${fmtNum(item.precio)}</div>
          <div class="ticker-delta ${cls}">${fmtDelta(item.variacion)}</div>
        </div>
      `;
    })
    .join("");
}

function renderPulso(pulso) {
  if (!pulso) return;
  const pct = ((pulso.suben / Math.max(pulso.total, 1)) * 100).toFixed(1);
  document.getElementById("pulseHeadline").textContent = pulso.titulo;
  document.getElementById("pulseUniverse").textContent = `${pulso.universo} · ${pulso.temporalidad}`;
  document.getElementById("pulseRatioBadge").textContent = `${pct}% alcista`;
  document.getElementById("pulseBarFill").style.width = `${pct}%`;
  document.getElementById("pulseDetail").textContent = `${pulso.suben} suben y ${pulso.bajan} bajan o siguen igual, de ${pulso.total} acciones del ${pulso.universo} con datos`;
}

function renderTodaySignals() {
  if (!state.resumen) return;
  const list = state.resumen.senales_hoy.filter((s) => s.categoria === state.signalCategory);
  const container = document.getElementById("todaySignalsList");
  container.innerHTML = list
    .map((s) => {
      const isBuy = s.accion === "compra";
      const badgeCls = isBuy ? "badge-bull" : "badge-bear";
      const arrow = isBuy ? "▲ compra" : "▼ venta";
      return `
        <div class="signal-row">
          <div>
            <div class="signal-title">${s.nombre} <span class="card-meta">(${s.ticker})</span></div>
            <div class="signal-sub">
              <span class="${isBuy ? "up" : "down"}">${arrow}</span> · ${s.estrategia} ·
              <button class="link-btn" type="button" onclick="openAssetChart('${s.ticker}', '${s.nombre}')">ver gráfico</button>
            </div>
          </div>
          <span class="badge ${badgeCls} num">${s.confianza}%</span>
        </div>
      `;
    })
    .join("");
}

function renderFullSignals() {
  if (!state.resumen) return;
  const list = state.resumen.senales_hoy.filter((s) =>
    state.scannerFilter === "Todas" ? true : s.accion === state.scannerFilter
  );
  const container = document.getElementById("fullSignalsList");
  container.innerHTML = list
    .map((s) => {
      const isBuy = s.accion === "compra";
      return `
        <div class="signal-row">
          <div>
            <div class="signal-title">${s.nombre} <span class="card-meta">${s.ticker} · ${s.categoria}</span></div>
            <div class="signal-sub">${s.estrategia} · Temp: ${s.temperatura}°</div>
          </div>
          <div style="display:flex;flex-direction:column;align-items:flex-end;gap:4px;">
            <span class="badge ${isBuy ? "badge-bull" : "badge-bear"} num">${isBuy ? "▲ COMPRA" : "▼ VENTA"} ${s.confianza}%</span>
            <button class="link-btn" type="button" onclick="openAssetChart('${s.ticker}', '${s.nombre}')">Abrir gráfico →</button>
          </div>
        </div>
      `;
    })
    .join("");
}

async function loadMovers(showAll = false) {
  const params = new URLSearchParams({
    universo: state.universo,
    temporalidad: state.temporalidad,
    agrupacion: state.agrupacion,
  });
  const res = await fetch(`/api/movers?${params.toString()}`);
  const data = await res.json();

  document.getElementById("moversSummary").textContent = `${data.universo} · ${data.temporalidad} · ${data.suben} suben, ${data.bajan} bajan`;
  const limit = showAll ? 15 : 6;

  const renderCol = (items, isUp) =>
    items
      .slice(0, limit)
      .map(
        (m) => `
        <div class="mover-item" onclick="openAssetChart('${m.ticker}', '${m.nombre}')">
          <div>
            <div class="mover-ticker">${m.ticker}</div>
            <div class="mover-name">${m.nombre}</div>
            <div class="mover-sector">${m.sector}</div>
          </div>
          <div class="mover-right">
            <div class="mover-price">${fmtNum(m.precio)}</div>
            <div class="mover-delta ${isUp ? "up" : "down"}">${fmtDelta(m.variacion)}</div>
          </div>
        </div>
      `
      )
      .join("");

  document.getElementById("gainersList").innerHTML = renderCol(data.subidas, true);
  document.getElementById("losersList").innerHTML = renderCol(data.bajadas, false);
}

function renderNews(noticias) {
  const container = document.getElementById("newsList");
  container.innerHTML = noticias
    .map((n) => {
      const tagCls = n.impacto === "alcista" ? "badge-bull" : n.impacto === "bajista" ? "badge-bear" : "badge-warn";
      return `
        <a class="news-item" href="${n.url}" target="_blank" rel="noopener noreferrer">
          <div class="news-title">${n.titulo}</div>
          <div class="news-meta">
            <span class="badge ${tagCls}">${n.impacto}</span>
            <span>${n.fuente}</span>
            <span>· hace ${n.hace}</span>
          </div>
        </a>
      `;
    })
    .join("");
}

async function loadGroups() {
  const params = new URLSearchParams({ tipo: state.groupType, plazo: state.groupPeriod });
  const res = await fetch(`/api/grupos?${params.toString()}`);
  const data = await res.json();

  document.getElementById("groupsSubtitle").textContent = `${data.total} grupos · rendimiento ${data.plazo.toLowerCase()} (Finviz)`;
  const maxAbs = Math.max(...data.items.map((i) => Math.abs(i.variacion)), 1);

  document.getElementById("groupsBarList").innerHTML = data.items
    .map((g) => {
      const isUp = g.variacion >= 0;
      const pctWidth = Math.min(100, Math.round((Math.abs(g.variacion) / maxAbs) * 100));
      return `
        <div class="group-bar-row">
          <div class="group-bar-top">
            <span>${g.nombre}</span>
            <span class="num ${isUp ? "up" : "down"}">${fmtDelta(g.variacion)}</span>
          </div>
          <div class="group-track">
            <div class="group-fill" style="width:${pctWidth}%;background:${isUp ? "var(--bull)" : "var(--bear)"};"></div>
          </div>
        </div>
      `;
    })
    .join("");

  // Sincronizar también el mapa de calor
  document.getElementById("heatmapGrid").innerHTML = data.items
    .map((g) => {
      let tileCls = "mild-bull";
      if (g.variacion >= 3) tileCls = "strong-bull";
      else if (g.variacion > 0) tileCls = "mild-bull";
      else if (g.variacion <= -2) tileCls = "strong-bear";
      else tileCls = "mild-bear";
      return `
        <div class="heat-tile ${tileCls}">
          <div style="font-size:13px;font-weight:700;">${g.nombre}</div>
          <div style="display:flex;justify-content:space-between;align-items:baseline;margin-top:8px;">
            <span class="card-meta">Peso ${g.cap}</span>
            <span class="num ${g.variacion >= 0 ? "up" : "down"}" style="font-size:16px;font-weight:800;">${fmtDelta(g.variacion)}</span>
          </div>
        </div>
      `;
    })
    .join("");
}

async function renderChart(ticker, nombre, period = "6mo", interval = "1d") {
  document.getElementById("chartAssetTitle").textContent = `📈 ${ticker} · ${nombre}`;
  const res = await fetch(`/api/historico/${encodeURIComponent(ticker)}?period=${period}&interval=${interval}`);
  const data = await res.json();

  if (data.analisis) {
    const a = data.analisis;
    const isBuy = a.accion === "compra";
    const badge = document.getElementById("chartSignalBadge");
    badge.className = `badge ${isBuy ? "badge-bull" : "badge-bear"} num`;
    badge.textContent = `${isBuy ? "▲ COMPRA" : "▼ VENTA"} · ${a.confianza}%`;
    document.getElementById("chartAssetMeta").textContent = `${a.estrategia} · ${period.toUpperCase()}`;
    document.getElementById("kpiTemp").textContent = `${a.temperatura}° ${a.temperatura >= 60 ? "Alcista" : "Frío"}`;
    document.getElementById("kpiTemp").className = `kpi-value ${a.temperatura >= 60 ? "up" : "down"}`;
    document.getElementById("kpiEma200").textContent = fmtNum(a.detalles?.ema200);
    document.getElementById("kpiAdx").textContent = fmtNum(a.detalles?.adx);
  }

  const container = document.getElementById("tvChartContainer");
  container.innerHTML = "";
  if (typeof LightweightCharts === "undefined") return;

  const isDark = state.theme === "dark";
  const chart = LightweightCharts.createChart(container, {
    width: container.clientWidth,
    height: 300,
    layout: {
      background: { color: isDark ? "#131822" : "#FFFFFF" },
      textColor: isDark ? "#94A3B8" : "#475569",
    },
    grid: {
      vertLines: { color: isDark ? "#1E293B" : "#F1F5F9" },
      horzLines: { color: isDark ? "#1E293B" : "#F1F5F9" },
    },
    timeScale: { borderColor: isDark ? "#263042" : "#E2E8F0" },
    rightPriceScale: { borderColor: isDark ? "#263042" : "#E2E8F0" },
  });

  const series = chart.addCandlestickSeries({
    upColor: "#10B981",
    downColor: "#F43F5E",
    borderVisible: false,
    wickUpColor: "#10B981",
    wickDownColor: "#F43F5E",
  });
  series.setData(data.velas || []);
  chart.timeScale().fitContent();
  state.chartInstance = chart;
  state.candleSeries = series;
}

function updatePnL() {
  const cap = parseFloat(document.getElementById("pnlCapital").value) || 0;
  const entry = parseFloat(document.getElementById("pnlEntry").value) || 1;
  const target = parseFloat(document.getElementById("pnlTarget").value) || entry;
  const stop = parseFloat(document.getElementById("pnlStop").value) || entry;

  const shares = cap / entry;
  const profit = (target - entry) * shares;
  const loss = Math.max(0, (entry - stop) * shares);
  const ratio = loss > 0 ? (profit / loss).toFixed(2) : "∞";

  document.getElementById("pnlProfitOut").textContent = `+$${profit.toFixed(2)}`;
  document.getElementById("pnlLossOut").textContent = `-$${loss.toFixed(2)}`;
  document.getElementById("pnlRatioOut").textContent = `1 : ${ratio}`;
}

function renderMacro(macroList) {
  const container = document.getElementById("macroEventsList");
  container.innerHTML = macroList
    .map((m) => {
      const cls = m.impacto === "alto" ? "badge-bear" : m.impacto === "medio" ? "badge-warn" : "badge-accent";
      return `
        <div class="signal-row">
          <div>
            <div class="signal-title">${m.evento}</div>
            <div class="signal-sub num">${m.hora} · ${m.pais} · Actual: <strong>${m.actual}</strong> (Prev: ${m.previsto})</div>
          </div>
          <span class="badge ${cls}">${m.impacto}</span>
        </div>
      `;
    })
    .join("");
}

function setupEvents() {
  document.getElementById("btnThemeToggle").addEventListener("click", () => {
    applyTheme(state.theme === "dark" ? "light" : "dark");
  });

  document.getElementById("btnToggleSearch").addEventListener("click", () => {
    const drawer = document.getElementById("searchDrawer");
    drawer.classList.toggle("open");
    if (drawer.classList.contains("open")) {
      document.getElementById("globalSearchInput").focus();
    }
  });

  document.getElementById("globalSearchInput").addEventListener("input", (e) => {
    const q = e.target.value.trim().toLowerCase();
    const box = document.getElementById("globalSearchResults");
    if (!q || !state.resumen) {
      box.style.display = "none";
      return;
    }
    const pool = [
      ...state.resumen.indices.map((i) => ({ ticker: i.ticker, nombre: i.nombre, extra: i.categoria })),
      ...state.resumen.senales_hoy.map((s) => ({ ticker: s.ticker, nombre: s.nombre, extra: s.estrategia })),
    ];
    const matches = pool.filter((p) => p.ticker.toLowerCase().includes(q) || p.nombre.toLowerCase().includes(q));
    if (!matches.length) {
      box.innerHTML = `<div class="search-item" onclick="openAssetChart('${q.toUpperCase()}', '${q.toUpperCase()}')"><span>Buscar ticker <strong>${q.toUpperCase()}</strong> en gráfico</span><span class="badge badge-accent">Abrir</span></div>`;
    } else {
      box.innerHTML = matches
        .map(
          (m) => `
          <div class="search-item" onclick="openAssetChart('${m.ticker}', '${m.nombre}')">
            <div><strong>${m.nombre}</strong> <span class="card-meta">(${m.ticker})</span></div>
            <span class="card-meta">${m.extra}</span>
          </div>
        `
        )
        .join("");
    }
    box.style.display = "block";
  });

  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  document.querySelectorAll("[data-signal-cat]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-signal-cat]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.signalCategory = btn.dataset.signalCat;
      renderTodaySignals();
    });
  });

  document.querySelectorAll("[data-scanner-filter]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-scanner-filter]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.scannerFilter = btn.dataset.scannerFilter;
      renderFullSignals();
    });
  });

  document.getElementById("selectUniverso").addEventListener("change", (e) => {
    state.universo = e.target.value;
    loadMovers();
  });

  document.getElementById("selectAgrupacion").addEventListener("change", (e) => {
    state.agrupacion = e.target.value;
    loadMovers();
  });

  document.getElementById("btnOpenFullMovers").addEventListener("click", () => loadMovers(true));

  document.querySelectorAll("#tfChipsRow .chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#tfChipsRow .chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      state.temporalidad = chip.dataset.tf;
      loadMovers();
    });
  });

  document.querySelectorAll("[data-group-type]").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("[data-group-type]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      state.groupType = btn.dataset.groupType;
      loadGroups();
    });
  });

  document.querySelectorAll("#groupPeriodChips .chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#groupPeriodChips .chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      state.groupPeriod = chip.dataset.groupPeriod;
      loadGroups();
    });
  });

  document.querySelectorAll("[data-chart-period]").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("[data-chart-period]").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      renderChart(state.selectedTicker, state.selectedName, chip.dataset.chartPeriod, chip.dataset.chartInterval);
    });
  });

  ["pnlCapital", "pnlEntry", "pnlTarget", "pnlStop"].forEach((id) => {
    document.getElementById(id).addEventListener("input", updatePnL);
  });
}

async function init() {
  applyTheme(state.theme);
  setupEvents();
  updatePnL();

  const res = await fetch("/api/resumen");
  state.resumen = await res.json();

  renderIndices(state.resumen.indices || []);
  renderPulso(state.resumen.pulso);
  renderTodaySignals();
  renderFullSignals();
  renderNews(state.resumen.noticias || []);
  renderMacro(state.resumen.macro || []);

  await Promise.all([loadMovers(), loadGroups()]);
}

document.addEventListener("DOMContentLoaded", init);
