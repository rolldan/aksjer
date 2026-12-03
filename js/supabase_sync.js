// Supabase Porteføljesynk & Autentisering (PC <-> Mobil)
// Prosjekt: https://ehzxjqtxaiaiofrqnasq.supabase.co
// Støtter både norsk side (site = 'aksjer') og svensk side (site = 'aktier')
// Beholder localStorage som offline-cache og synkroniserer via Supabase Realtime + polling.

(function () {
  const SUPABASE_URL = "https://ehzxjqtxaiaiofrqnasq.supabase.co";
  const SUPABASE_PUBLISHABLE_KEY = "sb_publishable_e10f6_gaI3RpbCAOI2PPxg_TPXAfGRA";

  const isSv = (document.documentElement.lang || "").toLowerCase().startsWith("sv");
  const SITE_ID = isSv ? "aktier" : "aksjer";
  const LAST_SYNC_TS_KEY = `supabase_last_sync_ts_${SITE_ID}`;

  const TXT = isSv
    ? {
        btnLoggedOut: "☁️ Synka portfölj (Logga in)",
        btnLoggedInPrefix: "☁️ Synkad:",
        modalTitle: "Molnsynkronisering av portfölj & bevakningslista (PC ↔ Mobil)",
        modalSub:
          "Logga in för att synkronisera ditt innehav, kassa och «Bevakningslista» automatiskt mellan dator och mobil via Supabase. Svenska (`aktier`) och norska (`aksjer`) portföljer hålls separata.",
        emailLabel: "E-postadress",
        emailPlaceholder: "namn@exempel.se",
        magicLinkBtn: "✉️ Skicka Magic Link på e-post",
        otpLabel: "Eller ange 6-siffrig engångskod från e-postmeddelandet:",
        otpPlaceholder: "123456",
        verifyOtpBtn: "Verifiera kod",
        passwordSectionTitle: "Eller logga in direkt med e-post + lösenord (smidigt på mobil & PC)",
        passwordPlaceholder: "Lösenord (minst 6 tecken)",
        loginPassBtn: "Logga in",
        signupPassBtn: "Skapa konto",
        oauthTitle: "Snabbinloggning (om aktiverat i Supabase Auth)",
        loggedInAs: "Inloggad som",
        siteBadge: "Aktiv portföljprofil",
        lastSynced: "Senast synkroniserad",
        neverSynced: "Inte synkad ännu",
        pushNowBtn: "⬆️ Spara lokal portfölj till molnet nu",
        pullNowBtn: "⬇️ Hämta senaste från molnet nu",
        logoutBtn: "Logga ut",
        closeBtn: "Stäng ✕",
        recoveryHint:
          "Har Mac/PC rätt portfölj men telefonen fel? Tryck «Spara lokal portfölj till molnet nu» på Mac först, öppna sedan en privat flik på telefonen och logga in med samma e-post.",
        sqlSummary: "⚙️ Första gången? SQL-schema för Supabase SQL Editor (klicka för att visa/kopiera)",
        copySqlBtn: "📋 Kopiera SQL-skript",
        copiedSqlMsg: "SQL kopierad till urklipp!",
        openDashboardLink: "Öppna Supabase SQL Editor →",
        statusSyncing: "Synkroniserar med Supabase...",
        statusSaved: "Sparad till Supabase-molnet",
        statusPulled: "Uppdaterad från Supabase-molnet",
        statusUploadedLocal:
          "Lokal portfölj var nyare/rikare — uppladdad till molnet. Logga in på andra enheter med samma e-post.",
        statusTableMissing:
          "Tabellen `public.user_portfolios` saknas i Supabase. Kör SQL-skriptet nedan i Supabase SQL Editor!",
        statusPermissionDenied:
          "Tabellen finns, men API-rollen saknar GRANT. Kör GRANT-delen i SQL-skriptet (anon + authenticated) i SQL Editor.",
        magicSentMsg:
          "Magic Link har skickats till din e-post! Klicka på länken i mejlet (eller skriv in den 6-siffriga koden nedan).",
        signupSentMsg:
          "Konto skapat! Om e-postbekräftelse är påslaget i Supabase, klicka på länken i mejlet som skickades till dig.",
      }
    : {
        btnLoggedOut: "☁️ Synk portefølje (Logg inn)",
        btnLoggedInPrefix: "☁️ Synket:",
        modalTitle: "Skysynkronisering av portefølje & «Følg med på» (PC ↔ Mobil)",
        modalSub:
          "Logg inn for å synkronisere aksjebeholdning, GAV, kontanter og «Følg med på»-listen automatisk mellom PC og mobil via Supabase. Norsk (`aksjer`) og svensk (`aktier`) portefølje holdes adskilt.",
        emailLabel: "E-postadresse",
        emailPlaceholder: "navn@eksempel.no",
        magicLinkBtn: "✉️ Send Magic Link på e-post",
        otpLabel: "Eller skriv inn 6-sifret kode fra e-posten:",
        otpPlaceholder: "123456",
        verifyOtpBtn: "Bekreft kode",
        passwordSectionTitle: "Eller logg inn direkte med e-post + passord (raskt på mobil & PC)",
        passwordPlaceholder: "Passord (minst 6 tegn)",
        loginPassBtn: "Logg inn",
        signupPassBtn: "Opprett konto",
        oauthTitle: "Hurtiginnlogging (hvis aktivert i Supabase Auth)",
        loggedInAs: "Innlogget som",
        siteBadge: "Aktiv porteføljeprofil",
        lastSynced: "Sist synkronisert",
        neverSynced: "Ikke synket ennå",
        pushNowBtn: "⬆️ Lagre lokal portefølje til skyen nå",
        pullNowBtn: "⬇️ Hent nyeste fra skyen nå",
        logoutBtn: "Logg ut",
        closeBtn: "Lukk ✕",
        recoveryHint:
          "Har Mac/PC riktig portefølje men telefonen feil? Trykk «Lagre lokal portefølje til skyen nå» på Mac først, åpne deretter en privat fane på telefonen og logg inn med samme e-post.",
        sqlSummary: "⚙️ Første gang? SQL-schema for Supabase SQL Editor (klikk for å vise/kopiere)",
        copySqlBtn: "📋 Kopier SQL-skript",
        copiedSqlMsg: "SQL kopiert til utklippstavlen!",
        openDashboardLink: "Åpne Supabase SQL Editor →",
        statusSyncing: "Synkroniserer med Supabase...",
        statusSaved: "Lagret til Supabase-skyen",
        statusPulled: "Oppdatert fra Supabase-skyen",
        statusUploadedLocal:
          "Lokal portefølje var nyere/rikere — lastet opp til skyen. Logg inn på andre enheter med samme e-post.",
        statusTableMissing:
          "Tabellen `public.user_portfolios` finnes ikke i Supabase ennå. Kjør SQL-skriptet nedenfor i Supabase SQL Editor!",
        statusPermissionDenied:
          "Tabellen finnes, men API-rollen mangler GRANT. Kjør GRANT-delen i SQL-skriptet (anon + authenticated) i SQL Editor.",
        magicSentMsg:
          "Magic Link er sendt til e-posten din! Klikk på lenken i e-posten (eller lim inn den 6-sifrede koden under).",
        signupSentMsg:
          "Konto opprettet! Hvis e-postbekreftelse er aktivert i Supabase, klikk på bekreftelseslenken i e-posten din.",
      };

  const SQL_SCHEMA_TEXT = `-- Kjør i Supabase Dashboard -> SQL Editor -> New query
create table if not exists public.user_portfolios (
  user_id uuid not null references auth.users(id) on delete cascade default auth.uid(),
  site text not null default 'aksjer' check (site in ('aksjer', 'aktier')),
  cash numeric not null default 0,
  watchlist jsonb not null default '[]'::jsonb,
  positions jsonb not null default '[]'::jsonb,
  updated_at timestamptz not null default now(),
  primary key (user_id, site)
);

create table if not exists public.user_positions (
  user_id uuid not null references auth.users(id) on delete cascade default auth.uid(),
  site text not null default 'aksjer' check (site in ('aksjer', 'aktier')),
  ticker text not null,
  name text not null default '',
  sector text not null default '',
  currency text not null default 'NOK',
  shares numeric not null default 0,
  gav numeric not null default 0,
  in_portfolio boolean not null default false,
  watched boolean not null default false,
  cash numeric not null default 0,
  watchlist jsonb not null default '[]'::jsonb,
  updated_at timestamptz not null default now(),
  primary key (user_id, site, ticker)
);

alter table public.user_portfolios enable row level security;
alter table public.user_positions enable row level security;

drop policy if exists "Users can view own portfolios" on public.user_portfolios;
create policy "Users can view own portfolios" on public.user_portfolios for select to authenticated using (auth.uid() = user_id);
drop policy if exists "Users can insert own portfolios" on public.user_portfolios;
create policy "Users can insert own portfolios" on public.user_portfolios for insert to authenticated with check (auth.uid() = user_id);
drop policy if exists "Users can update own portfolios" on public.user_portfolios;
create policy "Users can update own portfolios" on public.user_portfolios for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
drop policy if exists "Users can delete own portfolios" on public.user_portfolios;
create policy "Users can delete own portfolios" on public.user_portfolios for delete to authenticated using (auth.uid() = user_id);

drop policy if exists "Users can view own positions" on public.user_positions;
create policy "Users can view own positions" on public.user_positions for select to authenticated using (auth.uid() = user_id);
drop policy if exists "Users can insert own positions" on public.user_positions;
create policy "Users can insert own positions" on public.user_positions for insert to authenticated with check (auth.uid() = user_id);
drop policy if exists "Users can update own positions" on public.user_positions;
create policy "Users can update own positions" on public.user_positions for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
drop policy if exists "Users can delete own positions" on public.user_positions;
create policy "Users can delete own positions" on public.user_positions for delete to authenticated using (auth.uid() = user_id);

-- API-roller må ha GRANT (ellers: permission denied, feilaktig vist som «tabell mangler»)
grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on table public.user_portfolios to anon, authenticated;
grant select, insert, update, delete on table public.user_positions to anon, authenticated;
notify pgrst, 'reload schema';

alter table public.user_portfolios replica identity full;
do $$
begin
  if not exists (
    select 1 from pg_publication_tables
    where pubname = 'supabase_realtime' and schemaname = 'public' and tablename = 'user_portfolios'
  ) then
    alter publication supabase_realtime add table public.user_portfolios;
  end if;
end $$;`;

  function isMissingTableError(error) {
    if (!error) return false;
    const code = String(error.code || "");
    if (code === "42P01" || code === "PGRST205") return true;
    const msg = String(error.message || "").toLowerCase();
    return (
      msg.includes("user_portfolios") &&
      (msg.includes("does not exist") || msg.includes("could not find the table"))
    );
  }

  function isPermissionDeniedError(error) {
    if (!error) return false;
    const code = String(error.code || "");
    if (code === "42501") return true;
    const msg = String(error.message || "").toLowerCase();
    return msg.includes("permission denied") && msg.includes("user_portfolios");
  }

  function reportPortfolioError(error, { openSql = true } = {}) {
    if (isMissingTableError(error)) {
      setFeedback(TXT.statusTableMissing, true);
      if (openSql) {
        const detailsEl = document.getElementById("sb-sql-details");
        if (detailsEl) detailsEl.open = true;
      }
      return;
    }
    if (isPermissionDeniedError(error)) {
      setFeedback(TXT.statusPermissionDenied, true);
      if (openSql) {
        const detailsEl = document.getElementById("sb-sql-details");
        if (detailsEl) detailsEl.open = true;
      }
      return;
    }
    setFeedback(error.message || String(error), true);
  }

  // localStorage-nøkler for nettleserens egen portefølje (ikke server-JSON-default)
  const LOCAL_KEYS = isSv
    ? {
        portfolio: "aktier_portfolio_overrides_v1",
        watchlist: "aktier_watchlist_v1",
        cashField: "cash_sek",
      }
    : {
        portfolio: "rolldan_aksjer_custom_portfolio_v1",
        watchlist: "rolldan_aksjer_watchlist_v1",
        cashField: "cash_nok",
      };

  let sbClient = null;
  let currentUser = null;
  let realtimeChannel = null;
  let uploadTimer = null;
  let pollInterval = null;
  let lastSyncedIso = localStorage.getItem(LAST_SYNC_TS_KEY) || null;
  let isUploading = false;
  let reconcilePromise = null;

  /** Stabil redirect-URL for GitHub Pages (alltid med trailing slash). */
  function getAuthRedirectUrl() {
    let path = window.location.pathname || "/";
    if (/\/index\.html$/i.test(path)) {
      path = path.replace(/\/index\.html$/i, "/");
    }
    if (!path.endsWith("/")) {
      path += "/";
    }
    return window.location.origin + path;
  }

  function cloudSignal(row) {
    if (!row) {
      return { exists: false, isEmpty: true, updatedAt: null, score: 0 };
    }
    const cash = Number(row.cash || 0);
    const watchlist = Array.isArray(row.watchlist) ? row.watchlist : [];
    const positions = Array.isArray(row.positions) ? row.positions : [];
    const held = positions.filter((p) => p && (Number(p.shares) > 0 || p.in_portfolio));
    const isEmpty = cash === 0 && watchlist.length === 0 && held.length === 0;
    return {
      exists: true,
      isEmpty,
      updatedAt: row.updated_at || null,
      score: (cash !== 0 ? 1 : 0) + watchlist.length + held.length * 10,
    };
  }

  /** Leser kun nettleserens lagrede overrides — ikke recommendations.json-default. */
  function readLocalBrowserSignal() {
    let portfolio = null;
    let watchlist = [];
    let hasPortfolioKey = false;
    let hasWatchlistKey = false;
    try {
      const raw = localStorage.getItem(LOCAL_KEYS.portfolio);
      if (raw) {
        hasPortfolioKey = true;
        portfolio = JSON.parse(raw);
      }
    } catch (e) {
      /* ignore */
    }
    try {
      const raw = localStorage.getItem(LOCAL_KEYS.watchlist);
      if (raw) {
        hasWatchlistKey = true;
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) watchlist = parsed;
      }
    } catch (e) {
      /* ignore */
    }
    const cash = portfolio ? Number(portfolio[LOCAL_KEYS.cashField] || 0) : 0;
    const stocks = portfolio && Array.isArray(portfolio.stocks) ? portfolio.stocks : [];
    const held = stocks.filter((s) => s && (Number(s.shares) > 0 || s.in_portfolio));
    const savedAt = portfolio && portfolio.saved_at ? String(portfolio.saved_at) : null;
    const hasUserData = hasPortfolioKey || hasWatchlistKey;
    const isEmpty = !hasUserData || (cash === 0 && watchlist.length === 0 && held.length === 0);
    return {
      hasUserData,
      isEmpty,
      savedAt,
      score: (cash !== 0 ? 1 : 0) + watchlist.length + held.length * 10,
    };
  }

  function isLocalNewerThanCloud(localSavedAt, cloudUpdatedAt) {
    if (!localSavedAt) return false;
    if (!cloudUpdatedAt) return true;
    const localMs = Date.parse(localSavedAt);
    const cloudMs = Date.parse(cloudUpdatedAt);
    if (Number.isNaN(localMs)) return false;
    if (Number.isNaN(cloudMs)) return true;
    return localMs > cloudMs;
  }

  /** Tom lokal override skal aldri «vinne» over en sky med innhold (selv om saved_at er nyere). */
  function shouldPushLocalOverCloud(local, cloud, reason) {
    if (!local || local.isEmpty) return false;
    if (!cloud || !cloud.exists || cloud.isEmpty) return true;
    if (isLocalNewerThanCloud(local.savedAt, cloud.updatedAt)) return true;
    // Login-recovery: lokal har klart mer innhold (typisk etter at en tom enhet skrev nyere, men fattigere, sky-rad)
    if (
      (reason === "login" || reason === "login-retry" || reason === "session-restore") &&
      local.score >= cloud.score + 10
    ) {
      return true;
    }
    return false;
  }

  function shouldNotifyReconcile(manual, reason) {
    return (
      manual ||
      reason === "login" ||
      reason === "login-retry" ||
      reason === "session-restore"
    );
  }

  async function waitForAppData(timeoutMs = 10000) {
    if (window.appData && typeof window.getCloudPortfolioState === "function") return true;
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
      await new Promise((r) => setTimeout(r, 100));
      if (window.appData && typeof window.getCloudPortfolioState === "function") return true;
    }
    return Boolean(window.appData && typeof window.getCloudPortfolioState === "function");
  }

  async function afterSuccessfulLogin() {
    updateSyncHeaderBtn();
    setupRealtimeAndPolling();
    await waitForAppData();
    await reconcileCloudAndLocal({ manual: true, reason: "login" });
  }

  function injectStyles() {
    if (document.getElementById("supabase-sync-styles")) return;
    const st = document.createElement("style");
    st.id = "supabase-sync-styles";
    st.textContent = `
      .btn-cloud-sync {
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.2), rgba(56, 189, 248, 0.2));
        border: 1px solid rgba(52, 211, 153, 0.55);
        color: #ecfdf5;
        font-weight: 600;
        padding: 0.45rem 0.9rem;
        border-radius: 0.5rem;
        cursor: pointer;
        font-size: 0.84rem;
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        transition: all 0.15s ease;
      }
      .btn-cloud-sync:hover {
        border-color: #34d399;
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.32), rgba(56, 189, 248, 0.32));
      }
      .cloud-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        display: inline-block;
        background: #94a3b8;
      }
      .cloud-dot.online {
        background: #34d399;
        box-shadow: 0 0 8px #34d399;
      }
      .sb-modal-backdrop {
        position: fixed;
        inset: 0;
        background: rgba(2, 6, 23, 0.84);
        backdrop-filter: blur(4px);
        z-index: 10000;
        display: none;
        align-items: center;
        justify-content: center;
        padding: 1rem;
      }
      .sb-modal-backdrop.open {
        display: flex;
      }
      .sb-modal-card {
        background: #111827;
        border: 1px solid #334155;
        border-radius: 0.9rem;
        width: 100%;
        max-width: 640px;
        max-height: 92vh;
        overflow-y: auto;
        padding: 1.35rem;
        box-shadow: 0 20px 50px rgba(0, 0, 0, 0.65);
        color: #f8fafc;
      }
      .sb-box {
        background: #0b1120;
        border: 1px solid #1e293b;
        border-radius: 0.65rem;
        padding: 0.95rem;
        margin-top: 0.85rem;
      }
      .sb-input {
        width: 100%;
        background: #0f172a;
        color: #f8fafc;
        border: 1px solid #475569;
        border-radius: 0.45rem;
        padding: 0.55rem 0.75rem;
        font-size: 0.9rem;
      }
      .sb-sql-pre {
        background: #020617;
        color: #93c5fd;
        border: 1px solid #1e293b;
        border-radius: 0.45rem;
        padding: 0.75rem;
        font-size: 0.75rem;
        max-height: 220px;
        overflow-y: auto;
        white-space: pre;
        margin-top: 0.5rem;
      }
    `;
    document.head.appendChild(st);
  }

  function formatTimestamp(iso) {
    if (!iso) return TXT.neverSynced;
    try {
      const d = new Date(iso);
      return d.toLocaleString(isSv ? "sv-SE" : "nb-NO", {
        timeZone: "Europe/Oslo",
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
      }) + " CET";
    } catch (e) {
      return iso;
    }
  }

  function setFeedback(msg, isError = false) {
    const el = document.getElementById("sb-sync-feedback");
    if (!el) return;
    el.style.display = msg ? "block" : "none";
    el.style.color = isError ? "#f87171" : "#34d399";
    el.textContent = msg || "";
  }

  function updateSyncHeaderBtn() {
    const btn = document.getElementById("header-cloud-sync-btn");
    if (!btn) return;
    if (currentUser && currentUser.email) {
      const shortEmail = currentUser.email.split("@")[0];
      btn.innerHTML = `<span class="cloud-dot online"></span> ${TXT.btnLoggedInPrefix} <strong>${shortEmail}</strong>`;
    } else {
      btn.innerHTML = `<span class="cloud-dot"></span> ${TXT.btnLoggedOut}`;
    }

    const loggedOutView = document.getElementById("sb-auth-logged-out");
    const loggedInView = document.getElementById("sb-auth-logged-in");
    if (loggedOutView && loggedInView) {
      loggedOutView.style.display = currentUser ? "none" : "block";
      loggedInView.style.display = currentUser ? "block" : "none";
    }
    const emailSpan = document.getElementById("sb-user-email");
    if (emailSpan && currentUser) emailSpan.textContent = currentUser.email || currentUser.id;
    const lastSyncSpan = document.getElementById("sb-last-synced-time");
    if (lastSyncSpan) lastSyncSpan.textContent = formatTimestamp(lastSyncedIso);
  }

  function buildSyncUi() {
    const headerActions = document.querySelector("header .header-actions");
    if (headerActions && !document.getElementById("header-cloud-sync-btn")) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.id = "header-cloud-sync-btn";
      btn.className = "btn-cloud-sync";
      btn.onclick = () => {
        document.getElementById("sb-sync-modal")?.classList.add("open");
        updateSyncHeaderBtn();
      };
      headerActions.prepend(btn);
    }

    if (document.getElementById("sb-sync-modal")) return;

    const modal = document.createElement("div");
    modal.id = "sb-sync-modal";
    modal.className = "sb-modal-backdrop";
    modal.innerHTML = `
      <div class="sb-modal-card" onclick="event.stopPropagation()">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:0.75rem;">
          <div>
            <h2 style="font-size:1.15rem;font-weight:700;margin:0;">${TXT.modalTitle}</h2>
            <p style="font-size:0.82rem;color:#94a3b8;margin-top:0.25rem;">${TXT.modalSub}</p>
          </div>
          <button type="button" class="btn" id="sb-modal-close-btn">${TXT.closeBtn}</button>
        </div>

        <div id="sb-sync-feedback" style="display:none;margin-top:0.75rem;padding:0.55rem 0.75rem;border-radius:0.45rem;background:rgba(15,23,42,0.9);border:1px solid #334155;font-size:0.84rem;font-weight:600;"></div>

        <!-- UTELIGGER / IKKE INNLOGGET -->
        <div id="sb-auth-logged-out">
          <div class="sb-box">
            <label style="font-size:0.82rem;color:#cbd5e1;font-weight:600;display:block;margin-bottom:0.35rem;">${TXT.emailLabel}</label>
            <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
              <input type="email" id="sb-email-input" class="sb-input" style="flex:1;min-width:210px;" placeholder="${TXT.emailPlaceholder}" />
              <button type="button" class="btn btn-primary" id="sb-magic-link-btn">${TXT.magicLinkBtn}</button>
            </div>

            <div style="margin-top:0.7rem;padding-top:0.65rem;border-top:1px solid #1e293b;">
              <label style="font-size:0.78rem;color:#94a3b8;display:block;margin-bottom:0.3rem;">${TXT.otpLabel}</label>
              <div style="display:flex;gap:0.5rem;">
                <input type="text" id="sb-otp-input" class="sb-input" style="max-width:160px;letter-spacing:0.15em;text-align:center;" placeholder="${TXT.otpPlaceholder}" />
                <button type="button" class="btn" id="sb-verify-otp-btn">${TXT.verifyOtpBtn}</button>
              </div>
            </div>
          </div>

          <div class="sb-box">
            <div style="font-size:0.82rem;color:#cbd5e1;font-weight:600;margin-bottom:0.45rem;">🔑 ${TXT.passwordSectionTitle}</div>
            <div style="display:grid;grid-template-columns:1fr auto auto;gap:0.5rem;align-items:center;">
              <input type="password" id="sb-password-input" class="sb-input" placeholder="${TXT.passwordPlaceholder}" />
              <button type="button" class="btn btn-primary" id="sb-login-pass-btn">${TXT.loginPassBtn}</button>
              <button type="button" class="btn" id="sb-signup-pass-btn">${TXT.signupPassBtn}</button>
            </div>
          </div>

          <div class="sb-box" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
            <span style="font-size:0.8rem;color:#94a3b8;">${TXT.oauthTitle}:</span>
            <div style="display:flex;gap:0.5rem;">
              <button type="button" class="btn" id="sb-oauth-github-btn">GitHub</button>
              <button type="button" class="btn" id="sb-oauth-google-btn">Google</button>
            </div>
          </div>
        </div>

        <!-- INNLOGGET -->
        <div id="sb-auth-logged-in" style="display:none;">
          <div class="sb-box">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
              <div>
                <div style="font-size:0.78rem;color:#94a3b8;">${TXT.loggedInAs}</div>
                <strong id="sb-user-email" style="font-size:1rem;color:#38bdf8;">–</strong>
              </div>
              <div>
                <span class="pill">${TXT.siteBadge}: <strong>${SITE_ID}</strong></span>
              </div>
            </div>
            <div style="font-size:0.82rem;color:#cbd5e1;margin-top:0.55rem;">
              ${TXT.lastSynced}: <strong id="sb-last-synced-time">${formatTimestamp(lastSyncedIso)}</strong>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:0.55rem;margin-top:0.85rem;">
              <button type="button" class="btn btn-primary" id="sb-push-now-btn">${TXT.pushNowBtn}</button>
              <button type="button" class="btn" id="sb-pull-now-btn">${TXT.pullNowBtn}</button>
              <button type="button" class="btn btn-danger" id="sb-logout-btn">${TXT.logoutBtn}</button>
            </div>
            <p id="sb-recovery-hint" style="margin:0.85rem 0 0;font-size:0.78rem;line-height:1.45;color:#94a3b8;">
              ${TXT.recoveryHint}
            </p>
          </div>
        </div>

        <!-- SQL SCHEMA HJELPER -->
        <details id="sb-sql-details" style="margin-top:0.95rem;">
          <summary style="cursor:pointer;font-size:0.83rem;color:#38bdf8;font-weight:600;">${TXT.sqlSummary}</summary>
          <div class="sb-box" style="margin-top:0.45rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
              <button type="button" class="btn btn-primary" id="sb-copy-sql-btn" style="font-size:0.78rem;padding:0.3rem 0.65rem;">${TXT.copySqlBtn}</button>
              <a href="https://supabase.com/dashboard/project/ehzxjqtxaiaiofrqnasq/sql/new" target="_blank" rel="noopener" style="color:#38bdf8;font-size:0.8rem;font-weight:600;">${TXT.openDashboardLink}</a>
            </div>
            <pre class="sb-sql-pre" id="sb-sql-code"></pre>
          </div>
        </details>
      </div>
    `;

    modal.addEventListener("click", () => modal.classList.remove("open"));
    document.body.appendChild(modal);

    const sqlCodeEl = document.getElementById("sb-sql-code");
    if (sqlCodeEl) sqlCodeEl.textContent = SQL_SCHEMA_TEXT;

    document.getElementById("sb-modal-close-btn")?.addEventListener("click", () => {
      modal.classList.remove("open");
    });

    document.getElementById("sb-copy-sql-btn")?.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(SQL_SCHEMA_TEXT);
        setFeedback(TXT.copiedSqlMsg, false);
      } catch (e) {
        setFeedback("Kunde inte kopiera automatiskt — markera texten i rutan.", true);
      }
    });

    document.getElementById("sb-magic-link-btn")?.addEventListener("click", handleMagicLink);
    document.getElementById("sb-verify-otp-btn")?.addEventListener("click", handleVerifyOtp);
    document.getElementById("sb-login-pass-btn")?.addEventListener("click", () => handlePasswordAuth("login"));
    document.getElementById("sb-signup-pass-btn")?.addEventListener("click", () => handlePasswordAuth("signup"));
    document.getElementById("sb-oauth-github-btn")?.addEventListener("click", () => handleOAuth("github"));
    document.getElementById("sb-oauth-google-btn")?.addEventListener("click", () => handleOAuth("google"));
    document.getElementById("sb-push-now-btn")?.addEventListener("click", () => pushToSupabase(true));
    document.getElementById("sb-pull-now-btn")?.addEventListener("click", () => pullFromSupabase(true));
    document.getElementById("sb-logout-btn")?.addEventListener("click", handleLogout);

    updateSyncHeaderBtn();
  }

  async function handleMagicLink() {
    if (!sbClient) return;
    const email = (document.getElementById("sb-email-input")?.value || "").trim();
    if (!email) {
      setFeedback(isSv ? "Ange din e-postadress först." : "Skriv inn e-postadressen din først.", true);
      return;
    }
    setFeedback(TXT.statusSyncing, false);
    const redirectUrl = getAuthRedirectUrl();
    const { error } = await sbClient.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: redirectUrl, shouldCreateUser: true },
    });
    if (error) {
      setFeedback(error.message, true);
    } else {
      setFeedback(TXT.magicSentMsg, false);
    }
  }

  async function handleVerifyOtp() {
    if (!sbClient) return;
    const email = (document.getElementById("sb-email-input")?.value || "").trim();
    const token = (document.getElementById("sb-otp-input")?.value || "").trim();
    if (!email || !token) {
      setFeedback(
        isSv ? "Ange både e-postadress och 6-siffrig kod." : "Skriv inn både e-postadresse og 6-sifret kode.",
        true
      );
      return;
    }
    setFeedback(TXT.statusSyncing, false);
    const { data, error } = await sbClient.auth.verifyOtp({
      email,
      token,
      type: "email",
    });
    if (error) {
      setFeedback(error.message, true);
    } else if (data?.session?.user) {
      currentUser = data.session.user;
      // onAuthStateChange kjører også — afterSuccessfulLogin er idempotent via reconcile-lås
      await afterSuccessfulLogin();
    }
  }

  async function handlePasswordAuth(mode) {
    if (!sbClient) return;
    const email = (document.getElementById("sb-email-input")?.value || "").trim();
    const password = document.getElementById("sb-password-input")?.value || "";
    if (!email || password.length < 6) {
      setFeedback(
        isSv
          ? "Ange e-postadress och ett lösenord på minst 6 tecken."
          : "Skriv inn e-postadresse og et passord på minst 6 tegn.",
        true
      );
      return;
    }
    setFeedback(TXT.statusSyncing, false);
    if (mode === "signup") {
      const redirectUrl = getAuthRedirectUrl();
      const { data, error } = await sbClient.auth.signUp({
        email,
        password,
        options: { emailRedirectTo: redirectUrl },
      });
      if (error) {
        setFeedback(error.message, true);
      } else if (data?.session?.user) {
        currentUser = data.session.user;
        await afterSuccessfulLogin();
      } else {
        setFeedback(TXT.signupSentMsg, false);
      }
    } else {
      const { data, error } = await sbClient.auth.signInWithPassword({ email, password });
      if (error) {
        setFeedback(error.message, true);
      } else if (data?.session?.user) {
        currentUser = data.session.user;
        await afterSuccessfulLogin();
      }
    }
  }

  async function handleOAuth(provider) {
    if (!sbClient) return;
    const redirectUrl = getAuthRedirectUrl();
    const { error } = await sbClient.auth.signInWithOAuth({
      provider,
      options: { redirectTo: redirectUrl },
    });
    if (error) setFeedback(error.message, true);
  }

  async function handleLogout() {
    if (!sbClient) return;
    await sbClient.auth.signOut();
    currentUser = null;
    if (realtimeChannel) {
      sbClient.removeChannel(realtimeChannel);
      realtimeChannel = null;
    }
    updateSyncHeaderBtn();
    setFeedback(isSv ? "Utloggad." : "Logget ut.", false);
  }

  async function pushToSupabase(manual = false, opts = {}) {
    if (!sbClient || !currentUser || isUploading) return;
    if (typeof window.getCloudPortfolioState !== "function") return;
    const state = window.getCloudPortfolioState();
    if (!state) return;
    const notify = Boolean(manual || opts.notify);
    const successMsg = opts.successMsg || TXT.statusSaved;

    isUploading = true;
    try {
      if (notify) setFeedback(TXT.statusSyncing, false);
      const nowIso = new Date().toISOString();
      const row = {
        user_id: currentUser.id,
        site: SITE_ID,
        cash: Number(state.cash || 0),
        watchlist: Array.isArray(state.watchlist) ? state.watchlist : [],
        positions: Array.isArray(state.positions) ? state.positions : [],
        updated_at: nowIso,
      };

      const { error } = await sbClient
        .from("user_portfolios")
        .upsert(row, { onConflict: "user_id,site" });

      if (error) {
        reportPortfolioError(error);
        return;
      }

      lastSyncedIso = nowIso;
      localStorage.setItem(LAST_SYNC_TS_KEY, lastSyncedIso);
      updateSyncHeaderBtn();
      if (notify) setFeedback(`${successMsg} (${formatTimestamp(nowIso)})`, false);
    } finally {
      isUploading = false;
    }
  }

  async function applyCloudRow(data, manual) {
    lastSyncedIso = data.updated_at || new Date().toISOString();
    localStorage.setItem(LAST_SYNC_TS_KEY, lastSyncedIso);
    window.applyCloudPortfolioState(data);
    updateSyncHeaderBtn();
    if (manual) setFeedback(`${TXT.statusPulled} (${formatTimestamp(lastSyncedIso)})`, false);
  }

  /**
   * Merge-regler etter login / poll:
   * - Tom sky + lokal nettleserdata → last OPP lokal
   * - Sky med data + tom lokal (inkl. «tom override» med nyere saved_at) → hent NED sky
   * - Begge har meningsfull data → nyeste tidsstempel vinner; ved login også rikere lokal
   * - Tom sky-rad skal aldri overskrive lokal portefølje/bevakningslista
   * - Tom lokal skal aldri overskrive sky med innhold (unntatt eksplisitt «Lagre … nå»)
   */
  async function reconcileCloudAndLocal({ manual = false, reason = "poll" } = {}) {
    if (!sbClient || !currentUser) return;
    if (typeof window.applyCloudPortfolioState !== "function") return;

    if (reconcilePromise) {
      await reconcilePromise;
      // Etter overlappende login/OTP: kjør én gang til så vi ikke mister synk
      if (reason === "login" && !reconcilePromise) {
        return reconcileCloudAndLocal({ manual: true, reason: "login-retry" });
      }
      return;
    }

    reconcilePromise = (async () => {
      const notify = shouldNotifyReconcile(manual, reason);
      if (notify) setFeedback(TXT.statusSyncing, false);

      const ready = await waitForAppData(reason === "login" || manual ? 10000 : 0);
      if (!ready) {
        if (reason === "login" || manual) {
          setFeedback(
            isSv
              ? "Appdata laddas fortfarande — öppna synk igen om ett ögonblick."
              : "Appdata lastes fortsatt — åpne synk igjen om et øyeblikk.",
            true
          );
        }
        return;
      }

      const { data, error } = await sbClient
        .from("user_portfolios")
        .select("*")
        .eq("user_id", currentUser.id)
        .eq("site", SITE_ID)
        .maybeSingle();

      if (error) {
        if (isMissingTableError(error) || isPermissionDeniedError(error) || notify) {
          reportPortfolioError(error);
        }
        return;
      }

      const local = readLocalBrowserSignal();
      const cloud = cloudSignal(data);
      const pushOpts = {
        notify,
        successMsg: TXT.statusUploadedLocal,
      };

      // 1) Ingen sky-rad → last opp lokal (seed)
      if (!cloud.exists) {
        await pushToSupabase(false, pushOpts);
        return;
      }

      // 2) Tom sky skal aldri overskrive lokal brukerdata
      if (cloud.isEmpty && local.hasUserData && !local.isEmpty) {
        await pushToSupabase(false, pushOpts);
        return;
      }

      // 3) Sky har innhold, lokal er tom / mangler overrides → alltid hent sky
      //    (viktig: tom lokal med «ny» saved_at etter wipe skal IKKE pushe over sky)
      if (!cloud.isEmpty && (local.isEmpty || !local.hasUserData)) {
        await applyCloudRow(data, notify);
        return;
      }

      // 4) Begge har meningsfull data → nyeste / rikere lokal vinner ved behov
      if (!cloud.isEmpty && !local.isEmpty) {
        if (shouldPushLocalOverCloud(local, cloud, reason)) {
          await pushToSupabase(false, pushOpts);
        } else if (manual || reason === "login" || !lastSyncedIso || data.updated_at !== lastSyncedIso) {
          await applyCloudRow(data, notify);
        }
        return;
      }

      // 5) Begge «tomme»: ved login/manuell, seed sky; ved poll, hopp over
      if (manual || reason === "login") {
        await pushToSupabase(false, { notify, successMsg: TXT.statusSaved });
      } else if (!lastSyncedIso || data.updated_at !== lastSyncedIso) {
        // Hold lastSynced i sync uten å tømme noe meningsfullt
        lastSyncedIso = data.updated_at || lastSyncedIso;
        if (lastSyncedIso) localStorage.setItem(LAST_SYNC_TS_KEY, lastSyncedIso);
      }
    })();

    try {
      await reconcilePromise;
    } finally {
      reconcilePromise = null;
    }
  }

  async function pullFromSupabase(manual = false) {
    await reconcileCloudAndLocal({ manual, reason: manual ? "manual" : "poll" });
  }

  function setupRealtimeAndPolling() {
    if (!sbClient || !currentUser) return;
    if (realtimeChannel) {
      sbClient.removeChannel(realtimeChannel);
      realtimeChannel = null;
    }

    realtimeChannel = sbClient
      .channel(`portfolio-sync-${SITE_ID}-${currentUser.id}`)
      .on(
        "postgres_changes",
        {
          event: "*",
          schema: "public",
          table: "user_portfolios",
          filter: `user_id=eq.${currentUser.id}`,
        },
        (payload) => {
          const newRow = payload?.new;
          if (!newRow || newRow.site !== SITE_ID) return;
          if (!newRow.updated_at || newRow.updated_at === lastSyncedIso) return;
          const cloud = cloudSignal(newRow);
          const local = readLocalBrowserSignal();
          // Ikke la en tom/fattigere sky-rad slette nyere lokal portefølje
          if (shouldPushLocalOverCloud(local, cloud, "realtime")) {
            pushToSupabase(false, { notify: false });
            return;
          }
          lastSyncedIso = newRow.updated_at;
          localStorage.setItem(LAST_SYNC_TS_KEY, lastSyncedIso);
          if (typeof window.applyCloudPortfolioState === "function") {
            window.applyCloudPortfolioState(newRow);
          }
          updateSyncHeaderBtn();
        }
      )
      .subscribe();

    if (pollInterval) clearInterval(pollInterval);
    pollInterval = setInterval(() => {
      if (currentUser && !isUploading && document.visibilityState === "visible") {
        pullFromSupabase(false);
      }
    }, 15000);
  }

  window.scheduleCloudPortfolioUpload = function () {
    if (!sbClient || !currentUser || window._isApplyingCloudState) return;
    if (uploadTimer) clearTimeout(uploadTimer);
    uploadTimer = setTimeout(() => {
      pushToSupabase(false);
    }, 350);
  };

  window.onAppDataReadyForCloudSync = function () {
    if (currentUser) {
      reconcileCloudAndLocal({ manual: false, reason: "app-ready" });
    }
  };

  function cleanupAuthRedirectParams() {
    try {
      const hash = window.location.hash || "";
      const search = window.location.search || "";
      const hasAuth =
        hash.includes("access_token") ||
        hash.includes("refresh_token") ||
        search.includes("code=") ||
        search.includes("type=recovery");
      if (!hasAuth) return;
      window.history.replaceState({}, document.title, getAuthRedirectUrl());
    } catch (e) {
      /* ignore */
    }
  }

  async function initSupabaseSync() {
    injectStyles();
    buildSyncUi();

    if (!window.supabase || typeof window.supabase.createClient !== "function") {
      console.warn("Supabase JS SDK er ikke lastet.");
      return;
    }

    sbClient = window.supabase.createClient(SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        detectSessionInUrl: true,
      },
    });
    window.sbClient = sbClient;

    const { data: sessionData } = await sbClient.auth.getSession();
    if (sessionData?.session?.user) {
      currentUser = sessionData.session.user;
      updateSyncHeaderBtn();
      setupRealtimeAndPolling();
      cleanupAuthRedirectParams();
      if (window.appData) {
        await reconcileCloudAndLocal({ manual: false, reason: "session-restore" });
      }
    }

    sbClient.auth.onAuthStateChange(async (event, session) => {
      const nextUser = session?.user || null;
      const prevId = currentUser?.id || null;
      const nextId = nextUser?.id || null;
      const changedUser = nextId !== prevId;
      currentUser = nextUser;
      updateSyncHeaderBtn();

      if (!currentUser) {
        if (realtimeChannel) {
          sbClient.removeChannel(realtimeChannel);
          realtimeChannel = null;
        }
        return;
      }

      // INITIAL_SESSION håndteres via getSession over; TOKEN_REFRESHED trenger ikke full reconcile
      if (event === "INITIAL_SESSION") return;

      if (changedUser || event === "SIGNED_IN") {
        cleanupAuthRedirectParams();
        setupRealtimeAndPolling();
        await waitForAppData();
        await reconcileCloudAndLocal({ manual: true, reason: "login" });
      }
    });

    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible" && currentUser) {
        reconcileCloudAndLocal({ manual: false, reason: "visibility" });
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initSupabaseSync);
  } else {
    initSupabaseSync();
  }
})();
