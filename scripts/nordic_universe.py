#!/usr/bin/env python3
"""
Nordiskt aktieuniversum (~140 aktier på Oslo Börs .OL, Stockholmsbörsen .ST,
Nasdaq Copenhagen .CO och Nasdaq Helsinki .HE) samt parallell inhämtning av:
1. Aktuella kurser + 10-års månatligt säsongsmönster -> data/nordic_stocks.json
2. Historiska kursserier för kursgrafer (1M, 3M, 6M, 1Å, 3Å, 5Å, 10Å) -> data/chart_history.json
"""

from concurrent.futures import ThreadPoolExecutor
import datetime
import json
import os
import statistics
import urllib.parse
import urllib.request

NORDIC_CATALOG = [
    # --- OSLO BØRS (.OL) ---
    {"ticker": "EQNR.OL", "name": "Equinor ASA", "exchange": "OSE", "currency": "NOK", "sector": "Energi / Olje & Gass"},
    {"ticker": "DNB.OL", "name": "DNB Bank ASA", "exchange": "OSE", "currency": "NOK", "sector": "Bank & Finans"},
    {"ticker": "KOG.OL", "name": "Kongsberg Gruppen ASA", "exchange": "OSE", "currency": "NOK", "sector": "Forsvar & Maritim teknologi"},
    {"ticker": "TEL.OL", "name": "Telenor ASA", "exchange": "OSE", "currency": "NOK", "sector": "Telekom"},
    {"ticker": "NHY.OL", "name": "Norsk Hydro ASA", "exchange": "OSE", "currency": "NOK", "sector": "Materialer / Aluminium"},
    {"ticker": "ORK.OL", "name": "Orkla ASA", "exchange": "OSE", "currency": "NOK", "sector": "Konsum / Dagligvare"},
    {"ticker": "MOWI.OL", "name": "Mowi ASA", "exchange": "OSE", "currency": "NOK", "sector": "Sjømat"},
    {"ticker": "YAR.OL", "name": "Yara International ASA", "exchange": "OSE", "currency": "NOK", "sector": "Kjemi / Gjødsel"},
    {"ticker": "AKRBP.OL", "name": "Aker BP ASA", "exchange": "OSE", "currency": "NOK", "sector": "Energi / Olje & Gass"},
    {"ticker": "SALM.OL", "name": "SalMar ASA", "exchange": "OSE", "currency": "NOK", "sector": "Sjømat"},
    {"ticker": "GJF.OL", "name": "Gjensidige Forsikring ASA", "exchange": "OSE", "currency": "NOK", "sector": "Forsikring"},
    {"ticker": "STB.OL", "name": "Storebrand ASA", "exchange": "OSE", "currency": "NOK", "sector": "Forsikring & Pensjon"},
    {"ticker": "FRO.OL", "name": "Frontline plc", "exchange": "OSE", "currency": "NOK", "sector": "Shipping / Tank"},
    {"ticker": "SUBC.OL", "name": "Subsea 7 S.A.", "exchange": "OSE", "currency": "NOK", "sector": "Oljeservice / Subsea"},
    {"ticker": "NOD.OL", "name": "Nordic Semiconductor ASA", "exchange": "OSE", "currency": "NOK", "sector": "Teknologi / Halvledere"},
    {"ticker": "TOM.OL", "name": "Tomra Systems ASA", "exchange": "OSE", "currency": "NOK", "sector": "Industri / Gjenvinning"},
    {"ticker": "AFG.OL", "name": "AF Gruppen ASA", "exchange": "OSE", "currency": "NOK", "sector": "Bygg & Anlegg"},
    {"ticker": "VEI.OL", "name": "Veidekke ASA", "exchange": "OSE", "currency": "NOK", "sector": "Bygg & Anlegg"},
    {"ticker": "ATEA.OL", "name": "Atea ASA", "exchange": "OSE", "currency": "NOK", "sector": "IT-tjenester"},
    {"ticker": "BWLPG.OL", "name": "BW LPG Limited", "exchange": "OSE", "currency": "NOK", "sector": "Shipping / LPG"},
    {"ticker": "DOFG.OL", "name": "DOF Group ASA", "exchange": "OSE", "currency": "NOK", "sector": "Oljeservice / Subsea"},
    {"ticker": "VAR.OL", "name": "Vår Energi ASA", "exchange": "OSE", "currency": "NOK", "sector": "Energi / Olje & Gass"},
    {"ticker": "HAFNI.OL", "name": "Hafnia Limited", "exchange": "OSE", "currency": "NOK", "sector": "Shipping / Produkttank"},
    {"ticker": "MPCC.OL", "name": "MPC Container Ships ASA", "exchange": "OSE", "currency": "NOK", "sector": "Shipping / Container"},
    {"ticker": "WAWI.OL", "name": "Wallenius Wilhelmsen ASA", "exchange": "OSE", "currency": "NOK", "sector": "Shipping / Bilfrakt"},
    {"ticker": "HAUTO.OL", "name": "Höegh Autoliners ASA", "exchange": "OSE", "currency": "NOK", "sector": "Shipping / Bilfrakt"},
    {"ticker": "BAKKA.OL", "name": "Bakkafrost P/F", "exchange": "OSE", "currency": "NOK", "sector": "Sjømat"},
    {"ticker": "LSG.OL", "name": "Lerøy Seafood Group ASA", "exchange": "OSE", "currency": "NOK", "sector": "Sjømat"},
    {"ticker": "AUSS.OL", "name": "Austevoll Seafood ASA", "exchange": "OSE", "currency": "NOK", "sector": "Sjømat"},
    {"ticker": "GSF.OL", "name": "Grieg Seafood ASA", "exchange": "OSE", "currency": "NOK", "sector": "Sjømat"},
    {"ticker": "AKER.OL", "name": "Aker ASA", "exchange": "OSE", "currency": "NOK", "sector": "Investeringsselskap"},
    {"ticker": "AKSO.OL", "name": "Aker Solutions ASA", "exchange": "OSE", "currency": "NOK", "sector": "Oljeservice"},
    {"ticker": "TGS.OL", "name": "TGS ASA", "exchange": "OSE", "currency": "NOK", "sector": "Oljeservice / Seismikk"},
    {"ticker": "BNOR.OL", "name": "BlueNord ASA", "exchange": "OSE", "currency": "NOK", "sector": "Energi / Olje & Gass"},
    {"ticker": "OET.OL", "name": "Okeanis Eco Tankers Corp.", "exchange": "OSE", "currency": "NOK", "sector": "Shipping / Tank"},
    {"ticker": "SNI.OL", "name": "Stolt-Nielsen Limited", "exchange": "OSE", "currency": "NOK", "sector": "Shipping / Kjemikalietank"},
    {"ticker": "MING.OL", "name": "SpareBank 1 SMN", "exchange": "OSE", "currency": "NOK", "sector": "Bank & Finans"},
    {"ticker": "SB1NO.OL", "name": "SpareBank 1 Sør-Norge ASA", "exchange": "OSE", "currency": "NOK", "sector": "Bank & Finans"},
    {"ticker": "NONG.OL", "name": "SpareBank 1 Nord-Norge", "exchange": "OSE", "currency": "NOK", "sector": "Bank & Finans"},
    {"ticker": "PROT.OL", "name": "Protector Forsikring ASA", "exchange": "OSE", "currency": "NOK", "sector": "Forsikring"},
    {"ticker": "KIT.OL", "name": "Kitron ASA", "exchange": "OSE", "currency": "NOK", "sector": "Teknologi / Elektronikk"},
    {"ticker": "BOUV.OL", "name": "Bouvet ASA", "exchange": "OSE", "currency": "NOK", "sector": "IT-konsulenter"},
    {"ticker": "ENTRA.OL", "name": "Entra ASA", "exchange": "OSE", "currency": "NOK", "sector": "Eiendom"},
    {"ticker": "EPR.OL", "name": "Europris ASA", "exchange": "OSE", "currency": "NOK", "sector": "Detaljhandel"},
    {"ticker": "KID.OL", "name": "Kid ASA", "exchange": "OSE", "currency": "NOK", "sector": "Detaljhandel"},
    {"ticker": "NAS.OL", "name": "Norwegian Air Shuttle ASA", "exchange": "OSE", "currency": "NOK", "sector": "Luftfart"},
    {"ticker": "NEL.OL", "name": "Nel ASA", "exchange": "OSE", "currency": "NOK", "sector": "Fornybar energi / Hydrogen"},
    {"ticker": "SCATC.OL", "name": "Scatec ASA", "exchange": "OSE", "currency": "NOK", "sector": "Fornybar energi"},
    {"ticker": "BORR.OL", "name": "Borr Drilling Limited", "exchange": "OSE", "currency": "NOK", "sector": "Oljeservice / Drilling"},
    {"ticker": "CADLR.OL", "name": "Cadeler A/S", "exchange": "OSE", "currency": "NOK", "sector": "Havvind / Installasjon"},

    # --- STOCKHOLMSBÖRSEN (.ST) ---
    {"ticker": "INVE-B.ST", "name": "Investor AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Investmentbolag"},
    {"ticker": "INVE-A.ST", "name": "Investor AB (ser. A)", "exchange": "SSE", "currency": "SEK", "sector": "Investmentbolag"},
    {"ticker": "VOLV-B.ST", "name": "AB Volvo (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Fordon"},
    {"ticker": "ATCO-A.ST", "name": "Atlas Copco AB (ser. A)", "exchange": "SSE", "currency": "SEK", "sector": "Industri"},
    {"ticker": "ATCO-B.ST", "name": "Atlas Copco AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Industri"},
    {"ticker": "AZN.ST", "name": "AstraZeneca PLC", "exchange": "SSE", "currency": "SEK", "sector": "Hälsovård / Läkemedel"},
    {"ticker": "SAAB-B.ST", "name": "Saab AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Försvar & Säkerhet"},
    {"ticker": "ABB.ST", "name": "ABB Ltd", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Automation"},
    {"ticker": "ASSA-B.ST", "name": "Assa Abloy AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Säkerhet"},
    {"ticker": "SAND.ST", "name": "Sandvik AB", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Gruvteknik"},
    {"ticker": "HEXA-B.ST", "name": "Hexagon AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Teknologi / Mätteknik"},
    {"ticker": "EVO.ST", "name": "Evolution AB", "exchange": "SSE", "currency": "SEK", "sector": "Teknologi / iGaming"},
    {"ticker": "NDA-SE.ST", "name": "Nordea Bank Abp", "exchange": "SSE", "currency": "SEK", "sector": "Bank & Finans"},
    {"ticker": "SEB-A.ST", "name": "Skandinaviska Enskilda Banken (ser. A)", "exchange": "SSE", "currency": "SEK", "sector": "Bank & Finans"},
    {"ticker": "SWED-A.ST", "name": "Swedbank AB (ser. A)", "exchange": "SSE", "currency": "SEK", "sector": "Bank & Finans"},
    {"ticker": "SHB-A.ST", "name": "Svenska Handelsbanken AB (ser. A)", "exchange": "SSE", "currency": "SEK", "sector": "Bank & Finans"},
    {"ticker": "ERIC-B.ST", "name": "Telefonaktiebolaget LM Ericsson (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Telekom / Nätverk"},
    {"ticker": "ESSITY-B.ST", "name": "Essity AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Hygien & Hälsa"},
    {"ticker": "BOL.ST", "name": "Boliden AB", "exchange": "SSE", "currency": "SEK", "sector": "Råvaror / Gruvor"},
    {"ticker": "ALFA.ST", "name": "Alfa Laval AB", "exchange": "SSE", "currency": "SEK", "sector": "Industri"},
    {"ticker": "NIBE-B.ST", "name": "NIBE Industrier AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Värmepumpar"},
    {"ticker": "SKA-B.ST", "name": "Skanska AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Bygg & Fastighet"},
    {"ticker": "AXFO.ST", "name": "Axfood AB", "exchange": "SSE", "currency": "SEK", "sector": "Dagligvaror"},
    {"ticker": "HM-B.ST", "name": "H & M Hennes & Mauritz AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Detaljhandel / Mode"},
    {"ticker": "TELIA.ST", "name": "Telia Company AB", "exchange": "SSE", "currency": "SEK", "sector": "Telekom"},
    {"ticker": "SYNSAM.ST", "name": "Synsam AB", "exchange": "SSE", "currency": "SEK", "sector": "Detaljhandel / Optik"},
    {"ticker": "IVSO.ST", "name": "Invisio AB", "exchange": "SSE", "currency": "SEK", "sector": "Försvar & Kommunikation"},
    {"ticker": "SKF-B.ST", "name": "AB SKF (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Industri"},
    {"ticker": "EPI-A.ST", "name": "Epiroc AB (ser. A)", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Gruvteknik"},
    {"ticker": "EQT.ST", "name": "EQT AB", "exchange": "SSE", "currency": "SEK", "sector": "Finans / Private Equity"},
    {"ticker": "LATO-B.ST", "name": "Investment AB Latour (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Investmentbolag"},
    {"ticker": "INDT.ST", "name": "Indutrade AB", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Teknikhandel"},
    {"ticker": "LIFCO-B.ST", "name": "Lifco AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Serieförvärvare"},
    {"ticker": "ADDT-B.ST", "name": "Addtech AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Teknikhandel"},
    {"ticker": "LUND-B.ST", "name": "L E Lundbergföretagen AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Investmentbolag"},
    {"ticker": "KINV-B.ST", "name": "Kinnevik AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Investmentbolag"},
    {"ticker": "AZA.ST", "name": "Avanza Bank Holding AB", "exchange": "SSE", "currency": "SEK", "sector": "Bank & Finans"},
    {"ticker": "SAVE.ST", "name": "Nordnet AB (publ)", "exchange": "SSE", "currency": "SEK", "sector": "Bank & Finans"},
    {"ticker": "CAST.ST", "name": "Castellum AB", "exchange": "SSE", "currency": "SEK", "sector": "Fastigheter"},
    {"ticker": "BALD-B.ST", "name": "Fastighets AB Balder (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Fastigheter"},
    {"ticker": "SAGA-B.ST", "name": "AB Sagax (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Fastigheter"},
    {"ticker": "FABG.ST", "name": "Fabege AB", "exchange": "SSE", "currency": "SEK", "sector": "Fastigheter"},
    {"ticker": "WALL-B.ST", "name": "Wallenstam AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Fastigheter"},
    {"ticker": "HUFV-A.ST", "name": "Hufvudstaden AB (ser. A)", "exchange": "SSE", "currency": "SEK", "sector": "Fastigheter"},
    {"ticker": "SECT-B.ST", "name": "Sectra AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Hälsovård / Medicinteknik"},
    {"ticker": "SOBI.ST", "name": "Swedish Orphan Biovitrum AB", "exchange": "SSE", "currency": "SEK", "sector": "Hälsovård / Läkemedel"},
    {"ticker": "GETI-B.ST", "name": "Getinge AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Hälsovård / Medicinteknik"},
    {"ticker": "ELUX-B.ST", "name": "AB Electrolux (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Sällanköpsvaror"},
    {"ticker": "HUSQ-B.ST", "name": "Husqvarna AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Sällanköpsvaror"},
    {"ticker": "TREL-B.ST", "name": "Trelleborg AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Industri"},
    {"ticker": "AAK.ST", "name": "AAK AB", "exchange": "SSE", "currency": "SEK", "sector": "Livsmedel / Specialfetter"},
    {"ticker": "HOLM-B.ST", "name": "Holmen AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Skog & Papper"},
    {"ticker": "SCA-B.ST", "name": "Svenska Cellulosa AB SCA (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Skog & Papper"},
    {"ticker": "SSAB-B.ST", "name": "SSAB AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Råvaror / Stål"},
    {"ticker": "TELE2-B.ST", "name": "Tele2 AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Telekom"},
    {"ticker": "SINCH.ST", "name": "Sinch AB", "exchange": "SSE", "currency": "SEK", "sector": "Teknologi / Molntjänster"},
    {"ticker": "TRUE-B.ST", "name": "Truecaller AB (ser. B)", "exchange": "SSE", "currency": "SEK", "sector": "Teknologi / Applikationer"},
    {"ticker": "BOOZT.ST", "name": "Boozt AB", "exchange": "SSE", "currency": "SEK", "sector": "E-handel"},
    {"ticker": "RUSTA.ST", "name": "Rusta AB", "exchange": "SSE", "currency": "SEK", "sector": "Detaljhandel"},
    {"ticker": "ALLEI.ST", "name": "Alleima AB", "exchange": "SSE", "currency": "SEK", "sector": "Industri / Materialteknik"},
    {"ticker": "MYCR.ST", "name": "Mycronic AB", "exchange": "SSE", "currency": "SEK", "sector": "Teknologi / Halvledarutrustning"},

    # --- NASDAQ COPENHAGEN (.CO) ---
    {"ticker": "NOVO-B.CO", "name": "Novo Nordisk A/S (B)", "exchange": "CSE", "currency": "DKK", "sector": "Helse / Legemidler"},
    {"ticker": "DSV.CO", "name": "DSV A/S", "exchange": "CSE", "currency": "DKK", "sector": "Transport & Logistikk"},
    {"ticker": "MAERSK-B.CO", "name": "A.P. Møller - Mærsk A/S (B)", "exchange": "CSE", "currency": "DKK", "sector": "Shipping & Logistikk"},
    {"ticker": "VWS.CO", "name": "Vestas Wind Systems A/S", "exchange": "CSE", "currency": "DKK", "sector": "Fornybar energi / Vindkraft"},
    {"ticker": "ORSTED.CO", "name": "Ørsted A/S", "exchange": "CSE", "currency": "DKK", "sector": "Fornybar energi / Havvind"},
    {"ticker": "CARL-B.CO", "name": "Carlsberg A/S (B)", "exchange": "CSE", "currency": "DKK", "sector": "Konsum / Bryggeri"},
    {"ticker": "COLO-B.CO", "name": "Coloplast A/S (B)", "exchange": "CSE", "currency": "DKK", "sector": "Helse / Medisinsk utstyr"},
    {"ticker": "PNDORA.CO", "name": "Pandora A/S", "exchange": "CSE", "currency": "DKK", "sector": "Detaljhandel / Smykker"},
    {"ticker": "DANSKE.CO", "name": "Danske Bank A/S", "exchange": "CSE", "currency": "DKK", "sector": "Bank & Finans"},
    {"ticker": "GMAB.CO", "name": "Genmab A/S", "exchange": "CSE", "currency": "DKK", "sector": "Biotech / Onkologi"},
    {"ticker": "TRYG.CO", "name": "Tryg A/S", "exchange": "CSE", "currency": "DKK", "sector": "Forsikring"},
    {"ticker": "NZYM-B.CO", "name": "Novonesis (Novozymes) B", "exchange": "CSE", "currency": "DKK", "sector": "Biotech / Enzymer"},
    {"ticker": "DEMANT.CO", "name": "Demant A/S", "exchange": "CSE", "currency": "DKK", "sector": "Helse / Hørsel"},
    {"ticker": "AMBU-B.CO", "name": "Ambu A/S (B)", "exchange": "CSE", "currency": "DKK", "sector": "Helse / Medisinsk utstyr"},
    {"ticker": "GN.CO", "name": "GN Store Nord A/S", "exchange": "CSE", "currency": "DKK", "sector": "Teknologi / Lyd & Hørsel"},
    {"ticker": "ISS.CO", "name": "ISS A/S", "exchange": "CSE", "currency": "DKK", "sector": "Service / Facility Management"},
    {"ticker": "JYSK.CO", "name": "Jyske Bank A/S", "exchange": "CSE", "currency": "DKK", "sector": "Bank & Finans"},
    {"ticker": "SYDB.CO", "name": "Sydbank A/S", "exchange": "CSE", "currency": "DKK", "sector": "Bank & Finans"},
    {"ticker": "ROCK-B.CO", "name": "Rockwool A/S (B)", "exchange": "CSE", "currency": "DKK", "sector": "Byggevarer / Isolasjon"},
    {"ticker": "ZEAL.CO", "name": "Zealand Pharma A/S", "exchange": "CSE", "currency": "DKK", "sector": "Biotech / Legemidler"},
    {"ticker": "BAVA.CO", "name": "Bavarian Nordic A/S", "exchange": "CSE", "currency": "DKK", "sector": "Biotech / Vaksiner"},
    {"ticker": "FLS.CO", "name": "FLSmidth & Co. A/S", "exchange": "CSE", "currency": "DKK", "sector": "Industri / Gruveteknologi"},

    # --- NASDAQ HELSINKI (.HE) ---
    {"ticker": "NOKIA.HE", "name": "Nokia Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Telekom / Nettverk"},
    {"ticker": "SAMPO.HE", "name": "Sampo Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Forsikring"},
    {"ticker": "KNEBV.HE", "name": "Kone Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Industri / Heiser"},
    {"ticker": "NESTE.HE", "name": "Neste Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Energi / Fornybart drivstoff"},
    {"ticker": "FORTUM.HE", "name": "Fortum Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Kraft & Energi"},
    {"ticker": "UPM.HE", "name": "UPM-Kymmene Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Skog & Bioprodukter"},
    {"ticker": "WRT1V.HE", "name": "Wärtsilä Oyj Abp", "exchange": "HEX", "currency": "EUR", "sector": "Industri / Maritim & Energi"},
    {"ticker": "STERV.HE", "name": "Stora Enso Oyj (R)", "exchange": "HEX", "currency": "EUR", "sector": "Skog & Emballasje"},
    {"ticker": "METSO.HE", "name": "Metso Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Industri / Gruveteknologi"},
    {"ticker": "ELISA.HE", "name": "Elisa Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Telekom"},
    {"ticker": "KESKOB.HE", "name": "Kesko Oyj (B)", "exchange": "HEX", "currency": "EUR", "sector": "Handel / Dagligvare & Bygg"},
    {"ticker": "ORNBV.HE", "name": "Orion Oyj (B)", "exchange": "HEX", "currency": "EUR", "sector": "Helse / Legemidler"},
    {"ticker": "VALMT.HE", "name": "Valmet Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Industri / Prosess"},
    {"ticker": "KCR.HE", "name": "Konecranes Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Industri / Kraner & Løft"},
    {"ticker": "HUH1V.HE", "name": "Huhtamäki Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Emballasje"},
    {"ticker": "OUT1V.HE", "name": "Outokumpu Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Materialer / Rustfritt stål"},
    {"ticker": "REG1V.HE", "name": "Revenio Group Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Medtech / Øyediagnostikk"},
    {"ticker": "QTCOM.HE", "name": "Qt Group Oyj", "exchange": "HEX", "currency": "EUR", "sector": "Teknologi / Programvare"},
]


def _fetch_chart_json(symbol: str, interval: str, rng: str, timeout: int = 8):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?interval={interval}&range={rng}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read())
    results = payload.get("chart", {}).get("result") or []
    return results[0] if results else None


def _compute_seasonality_from_monthly(points, lang: str = "no"):
    if len(points) < 4:
        return None
    month_names = (
        ["", "Jan", "Feb", "Mar", "Apr", "Maj", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dec"]
        if lang == "sv"
        else ["", "Jan", "Feb", "Mar", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Des"]
    )
    by_month = {m: [] for m in range(1, 13)}
    years_seen = set()
    for i in range(1, len(points)):
        y_prev, m_prev, c_prev = points[i - 1]
        y_cur, m_cur, c_cur = points[i]
        diff_months = (y_cur - y_prev) * 12 + (m_cur - m_prev)
        if diff_months != 1 or c_prev <= 0:
            continue
        ret_pct = ((c_cur / c_prev) - 1.0) * 100.0
        if -75.0 <= ret_pct <= 150.0:
            by_month[m_cur].append(ret_pct)
            years_seen.add(y_cur)

    months_stats = []
    for m in range(1, 13):
        vals = by_month[m]
        if vals:
            avg_val = round(sum(vals) / len(vals), 2)
            med_val = round(statistics.median(vals), 2)
            win_rate = int(round((sum(1 for v in vals if v > 0) / len(vals)) * 100.0, 0))
            months_stats.append({
                "month": m,
                "name": month_names[m],
                "avg_pct": avg_val,
                "median_pct": med_val,
                "win_rate_pct": win_rate,
                "count": len(vals),
            })
        else:
            months_stats.append({
                "month": m,
                "name": month_names[m],
                "avg_pct": 0.0,
                "median_pct": 0.0,
                "win_rate_pct": 0,
                "count": 0,
            })

    valid = [ms for ms in months_stats if ms["count"] >= 2] or [ms for ms in months_stats if ms["count"] >= 1]
    if not valid:
        return None
    sorted_by_avg = sorted(valid, key=lambda x: x["avg_pct"], reverse=True)
    best_months = sorted_by_avg[:2]
    weakest_months = list(reversed(sorted_by_avg[-2:]))

    month_map = {ms["month"]: ms["avg_pct"] for ms in months_stats}
    windows_3m = []
    for start_m in range(1, 13):
        m1 = start_m
        m3 = ((start_m + 1) % 12) + 1
        m2 = (start_m % 12) + 1
        sum_3m = round(month_map.get(m1, 0.0) + month_map.get(m2, 0.0) + month_map.get(m3, 0.0), 1)
        windows_3m.append((f"{month_names[m1]}–{month_names[m3]}", sum_3m))
    windows_3m.sort(key=lambda x: x[1], reverse=True)
    best_3m, weak_3m = windows_3m[0], windows_3m[-1]
    n_years = len(years_seen)
    b1, b2 = best_months[0], best_months[1] if len(best_months) > 1 else best_months[0]
    w1, w2 = weakest_months[0], weakest_months[1] if len(weakest_months) > 1 else weakest_months[0]

    if lang == "sv":
        summary = (
            f"Baserat på {n_years} års kurshistorik har {b1['name']} ({b1['avg_pct']:+.1f} %, positiv i {b1['win_rate_pct']} % av åren) "
            f"och {b2['name']} ({b2['avg_pct']:+.1f} %) varit starkast, medan {w1['name']} ({w1['avg_pct']:+.1f} %) och {w2['name']} ({w2['avg_pct']:+.1f} %) varit svagast. "
            f"Bästa 3-månadersperiod: {best_3m[0]} ({best_3m[1]:+.1f} %)."
        )
        return {
            "years_analyzed": n_years,
            "best_months": [{"name": bm["name"], "avg_pct": bm["avg_pct"], "win_rate_pct": bm["win_rate_pct"], "count": bm["count"]} for bm in best_months],
            "weakest_months": [{"name": wm["name"], "avg_pct": wm["avg_pct"], "win_rate_pct": wm["win_rate_pct"], "count": wm["count"]} for wm in weakest_months],
            "best_3m_window": f"{best_3m[0]} ({best_3m[1]:+.1f} %)",
            "weakest_3m_window": f"{weak_3m[0]} ({weak_3m[1]:+.1f} %)",
            "months": months_stats,
            "summary_sv": summary,
        }
    else:
        summary = (
            f"Basert på {n_years} års kurshistorikk har {b1['name']} ({b1['avg_pct']:+.1f} %, positiv i {b1['win_rate_pct']} % av årene) "
            f"og {b2['name']} ({b2['avg_pct']:+.1f} %) vært sterkest, mens {w1['name']} ({w1['avg_pct']:+.1f} %) og {w2['name']} ({w2['avg_pct']:+.1f} %) har vært svakest. "
            f"Beste 3-månedersperiode: {best_3m[0]} ({best_3m[1]:+.1f} %)."
        )
        return {
            "years_analyzed": n_years,
            "best_months": [{"name": bm["name"], "avg_pct": bm["avg_pct"], "win_rate_pct": bm["win_rate_pct"], "count": bm["count"]} for bm in best_months],
            "weakest_months": [{"name": wm["name"], "avg_pct": wm["avg_pct"], "win_rate_pct": wm["win_rate_pct"], "count": wm["count"]} for wm in weakest_months],
            "best_3m_window": f"{best_3m[0]} ({best_3m[1]:+.1f} %)",
            "weakest_3m_window": f"{weak_3m[0]} ({weak_3m[1]:+.1f} %)",
            "months": months_stats,
            "summary_no": summary,
        }


def fetch_stock_bundle(entry: dict, lang: str = "no"):
    ticker = entry["ticker"]
    out_meta = dict(entry)
    chart_bundle = {"d": [], "w": [], "m": []}

    # 1. 1Y daily (ger exakt kurs, dagsförändring samt 1M, 3M, 6M, 1Å grafdata)
    try:
        res_d = _fetch_chart_json(ticker, "1d", "1y")
        if res_d:
            meta = res_d.get("meta", {})
            price = meta.get("regularMarketPrice")
            ts_list = res_d.get("timestamp") or []
            cl_list = (res_d.get("indicators", {}).get("quote", [{}])[0].get("close")) or []
            daily_pts = []
            for ts, cl in zip(ts_list, cl_list):
                if cl is not None and cl > 0:
                    dt_str = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
                    daily_pts.append([dt_str, round(float(cl), 2)])
            chart_bundle["d"] = daily_pts[-255:]
            if price is None and daily_pts:
                price = daily_pts[-1][1]
            prev_close = daily_pts[-2][1] if len(daily_pts) >= 2 else (meta.get("chartPreviousClose") or price)
            if price is not None:
                out_meta["price"] = round(float(price), 2)
                out_meta["prev_close"] = round(float(prev_close), 2) if prev_close else round(float(price), 2)
                out_meta["day_change_pct"] = (
                    round(((float(price) / float(prev_close)) - 1.0) * 100.0, 2)
                    if prev_close and prev_close > 0
                    else 0.0
                )
    except Exception:
        pass

    # 2. 5Y weekly (ger 3Å och 5Å grafdata, vi sparar varannan vecka ~130 punkter för kompakt filstorlek)
    try:
        res_w = _fetch_chart_json(ticker, "1wk", "5y")
        if res_w:
            ts_list = res_w.get("timestamp") or []
            cl_list = (res_w.get("indicators", {}).get("quote", [{}])[0].get("close")) or []
            wk_pts = []
            for ts, cl in zip(ts_list, cl_list):
                if cl is not None and cl > 0:
                    dt_str = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
                    wk_pts.append([dt_str, round(float(cl), 2)])
            if len(wk_pts) > 140:
                sampled = wk_pts[::2]
                if wk_pts[-1] != sampled[-1]:
                    sampled.append(wk_pts[-1])
                chart_bundle["w"] = sampled
            else:
                chart_bundle["w"] = wk_pts
    except Exception:
        pass

    # 3. 10Y monthly (ger 10Å / Max grafdata + 10-års säsongsmönster)
    try:
        res_m = _fetch_chart_json(ticker, "1mo", "10y")
        if res_m:
            ts_list = res_m.get("timestamp") or []
            cl_list = (res_m.get("indicators", {}).get("quote", [{}])[0].get("close")) or []
            mo_pts = []
            raw_ym = []
            for ts, cl in zip(ts_list, cl_list):
                if cl is not None and cl > 0:
                    dt = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc)
                    mo_pts.append([dt.strftime("%Y-%m-%d"), round(float(cl), 2)])
                    raw_ym.append((dt.year, dt.month, float(cl)))
            chart_bundle["m"] = mo_pts
            seas = _compute_seasonality_from_monthly(raw_ym, lang=lang)
            if seas:
                out_meta["seasonality"] = seas
    except Exception:
        pass

    return ticker, out_meta, chart_bundle


def update_nordic_universe_files(base_dir: str, extra_stocks: list = None, lang: str = "no"):
    catalog_map = {item["ticker"].upper(): dict(item) for item in NORDIC_CATALOG}
    for s in extra_stocks or []:
        t = (s.get("ticker") or "").upper()
        if t and t not in catalog_map:
            catalog_map[t] = {
                "ticker": t,
                "name": s.get("name") or t,
                "exchange": s.get("exchange") or ("SSE" if t.endswith(".ST") else "OSE" if t.endswith(".OL") else "NORDIC"),
                "currency": s.get("currency") or ("SEK" if t.endswith(".ST") else "NOK" if t.endswith(".OL") else "EUR"),
                "sector": s.get("sector") or ("Övrigt" if lang == "sv" else "Annet"),
            }
        elif t in catalog_map and s.get("isin"):
            catalog_map[t]["isin"] = s["isin"]

    entries = list(catalog_map.values())

    def _worker(entry):
        return fetch_stock_bundle(entry, lang=lang)

    nordic_stocks_list = []
    chart_history_map = {}

    with ThreadPoolExecutor(max_workers=16) as pool:
        for ticker, meta_item, chart_item in pool.map(_worker, entries):
            if meta_item.get("price"):
                nordic_stocks_list.append(meta_item)
            if chart_item.get("d") or chart_item.get("m"):
                chart_history_map[ticker] = chart_item

    nordic_stocks_list.sort(key=lambda x: x.get("name", ""))

    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    nordic_path = os.path.join(data_dir, "nordic_stocks.json")
    with open(nordic_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "updated_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).isoformat(timespec="seconds"),
                "count": len(nordic_stocks_list),
                "stocks": nordic_stocks_list,
            },
            f,
            ensure_ascii=False,
            separators=(",", ":"),
        )

    chart_path = os.path.join(data_dir, "chart_history.json")
    with open(chart_path, "w", encoding="utf-8") as f:
        json.dump(chart_history_map, f, ensure_ascii=False, separators=(",", ":"))

    print(
        f"[OK] Sparade nordiskt aktieuniversum ({len(nordic_stocks_list)} aktier) i {nordic_path} "
        f"och kursgrafer ({len(chart_history_map)} aktier) i {chart_path}."
    )
    return nordic_stocks_list, chart_history_map


if __name__ == "__main__":
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    update_nordic_universe_files(base, lang="sv")
