# Nordiske Megleranbefalinger, Børsmeldinger & Porteføljestyring (`rolldan/aksjer`)

**Live nettside:** [https://rolldan.github.io/aksjer/](https://rolldan.github.io/aksjer/)

Oversiktlig nettside og automatisert oppdateringsløsning for megleranbefalinger, kursmål, børsmeldinger fra Oslo Børs (NewsWeb) og porteføljestyring, tilpasset reglene **maks 15 % i én enkeltaksje** og **maks 30 % i én enkeltsektor**.

## Funksjoner

1. **Aktuell daglig porteføljeverdi og time-for-time-oppdatering:**
   - `.github/workflows/update-recommendations.yml` kjører **omtrent hver time** (`cron: "5 * * * *"` og `"35 * * * *"`) hele uken og oppdaterer aksjekurser og valutakurser (`NOK`, `SEK`, `DKK`, `EUR`), total porteføljeverdi i NOK, dagens endring i NOK og %, urealisert gevinst/tap, porteføljevekter, børsmeldinger og oppside til kursmål. (GitHub kan forsinke planlagte jobber i offentlige repo; dobbelt cron øker treffsikkerheten.)
   - Daglig verdiutvikling logges automatisk i `daily_values` og vises under fanen **Porteføljegrep & Daglig verdi**.
   - **Kilde for aktive holdings:** Supabase (`public.user_portfolios`) er source of truth for beholdning/kontanter/watchlist før beregning av `metadata`/`daily_values`. Hvis Supabase-sync mangler eller feiler, brukes en eksplisitt `SOLGT`-fail-safe (bl.a. `LSG.OL` / Lerøy) så solgte posisjoner ikke skrives tilbake, og sektorvekter rekalkuleres fra aktive holdings.
2. **Siste børsmeldinger fra Oslo Børs (NewsWeb):**
   - Egen fane **Børsmeldinger (Oslo Børs)** som henter meldinger direkte fra Oslo Børs NewsWeb API med **7 dagers datofilter** (samme mønster som NewsWeb-UI; uten dato returnerer API bare et lite utdrag).
   - Filtrer på **Kun mine porteføljeaksjer**, **Mine aksjer + kandidataksjer**, **Kun kandidataksjer** eller **Øvrige selskaper på Oslo Børs**, samt kategorifilter for **Meldepliktig handel (Innsidehandel)**, **Resultat- og kvartalsrapporter**, **Flagging / Kapitalendringer** og **Kontrakter / øvrige børsmeldinger**.
3. **Manuell oppdatering av aksjelisten direkte på nettsiden:**
   - Under fanen **Rediger aksjeliste / Portefølje** kan du endre antall aksjer, GAV (snittkurs), kurs, sektor og kontantbeløp, legge til nye aksjer, fjerne aksjer eller hurtigimportere linjer (`TICKER ANTALL GAV`).
   - Endringer lagres umiddelbart i nettleserens `localStorage` og kan også lagres permanent tilbake til GitHub-repoet (`rolldan/aksjer`) med et GitHub Personal Access Token eller lastes ned som JSON.
4. **Megleranbefalinger og kursmål:**
   - Filtrering på 10 nordiske meglerhus (**Pareto Securities**, **DNB Carnegie**, **ABG Sundal Collier**, **Arctic Securities**, **SB1 Markets**, **SEB**, **Fearnley Securities**, **Clarksons Securities**, **Nordea**, **Danske Bank**), anbefaling (`KJØP`, `HOLD`, `SELG`) og porteføljestatus.

## Drift: Supabase-sync for workflow

For at timejobben skal bruke live-porteføljen, må følgende GitHub Secrets settes i repoet:

- `SUPABASE_URL` (f.eks. `https://<project>.supabase.co`)
- `SUPABASE_SERVICE_ROLE_KEY`
- `SUPABASE_PORTFOLIO_USER_ID` (brukerens Supabase `auth.users.id`)
- `SUPABASE_PORTFOLIO_SITE` (`aksjer` for norsk side, `aktier` for svensk)

Hvis disse ikke er satt korrekt, logger workflowen en advarsel og faller tilbake til den eksplisitte `SOLGT`-listen i `scripts/fetch_recommendations.py` (`EXPLICITLY_SOLD_TICKERS`). Det hindrer at solgte aksjer (f.eks. Lerøy) dukker opp igjen, men **full live-portefølje** (alle kjøp/salg i skyen) krever at secretlene over er satt.

Sett secretlene under GitHub → **Settings → Secrets and variables → Actions** for `rolldan/aksjer`.

## Hvis du må skrive holdings fra UI tilbake til GitHub-kilden manuelt

1. Åpne fanen **Rediger aksjeliste / Portefølje**.
2. Verifiser at sky-synk er på (knapp i header viser `☁️ Synket: ...`).
3. Lim inn GitHub PAT i feltet **GitHub token** (må ha `repo`-skrivetilgang).
4. Klikk **Lagre permanent til GitHub**.
5. Vent på grønn statusmelding i UI.
