// Nordisk aktiesökning (.OL, .ST, .CO, .HE) + Interaktiva kursgrafer (1M, 3M, 6M, 1Å, 3Å, 5Å, 10Å)
// Fungerar på både den norska sidan (lang="no") och den svenska sidan (lang="sv").

(function () {
  const isSv = (document.documentElement.lang || "").toLowerCase().startsWith("sv");

  function fmtNum(num, decimals = 2) {
    if (num === null || num === undefined || isNaN(num)) return "–";
    return Number(num).toLocaleString(isSv ? "sv-SE" : "nb-NO", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
  }

  const TXT = isSv
    ? {
        searchTitle: "Sök nordiska aktier på alla börser (.ST · .OL · .CO · .HE)",
        searchPlaceholder:
          "Sök bolagsnamn, ticker eller sektor (t.ex. Investor, Equinor, Frontline, Novo, Nokia, Avanza, Sinch...)",
        suffixHelp:
          "<strong>Börssuffix i Norden:</strong> " +
          "<code>.ST</code> = Stockholmsbörsen (SEK, t.ex. <code>INVE-B.ST</code>, <code>VOLV-B.ST</code>, <code>SAAB-B.ST</code>) · " +
          "<code>.OL</code> = Oslo Börs (NOK, t.ex. <code>EQNR.OL</code>, <code>FRO.OL</code>, <code>MOWI.OL</code>) · " +
          "<code>.CO</code> = Köpenhamn (DKK, t.ex. <code>NOVO-B.CO</code>, <code>MAERSK-B.CO</code>, <code>DSV.CO</code>) · " +
          "<code>.HE</code> = Helsingfors (EUR, t.ex. <code>NOKIA.HE</code>, <code>SAMPO.HE</code>, <code>KNEBV.HE</code>)",
        allExchanges: "Alla nordiska börser",
        oseOnly: "Oslo Börs (.OL)",
        sseOnly: "Stockholmsbörsen (.ST)",
        cseOnly: "Köpenhamn (.CO)",
        hexOnly: "Helsingfors (.HE)",
        showPopularBtn: "Visa alla 148 nordiska aktier",
        hideResultsBtn: "Dölj sökresultat",
        chartBtn: "📈 Kursgraf",
        watchBtn: "☆ Bevaka",
        watchedBtn: "★ Bevakas",
        addPortBtn: "+ Lägg i portfölj",
        inPortBadge: "I portfölj",
        sharesPlaceholder: "Antal",
        gavPlaceholder: "GAV (valfritt)",
        liveLookupBtn: "Hämta ny ticker från Yahoo Finance:",
        addedWatchToast: "Tillagd i Bevakningslistan — Öppna fliken Bevakningslista →",
        removedWatchToast: "Borttagen från Bevakningslistan",
        addedPortToast: "Tillagd i din portfölj — Öppna Portföljförslag →",
        period1M: "1 mån",
        period3M: "3 mån",
        period6M: "6 mån",
        period1Y: "1 år",
        period3Y: "3 år",
        period5Y: "5 år",
        period10Y: "10 år / Max",
        statReturn: "Utveckling i perioden",
        statLatest: "Senaste kurs",
        statHighLow: "Högst / Lägst i perioden",
        statTargets: "Analyshusens riktkurs (snitt)",
        closeModal: "Stäng ✕",
        loadingChart: "Laddar kurshistorik från Yahoo Finance...",
        noChartData: "Ingen kurshistorik tillgänglig för denna ticker ännu.",
      }
    : {
        searchTitle: "Søk nordiske aksjer på tvers av børser (.OL · .ST · .CO · .HE)",
        searchPlaceholder:
          "Søk selskapsnavn, ticker eller sektor (f.eks. Equinor, Frontline, Yara, Investor, Saab, Novo, Nokia...)",
        suffixHelp:
          "<strong>Børs-suffikser i Norden:</strong> " +
          "<code>.OL</code> = Oslo Børs (NOK, f.eks. <code>EQNR.OL</code>, <code>FRO.OL</code>, <code>MOWI.OL</code>, <code>YAR.OL</code>) · " +
          "<code>.ST</code> = Stockholmsbörsen (SEK, f.eks. <code>INVE-B.ST</code>, <code>VOLV-B.ST</code>, <code>SAAB-B.ST</code>) · " +
          "<code>.CO</code> = København (DKK, f.eks. <code>NOVO-B.CO</code>, <code>MAERSK-B.CO</code>, <code>DSV.CO</code>) · " +
          "<code>.HE</code> = Helsinki (EUR, f.eks. <code>NOKIA.HE</code>, <code>SAMPO.HE</code>, <code>KNEBV.HE</code>)",
        allExchanges: "Alle nordiske børser",
        oseOnly: "Oslo Børs (.OL)",
        sseOnly: "Stockholm (.ST)",
        cseOnly: "København (.CO)",
        hexOnly: "Helsinki (.HE)",
        showPopularBtn: "Vis alle 148 nordiske aksjer",
        hideResultsBtn: "Skjul søkeresultater",
        chartBtn: "📈 Kursgraf",
        watchBtn: "☆ Følg med på",
        watchedBtn: "★ Følges",
        addPortBtn: "+ Legg i portefølje",
        inPortBadge: "I portefølje",
        sharesPlaceholder: "Antall",
        gavPlaceholder: "GAV (valgfritt)",
        liveLookupBtn: "Hent ny ticker fra Yahoo Finance:",
        addedWatchToast: "Lagt til i «Følg med på» — Åpne fanen «Følg med på» →",
        removedWatchToast: "Fjernet fra «Følg med på»",
        addedPortToast: "Lagt til i porteføljen — Åpne Porteføljegrep →",
        period1M: "1 mnd",
        period3M: "3 mnd",
        period6M: "6 mnd",
        period1Y: "1 år",
        period3Y: "3 år",
        period5Y: "5 år",
        period10Y: "10 år / Maks",
        statReturn: "Utvikling i perioden",
        statLatest: "Siste kurs",
        statHighLow: "Høyest / Lavest i perioden",
        statTargets: "Meglerhusenes kursmål (snitt)",
        closeModal: "Lukk ✕",
        loadingChart: "Henter kurshistorikk fra Yahoo Finance...",
        noChartData: "Ingen kurshistorikk tilgjengelig for denne tickeren ennå.",
      };

  let nordicCatalog = [];
  window.nordicCatalogMap = new Map();
  let chartHistoryMap = {};
  let chartHistoryLoaded = false;
  let showAllSearch = false;
  let activeChartTicker = null;
  let activeChartRange = "1Y";

  function injectStyles() {
    if (document.getElementById("nordic-search-chart-styles")) return;
    const style = document.createElement("style");
    style.id = "nordic-search-chart-styles";
    style.textContent = `
      .nordic-search-box {
        background: linear-gradient(180deg, rgba(30, 41, 59, 0.92) 0%, rgba(17, 24, 39, 0.96) 100%);
        border: 1px solid rgba(56, 189, 248, 0.45);
        border-radius: 0.85rem;
        padding: 1.1rem 1.25rem;
        margin-bottom: 1.35rem;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
      }
      .nordic-search-controls {
        display: grid;
        grid-template-columns: 1fr auto auto;
        gap: 0.65rem;
        margin-top: 0.65rem;
        align-items: center;
      }
      @media (max-width: 760px) {
        .nordic-search-controls {
          grid-template-columns: 1fr;
        }
      }
      .nordic-search-input {
        width: 100%;
        background: #0b1120;
        color: #f8fafc;
        border: 1px solid #475569;
        border-radius: 0.5rem;
        padding: 0.65rem 0.9rem;
        font-size: 0.95rem;
      }
      .nordic-search-input:focus {
        outline: none;
        border-color: #38bdf8;
        box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.2);
      }
      .nordic-results-list {
        margin-top: 0.85rem;
        max-height: 430px;
        overflow-y: auto;
        border-top: 1px solid #334155;
        padding-top: 0.65rem;
        display: flex;
        flex-direction: column;
        gap: 0.45rem;
      }
      .nordic-result-row {
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.65rem;
        background: #111827;
        border: 1px solid #1e293b;
        border-radius: 0.55rem;
        padding: 0.6rem 0.85rem;
      }
      .nordic-result-row:hover {
        border-color: rgba(56, 189, 248, 0.45);
      }
      .nordic-result-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        align-items: center;
      }
      .btn-chart {
        background: rgba(167, 139, 250, 0.16);
        color: #c4b5fd;
        border: 1px solid rgba(167, 139, 250, 0.45);
        padding: 0.25rem 0.65rem;
        border-radius: 999px;
        cursor: pointer;
        font-size: 0.76rem;
        font-weight: 600;
        transition: all 0.15s ease;
        white-space: nowrap;
      }
      .btn-chart:hover {
        background: rgba(167, 139, 250, 0.28);
        color: #fff;
        border-color: #a78bfa;
      }
      .chart-modal-backdrop {
        position: fixed;
        inset: 0;
        background: rgba(2, 6, 23, 0.82);
        backdrop-filter: blur(4px);
        z-index: 9999;
        display: none;
        align-items: center;
        justify-content: center;
        padding: 1rem;
      }
      .chart-modal-backdrop.open {
        display: flex;
      }
      .chart-modal-card {
        background: #111827;
        border: 1px solid #334155;
        border-radius: 0.9rem;
        width: 100%;
        max-width: 920px;
        max-height: 92vh;
        overflow-y: auto;
        padding: 1.35rem;
        box-shadow: 0 20px 50px rgba(0, 0, 0, 0.6);
      }
      .chart-range-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 0.4rem;
        margin: 0.9rem 0;
      }
      .chart-range-btn {
        background: #1e293b;
        color: #94a3b8;
        border: 1px solid #334155;
        padding: 0.4rem 0.85rem;
        border-radius: 0.45rem;
        cursor: pointer;
        font-size: 0.83rem;
        font-weight: 700;
      }
      .chart-range-btn.active {
        background: #38bdf8;
        color: #0f172a;
        border-color: #38bdf8;
      }
      .chart-svg-wrap {
        position: relative;
        background: #0b1120;
        border: 1px solid #1e293b;
        border-radius: 0.65rem;
        padding: 0.75rem;
        min-height: 290px;
      }
      .chart-hover-info {
        font-size: 0.82rem;
        color: #cbd5e1;
        min-height: 1.4rem;
        margin-bottom: 0.35rem;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
      }
    `;
    document.head.appendChild(style);
  }

  function exchangeLabel(exch, ticker) {
    const t = String(ticker || "").toUpperCase();
    if (t.endsWith(".OL") || exch === "OSE") return "Oslo Børs (.OL)";
    if (t.endsWith(".ST") || exch === "SSE") return "Stockholmsbörsen (.ST)";
    if (t.endsWith(".CO") || exch === "CSE") return isSv ? "Köpenhamn (.CO)" : "København (.CO)";
    if (t.endsWith(".HE") || exch === "HEX") return isSv ? "Helsingfors (.HE)" : "Helsinki (.HE)";
    return exch || "Norden";
  }

  function getAppData() {
    return typeof appData !== "undefined" && appData ? appData : window.appData;
  }

  function checkIsWatched(ticker) {
    const t = String(ticker || "").toUpperCase();
    if (typeof window.isWatched === "function") return Boolean(window.isWatched(t));
    if (typeof isWatched === "function") return Boolean(isWatched(t));
    const ad = getAppData();
    if (ad && Array.isArray(ad.watchlist)) {
      return ad.watchlist.some((w) => String(w).toUpperCase() === t);
    }
    return false;
  }

  function findInAppStocks(ticker) {
    const t = String(ticker || "").toUpperCase();
    return (getAppData()?.stocks || []).find((s) => String(s.ticker || "").toUpperCase() === t);
  }

  function getMergedUniverse() {
    const map = new Map();
    (nordicCatalog || []).forEach((s) => {
      map.set(String(s.ticker).toUpperCase(), { ...s });
    });
    (getAppData()?.stocks || []).forEach((s) => {
      const key = String(s.ticker).toUpperCase();
      const prev = map.get(key) || {};
      map.set(key, {
        ...prev,
        ...s,
        price: s.price && s.price > 0 ? s.price : prev.price || 0,
        prev_close: s.prev_close && s.prev_close > 0 ? s.prev_close : prev.prev_close || 0,
        day_change_pct: s.day_change_pct || prev.day_change_pct || 0,
        seasonality: s.seasonality || prev.seasonality || null,
      });
    });
    return Array.from(map.values());
  }

  function ensureStockInAppData(stockEntry) {
    const ad = getAppData();
    if (!ad) return null;
    if (!Array.isArray(ad.stocks)) ad.stocks = [];
    const t = String(stockEntry.ticker || "").toUpperCase();
    const catMatch = window.nordicCatalogMap.get(t) || {};
    let existing = findInAppStocks(t);
    if (!existing) {
      existing = {
        ticker: t,
        name: stockEntry.name || catMatch.name || t,
        exchange:
          stockEntry.exchange ||
          catMatch.exchange ||
          (t.endsWith(".ST") ? "SSE" : t.endsWith(".OL") ? "OSE" : t.endsWith(".CO") ? "CSE" : "HEX"),
        currency:
          stockEntry.currency ||
          catMatch.currency ||
          (t.endsWith(".ST") ? "SEK" : t.endsWith(".OL") ? "NOK" : t.endsWith(".CO") ? "DKK" : "EUR"),
        sector: stockEntry.sector || catMatch.sector || (isSv ? "Övrigt" : "Annet"),
        in_portfolio: false,
        shares: 0,
        gav: 0,
        price: Number(stockEntry.price || catMatch.price || 0),
        prev_close: Number(stockEntry.prev_close || catMatch.prev_close || stockEntry.price || 0),
        day_change_pct: Number(stockEntry.day_change_pct || catMatch.day_change_pct || 0),
        seasonality: stockEntry.seasonality || catMatch.seasonality || null,
        value_nok: 0,
        value_sek: 0,
        weight_pct: 0,
        rule_status: isSv ? "Bevakad" : "Følg med på",
        portfolio_action: isSv ? "BEVAKA" : "FØLG MED PÅ",
        portfolio_rationale: isSv ? "Tillagd från nordiskt aktiesök." : "Lagt til fra nordisk aksjesøk.",
        recommendations: stockEntry.recommendations || [],
      };
      ad.stocks.push(existing);
    } else {
      if (existing.name === existing.ticker && (stockEntry.name || catMatch.name)) {
        existing.name = stockEntry.name || catMatch.name;
      }
      if ((!existing.price || existing.price <= 0) && (stockEntry.price || catMatch.price)) {
        existing.price = Number(stockEntry.price || catMatch.price);
        existing.prev_close = Number(stockEntry.prev_close || catMatch.prev_close || existing.price);
        existing.day_change_pct = Number(stockEntry.day_change_pct || catMatch.day_change_pct || 0);
      }
      if (!existing.seasonality && (stockEntry.seasonality || catMatch.seasonality)) {
        existing.seasonality = stockEntry.seasonality || catMatch.seasonality;
      }
    }
    return existing;
  }

  window.syncNordicCatalogIntoAppData = function () {
    const ad = getAppData();
    if (!ad || !window.nordicCatalogMap.size) return;
    if (Array.isArray(ad.watchlist)) {
      ad.watchlist.forEach((wt) => {
        const clean = String(wt || "").toUpperCase();
        const cat = window.nordicCatalogMap.get(clean);
        if (cat) ensureStockInAppData(cat);
      });
    }
    (ad.stocks || []).forEach((s) => {
      const cat = window.nordicCatalogMap.get(String(s.ticker || "").toUpperCase());
      if (cat) {
        if (s.name === s.ticker && cat.name) s.name = cat.name;
        if (!s.price || s.price <= 0) s.price = Number(cat.price || 0);
        if (!s.prev_close || s.prev_close <= 0) s.prev_close = Number(cat.prev_close || s.price || 0);
        if (!s.day_change_pct) s.day_change_pct = Number(cat.day_change_pct || 0);
        if (!s.seasonality && cat.seasonality) s.seasonality = cat.seasonality;
        if ((!s.sector || s.sector === "Følg med på" || s.sector === "Bevakad") && cat.sector) s.sector = cat.sector;
      }
    });
  };

  function showSearchToast(msg, targetTabId) {
    const toastEl = document.getElementById("nordic-search-toast");
    if (!toastEl) return;
    toastEl.style.display = "block";
    toastEl.innerHTML = `<span style="cursor:pointer;text-decoration:underline;">✓ ${msg}</span>`;
    toastEl.onclick = () => {
      if (targetTabId) {
        const tabBtn = document.querySelector(`.tab-btn[data-tab="${targetTabId}"]`);
        tabBtn?.click();
      }
    };
  }

  window.addNordicStockToWatchlist = async function (ticker) {
    const t = String(ticker || "").trim().toUpperCase();
    if (!t) return;
    const uni = getMergedUniverse().find((x) => String(x.ticker).toUpperCase() === t) || { ticker: t, name: t };
    const st = ensureStockInAppData(uni);

    if (typeof window.toggleWatchlist === "function") {
      window.toggleWatchlist(t, uni.name || t);
    } else if (typeof toggleWatchlist === "function") {
      toggleWatchlist(t, uni.name || t);
    }

    if (typeof window.saveLocalOverrides === "function") {
      window.saveLocalOverrides();
    } else if (typeof saveLocalOverrides === "function") {
      saveLocalOverrides();
    }

    if (typeof window.refreshAllViews === "function") {
      window.refreshAllViews(false);
    } else if (typeof refreshAllViews === "function") {
      refreshAllViews(false);
    }

    renderNordicSearchResults();
    decorateStockCardsWithChartButtons();
    const nowWatched = checkIsWatched(t);
    showSearchToast(
      `${uni.name || t} (${t}): ${nowWatched ? TXT.addedWatchToast : TXT.removedWatchToast}`,
      nowWatched ? "panel-watchlist" : null
    );

    if (st && (!st.price || st.price <= 0)) {
      await fetchLiveQuoteAndHistoryFallback(t, st);
      if (typeof window.saveLocalOverrides === "function") window.saveLocalOverrides();
      if (typeof window.refreshAllViews === "function") window.refreshAllViews(false);
      renderNordicSearchResults();
    }
  };

  window.addNordicStockToPortfolio = async function (ticker, sharesInputId, gavInputId) {
    const t = String(ticker || "").trim().toUpperCase();
    if (!t) return;
    const sharesEl = sharesInputId ? document.getElementById(sharesInputId) : null;
    const gavEl = gavInputId ? document.getElementById(gavInputId) : null;
    const rawShares = sharesEl ? Number(sharesEl.value) : 0;
    const rawGav = gavEl ? Number(gavEl.value) : 0;

    const uni = getMergedUniverse().find((x) => String(x.ticker).toUpperCase() === t) || { ticker: t, name: t };
    const st = ensureStockInAppData(uni);
    if (!st) return;

    const sharesToSet = rawShares > 0 ? rawShares : st.shares > 0 ? st.shares : 10;
    st.shares = sharesToSet;
    st.in_portfolio = true;
    if (rawGav > 0) {
      st.gav = rawGav;
    } else if (!st.gav || st.gav <= 0) {
      st.gav = st.price || 100;
    }

    if (typeof window.recomputePortfolioMetrics === "function") window.recomputePortfolioMetrics();
    if (typeof window.saveLocalOverrides === "function") window.saveLocalOverrides();
    if (typeof window.refreshAllViews === "function") window.refreshAllViews(true);

    renderNordicSearchResults();
    decorateStockCardsWithChartButtons();
    showSearchToast(`${st.name} (${t}, ${sharesToSet} st): ${TXT.addedPortToast}`, "panel-rebalance");

    if (!st.price || st.price <= 0) {
      await fetchLiveQuoteAndHistoryFallback(t, st);
      if (typeof window.recomputePortfolioMetrics === "function") window.recomputePortfolioMetrics();
      if (typeof window.saveLocalOverrides === "function") window.saveLocalOverrides();
      if (typeof window.refreshAllViews === "function") window.refreshAllViews(true);
      renderNordicSearchResults();
    }
  };

  async function fetchLiveQuoteAndHistoryFallback(ticker, stockObj) {
    try {
      const yUrl = `https://query2.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(ticker)}?interval=1d&range=1y`;
      const proxyUrl = `https://api.allorigins.win/raw?url=${encodeURIComponent(yUrl)}`;
      const resp = await fetch(proxyUrl);
      if (!resp.ok) return null;
      const data = await resp.json();
      const res = data?.chart?.result?.[0];
      if (!res) return null;
      const meta = res.meta || {};
      const ts = res.timestamp || [];
      const cl = res.indicators?.quote?.[0]?.close || [];
      const daily = [];
      for (let i = 0; i < ts.length; i++) {
        if (cl[i] !== null && cl[i] !== undefined && cl[i] > 0) {
          const d = new Date(ts[i] * 1000).toISOString().slice(0, 10);
          daily.push([d, Number(cl[i].toFixed(2))]);
        }
      }
      if (daily.length) {
        chartHistoryMap[ticker.toUpperCase()] = {
          ...(chartHistoryMap[ticker.toUpperCase()] || {}),
          d: daily,
        };
      }
      if (stockObj) {
        const latestPrice = meta.regularMarketPrice || (daily.length ? daily[daily.length - 1][1] : 0);
        const prevClose = daily.length >= 2 ? daily[daily.length - 2][1] : latestPrice;
        if (latestPrice > 0) {
          stockObj.price = Number(latestPrice.toFixed(2));
          stockObj.prev_close = Number(prevClose.toFixed(2));
          stockObj.day_change_pct =
            prevClose > 0 ? Number((((latestPrice / prevClose) - 1) * 100).toFixed(2)) : 0;
        }
        if (stockObj.name === stockObj.ticker && (meta.longName || meta.shortName)) {
          stockObj.name = meta.longName || meta.shortName;
        }
        if (meta.currency) stockObj.currency = meta.currency;
      }
      return chartHistoryMap[ticker.toUpperCase()];
    } catch (e) {
      return null;
    }
  }

  function buildSearchBoxDom() {
    const mainEl = document.querySelector("main.container");
    if (!mainEl || document.getElementById("nordic-global-search-box")) return;

    const box = document.createElement("div");
    box.id = "nordic-global-search-box";
    box.className = "nordic-search-box";
    box.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:0.5rem;">
        <div>
          <h2 style="font-size:1.08rem;font-weight:700;margin:0;color:#f8fafc;">🔍 ${TXT.searchTitle}</h2>
          <p style="font-size:0.79rem;color:#94a3b8;margin-top:0.25rem;">${TXT.suffixHelp}</p>
        </div>
      </div>
      <div class="nordic-search-controls">
        <input type="text" id="nordic-global-search-input" class="nordic-search-input" placeholder="${TXT.searchPlaceholder}" />
        <select id="nordic-global-exch-filter" class="nordic-search-input" style="width:auto;min-width:195px;">
          <option value="ALL">${TXT.allExchanges} (148)</option>
          <option value="OSE">${TXT.oseOnly}</option>
          <option value="SSE">${TXT.sseOnly}</option>
          <option value="CSE">${TXT.cseOnly}</option>
          <option value="HEX">${TXT.hexOnly}</option>
        </select>
        <button class="btn" id="nordic-toggle-all-btn" type="button">${TXT.showPopularBtn}</button>
      </div>
      <div id="nordic-search-toast" style="display:none;margin-top:0.55rem;font-size:0.84rem;font-weight:600;color:#34d399;"></div>
      <div id="nordic-global-results" class="nordic-results-list" style="display:none;"></div>
    `;

    const tabsEl = mainEl.querySelector(".tabs");
    if (tabsEl) {
      mainEl.insertBefore(box, tabsEl);
    } else {
      mainEl.prepend(box);
    }

    const inputEl = document.getElementById("nordic-global-search-input");
    const exchEl = document.getElementById("nordic-global-exch-filter");
    const toggleBtn = document.getElementById("nordic-toggle-all-btn");

    inputEl?.addEventListener("input", () => {
      renderNordicSearchResults();
    });
    exchEl?.addEventListener("change", () => {
      showAllSearch = true;
      renderNordicSearchResults();
    });
    toggleBtn?.addEventListener("click", () => {
      showAllSearch = !showAllSearch;
      renderNordicSearchResults();
    });
  }

  function renderNordicSearchResults() {
    const resultsEl = document.getElementById("nordic-global-results");
    const inputEl = document.getElementById("nordic-global-search-input");
    const exchEl = document.getElementById("nordic-global-exch-filter");
    const toggleBtn = document.getElementById("nordic-toggle-all-btn");
    if (!resultsEl) return;

    const q = (inputEl?.value || "").trim().toLowerCase();
    const exch = exchEl?.value || "ALL";

    if (!q && !showAllSearch) {
      resultsEl.style.display = "none";
      if (toggleBtn) toggleBtn.textContent = TXT.showPopularBtn;
      return;
    }

    if (toggleBtn) {
      toggleBtn.textContent = showAllSearch && !q ? TXT.hideResultsBtn : TXT.showPopularBtn;
    }

    const allStocks = getMergedUniverse();
    const matches = allStocks.filter((s) => {
      const t = String(s.ticker || "").toUpperCase();
      const sExch =
        s.exchange ||
        (t.endsWith(".OL") ? "OSE" : t.endsWith(".ST") ? "SSE" : t.endsWith(".CO") ? "CSE" : "HEX");
      if (exch !== "ALL" && sExch !== exch) return false;
      if (!q) return true;
      const hay = `${s.ticker} ${s.name || ""} ${s.sector || ""} ${s.isin || ""}`.toLowerCase();
      return hay.includes(q);
    });

    resultsEl.style.display = "flex";

    const rowsHtml = matches.slice(0, 60).map((s, idx) => {
      const t = String(s.ticker).toUpperCase();
      const safeT = t.replace(/'/g, "\\'");
      const appSt = findInAppStocks(t);
      const inPort = Boolean(appSt && appSt.in_portfolio && appSt.shares > 0);
      const watched = checkIsWatched(t);
      const dayPct = Number(s.day_change_pct || 0);
      const daySign = dayPct >= 0 ? "+" : "";
      const dayCls = dayPct >= 0 ? "upside-pos" : "upside-neg";
      const shId = `ns-sh-${idx}`;
      const gavId = `ns-gav-${idx}`;

      return `
        <div class="nordic-result-row">
          <div>
            <strong style="font-size:0.95rem;cursor:pointer;color:#38bdf8;" onclick="window.openStockChartModal('${safeT}')">${s.name}</strong>
            <span class="pill" style="margin-left:0.35rem;">${t}</span>
            <span style="font-size:0.76rem;color:#94a3b8;margin-left:0.35rem;">${exchangeLabel(s.exchange, t)} · ${s.sector || ""}</span>
            <div style="font-size:0.82rem;margin-top:0.15rem;">
              <span>${TXT.statLatest}: <strong>${s.price ? `${fmtNum(s.price)} ${s.currency}` : "–"}</strong></span>
              <span class="${dayCls}" style="margin-left:0.4rem;">(${daySign}${fmtNum(dayPct)} %)</span>
              ${inPort ? `<span class="badge badge-portfolio" style="margin-left:0.5rem;">${TXT.inPortBadge} (${appSt.shares} st)</span>` : ""}
            </div>
          </div>
          <div class="nordic-result-actions">
            <button class="btn-chart" type="button" onclick="window.openStockChartModal('${safeT}')">${TXT.chartBtn}</button>
            <button class="btn-watch ${watched ? "active" : ""}" type="button" onclick="window.addNordicStockToWatchlist('${safeT}')">
              ${watched ? TXT.watchedBtn : TXT.watchBtn}
            </button>
            <input type="number" id="${shId}" class="inline-input" style="width:68px;" placeholder="${TXT.sharesPlaceholder}" value="${inPort ? appSt.shares : ""}" />
            <input type="number" step="0.01" id="${gavId}" class="inline-input" style="width:82px;" placeholder="${TXT.gavPlaceholder}" value="${inPort && appSt.gav ? appSt.gav : ""}" />
            <button class="btn btn-primary" style="padding:0.3rem 0.65rem;font-size:0.78rem;" type="button" onclick="window.addNordicStockToPortfolio('${safeT}', '${shId}', '${gavId}')">
              ${TXT.addPortBtn}
            </button>
          </div>
        </div>
      `;
    });

    let customRowHtml = "";
    if (q.length >= 2) {
      const candidateTicker = q.toUpperCase().includes(".")
        ? q.toUpperCase().trim()
        : `${q.toUpperCase().trim()}.${isSv ? "ST" : "OL"}`;
      const exactExists = matches.some((m) => String(m.ticker).toUpperCase() === candidateTicker);
      if (!exactExists && /^[A-Z0-9-]+(\.[A-Z]{2})?$/.test(candidateTicker)) {
        const safeC = candidateTicker.replace(/'/g, "\\'");
        customRowHtml = `
          <div class="nordic-result-row" style="border-style:dashed;">
            <div>
              <strong>${TXT.liveLookupBtn}</strong> <span class="pill">${candidateTicker}</span>
            </div>
            <div class="nordic-result-actions">
              <button class="btn-chart" type="button" onclick="window.openStockChartModal('${safeC}')">${TXT.chartBtn}</button>
              <button class="btn-watch" type="button" onclick="window.addNordicStockToWatchlist('${safeC}')">${TXT.watchBtn}</button>
              <button class="btn btn-primary" style="padding:0.3rem 0.65rem;font-size:0.78rem;" type="button" onclick="window.addNordicStockToPortfolio('${safeC}')">${TXT.addPortBtn}</button>
            </div>
          </div>
        `;
      }
    }

    resultsEl.innerHTML = rowsHtml.join("") + customRowHtml;
  }

  // --- INTERAKTIV KURSGRAF-MODAL (1M, 3M, 6M, 1Å, 3Å, 5Å, 10Å) ---

  function ensureChartModalDom() {
    if (document.getElementById("stock-chart-modal")) return;
    const modal = document.createElement("div");
    modal.id = "stock-chart-modal";
    modal.className = "chart-modal-backdrop";
    modal.innerHTML = `
      <div class="chart-modal-card" onclick="event.stopPropagation()">
        <div class="stock-header">
          <div>
            <h2 id="chart-modal-title" style="font-size:1.25rem;font-weight:700;margin:0;">–</h2>
            <div id="chart-modal-sub" class="stock-meta" style="margin-top:0.2rem;">–</div>
          </div>
          <div style="display:flex;gap:0.5rem;align-items:center;flex-wrap:wrap;">
            <button class="btn-watch" id="chart-modal-watch-btn" type="button"></button>
            <button class="btn btn-primary" id="chart-modal-port-btn" style="padding:0.3rem 0.7rem;font-size:0.8rem;" type="button">${TXT.addPortBtn}</button>
            <button class="btn" id="chart-modal-close-btn" type="button">${TXT.closeModal}</button>
          </div>
        </div>

        <div class="stock-metrics" style="margin-top:0.85rem;">
          <div class="metric-item">
            <span>${TXT.statLatest}</span>
            <strong id="chart-stat-latest">–</strong>
          </div>
          <div class="metric-item">
            <span>${TXT.statReturn}</span>
            <strong id="chart-stat-return">–</strong>
          </div>
          <div class="metric-item">
            <span>${TXT.statHighLow}</span>
            <strong id="chart-stat-hl">–</strong>
          </div>
          <div class="metric-item">
            <span>${TXT.statTargets}</span>
            <strong id="chart-stat-target">–</strong>
          </div>
        </div>

        <div class="chart-range-bar" id="chart-range-bar">
          <button class="chart-range-btn" data-range="1M">${TXT.period1M}</button>
          <button class="chart-range-btn" data-range="3M">${TXT.period3M}</button>
          <button class="chart-range-btn" data-range="6M">${TXT.period6M}</button>
          <button class="chart-range-btn active" data-range="1Y">${TXT.period1Y}</button>
          <button class="chart-range-btn" data-range="3Y">${TXT.period3Y}</button>
          <button class="chart-range-btn" data-range="5Y">${TXT.period5Y}</button>
          <button class="chart-range-btn" data-range="10Y">${TXT.period10Y}</button>
        </div>

        <div class="chart-svg-wrap">
          <div class="chart-hover-info" id="chart-hover-info"></div>
          <div id="chart-svg-container"></div>
        </div>
      </div>
    `;
    modal.addEventListener("click", () => {
      modal.classList.remove("open");
    });
    document.body.appendChild(modal);

    document.getElementById("chart-modal-close-btn")?.addEventListener("click", () => {
      modal.classList.remove("open");
    });

    document.querySelectorAll("#chart-range-bar .chart-range-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeChartRange = btn.getAttribute("data-range") || "1Y";
        document.querySelectorAll("#chart-range-bar .chart-range-btn").forEach((b) => {
          b.classList.toggle("active", b.getAttribute("data-range") === activeChartRange);
        });
        if (activeChartTicker) {
          renderChartInModal(activeChartTicker, activeChartRange);
        }
      });
    });
  }

  async function ensureChartHistoryLoaded() {
    if (chartHistoryLoaded) return;
    try {
      const resp = await fetch(`data/chart_history.json?t=${Date.now()}`);
      if (resp.ok) {
        chartHistoryMap = await resp.json();
        chartHistoryLoaded = true;
      }
    } catch (e) {
      console.warn("Kunde inte ladda chart_history.json:", e);
    }
  }

  function getSeriesForRange(ticker, rangeKey) {
    const entry = chartHistoryMap[String(ticker || "").toUpperCase()];
    if (!entry) return [];
    const d = entry.d || [];
    const w = entry.w || [];
    const m = entry.m || [];

    if (rangeKey === "1M") return d.slice(-22);
    if (rangeKey === "3M") return d.slice(-64);
    if (rangeKey === "6M") return d.slice(-128);
    if (rangeKey === "1Y") return d;
    if (rangeKey === "3Y") {
      if (w.length) {
        const cutoff = new Date();
        cutoff.setFullYear(cutoff.getFullYear() - 3);
        const isoCut = cutoff.toISOString().slice(0, 10);
        return w.filter((pt) => pt[0] >= isoCut);
      }
      return m.slice(-36);
    }
    if (rangeKey === "5Y") return w.length ? w : m.slice(-60);
    if (rangeKey === "10Y") return m.length ? m : w.length ? w : d;
    return d;
  }

  window.openStockChartModal = async function (ticker, initialRange) {
    ensureChartModalDom();
    const t = String(ticker || "").toUpperCase();
    activeChartTicker = t;
    if (initialRange) {
      activeChartRange = initialRange;
      document.querySelectorAll("#chart-range-bar .chart-range-btn").forEach((b) => {
        b.classList.toggle("active", b.getAttribute("data-range") === activeChartRange);
      });
    }

    const modal = document.getElementById("stock-chart-modal");
    modal?.classList.add("open");

    const svgContainer = document.getElementById("chart-svg-container");
    if (svgContainer) {
      svgContainer.innerHTML = `<div style="padding:3rem;text-align:center;color:#94a3b8;">${TXT.loadingChart}</div>`;
    }

    await ensureChartHistoryLoaded();
    const uni = getMergedUniverse().find((x) => String(x.ticker).toUpperCase() === t) || { ticker: t, name: t };
    const st = ensureStockInAppData(uni);

    if (!chartHistoryMap[t] || !(chartHistoryMap[t].d || []).length) {
      await fetchLiveQuoteAndHistoryFallback(t, st);
    }

    renderChartInModal(t, activeChartRange);
  };

  function renderChartInModal(ticker, rangeKey) {
    const t = String(ticker || "").toUpperCase();
    const uni = getMergedUniverse().find((x) => String(x.ticker).toUpperCase() === t) || { ticker: t, name: t };
    const appSt = findInAppStocks(t) || uni;
    const cur = appSt.currency || (t.endsWith(".ST") ? "SEK" : t.endsWith(".OL") ? "NOK" : "EUR");

    const titleEl = document.getElementById("chart-modal-title");
    const subEl = document.getElementById("chart-modal-sub");
    if (titleEl) titleEl.textContent = `${appSt.name || t} (${t})`;
    if (subEl) subEl.textContent = `${exchangeLabel(appSt.exchange, t)} · ${appSt.sector || ""}`;

    const watchBtn = document.getElementById("chart-modal-watch-btn");
    const watched = checkIsWatched(t);
    if (watchBtn) {
      watchBtn.className = `btn-watch ${watched ? "active" : ""}`;
      watchBtn.textContent = watched ? TXT.watchedBtn : TXT.watchBtn;
      watchBtn.onclick = () => {
        window.addNordicStockToWatchlist(t);
        renderChartInModal(t, rangeKey);
      };
    }

    const portBtn = document.getElementById("chart-modal-port-btn");
    if (portBtn) {
      portBtn.onclick = () => {
        window.addNordicStockToPortfolio(t);
        renderChartInModal(t, rangeKey);
      };
    }

    const pts = getSeriesForRange(t, rangeKey);
    const svgContainer = document.getElementById("chart-svg-container");
    const hoverInfo = document.getElementById("chart-hover-info");

    if (!pts || pts.length < 2) {
      if (svgContainer) {
        svgContainer.innerHTML = `<div style="padding:3rem;text-align:center;color:#94a3b8;">${TXT.noChartData}</div>`;
      }
      return;
    }

    const startPt = pts[0];
    const endPt = pts[pts.length - 1];
    const prices = pts.map((p) => p[1]);
    const minP = Math.min(...prices);
    const maxP = Math.max(...prices);
    const retPct = startPt[1] > 0 ? ((endPt[1] / startPt[1]) - 1) * 100 : 0;
    const retAbs = endPt[1] - startPt[1];
    const isPos = retPct >= 0;
    const strokeColor = isPos ? "#34d399" : "#f87171";

    const latestEl = document.getElementById("chart-stat-latest");
    const returnEl = document.getElementById("chart-stat-return");
    const hlEl = document.getElementById("chart-stat-hl");
    const targetEl = document.getElementById("chart-stat-target");

    if (latestEl) latestEl.textContent = `${fmtNum(endPt[1])} ${cur}`;
    if (returnEl) {
      const sign = isPos ? "+" : "";
      returnEl.className = isPos ? "upside-pos" : "upside-neg";
      returnEl.textContent = `${sign}${fmtNum(retPct, 2)} % (${sign}${fmtNum(retAbs, 2)} ${cur})`;
    }
    if (hlEl) {
      hlEl.textContent = `${fmtNum(maxP)} / ${fmtNum(minP)} ${cur}`;
    }
    const recs = appSt.recommendations || [];
    if (targetEl) {
      if (recs.length) {
        const avgT = recs.reduce((a, r) => a + Number(r.target || 0), 0) / recs.length;
        const upPct = endPt[1] > 0 ? ((avgT / endPt[1]) - 1) * 100 : 0;
        const uSign = upPct >= 0 ? "+" : "";
        targetEl.innerHTML = `${fmtNum(avgT, 1)} ${cur} <span class="${upPct >= 0 ? "upside-pos" : "upside-neg"}">(${uSign}${fmtNum(upPct, 1)} %)</span>`;
      } else {
        targetEl.textContent = "–";
      }
    }

    if (hoverInfo) {
      const sign = isPos ? "+" : "";
      hoverInfo.innerHTML = `
        <span>Period: <strong>${startPt[0]} &rarr; ${endPt[0]}</strong></span>
        <span>Kurs: <strong>${fmtNum(endPt[1])} ${cur}</strong> (<strong class="${isPos ? "upside-pos" : "upside-neg"}">${sign}${fmtNum(retPct, 2)} %</strong>)</span>
      `;
    }

    const W = 820;
    const H = 260;
    const padL = 12;
    const padR = 58;
    const padT = 16;
    const padB = 26;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const spanP = Math.max(0.0001, maxP - minP);

    const coords = pts.map((p, i) => {
      const x = padL + (i / (pts.length - 1)) * plotW;
      const y = padT + plotH - ((p[1] - minP) / spanP) * plotH;
      return [Number(x.toFixed(1)), Number(y.toFixed(1)), p[0], p[1]];
    });

    const polyPoints = coords.map((c) => `${c[0]},${c[1]}`).join(" ");
    const areaPoints = `${coords[0][0]},${padT + plotH} ${polyPoints} ${coords[coords.length - 1][0]},${padT + plotH}`;

    const gridLevels = [0, 0.25, 0.5, 0.75, 1];
    const gridLinesHtml = gridLevels
      .map((g) => {
        const y = (padT + plotH * (1 - g)).toFixed(1);
        const val = minP + spanP * g;
        return `
          <line x1="${padL}" y1="${y}" x2="${padL + plotW}" y2="${y}" stroke="rgba(148,163,184,0.13)" stroke-dasharray="3,3" />
          <text x="${padL + plotW + 6}" y="${Number(y) + 4}" fill="#94a3b8" font-size="11">${fmtNum(val, val < 20 ? 2 : 0)}</text>
        `;
      })
      .join("");

    const labelIdxs = [0, Math.floor(pts.length / 2), pts.length - 1];
    const xLabelsHtml = labelIdxs
      .map((idx) => {
        const c = coords[idx];
        return `<text x="${c[0]}" y="${H - 6}" fill="#94a3b8" font-size="11" text-anchor="${
          idx === 0 ? "start" : idx === pts.length - 1 ? "end" : "middle"
        }">${c[2]}</text>`;
      })
      .join("");

    if (svgContainer) {
      svgContainer.innerHTML = `
        <svg id="stock-chart-svg" viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;display:block;cursor:crosshair;">
          <defs>
            <linearGradient id="chartGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="${strokeColor}" stop-opacity="0.32" />
              <stop offset="100%" stop-color="${strokeColor}" stop-opacity="0.01" />
            </linearGradient>
          </defs>
          ${gridLinesHtml}
          <polygon points="${areaPoints}" fill="url(#chartGrad)" />
          <polyline fill="none" stroke="${strokeColor}" stroke-width="2.4" points="${polyPoints}" />
          <line id="chart-hover-line" x1="0" y1="${padT}" x2="0" y2="${padT + plotH}" stroke="#38bdf8" stroke-width="1.2" visibility="hidden" />
          <circle id="chart-hover-dot" cx="0" cy="0" r="4.5" fill="#38bdf8" stroke="#0b1120" stroke-width="2" visibility="hidden" />
          ${xLabelsHtml}
        </svg>
      `;

      const svgEl = document.getElementById("stock-chart-svg");
      const hoverLine = document.getElementById("chart-hover-line");
      const hoverDot = document.getElementById("chart-hover-dot");

      svgEl?.addEventListener("mousemove", (evt) => {
        const rect = svgEl.getBoundingClientRect();
        const relX = ((evt.clientX - rect.left) / rect.width) * W;
        const clampedX = Math.max(padL, Math.min(padL + plotW, relX));
        const idx = Math.round(((clampedX - padL) / plotW) * (coords.length - 1));
        const c = coords[Math.max(0, Math.min(coords.length - 1, idx))];
        if (!c) return;
        hoverLine?.setAttribute("x1", String(c[0]));
        hoverLine?.setAttribute("x2", String(c[0]));
        hoverLine?.setAttribute("visibility", "visible");
        hoverDot?.setAttribute("cx", String(c[0]));
        hoverDot?.setAttribute("cy", String(c[1]));
        hoverDot?.setAttribute("visibility", "visible");
        const diffPct = startPt[1] > 0 ? ((c[3] / startPt[1]) - 1) * 100 : 0;
        const dSign = diffPct >= 0 ? "+" : "";
        if (hoverInfo) {
          hoverInfo.innerHTML = `
            <span>${isSv ? "Datum" : "Dato"}: <strong>${c[2]}</strong> (${isSv ? "från" : "fra"} ${startPt[0]})</span>
            <span>Kurs: <strong>${fmtNum(c[3])} ${cur}</strong> (<strong class="${diffPct >= 0 ? "upside-pos" : "upside-neg"}">${dSign}${fmtNum(diffPct, 2)} %</strong>)</span>
          `;
        }
      });
    }
  }

  function enrichWatchlistDropdown() {
    const sel = document.getElementById("wl-select-existing");
    if (!sel || !nordicCatalog.length) return;
    const currentVal = sel.value;
    const all = getMergedUniverse().sort((a, b) => (a.name || "").localeCompare(b.name || "", isSv ? "sv" : "no"));
    const firstOpt = sel.options[0] ? sel.options[0].outerHTML : `<option value="">--</option>`;
    sel.innerHTML =
      firstOpt +
      all
        .map((s) => {
          const wMark = checkIsWatched(s.ticker) ? (isSv ? " (★ Bevakas)" : " (★ Følges)") : "";
          return `<option value="${s.ticker}">${s.name} (${s.ticker} · ${s.currency})${wMark}</option>`;
        })
        .join("");
    sel.value = currentVal;
    if (!sel.dataset.nordicBound) {
      sel.dataset.nordicBound = "1";
      sel.addEventListener("change", () => {
        const val = (sel.value || "").toUpperCase();
        if (!val) return;
        const match = getMergedUniverse().find((x) => String(x.ticker).toUpperCase() === val);
        if (match) ensureStockInAppData(match);
      });
    }
  }
  window.enrichWatchlistDropdown = enrichWatchlistDropdown;

  function decorateStockCardsWithChartButtons() {
    document.querySelectorAll(".stock-card").forEach((card) => {
      if (card.querySelector(".btn-chart")) return;
      const watchBtn = card.querySelector(".btn-watch");
      if (!watchBtn) return;

      let ticker = watchBtn.getAttribute("data-watch-ticker") || "";
      if (!ticker) {
        const onclickAttr = watchBtn.getAttribute("onclick") || "";
        const m = onclickAttr.match(/toggleWatchlist\('([^']+)'\)/);
        if (m) ticker = m[1];
      }
      if (!ticker) return;
      const safeT = ticker.replace(/'/g, "\\'");

      const chartBtn = document.createElement("button");
      chartBtn.type = "button";
      chartBtn.className = "btn-chart";
      chartBtn.textContent = TXT.chartBtn;
      chartBtn.onclick = () => window.openStockChartModal(ticker);
      watchBtn.parentNode.insertBefore(chartBtn, watchBtn);

      const titleEl = card.querySelector(".stock-title");
      if (titleEl) {
        titleEl.style.cursor = "pointer";
        titleEl.title = TXT.chartBtn;
        titleEl.onclick = () => window.openStockChartModal(safeT);
      }
    });
  }

  async function initNordicSearchAndCharts() {
    injectStyles();
    buildSearchBoxDom();
    ensureChartModalDom();

    try {
      const resp = await fetch(`data/nordic_stocks.json?t=${Date.now()}`);
      if (resp.ok) {
        const payload = await resp.json();
        nordicCatalog = payload.stocks || [];
        window.nordicCatalogMap = new Map(
          nordicCatalog.map((s) => [String(s.ticker || "").toUpperCase(), s])
        );
        window.syncNordicCatalogIntoAppData();
        enrichWatchlistDropdown();
        if (typeof window.refreshAllViews === "function") {
          window.refreshAllViews(false);
        } else if (typeof refreshAllViews === "function") {
          refreshAllViews(false);
        }
      }
    } catch (e) {
      console.warn("Kunde inte ladda nordic_stocks.json:", e);
    }

    decorateStockCardsWithChartButtons();

    const observer = new MutationObserver(() => {
      decorateStockCardsWithChartButtons();
    });
    ["stocks-grid", "watchlist-grid", "seasonality-grid"].forEach((id) => {
      const el = document.getElementById(id);
      if (el) observer.observe(el, { childList: true });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initNordicSearchAndCharts);
  } else {
    initNordicSearchAndCharts();
  }
})();
