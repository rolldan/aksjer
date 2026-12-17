#!/usr/bin/env python3
"""
Oppdaterer data/recommendations.json hver time:
1. Sikrer at alle portefølje-, kandidat- og «Følg med på»-aksjer ligger i stocks-listen.
2. Henter siste aksjekurser og dagens kursendring fra Yahoo Finance (OSE, SSE, CSE, HEX) + valutakurser (SEK, DKK, EUR -> NOK).
3. Beregner historisk sesongmønster (månedlig gjennomsnittsavkastning, andel positive år, beste/svakeste måneder og 3-månedersperioder siste opptil 10 år) fra Yahoo Finance.
4. Beregner aktuell porteføljeverdi i NOK (både mobilverdi uten suspendert Cadeler A/S og totalverdi inkl. Cadeler-oppgjør), dagens endring, urealisert resultat, porteføljevekter og oppside til kursmål.
5. Henter siste børsmeldinger fra Oslo Børs NewsWeb API.
6. Henter siste finansnyheter om kursmål og anbefalinger fra RSS (Google News NO/SE og E24).
"""

import datetime
import json
import os
import re
import statistics
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "recommendations.json")

OSLO_TZ = datetime.timezone(datetime.timedelta(hours=1))

MONTH_NAMES_NO = [
    "", "Jan", "Feb", "Mar", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Des"
]

FX_SYMBOLS = {
    "NOK": None,
    "SEK": "SEKNOK=X",
    "DKK": "DKKNOK=X",
    "EUR": "EURNOK=X",
}

DEFAULT_FX = {
    "NOK": 1.0,
    "SEK": 0.9568,
    "DKK": 1.4370,
    "EUR": 10.7414,
}

DEFAULT_WATCHLIST = [
    "DNB.OL",
    "NOVO-B.CO",
    "SYNSAM.ST",
    "INVE-B.ST",
    "SALM.OL",
    "MOWI.OL",
    "AKRBP.OL",
    "SUBC.OL",
    "SCATC.OL",
    "KIT.OL",
    "VEND.OL",
    "MING.OL",
    "KOG.OL",
    "NOD.OL",
    "AUTO.OL",
    "HAUTO.OL",
    "GJF.OL",
    "PLSV.OL",
    "CAPT.OL",
    "KLDVK.OL",
]

# Eksplisitt solgte posisjoner (fail-safe når Supabase-secrets mangler, og belte+bukseseler etter sync).
# Oppdater når bruker bekrefter nye salg uten at sky-synk er tilgjengelig.
EXPLICITLY_SOLD_TICKERS = {
    "ENVIP.OL": "Solgt/fjernet ~2026-12-04 (Europe/Oslo).",
    "QEC.OL": "Solgt/fjernet ~2026-12-04 (Europe/Oslo).",
    "LSG.OL": "Solgt ~2026-12-10 (Europe/Oslo). Bruker bekreftet at Lerøy (LSG.OL) er solgt; fjernet fra aktiv portefølje.",
    "BAKKA.OL": "Solgt ~2026-12-10 (Europe/Oslo). Bruker bekreftet at Bakkafrost (BAKKA.OL) er solgt; ingen fisk/sjømat igjen i aktiv portefølje.",
}

SECTOR_BUCKETS = [
    ("Samlet Industri (inkl. Forsvar og Miljø/Kompositt)", ("industri", "forsvar", "miljø", "kompositt")),
    ("Teknologi (Halvledere og Medieteknologi)", ("teknologi", "halvleder", "medieteknologi")),
    ("Telekom", ("telekom",)),
    ("Sjømat", ("sjømat", "seafood", "fisk")),
    ("Energi, Offshore og Vindservice", ("energi", "offshore", "vind")),
    ("Helse og Medtech", ("helse", "medtech")),
    ("Konsum / Detaljhandel", ("konsum", "detalj")),
    ("Finans / Bank / Investeringsselskaper", ("finans", "bank", "invest")),
]

ADDITIONAL_CANDIDATES = [
    {
        "ticker": "MOWI.OL",
        "name": "Mowi ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Sjømat",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 225.60,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "Kjøp hos SEB (250 NOK) og inne i DNB Carnegies ukesportefølje.",
        "recommendations": [
            {"broker": "SEB", "rating": "KJØP", "target": 250.0, "upside_pct": 10.8, "date": "2026-11-18", "source": "Finansavisen (kjøpsanbefaling sammen med SalMar)"},
            {"broker": "Pareto Securities", "rating": "HOLD", "target": 230.0, "upside_pct": 2.0, "date": "2026-11-04", "source": "Pareto Research History"},
        ],
    },
    {
        "ticker": "KIT.OL",
        "name": "Kitron ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Teknologi",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 85.90,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "Tatt inn i DNB Carnegies ukesportefølje 09.11.2026 etter kursfall på Q3-tallene.",
        "recommendations": [
            {"broker": "DNB Carnegie", "rating": "HOLD", "target": 103.0, "upside_pct": 19.9, "date": "2026-11-09", "source": "Finansavisen / TDN Direkt (i DNB Carnegies ukesportefølje)"},
            {"broker": "Pareto Securities", "rating": "HOLD", "target": 90.44, "upside_pct": 5.3, "date": "2026-10-23", "source": "Pareto Research History"},
        ],
    },
    {
        "ticker": "DOFG.OL",
        "name": "DOF Group ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Energi og Offshore",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 122.10,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "Petrobras-forlengelser for tre PLSV-fartøy til 2032; Kjøp hos DNB Carnegie og Fearnley.",
        "recommendations": [
            {"broker": "DNB Carnegie", "rating": "KJØP", "target": 150.0, "upside_pct": 22.9, "date": "2026-11-09", "source": "DNB Nyheter"},
            {"broker": "Fearnley Securities", "rating": "KJØP", "target": 148.0, "upside_pct": 21.2, "date": "2026-08-10", "source": "Finansavisen"},
        ],
    },
    {
        "ticker": "KMAR.OL",
        "name": "Kongsberg Maritime ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Industri og Forsvar",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 58.84,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "Inne i Paretos månedsportefølje for november 2026.",
        "recommendations": [
            {"broker": "Pareto Securities", "rating": "KJØP", "target": 80.0, "upside_pct": 36.0, "date": "2026-11-02", "source": "Pareto Research History (i november-porteføljen)"},
        ],
    },
    {
        "ticker": "ODL.OL",
        "name": "Odfjell Drilling Ltd",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Energi og Offshore",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 109.40,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "Inne i Paretos månedsportefølje for november 2026.",
        "recommendations": [
            {"broker": "Pareto Securities", "rating": "KJØP", "target": 120.0, "upside_pct": 9.7, "date": "2026-11-03", "source": "Pareto Research History (i november-porteføljen)"},
        ],
    },
    {
        "ticker": "LINK.OL",
        "name": "LINK Mobility Group Holding ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Teknologi",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 25.10,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "Inne i Paretos november-portefølje (~11–13 % FCF-yield 2027–2028e).",
        "recommendations": [
            {"broker": "Pareto Securities", "rating": "KJØP", "target": 35.0, "upside_pct": 39.4, "date": "2026-11-04", "source": "Pareto Research History (i november-porteføljen)"},
        ],
    },
    {
        "ticker": "YAR.OL",
        "name": "Yara International ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Industri",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 402.00,
        "rule_status": "Overvåkes",
        "portfolio_action": "OVERBLIKK",
        "portfolio_rationale": "Uenighet blant meglerhusene: Kjøp hos Pareto (500 NOK), Hold hos SEB (420 NOK) og Selg hos DNB Carnegie (350 NOK).",
        "recommendations": [
            {"broker": "Pareto Securities", "rating": "KJØP", "target": 500.0, "upside_pct": 24.4, "date": "2026-10-23", "source": "Finansavisen / TDN Direkt"},
            {"broker": "SEB", "rating": "HOLD", "target": 420.0, "upside_pct": 4.5, "date": "2026-10-08", "source": "Finansavisen / TDN Direkt"},
            {"broker": "DNB Carnegie", "rating": "SELG", "target": 350.0, "upside_pct": -12.9, "date": "2026-10-23", "source": "Finansavisen / TDN Direkt"},
        ],
    },
    {
        "ticker": "ORK.OL",
        "name": "Orkla ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Konsum",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 101.90,
        "rule_status": "Overvåkes",
        "portfolio_action": "OVERBLIKK",
        "portfolio_rationale": "Hold hos både Pareto (107 NOK) og DNB Carnegie (95 NOK).",
        "recommendations": [
            {"broker": "Pareto Securities", "rating": "HOLD", "target": 107.0, "upside_pct": 5.0, "date": "2026-11-06", "source": "Pareto Research History"},
            {"broker": "DNB Carnegie", "rating": "HOLD", "target": 95.0, "upside_pct": -6.8, "date": "2026-11-06", "source": "DNB Nyheter"},
        ],
    },
    {
        "ticker": "VAR.OL",
        "name": "Vår Energi ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Energi og Offshore",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 49.50,
        "rule_status": "Overvåkes",
        "portfolio_action": "UNNGÅ",
        "portfolio_rationale": "Kjøp hos Nordea (62 NOK), men Selg hos ABG (45 NOK) og SEB (41 NOK).",
        "recommendations": [
            {"broker": "Nordea", "rating": "KJØP", "target": 62.0, "upside_pct": 25.3, "date": "2026-10-19", "source": "Placera / Finwire"},
            {"broker": "ABG Sundal Collier", "rating": "SELG", "target": 45.0, "upside_pct": -9.1, "date": "2026-11-20", "source": "Finansavisen"},
            {"broker": "SEB", "rating": "SELG", "target": 41.0, "upside_pct": -17.2, "date": "2026-11-10", "source": "Börskollen / Finwire"},
        ],
    },
    {
        "ticker": "GJF.OL",
        "name": "Gjensidige Forsikring ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Finans",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 260.00,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "ABG best ideas desember med kursmål 305 (KJØP); Pareto HOLD 280.",
        "recommendations": [
            {"broker": "ABG Sundal Collier", "rating": "KJØP", "target": 305.0, "upside_pct": 5.7, "date": "2026-12-01", "source": "Finansavisen (ABG best ideas desember)"},
            {"broker": "Pareto Securities", "rating": "HOLD", "target": 280.0, "upside_pct": -3.0, "date": "2026-10-26", "source": "Pareto Research History"},
        ],
    },
    {
        "ticker": "AUTO.OL",
        "name": "AutoStore Holdings Ltd.",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Teknologi",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 15.90,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "Bred kjøpsstøtte (DNB Carnegie 24; Pareto/Arctic/SB1/Nordea ~19; ABG/SEB ~20), Fearnley HOLD 13.",
        "recommendations": [
            {"broker": "DNB Carnegie", "rating": "KJØP", "target": 24.0, "upside_pct": 50.9, "date": "2026-11-09", "source": "Finansavisen / TDN Direkt (oppgradert fra Hold/17)"},
            {"broker": "ABG Sundal Collier", "rating": "KJØP", "target": 20.0, "upside_pct": 25.8, "date": "2026-11-06", "source": "Finansavisen / TDN Direkt"},
            {"broker": "SEB", "rating": "KJØP", "target": 20.0, "upside_pct": 25.8, "date": "2026-08-25", "source": "TargetWatch / Finansavisen"},
            {"broker": "Arctic Securities", "rating": "KJØP", "target": 19.0, "upside_pct": 19.5, "date": "2026-11-06", "source": "Finansavisen / TDN Direkt"},
            {"broker": "SB1 Markets", "rating": "KJØP", "target": 19.0, "upside_pct": 19.5, "date": "2026-08-14", "source": "TargetWatch / Investorprat"},
            {"broker": "Nordea", "rating": "KJØP", "target": 19.0, "upside_pct": 19.5, "date": "2026-11-06", "source": "Finansavisen / TDN Direkt"},
            {"broker": "Pareto Securities", "rating": "KJØP", "target": 18.0, "upside_pct": 13.2, "date": "2026-11-06", "source": "Pareto Research History"},
            {"broker": "Fearnley Securities", "rating": "HOLD", "target": 13.0, "upside_pct": -18.2, "date": "2026-11-06", "source": "Finansavisen / TDN Direkt (oppgradert fra Selg)"},
        ],
    },
    {
        "ticker": "HAUTO.OL",
        "name": "Höegh Autoliners ASA",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Shipping / Transport",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 162.70,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "ABG best ideas desember (194) og Pareto KJØP ~200 (03.12).",
        "recommendations": [
            {"broker": "Pareto Securities", "rating": "KJØP", "target": 200.0, "upside_pct": 22.9, "date": "2026-12-03", "source": "Pareto Research History"},
            {"broker": "ABG Sundal Collier", "rating": "KJØP", "target": 194.0, "upside_pct": 19.2, "date": "2026-12-01", "source": "Finansavisen (ABG best ideas desember)"},
        ],
    },
    {
        "ticker": "CAPT.OL",
        "name": "Capital Tankers Corp.",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Shipping / Transport",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 178.78,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "DNB Carnegie startet dekning 17.12.2026 med KJØP 310. Bred kjøpsstøtte blant tankmeglere.",
        "recommendations": [
            {"broker": "DNB Carnegie", "rating": "KJØP", "target": 310.0, "upside_pct": 73.4, "date": "2026-12-17", "source": "Finansavisen / TDN Direkt (starter dekning)"},
            {"broker": "Fearnley Securities", "rating": "KJØP", "target": 318.0, "upside_pct": 77.9, "date": "2026-12-01", "source": "Finansavisen / TDN Direkt"},
            {"broker": "Arctic Securities", "rating": "KJØP", "target": 291.0, "upside_pct": 62.8, "date": "2026-12-01", "source": "Finansavisen / TDN Direkt (hevet fra 247)"},
            {"broker": "SB1 Markets", "rating": "KJØP", "target": 280.0, "upside_pct": 56.6, "date": "2026-10-07", "source": "Investorprat"},
            {"broker": "ABG Sundal Collier", "rating": "KJØP", "target": 270.0, "upside_pct": 51.0, "date": "2026-12-01", "source": "Finansavisen / TDN Direkt (hevet fra 233)"},
            {"broker": "Pareto Securities", "rating": "KJØP", "target": 250.0, "upside_pct": 39.8, "date": "2026-12-01", "source": "Finansavisen (25,50 USD ≈ 250 NOK)"},
            {"broker": "Clarksons Securities", "rating": "KJØP", "target": 225.0, "upside_pct": 25.9, "date": "2026-12-01", "source": "Finansavisen / TDN Direkt (hevet fra 200)"},
        ],
    },
    {
        "ticker": "KLDVK.OL",
        "name": "Kaldvik AS",
        "exchange": "OSE",
        "currency": "NOK",
        "sector": "Sjømat",
        "in_portfolio": False,
        "shares": 0,
        "gav": 0,
        "price": 1.14,
        "rule_status": "Kandidat",
        "portfolio_action": "KANDIDAT",
        "portfolio_rationale": "ABG KJØP 0,60 EUR (30.10.2026, ned fra 0,80). Euronext Growth («Kalding»).",
        "recommendations": [
            {"broker": "ABG Sundal Collier", "rating": "KJØP", "target": 6.47, "upside_pct": 467.5, "date": "2026-10-30", "source": "Finansavisen / TDN Direkt (0,60 EUR ≈ 6,47 NOK; ned fra 0,80 EUR)"},
        ],
    },
]

EXTRA_OSLO_ISSUERS = [
    "MOWI", "DOFG", "KIT", "KMAR", "ODL", "LINK", "ORK", "YAR", "VAR", "GJF",
    "ELK", "B2I", "ENDUR", "AUTO", "HAUTO", "NHY", "TGS", "BOHUS", "PLSV",
    "CAPT", "KLDVK",
]

RSS_FEEDS = [
    {
        "name": "Google News – Kursmål & Meglerhus (NO)",
        "url": "https://news.google.com/rss/search?q="
        + urllib.parse.quote(
            '("kursmål" OR "anbefaling" OR "oppgraderer" OR "nedgraderer") '
            '("Pareto" OR "DNB Carnegie" OR "ABG" OR "Arctic" OR "SB1 Markets" OR "SEB" OR "Fearnley" OR "Nordea" OR "Danske Bank")'
        )
        + "&hl=no&gl=NO&ceid=NO:no",
    },
    {
        "name": "Google News – AutoStore & shipping (NO)",
        "url": "https://news.google.com/rss/search?q="
        + urllib.parse.quote(
            '(AutoStore OR "Höegh Autoliners" OR Hafnia OR "Subsea 7" OR Paratus) '
            '("kursmål" OR anbefaling OR oppgraderer) '
            '(Pareto OR Carnegie OR ABG OR Arctic OR Fearnley OR Nordea OR SEB)'
        )
        + "&hl=no&gl=NO&ceid=NO:no",
    },
    {
        "name": "Google News – Riktkurs & Analys (SE)",
        "url": "https://news.google.com/rss/search?q="
        + urllib.parse.quote(
            '("riktkurs" OR "köp" OR "behåll") ("DNB Carnegie" OR "SEB" OR "Nordea" OR "Pareto" OR "ABG") '
            '("Synsam" OR "Invisio" OR "Novo Nordisk" OR "Investor")'
        )
        + "&hl=sv&gl=SE&ceid=SE:sv",
    },
    {
        "name": "E24 Børs og Finans RSS",
        "url": "https://e24.no/rss2/?seksjon=boers-og-finans",
    },
]

BROKER_PATTERNS = {
    "Pareto Securities": r"\bpareto\b",
    "DNB Carnegie": r"\b(?:dnb\s*carnegie|dnb\s*markets|carnegie)\b",
    "ABG Sundal Collier": r"\babg\b",
    "Arctic Securities": r"\barctic\b",
    "SB1 Markets": r"\b(?:sb1|sparebank\s*1\s*markets)\b",
    "SEB": r"\bseb\b",
    "Fearnley Securities": r"\bfearnley\b",
    "Clarksons Securities": r"\bclarksons\b",
    "Nordea": r"\bnordea\b",
    "Danske Bank": r"\bdanske\s*bank\b",
}

RATING_PATTERNS = [
    ("KJØP", r"\b(?:kjøp|kjøpsanbefaling|oppgraderer\s+til\s+kjøp|köp|buy)\b"),
    ("SELG", r"\b(?:selg|salgsanbefaling|nedgraderer\s+til\s+selg|sälj|sell)\b"),
    ("HOLD", r"\b(?:hold|nøytral|behåll|avvakt|nedgraderer\s+til\s+hold)\b"),
]

TARGET_REGEX = re.compile(
    r"(?:kursmål(?:et)?|riktkurs(?:en)?)\s*(?:på|til|:)?\s*(\d{1,4}(?:[.,]\d{1,2})?)",
    re.IGNORECASE,
)

# Korte/tvetydige ticker-baser som IKKE skal matches som hele ord i nyhetstitler
# (f.eks. «auto» i AutoStore, «kit» i «kjøpsanbefaling»).
AMBIGUOUS_TICKER_BASES = {
    "auto", "kit", "nod", "ork", "var", "tel", "hex", "sal", "nov", "sub", "end", "link",
}

# Alias → ticker for RSS/nyhetsgjenkjenning (lengste treff vinner).
STOCK_ALIASES = {
    "autostore holdings": "AUTO.OL",
    "autostore": "AUTO.OL",
    "auto store": "AUTO.OL",
    "capital tankers": "CAPT.OL",
    "kaldvik": "KLDVK.OL",
    "kalding": "KLDVK.OL",
    "höegh autoliners": "HAUTO.OL",
    "hoegh autoliners": "HAUTO.OL",
    "høegh autoliners": "HAUTO.OL",
    "vår energi": "VAR.OL",
    "var energi": "VAR.OL",
    "paratus energy": "PLSV.OL",
    "paratus": "PLSV.OL",
    "norsk hydro": "NHY.OL",
    "sparebank 1 smn": "MING.OL",
    "gjensidige forsikring": "GJF.OL",
    "gjensidige": "GJF.OL",
    "storebrand": "STB.OL",
    "investor ab": "INVE-B.ST",
    "kongsberg gruppen": "KOG.OL",
    "kongsberg maritime": "KMAR.OL",
    "nordic semiconductor": "NOD.OL",
    "subsea 7": "SUBC.OL",
    "subsea7": "SUBC.OL",
    "dnb bank": "DNB.OL",
    "aker bp": "AKRBP.OL",
    "b2 impact": "B2I.OL",
    "hexagon composites": "HEX.OL",
    "envipco": "ENVIP.OL",
    "novo nordisk": "NOVO-B.CO",
    "odfjell drilling": "ODL.OL",
    "link mobility": "LINK.OL",
    "dof group": "DOFG.OL",
    "salmar": "SALM.OL",
    "mowi": "MOWI.OL",
    "hafnia": "HAFNI.OL",
    "scatec": "SCATC.OL",
    "telenor": "TEL.OL",
    "equinor": "EQNR.OL",
    "yara": "YAR.OL",
    "orkla": "ORK.OL",
    "vend marketplaces": "VEND.OL",
    "kitron": "KIT.OL",
    "elkem": "ELK.OL",
    "bakkafrost": "BAKKA.OL",
    "lerøy": "LSG.OL",
    "leroy": "LSG.OL",
}

PARETO_HISTORY_URL = "https://paretosec.com/compliancedownloads/ParetoSecuritiesResearchHistory.pdf"

PARETO_NAME_TO_TICKER = {
    "autostore": "AUTO.OL",
    "capital tankers": "CAPT.OL",
    "kaldvik": "KLDVK.OL",
    "dnb": "DNB.OL",
    "storebrand": "STB.OL",
    "gjensidige forsikring": "GJF.OL",
    "sparebank 1 smn": "MING.OL",
    "salmar": "SALM.OL",
    "mowi": "MOWI.OL",
    "subsea 7": "SUBC.OL",
    "hafnia ltd.": "HAFNI.OL",
    "hafnia ltd": "HAFNI.OL",
    "equinor": "EQNR.OL",
    "kongsberg gruppen": "KOG.OL",
    "kongsberg maritime": "KMAR.OL",
    "nordic semiconductor": "NOD.OL",
    "telenor": "TEL.OL",
    "aker bp": "AKRBP.OL",
    "kitron": "KIT.OL",
    "orkla": "ORK.OL",
    "yara": "YAR.OL",
    "scatec": "SCATC.OL",
    "odfjell drilling": "ODL.OL",
    "link mobility group": "LINK.OL",
    "hexagon composites": "HEX.OL",
    "envipco holding": "ENVIP.OL",
    "vend": "VEND.OL",
    "höegh autoliners": "HAUTO.OL",
    "norsk hydro": "NHY.OL",
    "paratus energy services": "PLSV.OL",
    "vår energi": "VAR.OL",
}

BORSMELDING_NOISE_PATTERNS = re.compile(
    r"(?:renteregulering|fixation of interest rate|offentliggjøring av rente|new interest rate|"
    r"mottatt søknad om notering av obligasjonslån|received application for listing of bonds|"
    r"result of issuing auction ngb|treasury bills|statskasseveksler)",
    re.IGNORECASE,
)


def _recalc_upside(stock: dict, rec: dict):
    price = float(stock.get("price") or 0)
    target = rec.get("target")
    if price > 0 and target is not None:
        try:
            rec["upside_pct"] = round(((float(target) / price) - 1) * 100, 1)
        except (TypeError, ValueError, ZeroDivisionError):
            pass


def upsert_recommendation(stock: dict, broker: str, rating, target, date: str, source: str) -> bool:
    """Oppdater/sett inn én megler-anbefaling på et aksjekort. Returnerer True ved endring."""
    if not stock or not broker:
        return False
    if rating is None and target is None:
        return False

    recs = stock.setdefault("recommendations", [])
    existing = next((r for r in recs if (r.get("broker") or "") == broker), None)
    date = date or datetime.date.today().isoformat()

    if existing:
        old_date = existing.get("date") or ""
        if date < old_date:
            return False
        changed = False
        if date > old_date:
            existing["date"] = date
            changed = True
        if rating and existing.get("rating") != rating:
            existing["rating"] = rating
            changed = True
        if target is not None:
            try:
                t = float(target)
            except (TypeError, ValueError):
                t = None
            if t is not None and existing.get("target") != t:
                existing["target"] = t
                changed = True
        if source and existing.get("source") != source:
            existing["source"] = source
            changed = True
        if changed:
            _recalc_upside(stock, existing)
        return changed

    entry = {
        "broker": broker,
        "rating": rating or "HOLD",
        "target": float(target) if target is not None else None,
        "date": date,
        "source": source or "RSS",
    }
    _recalc_upside(stock, entry)
    recs.append(entry)
    recs.sort(key=lambda r: r.get("date") or "", reverse=True)
    return True


def ensure_candidates_and_watchlist(data: dict):
    stocks = data.setdefault("stocks", [])
    by_ticker = {(s.get("ticker") or "").upper(): s for s in stocks}

    for cand in ADDITIONAL_CANDIDATES:
        t = cand["ticker"].upper()
        if t not in by_ticker:
            stocks.append(dict(cand))
            by_ticker[t] = stocks[-1]
        else:
            # Synk seed-anbefalinger inn på eksisterende kort (mangler/eldre broker-linjer).
            existing = by_ticker[t]
            for field in ("name", "sector", "portfolio_rationale", "rule_status", "portfolio_action"):
                if cand.get(field) and (
                    not existing.get(field)
                    or existing.get(field) in ("Følg med på", "FØLG MED PÅ", "Overvåkes", t)
                ):
                    existing[field] = cand[field]
            for rec in cand.get("recommendations") or []:
                upsert_recommendation(
                    existing,
                    rec.get("broker"),
                    rec.get("rating"),
                    rec.get("target"),
                    rec.get("date"),
                    rec.get("source") or "ADDITIONAL_CANDIDATES seed",
                )

    if "watchlist" not in data or not isinstance(data["watchlist"], list) or len(data["watchlist"]) == 0:
        data["watchlist"] = list(DEFAULT_WATCHLIST)
    else:
        # Sørg for at standardfølger (AUTO m.fl.) ikke forsvinner fra watchlist over tid.
        for wt in DEFAULT_WATCHLIST:
            if wt not in data["watchlist"]:
                data["watchlist"].append(wt)

    existing_tickers = set(by_ticker.keys())
    for wt in data["watchlist"]:
        wt_up = (wt or "").strip().upper()
        if wt_up and wt_up not in existing_tickers:
            stocks.append({
                "ticker": wt_up,
                "name": wt_up,
                "exchange": "OSE" if wt_up.endswith(".OL") else "NORDIC",
                "currency": "NOK" if wt_up.endswith(".OL") else "SEK",
                "sector": "Overvåkes",
                "in_portfolio": False,
                "shares": 0,
                "gav": 0,
                "price": 0.0,
                "value_nok": 0.0,
                "weight_pct": 0.0,
                "rule_status": "Følg med på",
                "portfolio_action": "FØLG MED PÅ",
                "portfolio_rationale": "Lagt til i «Følg med på»-listen.",
                "recommendations": [],
            })
            existing_tickers.add(wt_up)


def upsert_stock_from_cloud(data: dict, position: dict):
    stocks = data.setdefault("stocks", [])
    ticker = (position.get("ticker") or "").strip().upper()
    if not ticker:
        return

    existing = None
    for s in stocks:
        if (s.get("ticker") or "").upper() == ticker:
            existing = s
            break

    if existing is None:
        existing = {
            "ticker": ticker,
            "name": position.get("name") or ticker,
            "exchange": position.get("exchange") or ("OSE" if ticker.endswith(".OL") else "NORDIC"),
            "currency": position.get("currency") or ("NOK" if ticker.endswith(".OL") else "SEK"),
            "sector": position.get("sector") or "Annet",
            "recommendations": [],
        }
        stocks.append(existing)

    existing["name"] = position.get("name") or existing.get("name") or ticker
    existing["exchange"] = position.get("exchange") or existing.get("exchange") or "OSE"
    existing["currency"] = position.get("currency") or existing.get("currency") or "NOK"
    existing["sector"] = position.get("sector") or existing.get("sector") or "Annet"
    existing["in_portfolio"] = bool(position.get("in_portfolio"))
    existing["shares"] = float(position.get("shares") or 0.0)
    existing["gav"] = float(position.get("gav") or 0.0)

    # Bruk skyens pris som fallback inntil Yahoo oppdaterer.
    cloud_price = float(position.get("price") or 0.0)
    cloud_prev = float(position.get("prev_close") or cloud_price or 0.0)
    if cloud_price > 0:
        existing["price"] = cloud_price
        existing["prev_close"] = cloud_prev
    existing["day_change_pct"] = float(position.get("day_change_pct") or existing.get("day_change_pct") or 0.0)

    if position.get("seasonality"):
        existing["seasonality"] = position.get("seasonality")
    if position.get("portfolio_action"):
        existing["portfolio_action"] = position.get("portfolio_action")
    if position.get("portfolio_rationale"):
        existing["portfolio_rationale"] = position.get("portfolio_rationale")


def sync_portfolio_from_supabase(data: dict, now_oslo: datetime.datetime):
    """
    Synker portefølje-tilstand fra Supabase (source of truth) inn i recommendations.json.
    Krever service role key pga RLS.
    """
    supabase_url = (os.getenv("SUPABASE_URL") or "").rstrip("/")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or ""
    sync_user = os.getenv("SUPABASE_PORTFOLIO_USER_ID") or ""
    sync_site = os.getenv("SUPABASE_PORTFOLIO_SITE") or "aksjer"

    meta = data.setdefault("metadata", {})
    required_env = os.getenv("SUPABASE_SYNC_REQUIRED")
    if required_env is None:
        required = os.getenv("GITHUB_ACTIONS", "").lower() == "true"
    else:
        required = required_env.strip().lower() in {"1", "true", "yes", "on"}

    if not (supabase_url and service_key and sync_user):
        msg = "Supabase-sync hoppet over (mangler SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY/SUPABASE_PORTFOLIO_USER_ID)."
        print(f"[WARN] {msg}")
        meta["supabase_sync"] = {
            "status": "skipped_missing_env",
            "required": required,
            "site": sync_site,
            "synced_at": now_oslo.isoformat(timespec="seconds"),
            "message": msg,
        }
        return False, required

    query = (
        f"{supabase_url}/rest/v1/user_portfolios"
        f"?select=user_id,site,cash,watchlist,positions,updated_at"
        f"&user_id=eq.{urllib.parse.quote(sync_user)}"
        f"&site=eq.{urllib.parse.quote(sync_site)}"
        f"&limit=1"
    )
    req = urllib.request.Request(
        query,
        headers={
            "apikey": service_key,
            "Authorization": f"Bearer {service_key}",
            "Accept": "application/json",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            payload = json.loads(resp.read())
    except Exception as e:
        msg = f"Supabase-sync feilet: {e}"
        print(f"[WARN] {msg}")
        meta["supabase_sync"] = {
            "status": "error",
            "required": required,
            "site": sync_site,
            "synced_at": now_oslo.isoformat(timespec="seconds"),
            "message": msg,
        }
        return False, required

    if not isinstance(payload, list) or len(payload) == 0:
        msg = "Fant ingen Supabase-rad for valgt user/site."
        print(f"[WARN] {msg}")
        meta["supabase_sync"] = {
            "status": "no_row",
            "required": required,
            "site": sync_site,
            "synced_at": now_oslo.isoformat(timespec="seconds"),
            "message": msg,
        }
        return False, required

    row = payload[0]
    positions = row.get("positions") if isinstance(row.get("positions"), list) else []
    watchlist = row.get("watchlist") if isinstance(row.get("watchlist"), list) else []
    cash = float(row.get("cash") or 0.0)

    cloud_tickers = set()
    for p in positions:
        t = (p.get("ticker") or "").strip().upper()
        if not t:
            continue
        cloud_tickers.add(t)
        upsert_stock_from_cloud(data, p)

    # Supabase er source-of-truth: alt som ikke finnes i cloud settes ut av aktiv portefølje.
    for s in data.get("stocks", []):
        t = (s.get("ticker") or "").strip().upper()
        if not t:
            continue
        if t not in cloud_tickers:
            s["in_portfolio"] = False
            s["shares"] = 0
            s["value_nok"] = 0.0
            s["weight_pct"] = 0.0
            s["day_change_nok"] = 0.0

    data["watchlist"] = [str(w).strip().upper() for w in watchlist if str(w).strip()]
    meta["cash_nok"] = cash
    meta["supabase_sync"] = {
        "status": "ok",
        "required": required,
        "site": sync_site,
        "user_id": sync_user,
        "row_updated_at": row.get("updated_at"),
        "synced_at": now_oslo.isoformat(timespec="seconds"),
        "positions_count": len(positions),
        "watchlist_count": len(data["watchlist"]),
    }
    print(
        f"[OK] Synket portefølje fra Supabase ({sync_site}): "
        f"{len(positions)} posisjoner, {len(data['watchlist'])} watchlist, cash {cash:.2f} NOK."
    )
    return True, required


def apply_explicit_sold_positions(data: dict, now_oslo: datetime.datetime):
    """
    Fail-safe: marker eksplisitt solgte tickere utenfor porteføljen.
    Brukes når Supabase ikke er tilgjengelig, og alltid etter sync som ekstra sikkerhet.
    """
    meta = data.setdefault("metadata", {})
    sold_today = []
    realized_delta = 0.0

    for s in data.get("stocks", []):
        ticker = (s.get("ticker") or "").strip().upper()
        if ticker not in EXPLICITLY_SOLD_TICKERS:
            continue

        was_active = bool(s.get("in_portfolio")) and float(s.get("shares") or 0) > 0
        if was_active:
            # Bokfør sist kjente markeds-PnL som realisert når posisjonen lukkes her.
            realized_delta += float(s.get("unrealized_nok") or 0.0)
            sold_today.append(ticker)

        note = EXPLICITLY_SOLD_TICKERS[ticker]
        s["in_portfolio"] = False
        s["shares"] = 0
        s["value_nok"] = 0.0
        s["weight_pct"] = 0.0
        s["day_change_nok"] = 0.0
        s["rule_status"] = "Solgt / fjernet"
        s["portfolio_action"] = "SOLGT"
        if was_active or not (s.get("portfolio_rationale") or "").strip():
            s["portfolio_rationale"] = note

    if realized_delta:
        meta["realized_pnl_nok"] = round(float(meta.get("realized_pnl_nok") or 0.0) + realized_delta, 2)

    # Fjern aktive rebalanseringssteg for solgte tickere.
    plan = data.get("rebalancing_plan") or []
    if plan:
        data["rebalancing_plan"] = [
            step
            for step in plan
            if (step.get("ticker") or "").strip().upper() not in EXPLICITLY_SOLD_TICKERS
        ]

    meta["explicit_sold_failsafe"] = {
        "applied_at": now_oslo.isoformat(timespec="seconds"),
        "tickers": sorted(EXPLICITLY_SOLD_TICKERS.keys()),
        "newly_marked_sold": sold_today,
        "realized_pnl_delta_nok": round(realized_delta, 2),
    }
    if sold_today:
        print(f"[OK] Fail-safe SOLGT markert for: {', '.join(sold_today)}")
    else:
        print("[OK] Fail-safe SOLGT-liste sjekket (ingen aktive treff).")
    return True


def _sector_bucket_name(raw_sector: str) -> str:
    text = (raw_sector or "").strip().lower()
    if not text:
        return "Annet"
    for name, needles in SECTOR_BUCKETS:
        if any(n in text for n in needles):
            return name
    return raw_sector.strip() or "Annet"


def recalculate_sectors(data: dict):
    """Rekalkuler sektorvekter fra aktive holdings (etter sync/sold-fail-safe og kursoppdatering)."""
    stocks = data.get("stocks", [])
    active = [s for s in stocks if s.get("in_portfolio") and float(s.get("shares") or 0) > 0]
    total = sum(float(s.get("value_nok") or 0.0) for s in active)

    totals = {}
    for s in active:
        bucket = _sector_bucket_name(s.get("sector") or "")
        totals[bucket] = totals.get(bucket, 0.0) + float(s.get("value_nok") or 0.0)

    # Behold post_rebalance_pct fra eksisterende sektorrader der navn matcher; ellers = nåværende vekt.
    prev_post = {
        (row.get("name") or ""): float(row.get("post_rebalance_pct") or 0.0)
        for row in (data.get("sectors") or [])
        if row.get("name")
    }

    ordered_names = [name for name, _ in SECTOR_BUCKETS]
    for extra in totals:
        if extra not in ordered_names:
            ordered_names.append(extra)

    sectors = []
    for name in ordered_names:
        value = round(float(totals.get(name, 0.0)), 2)
        weight = round((value / total) * 100.0, 2) if total > 0 else 0.0
        post = prev_post.get(name, weight)
        if value <= 0 and weight <= 0:
            status = "Ingen eksponering (0 %)" if name == "Sjømat" else "Undervektet (0 %)"
        elif weight > 30.0:
            status = "BRUDD (> 30 %)"
        else:
            status = "Innenfor (< 30 %)"
        # Ta med 0 %-sektorer som UI allerede forventer (Sjømat/Finans), hopp over øvrige tomme.
        if value <= 0 and name not in prev_post and name not in ("Sjømat", "Finans / Bank / Investeringsselskaper"):
            continue
        sectors.append(
            {
                "name": name,
                "value_nok": value,
                "weight_pct": weight,
                "post_rebalance_pct": round(post, 2),
                "status": status,
            }
        )

    # Sorter aktive sektorer etter vekt, behold 0 %-rader nederst i fast rekkefølge.
    active_rows = [r for r in sectors if r["value_nok"] > 0]
    zero_rows = [r for r in sectors if r["value_nok"] <= 0]
    active_rows.sort(key=lambda r: r["weight_pct"], reverse=True)
    data["sectors"] = active_rows + zero_rows
    sjomat = next((r for r in data["sectors"] if r["name"] == "Sjømat"), None)
    if sjomat:
        print(f"[OK] Sektor Sjømat: {sjomat['weight_pct']:.2f} % ({sjomat['value_nok']:.2f} NOK)")
    return data["sectors"]


def fetch_yahoo_quote(symbol: str, timeout: int = 8):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?interval=1d&range=5d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read())
    results = payload.get("chart", {}).get("result") or []
    if not results:
        return None
    meta = results[0].get("meta", {})
    price = meta.get("regularMarketPrice")
    closes = [
        c
        for c in (results[0].get("indicators", {}).get("quote", [{}])[0].get("close") or [])
        if c is not None
    ]
    prev_close = closes[-2] if len(closes) >= 2 else (meta.get("chartPreviousClose") or meta.get("previousClose"))
    if price is None:
        return None
    day_change_pct = 0.0
    if prev_close and prev_close > 0:
        day_change_pct = round(((price / prev_close) - 1.0) * 100.0, 2)
    return {
        "price": round(float(price), 4 if price < 5 else 2),
        "prev_close": round(float(prev_close), 4 if prev_close and prev_close < 5 else 2) if prev_close else None,
        "day_change_pct": day_change_pct,
        "short_name": meta.get("longName") or meta.get("shortName"),
        "currency": meta.get("currency"),
    }


def fetch_yahoo_seasonality(symbol: str, timeout: int = 8):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?interval=1mo&range=10y"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read())
    results = payload.get("chart", {}).get("result") or []
    if not results:
        return None
    res = results[0]
    timestamps = res.get("timestamp") or []
    closes = (res.get("indicators", {}).get("quote", [{}])[0].get("close")) or []
    if len(timestamps) < 4 or len(closes) < 4:
        return None

    points = []
    for ts, cl in zip(timestamps, closes):
        if cl is not None and cl > 0:
            dt = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc)
            points.append((dt.year, dt.month, float(cl)))

    if len(points) < 4:
        return None

    by_month = {m: [] for m in range(1, 13)}
    years_seen = set()
    for i in range(1, len(points)):
        y_prev, m_prev, c_prev = points[i - 1]
        y_cur, m_cur, c_cur = points[i]
        # Kun påfølgende måneder
        diff_months = (y_cur - y_prev) * 12 + (m_cur - m_prev)
        if diff_months != 1 or c_prev <= 0:
            continue
        ret_pct = ((c_cur / c_prev) - 1.0) * 100.0
        # Filtrer ut ekstreme databrudd/spleis-feil
        if -75.0 <= ret_pct <= 150.0:
            by_month[m_cur].append(ret_pct)
            years_seen.add(y_cur)

    months_stats = []
    for m in range(1, 13):
        vals = by_month[m]
        if vals:
            avg_val = round(sum(vals) / len(vals), 2)
            med_val = round(statistics.median(vals), 2)
            win_rate = round((sum(1 for v in vals if v > 0) / len(vals)) * 100.0, 0)
            months_stats.append({
                "month": m,
                "name": MONTH_NAMES_NO[m],
                "avg_pct": avg_val,
                "median_pct": med_val,
                "win_rate_pct": int(win_rate),
                "count": len(vals),
            })
        else:
            months_stats.append({
                "month": m,
                "name": MONTH_NAMES_NO[m],
                "avg_pct": 0.0,
                "median_pct": 0.0,
                "win_rate_pct": 0,
                "count": 0,
            })

    valid_months = [ms for ms in months_stats if ms["count"] >= 2]
    if not valid_months:
        valid_months = [ms for ms in months_stats if ms["count"] >= 1]
    if not valid_months:
        return None

    sorted_by_avg = sorted(valid_months, key=lambda x: x["avg_pct"], reverse=True)
    best_months = sorted_by_avg[:2]
    weakest_months = list(reversed(sorted_by_avg[-2:]))

    # Beregn beste og svakeste rullerende 3-månedersperiode
    month_map = {ms["month"]: ms["avg_pct"] for ms in months_stats}
    windows_3m = []
    for start_m in range(1, 13):
        m1 = start_m
        m2 = ((start_m) % 12) + 1
        m3 = ((start_m + 1) % 12) + 1
        sum_3m = round(month_map.get(m1, 0.0) + month_map.get(m2, 0.0) + month_map.get(m3, 0.0), 1)
        label = f"{MONTH_NAMES_NO[m1]}–{MONTH_NAMES_NO[m3]}"
        windows_3m.append((label, sum_3m))

    windows_3m.sort(key=lambda x: x[1], reverse=True)
    best_3m = windows_3m[0]
    weak_3m = windows_3m[-1]

    n_years = len(years_seen)
    b1, b2 = best_months[0], best_months[1] if len(best_months) > 1 else best_months[0]
    w1, w2 = weakest_months[0], weakest_months[1] if len(weakest_months) > 1 else weakest_months[0]

    summary_no = (
        f"Basert på {n_years} år med kursdata har {b1['name']} ({b1['avg_pct']:+.1f} %, positiv i {b1['win_rate_pct']} % av årene) "
        f"og {b2['name']} ({b2['avg_pct']:+.1f} %) vært de historisk sterkeste månedene, "
        f"mens {w1['name']} ({w1['avg_pct']:+.1f} %) og {w2['name']} ({w2['avg_pct']:+.1f} %) har vært svakest. "
        f"Beste 3-månedersperiode historisk er {best_3m[0]} ({best_3m[1]:+.1f} % samlet snitt). "
        f"(Historisk sesongmønster er kun statistikk og ingen garanti for fremtidig kursutvikling.)"
    )

    return {
        "years_analyzed": n_years,
        "best_months": [
            {"name": bm["name"], "avg_pct": bm["avg_pct"], "win_rate_pct": bm["win_rate_pct"], "count": bm["count"]}
            for bm in best_months
        ],
        "weakest_months": [
            {"name": wm["name"], "avg_pct": wm["avg_pct"], "win_rate_pct": wm["win_rate_pct"], "count": wm["count"]}
            for wm in weakest_months
        ],
        "best_3m_window": f"{best_3m[0]} ({best_3m[1]:+.1f} %)",
        "weakest_3m_window": f"{weak_3m[0]} ({weak_3m[1]:+.1f} %)",
        "months": months_stats,
        "summary_no": summary_no,
    }


def update_prices_and_portfolio(data: dict, now_oslo: datetime.datetime):
    fx_rates = dict(DEFAULT_FX)
    for cur, sym in FX_SYMBOLS.items():
        if not sym:
            continue
        try:
            q = fetch_yahoo_quote(sym)
            if q and q.get("price"):
                fx_rates[cur] = round(float(q["price"]), 4)
        except Exception as e:
            print(f"[WARN] Kunne ikke hente valutakurs {sym}: {e}")

    data.setdefault("metadata", {})["fx_rates"] = fx_rates

    stocks = data.get("stocks", [])
    updated_count = 0
    seasonality_count = 0

    for s in stocks:
        ticker = s.get("ticker", "")
        if not ticker or ticker == "PLCS":
            continue

        # Oppdater sesongmønster (10 års månedlige data)
        try:
            seas = fetch_yahoo_seasonality(ticker)
            if seas:
                s["seasonality"] = seas
                seasonality_count += 1
        except Exception as e:
            print(f"[WARN] Kunne ikke beregne sesongdata for {ticker}: {e}")

        # Cadeler A/S (440 aksjer) er under tvangsinnløsning (Squeeze-out) til fast kontantkurs 58,42 NOK (frist 07.12.2026)
        if ticker == "CDLR.OL" and s.get("squeeze_out_price"):
            s["price"] = float(s["squeeze_out_price"])
            s["prev_close"] = float(s["squeeze_out_price"])
            s["day_change_pct"] = 0.0
            s["price_updated_at"] = "Fast innløsningskurs (58,42 NOK)"
        else:
            try:
                q = fetch_yahoo_quote(ticker)
                if q and q.get("price"):
                    s["price"] = q["price"]
                    s["prev_close"] = q["prev_close"]
                    s["day_change_pct"] = q["day_change_pct"]
                    s["price_updated_at"] = now_oslo.strftime("%Y-%m-%d %H:%M CET")
                    if s.get("name") == ticker and q.get("short_name"):
                        s["name"] = q["short_name"]
                    updated_count += 1
            except Exception as e:
                print(f"[WARN] Kunne ikke hente kurs for {ticker}: {e}")

        price = float(s.get("price") or 0.0)
        for rec in s.get("recommendations", []):
            target = float(rec.get("target") or 0.0)
            if price > 0 and target > 0:
                rec["upside_pct"] = round(((target / price) - 1.0) * 100.0, 1)

    total_portfolio_nok = 0.0
    total_prev_nok = 0.0
    for s in stocks:
        shares = float(s.get("shares") or 0.0)
        price = float(s.get("price") or 0.0)
        prev_close = float(s.get("prev_close") or price)
        cur = s.get("currency", "NOK")
        fx = float(fx_rates.get(cur, 1.0))

        if s.get("in_portfolio") and shares > 0:
            val_nok = round(shares * price * fx, 2)
            prev_nok = round(shares * prev_close * fx, 2)
            s["value_nok"] = val_nok
            s["day_change_nok"] = round(val_nok - prev_nok, 2)
            gav = float(s.get("gav") or 0.0)
            cost_nok = round(shares * gav * fx, 2) if gav > 0 else val_nok
            s["cost_nok"] = cost_nok
            s["unrealized_nok"] = round(val_nok - cost_nok, 2)
            s["unrealized_pct"] = round(((val_nok / cost_nok) - 1.0) * 100.0, 2) if cost_nok > 0 else 0.0
            total_portfolio_nok += val_nok
            total_prev_nok += prev_nok
        else:
            s["value_nok"] = 0.0
            s["day_change_nok"] = 0.0
            s["weight_pct"] = 0.0

    cdlr_val = sum(float(s.get("value_nok") or 0.0) for s in stocks if s.get("ticker") == "CDLR.OL" and s.get("in_portfolio"))
    mobile_portfolio_nok = round(total_portfolio_nok - cdlr_val, 2)
    total_portfolio_nok = round(total_portfolio_nok, 2)
    total_prev_nok = round(total_prev_nok, 2)

    for s in stocks:
        if s.get("in_portfolio") and total_portfolio_nok > 0:
            w = round((float(s.get("value_nok") or 0.0) / total_portfolio_nok) * 100.0, 2)
            s["weight_pct"] = w
            if w > 15.0:
                s["rule_status"] = f"BRUDD (> 15 %: {w:.2f} %)"
            elif w >= 12.0:
                s["rule_status"] = "Nær taket (12–15 %)"
            elif "kvalitetskrav" not in (s.get("rule_status") or "").lower() and "tvangsinnløsning" not in (s.get("rule_status") or "").lower():
                s["rule_status"] = "Innenfor (< 15 %)"

    meta = data.setdefault("metadata", {})
    cash_nok = float(meta.get("cash_nok") or 33.15)
    # Når Supabase er source-of-truth må kostpris følge aktive beholdninger.
    cost_basis_nok = round(
        sum(float(s.get("cost_nok") or 0.0) for s in stocks if s.get("in_portfolio") and float(s.get("shares") or 0) > 0),
        2,
    )
    meta["cost_basis_nok"] = cost_basis_nok
    day_change_nok = round(total_portfolio_nok - total_prev_nok, 2)
    day_change_pct = round(((total_portfolio_nok / total_prev_nok) - 1.0) * 100.0, 2) if total_prev_nok > 0 else 0.0

    meta["updated_at"] = now_oslo.isoformat(timespec="seconds")
    meta["portfolio_value_nok"] = total_portfolio_nok
    meta["mobile_visible_value_nok"] = mobile_portfolio_nok
    meta["cadeler_squeeze_out_nok"] = round(cdlr_val, 2)
    meta["total_value_nok"] = round(total_portfolio_nok + cash_nok, 2)
    meta["day_change_nok"] = day_change_nok
    meta["day_change_pct"] = day_change_pct
    meta["unrealized_pnl_nok"] = round(total_portfolio_nok - cost_basis_nok, 2)
    meta["unrealized_pnl_pct"] = round(((total_portfolio_nok - cost_basis_nok) / cost_basis_nok) * 100.0, 2)

    today_str = now_oslo.strftime("%Y-%m-%d")
    daily_values = data.get("daily_values", [])
    if not daily_values:
        daily_values = [
            {
                "date": "2026-11-24",
                "portfolio_value_nok": 344223.40,
                "total_value_nok": 344256.55,
                "day_change_nok": -978.84,
                "day_change_pct": -0.28,
                "unrealized_pnl_nok": -34604.77,
            }
        ]
    today_entry = {
        "date": today_str,
        "updated_at": now_oslo.strftime("%H:%M CET"),
        "portfolio_value_nok": total_portfolio_nok,
        "mobile_visible_value_nok": mobile_portfolio_nok,
        "total_value_nok": meta["total_value_nok"],
        "day_change_nok": day_change_nok,
        "day_change_pct": day_change_pct,
        "unrealized_pnl_nok": meta["unrealized_pnl_nok"],
    }
    by_date = {d["date"]: d for d in daily_values if d.get("date")}
    by_date[today_str] = today_entry
    data["daily_values"] = sorted(by_date.values(), key=lambda x: x["date"], reverse=True)[:60]

    recalculate_sectors(data)

    print(
        f"[OK] Oppdaterte kurser for {updated_count} aksjer og sesongmønster for {seasonality_count} aksjer. "
        f"Mobilverdi: {mobile_portfolio_nok:,.2f} NOK | Inkl. Cadeler: {total_portfolio_nok:,.2f} NOK"
    )


def format_newsweb_time(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00")).astimezone(OSLO_TZ)
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return iso_str[:16].replace("T", " ")


def resolve_newsweb_api_base(timeout: int = 8) -> str:
    """Hent aktiv NewsWeb API-base fra urls.json (fallback til api3)."""
    try:
        req = urllib.request.Request(
            "https://newsweb.oslobors.no/urls.json",
            headers={
                "Accept": "application/json",
                "User-Agent": "Mozilla/5.0 (compatible; NordiskPortefoljeBot/1.0; +https://github.com/rolldan/aksjer)",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            urls_info = json.loads(resp.read())
        return urls_info.get("api_large") or "https://api3.oslo.oslobors.no"
    except Exception as e:
        print(f"[WARN] Kunne ikke hente NewsWeb urls.json: {e}")
        return "https://api3.oslo.oslobors.no"


def build_newsweb_list_query(
    *,
    from_date: str = "",
    to_date: str = "",
    issuer: str = "",
    category: str = "",
    market: str = "",
    message_title: str = "",
) -> str:
    """Bygg samme query-streng som NewsWeb-UI (fra/til-dato er påkrevd for full liste)."""
    params = [
        ("category", category),
        ("issuer", str(issuer) if issuer is not None else ""),
        ("fromDate", from_date),
        ("toDate", to_date),
        ("market", market),
        ("messageTitle", message_title),
    ]
    return "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)


def fetch_newsweb_messages(api_base: str, query_suffix: str = "", timeout: int = 20):
    url = f"{api_base.rstrip('/')}/v1/newsreader/list{query_suffix}"
    req = urllib.request.Request(
        url,
        data=b"{}",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; NordiskPortefoljeBot/1.0; +https://github.com/rolldan/aksjer)",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read())
    data = payload.get("data") or {}
    return data.get("messages") or [], bool(data.get("overflow"))


def fetch_newsweb_issuer_map(api_base: str, timeout: int = 20) -> dict:
    """Kartlegg ticker/issuerSign -> numerisk issuerId (som NewsWeb-UI bruker)."""
    url = f"{api_base.rstrip('/')}/v1/newsreader/issuers"
    req = urllib.request.Request(
        url,
        data=b"{}",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; NordiskPortefoljeBot/1.0; +https://github.com/rolldan/aksjer)",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read())
    mapping = {}
    for item in (payload.get("data") or {}).get("issuers") or []:
        sign = (item.get("issuerSign") or item.get("symbol") or item.get("id") or "").strip().upper()
        issuer_id = item.get("issuerId")
        if sign and issuer_id is not None:
            mapping[sign] = issuer_id
    return mapping


def update_oslo_bors_meldinger(data: dict, now_oslo=None):
    now_oslo = now_oslo or datetime.datetime.now(OSLO_TZ)
    api_base = resolve_newsweb_api_base()

    stocks = data.get("stocks", [])
    portfolio_issuers = set()
    candidate_issuers = set(EXTRA_OSLO_ISSUERS)

    for s in stocks:
        ticker = s.get("ticker", "")
        if ticker.endswith(".OL"):
            issuer = ticker.split(".")[0].upper()
            if s.get("in_portfolio"):
                portfolio_issuers.add(issuer)
            else:
                candidate_issuers.add(issuer)

    # NewsWeb uten fromDate/toDate returnerer bare et lite «siste»-utdrag
    # (ofte < 30 meldinger lokalt, og enda færre fra GitHub Actions).
    # Offisiell UI sender alltid datofilter – samme mønster her.
    to_date = now_oslo.date()
    # 7 dager gir full liste uten overflow (~500 meldinger); lengre vindu trunkeres av API.
    from_date = to_date - datetime.timedelta(days=7)
    from_date_s = from_date.isoformat()
    to_date_s = to_date.isoformat()

    collected = {}
    fetch_errors = 0

    def process_msg(m, default_relevance="OSLO_BORS_ELLERS"):
        msg_id = m.get("messageId") or m.get("id")
        if not msg_id:
            return
        issuer = (m.get("issuerSign") or "").strip().upper()
        title = (m.get("title") or "").strip()
        if not title:
            return
        cats = m.get("category") or []
        cat_name = cats[0].get("category_no", "BØRSMELDING") if cats and isinstance(cats, list) else "BØRSMELDING"

        in_port = issuer in portfolio_issuers
        is_cand = issuer in candidate_issuers

        if in_port:
            relevance = "MINE_AKSJER"
        elif is_cand:
            relevance = "KANDIDATER"
        else:
            if BORSMELDING_NOISE_PATTERNS.search(title):
                return
            relevance = default_relevance

        pub_raw = m.get("publishedTime") or ""
        collected[int(msg_id)] = {
            "id": int(msg_id),
            "published": format_newsweb_time(pub_raw),
            "published_raw": pub_raw,
            "ticker": issuer,
            "issuer_name": (m.get("issuerName") or "").strip(),
            "category": cat_name,
            "title": title,
            "url": f"https://newsweb.oslobors.no/message/{msg_id}",
            "in_portfolio": in_port,
            "is_candidate": is_cand,
            "relevance": relevance,
        }

    general_query = build_newsweb_list_query(from_date=from_date_s, to_date=to_date_s)
    try:
        general_msgs, overflow = fetch_newsweb_messages(api_base, general_query)
        for m in general_msgs:
            process_msg(m, "OSLO_BORS_ELLERS")
        print(
            f"[OK] Hentet {len(general_msgs)} generelle meldinger fra Oslo Børs NewsWeb "
            f"({from_date_s}–{to_date_s}"
            f"{', overflow=true' if overflow else ''})"
        )
    except Exception as e:
        fetch_errors += 1
        print(f"[WARN] Kunne ikke hente generell NewsWeb-liste: {e}")
        # Fallback uten datofilter (begrenset utdrag) hvis datofilter feiler
        try:
            general_msgs, _ = fetch_newsweb_messages(api_base, "")
            for m in general_msgs:
                process_msg(m, "OSLO_BORS_ELLERS")
            print(f"[OK] Fallback: hentet {len(general_msgs)} meldinger uten datofilter")
        except Exception as e2:
            fetch_errors += 1
            print(f"[WARN] NewsWeb-fallback uten datofilter feilet også: {e2}")

    issuer_ids = {}
    try:
        issuer_ids = fetch_newsweb_issuer_map(api_base)
        print(f"[OK] Hentet {len(issuer_ids)} utstedere fra NewsWeb for ticker→issuerId")
    except Exception as e:
        print(f"[WARN] Kunne ikke hente NewsWeb-utstedere (bruker ticker direkte): {e}")

    # Suppler med utsteder-spesifikke kall for portefølje + kandidater, slik at
    # filtre «Mine aksjer» / «Kandidater» fortsatt treffer selv om den generelle
    # listen skulle være kort (typisk uten datofilter / ved overflow).
    tracked_issuers = sorted(portfolio_issuers) + sorted(candidate_issuers - portfolio_issuers)
    # Begrens antall ekstra API-kall; generell datofilter-liste dekker resten.
    tracked_issuers = tracked_issuers[:24]
    issuer_ok = 0
    for issuer in tracked_issuers:
        issuer_key = issuer_ids.get(issuer, issuer)
        query = build_newsweb_list_query(
            from_date=from_date_s,
            to_date=to_date_s,
            issuer=issuer_key,
        )
        try:
            issuer_msgs, _ = fetch_newsweb_messages(api_base, query)
            for m in issuer_msgs[:12]:
                process_msg(m)
            issuer_ok += 1
        except Exception as e:
            fetch_errors += 1
            print(f"[WARN] Kunne ikke hente NewsWeb for {issuer}: {e}")

    print(f"[OK] Hentet børsmeldinger for {issuer_ok}/{len(tracked_issuers)} fulgte utstedere")

    by_date = sorted(
        collected.values(),
        key=lambda x: x.get("published_raw", ""),
        reverse=True,
    )

    # Prioriter fulgte aksjer i den lagrede listen (ellers drukner de i «øvrige»).
    mine = [m for m in by_date if m.get("relevance") == "MINE_AKSJER"]
    candidates = [m for m in by_date if m.get("relevance") == "KANDIDATER"]
    other = [m for m in by_date if m.get("relevance") == "OSLO_BORS_ELLERS"]

    selected = []
    selected.extend(mine[:40])
    selected.extend(candidates[:40])
    remaining = max(0, 100 - len(selected))
    selected.extend(other[:remaining])
    # Dedup + nyeste først
    dedup = {}
    for m in selected:
        dedup[m["id"]] = m
    sorted_msgs = sorted(
        dedup.values(),
        key=lambda x: x.get("published_raw", ""),
        reverse=True,
    )

    previous = data.get("borsmeldinger") or []
    if not sorted_msgs and previous:
        print(
            f"[WARN] Ingen nye børsmeldinger hentet (feil={fetch_errors}); "
            f"beholder {len(previous)} tidligere meldinger."
        )
        data.setdefault("metadata", {})["last_newsweb_check"] = now_oslo.isoformat(timespec="seconds")
        data["metadata"]["newsweb_status"] = "beholdt_forrige"
        return

    data["borsmeldinger"] = sorted_msgs
    meta = data.setdefault("metadata", {})
    meta["last_newsweb_check"] = now_oslo.isoformat(timespec="seconds")
    meta["newsweb_status"] = "ok" if sorted_msgs else "tom"
    meta["newsweb_window"] = {"from": from_date_s, "to": to_date_s}
    if sorted_msgs:
        n_mine = sum(1 for m in sorted_msgs if m.get("relevance") == "MINE_AKSJER")
        n_cand = sum(1 for m in sorted_msgs if m.get("relevance") == "KANDIDATER")
        n_other = sum(1 for m in sorted_msgs if m.get("relevance") == "OSLO_BORS_ELLERS")
        print(
            f"[OK] Lagret {len(sorted_msgs)} børsmeldinger fra Oslo Børs NewsWeb "
            f"(mine={n_mine}, kandidater={n_cand}, øvrige={n_other}; "
            f"nyeste: {sorted_msgs[0].get('published')} – {sorted_msgs[0].get('title', '')[:70]})"
        )
    else:
        print("[WARN] Lagret 0 børsmeldinger fra Oslo Børs NewsWeb.")


def detect_broker(text: str):
    for broker, pattern in BROKER_PATTERNS.items():
        if re.search(pattern, text, re.IGNORECASE):
            return broker
    return None


def detect_rating(text: str):
    for rating, pattern in RATING_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return rating
    return None


def detect_target(text: str):
    m = TARGET_REGEX.search(text)
    if not m:
        return None
    try:
        val = float(m.group(1).replace(",", "."))
        if 1.0 <= val <= 5000.0:
            return val
    except ValueError:
        pass
    return None


def detect_stock(text: str, stocks: list):
    text_lower = text.lower()
    stocks_by_ticker = {(s.get("ticker") or "").upper(): s for s in stocks}

    # 1) Eksplisitte alias (lengste først) — nødvendig for AutoStore vs ticker AUTO.
    for alias in sorted(STOCK_ALIASES.keys(), key=len, reverse=True):
        if alias in text_lower:
            ticker = STOCK_ALIASES[alias]
            if ticker in stocks_by_ticker:
                return ticker

    # 2) Selskapsnavn (lengste først for å unngå «Kongsberg» → Maritime før Gruppen).
    name_hits = []
    for s in stocks:
        name_clean = (
            (s.get("name") or "")
            .replace("ASA", "")
            .replace("A/S", "")
            .replace("AB", "")
            .replace("Oyj", "")
            .replace("Ltd.", "")
            .replace("Ltd", "")
            .replace("Corp", "")
            .replace("Holdings", "")
            .replace("Holding", "")
            .replace("Group", "")
            .replace("ser. B", "")
            .strip(" .")
            .lower()
        )
        if name_clean and len(name_clean) >= 4 and name_clean in text_lower:
            name_hits.append((len(name_clean), s["ticker"]))
        # Første meningsfulle token (f.eks. «AutoStore» fra «AutoStore Holdings»).
        token = name_clean.split()[0] if name_clean else ""
        if token and len(token) >= 5 and re.search(rf"\b{re.escape(token)}\b", text_lower):
            name_hits.append((len(token), s["ticker"]))
    if name_hits:
        name_hits.sort(reverse=True)
        return name_hits[0][1]

    # 3) Ticker-base — hopp over tvetydige korte koder med mindre de står som «AUTO.OL» / «AUTO:».
    for s in stocks:
        ticker = s.get("ticker") or ""
        ticker_base = ticker.split(".")[0].lower()
        if len(ticker_base) < 3:
            continue
        if re.search(rf"\b{re.escape(ticker_base)}\.(?:ol|st|co|he)\b", text_lower):
            return ticker
        if re.search(rf"\b{re.escape(ticker_base)}\s*:", text_lower):
            return ticker
        if ticker_base in AMBIGUOUS_TICKER_BASES:
            continue
        if re.search(rf"\b{re.escape(ticker_base)}\b", text, re.IGNORECASE):
            return ticker
    return None


def parse_pub_date(raw_date: str) -> str:
    if not raw_date:
        return datetime.date.today().isoformat()
    try:
        dt = parsedate_to_datetime(raw_date)
        return dt.date().isoformat()
    except Exception:
        return datetime.date.today().isoformat()


def fetch_rss_items(feed_url: str, timeout: int = 12):
    req = urllib.request.Request(
        feed_url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; NordiskPortefoljeBot/1.0; +https://github.com/rolldan/aksjer)"
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        xml_bytes = resp.read()
    root = ET.fromstring(xml_bytes)
    items = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = parse_pub_date(item.findtext("pubDate") or "")
        source_el = item.find("source")
        source = (source_el.text.strip() if source_el is not None and source_el.text else "")
        if title:
            items.append({"title": title, "link": link, "published": pub_date, "source": source})
    return items


def apply_news_to_stock_recommendations(data: dict) -> int:
    """Skriv RSS/nyhets-deteksjoner inn på aksjekortene (tidligere ble de bare lagret i news_feed)."""
    stocks_by_ticker = {(s.get("ticker") or "").upper(): s for s in data.get("stocks", [])}
    applied = 0
    for entry in data.get("news_feed") or []:
        ticker = (entry.get("detected_ticker") or "").upper()
        broker = entry.get("broker")
        rating = entry.get("detected_rating")
        target = entry.get("detected_target")
        if not ticker or ticker not in stocks_by_ticker:
            continue
        if not broker or (rating is None and target is None):
            continue
        source = entry.get("source") or "RSS / Google News"
        title = (entry.get("title") or "")[:90]
        if upsert_recommendation(
            stocks_by_ticker[ticker],
            broker,
            rating,
            target,
            entry.get("published"),
            f"{source}: {title}" if title else source,
        ):
            applied += 1
    return applied


def update_rss_news(data: dict, now_oslo: datetime.datetime):
    stocks = data.get("stocks", [])
    existing_news = {n.get("title"): n for n in data.get("news_feed", []) if n.get("title")}
    collected = []

    for feed in RSS_FEEDS:
        try:
            items = fetch_rss_items(feed["url"])
            print(f"[OK] Hentet {len(items)} saker fra {feed['name']}")
        except Exception as e:
            print(f"[WARN] Kunne ikke hente {feed['name']}: {e}")
            continue

        for item in items:
            title = item["title"]
            broker = detect_broker(title)
            ticker = detect_stock(title, stocks)
            rating = detect_rating(title)
            target = detect_target(title)

            if not (broker or ticker or "kursmål" in title.lower() or "riktkurs" in title.lower()):
                continue

            entry = {
                "published": item["published"],
                "source": item["source"] or feed["name"],
                "broker": broker,
                "title": title,
                "link": item["link"],
                "detected_ticker": ticker,
                "detected_rating": rating,
                "detected_target": target,
            }
            collected.append(entry)

    for entry in collected:
        existing_news[entry["title"]] = entry

    sorted_news = sorted(
        existing_news.values(),
        key=lambda x: x.get("published", ""),
        reverse=True,
    )[:80]

    data["news_feed"] = sorted_news
    data.setdefault("metadata", {})["last_rss_check"] = now_oslo.isoformat(timespec="seconds")

    applied = apply_news_to_stock_recommendations(data)
    print(f"[OK] Anvendte {applied} RSS-deteksjoner på aksjekort (recommendations).")


def update_pareto_research_history(data: dict, now_oslo: datetime.datetime):
    """Hent Pareto Research History-PDF og oppdater siste Buy/Hold/Sell + kursmål."""
    stocks_by_ticker = {(s.get("ticker") or "").upper(): s for s in data.get("stocks", [])}
    try:
        req = urllib.request.Request(
            PARETO_HISTORY_URL,
            headers={"User-Agent": "Mozilla/5.0 (compatible; NordiskPortefoljeBot/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            pdf_bytes = resp.read()
    except Exception as e:
        print(f"[WARN] Kunne ikke hente Pareto Research History: {e}")
        return

    text = ""
    # 1) pdftotext (poppler) når tilgjengelig i CI
    try:
        import subprocess
        import tempfile

        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(pdf_bytes)
            tmp_path = tmp.name
        try:
            text = subprocess.check_output(
                ["pdftotext", "-layout", tmp_path, "-"],
                text=True,
                errors="replace",
                timeout=60,
            )
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
    except Exception:
        text = ""

    # 2) pypdf-fallback (pip install pypdf i workflow / lokalt)
    if not text or len(text) < 500:
        try:
            from pypdf import PdfReader
            import io

            reader = PdfReader(io.BytesIO(pdf_bytes))
            text = "\n".join((p.extract_text() or "") for p in reader.pages)
        except Exception as e:
            print(f"[WARN] Pareto PDF pypdf-fallback feilet: {e}")

    if not text or len(text) < 500:
        print("[WARN] Pareto Research History: tom/for kort tekst etter parsing.")
        return

    # Linjer typisk: 06.11.2026 AutoStore Buy 18,01 14,16 NOK ...
    line_re = re.compile(
        r"(?P<date>\d{2}\.\d{2}\.\d{4})\s+(?P<company>.+?)\s+"
        r"(?P<rec>Buy|Hold|Sell)\s+(?P<target>\d{1,4}(?:[.,]\d{1,2})?)",
        re.IGNORECASE,
    )
    rating_map = {"buy": "KJØP", "hold": "HOLD", "sell": "SELG"}
    latest = {}  # ticker -> (iso_date, rating, target)

    for m in line_re.finditer(text):
        company = (m.group("company") or "").strip().lower()
        company = re.sub(r"\s+", " ", company)
        ticker = PARETO_NAME_TO_TICKER.get(company)
        if not ticker:
            # Prøv kortere nøkler
            for name, t in PARETO_NAME_TO_TICKER.items():
                if company.startswith(name) or name in company:
                    ticker = t
                    break
        if not ticker or ticker not in stocks_by_ticker:
            continue
        d, mo, y = m.group("date").split(".")
        iso = f"{y}-{mo}-{d}"
        try:
            target = float(m.group("target").replace(",", "."))
        except ValueError:
            continue
        rating = rating_map.get(m.group("rec").lower())
        prev = latest.get(ticker)
        if prev is None or iso >= prev[0]:
            latest[ticker] = (iso, rating, target)

    applied = 0
    for ticker, (iso, rating, target) in latest.items():
        if upsert_recommendation(
            stocks_by_ticker[ticker],
            "Pareto Securities",
            rating,
            target,
            iso,
            "Pareto Research History PDF",
        ):
            applied += 1

    data.setdefault("metadata", {})["last_pareto_history_check"] = now_oslo.isoformat(timespec="seconds")
    print(f"[OK] Pareto Research History: oppdaterte {applied} aksjer ({len(latest)} treff i dekning).")


def main():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    now_oslo = datetime.datetime.now(OSLO_TZ)
    sync_ok, sync_required = sync_portfolio_from_supabase(data, now_oslo)
    # Alltid anvend eksplisitt SOLGT-liste (LSG.OL m.fl.) — beskytter Pages når secrets mangler.
    apply_explicit_sold_positions(data, now_oslo)
    if sync_required and not sync_ok:
        print(
            "[WARN] Supabase-sync mangler/feilet; fortsetter med eksplisitt SOLGT-fail-safe "
            "for å unngå at solgte posisjoner (f.eks. LSG.OL/BAKKA.OL) blir skrevet tilbake. "
            "Sett GitHub Secrets for full live-sync."
        )

    ensure_candidates_and_watchlist(data)
    update_prices_and_portfolio(data, now_oslo)
    update_oslo_bors_meldinger(data, now_oslo)
    update_rss_news(data, now_oslo)
    update_pareto_research_history(data, now_oslo)

    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")

    try:
        import nordic_universe
        nordic_universe.update_nordic_universe_files(BASE_DIR, extra_stocks=data.get("stocks", []), lang="no")
    except Exception as e:
        print(f"[WARN] Kunne ikke oppdatere nordic_stocks/chart_history: {e}")

    print(f"[FERDIG] Lagret oppdatert data i {DATA_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
