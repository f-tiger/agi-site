#!/usr/bin/env python3
"""Idempotent v3 SEO Cleanup, Zero-Cloaking Amazon.de Link Normalizer, DOM Repair & Spatial CRO Composer.

Enforces all v3 guardrails across sites/getecoback/site/:
  1. Zero self-hosted CBAM / EUDR / Chinese compliance links or residue.
  2. Zero structural/visible DOM nodes dangling outside </footer>; all <link rel="stylesheet">
     inside <head>; missing footers added to standalone public content pages.
  3. Zero 'Auf YouTube ansehen' outbound links (in-site youtube-nocookie play button preserved).
  4. Legacy summer cooling / BTU / fan guides receive a compact pure-internal-link winter bridge
     above the article fold (zero Amazon links in the bridge -> 100% compatible with dachgeschoss gate).
  5. 100% of amazon.de links are transparent direct links locked to tag=getecoback-21, with
     rel="sponsored nofollow noopener" (0 noreferrer, 0 /out/), data-affiliate-event="affiliate_outbound_click",
     data-slot="hero|calc|card|inline", data-slug="<product_slug>", and 0 broad category /s?k= queries.
  6. Zero UWG § 5 high-risk words ('Testsieger', 'Bester') and zero hardcoded static product € prices
     or fabricated star ratings.
  7. Spatial B2C / B2B CRO:
     - 3-column 'Kurz-Auswahl' hero cards (data-slot="hero") below <h1> on German winter guides;
     - 'Modellquelle öffnen' demoted to folded bottom gray text; first-screen defensive titles converted
       to positive sizing guidance; inline €10–€25 measurement/adapter accessory cards (data-slot="inline");
     - winter-cro.js mounted for zero-storage dual-track sendBeacon (GA4 + /_t) & dynamic calculator
       result cards (data-slot="calc");
     - Plan C Art. 41 DealerSupplierCheckBanner mounted in the bottom commercial zone above <footer>.
"""
from __future__ import annotations

from html import escape, unescape
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, quote_plus, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
WINTER_DATA = ROOT / "data" / "winter-products-de.json"
AUTO_CONTENT = ROOT / "data" / "auto-content.json"

TAG = "getecoback-21"
HERO_CTA = "Preis & Verfügbarkeit auf Amazon.de prüfen *"
HERO_DISC = "* Affiliate-Links zu Amazon.de: Für dich ändert sich der Preis nicht."
CHANNEL = "https://www.youtube.com/@ecobackde"

PRODUCTS = {p["id"]: p for p in json.loads(WINTER_DATA.read_text(encoding="utf-8"))}
CATALOG_DATA = ROOT / "data" / "product-catalog.json"
if CATALOG_DATA.is_file():
    for _item in json.loads(CATALOG_DATA.read_text(encoding="utf-8")).get("products", []):
        _pid = _item.get("id")
        _asin = _item.get("asin")
        if _pid and _asin and _pid not in PRODUCTS:
            PRODUCTS[_pid] = {
                "id": _pid,
                "name": _item.get("name", _pid),
                "query": _item.get("query", _item.get("name", _pid)),
                "asin": _asin,
                "amazonUrl": f"https://www.amazon.de/dp/{_asin}?tag={TAG}",
                "source": _item.get("source") or "",
            }
for _mpid, _mname, _masin, _msrc in (
    ("delonghi-ap98", "De'Longhi Pinguino GentleJet PAC AP98", "B0F3XL6LK6", "https://www.delonghi.com/de-de"),
    ("delonghi-n90", "De'Longhi PAC N90 ECO Silent", "B07NC5CP6F", "https://www.delonghi.com/de-de/s/PACN90ECOSILENT"),
    ("comfee-mpph-09crn7", "Comfee MPPH-09CRN7", "B07KJYD1ZP", "https://www.feelcomfee.com/content/dam/comfee-aem/de/produkte/klimatisieren-heizen/mpph-09crn7/comfee-MPPH-09CRN7-Datenblatt.pdf"),
    ("klarstein-12k", "Klarstein Kraftwerk Smart 12K", "B08VWSP8FW", "https://www.klarstein.de/"),
):
    PRODUCTS.setdefault(
        _mpid,
        {
            "id": _mpid,
            "name": _mname,
            "query": _mname,
            "asin": _masin,
            "amazonUrl": f"https://www.amazon.de/dp/{_masin}?tag={TAG}",
            "source": _msrc,
        },
    )
EVIDENCE_ONLY_ROUTES = set(json.loads(AUTO_CONTENT.read_text(encoding="utf-8")).get("pages", {}).keys())

# Editorial zero-Amazon pages: MUST keep 0 Amazon links across all passes.
EDITORIAL_ZERO_AMAZON_SLUGS = {
    "fenster-beschlagen-aussen",
    "klimaanlage-mit-heizfunktion",
    "mobile-klimaanlage-ueberwintern",
}

# Pages whose exact Amazon link count / position after measurement is locked by test_conversion_routes.py
# or deploy-getecoback.yml post-deploy check:
LOCKED_COMMERCE_ORDER_SLUGS = {
    "dachgeschoss-kuehlen",
    "trotec-luftentfeuchter-test",
    "richtig-lueften-im-winter",
    "beheizter-waeschestaender",
    "heizdecke-stromverbrauch",
}

# Exact replacement table converting EVERY generic category /s?k= query to either a
# repository-verified /dp/B0... ASIN or a narrow Brand + ExactModel SKU search:
BROAD_QUERY_TO_TARGET: dict[str, tuple[str, str]] = {
    # Dehumidifiers & moisture
    "luftentfeuchter": ("dp", "B0D2Q8DF1M"),
    "luftentfeuchter mit hygrostat": ("dp", "B0D2Q8DF1M"),
    "luftentfeuchter hygrostat": ("dp", "B0D2Q8DF1M"),
    "luftentfeuchter elektrisch leise": ("dp", "B0D2Q8DF1M"),
    "luftentfeuchter 12 liter": ("dp", "B0D2Q8DF1M"),
    "pro breeze luftentfeuchter 12l": ("dp", "B073XPF4JD"),
    "pro breeze pb-06 12l luftentfeuchter": ("dp", "B073XPF4JD"),
    "luftentfeuchter 10 liter": ("dp", "B0DW3WTH21"),
    "meacodry arete one 10l": ("dp", "B0DW3WTH21"),
    "meacodry arete one 12l": ("dp", "B09W36HZC7"),
    "meacodry arete two 12l luftentfeuchter": ("dp", "B0D2Q8DF1M"),
    "meacodry arete one 20l": ("dp", "B093TK2M7F"),
    "comfee mddf-16den7 luftentfeuchter": ("dp", "B07MQ2MFGC"),
    "comfee mddf-16den7-wf": ("dp", "B07MQ2MFGC"),
    "bosch dry 4000 d4000-eu luftentfeuchter": ("dp", "B0DLL2P9ZQ"),
    "bosch dry 4000": ("dp", "B0DLL2P9ZQ"),
    "comfee mddf-20den7": ("dp", "B07KJX6RDK"),
    "comfee mddf 20den7": ("dp", "B07KJX6RDK"),
    "comfee mddf-20den7 luftentfeuchter": ("dp", "B07KJX6RDK"),
    "meacodry arete one 25l": ("dp", "B09477NMMJ"),
    "meaco arete one 25l": ("dp", "B09477NMMJ"),
    "trotec ttk 26 e": ("dp", "B07BQTMKXG"),
    "trotec ttk 27 e": ("dp", "B0DQQ8GQFS"),
    "trotec ttk 30 e": ("dp", "B08P4YM7KP"),
    "trotec ttk 32 e": ("dp", "B087CSSVP9"),
    "trotec ttk 53 e": ("dp", "B08T9HDMCZ"),
    "trotec ttk 53 e luftentfeuchter": ("dp", "B08T9HDMCZ"),
    "trotec ttk 54 e": ("dp", "B06Y5H2G9L"),
    "trotec ttk 66 e": ("dp", "B06Y5PTJFN"),
    "trotec ttk 72 e": ("dp", "B01HMPAJS8"),
    "trotec ttk 75 e": ("dp", "B00FJ6DJLM"),
    "trotec ttk 90 e": ("dp", "B00EJJGSMC"),
    "trotec ttk 95 e": ("dp", "B088SZCVZJ"),
    "trotec ttk 96 e": ("dp", "B01ABVH0R8"),
    "trotec ttr 57 e adsorptionsluftentfeuchter": ("dp", "B07KQ7XJ43"),
    "meaco dd8l pro": ("dp", "B0FB9QG6M8"),
    "meaco dd8l junior": ("dp", "B085D9N28F"),
    "meaco dd8l junior adsorptionsentfeuchter": ("dp", "B085D9N28F"),
    "luftentfeuchter 20 liter": ("dp", "B07KJX6RDK"),
    "luftentfeuchter 25 liter": ("dp", "B09477NMMJ"),
    "luftentfeuchter 30 liter": ("dp", "B09477NMMJ"),
    "luftentfeuchter keller": ("dp", "B085D9N28F"),
    "raumentfeuchter granulat nachfüll": ("sku", "Ceresit Aero 360 Nachfülltabs 450g"),
    "luftentfeuchter granulat": ("sku", "Wenko Feuchtigkeitskiller 1000g 50270100"),
    "luftentfeuchter granulat wohnmobil": ("sku", "Pingi Auto Entfeuchter LV-A300"),
    "luftentfeuchter granulat nachfuellpack": ("sku", "Ceresit Aero 360 Nachfülltabs 450g"),
    "dehumidifier basement drain hose": ("sku", "Comfee Kondensatschlauch 12mm MDDF"),
    "luftentfeuchter keller ablaufschlauch": ("sku", "Trotec Kondensatschlauch 10mm TTK"),
    "kondensatschlauch luftentfeuchter": ("sku", "Trotec Kondensatschlauch 10mm TTK"),
    # Hygrometers & thermometers
    "thermopro tp50 thermo hygrometer": ("dp", "B0G1M6TKD4"),
    "temppro tp50 thermo hygrometer": ("dp", "B0G1M6TKD4"),
    "thermopro tp357 bluetooth hygrometer": ("dp", "B093PT1NL1"),
    "temppro tp357 bluetooth hygrometer": ("dp", "B093PT1NL1"),
    "govee h5075 bluetooth thermo hygrometer": ("dp", "B086YX1MKB"),
    "switchbot meter plus thermometer hygrometer": ("dp", "B09QBR7XJD"),
    "hygrometer innen": ("dp", "B09T3K8HFN"),
    "hygrometer innen digital": ("dp", "B09T3K8HFN"),
    "hygrometer luftfeuchtigkeit innen": ("dp", "B09T3K8HFN"),
    "thermo hygrometer min max": ("dp", "B09T3K8HFN"),
    "hygrometer innen min max": ("dp", "B000JG2RAG"),
    "hygrometer innen aussen taupunkt": ("dp", "B000JG2RAG"),
    "thermometer innen außen": ("sku", "TFA Dostmann 30.3054.10 Funk-Thermometer"),
    "thermometer infrarot oberfläche": ("sku", "Bosch UniversalTemp Infrarot-Thermometer 0603683100"),
    "infrarot thermometer": ("sku", "Bosch UniversalTemp Infrarot-Thermometer 0603683100"),
    # Power meters, smart plugs & timers
    "brennenstuhl primera-line pm 231 e 1506600": ("dp", "B007459MH6"),
    "energiekostenmessgerät steckdose": ("dp", "B007459MH6"),
    "strommessgeraet steckdose": ("dp", "B007459MH6"),
    "strommessgerät steckdose": ("dp", "B007459MH6"),
    "strommessgeraet kwh": ("dp", "B007459MH6"),
    "wlan steckdose zeitschaltuhr": ("sku", "TP-Link Tapo P110 WLAN Steckdose"),
    "smart home steckdose messfunktion": ("sku", "TP-Link Tapo P110 WLAN Steckdose"),
    "smart home steckdose": ("sku", "TP-Link Tapo P110 WLAN Steckdose"),
    "zeitschaltuhr digital": ("sku", "Brennenstuhl Primera-Line DT IP44 1507500"),
    "zeitschaltuhr": ("sku", "Brennenstuhl Primera-Line DT IP44 1507500"),
    "schaltbare steckdosenleiste": ("sku", "Brennenstuhl Eco-Line 6-fach 1159540376"),
    "steckdosenleiste schaltbar": ("sku", "Brennenstuhl Eco-Line 6-fach 1159540376"),
    "led lichterkette timer": ("sku", "Konstsmide LED Lichterkette Timer 3693-103"),
    # Heating, blankets, thermostats, seals
    "infrarotheizung": ("dp", "B0BWFPKH28"),
    "infrarotheizung 600 watt": ("dp", "B0BWFPKH28"),
    "infrarotheizung mit thermostat": ("dp", "B0BWFPKH28"),
    "infrarotheizung set": ("dp", "B0BWFPKH28"),
    "infrarot heizpanel": ("dp", "B0BWFPKH28"),
    "könighaus p600 eco 600 w infrarotheizung": ("dp", "B0BWFPKH28"),
    "könighaus p600 eco 600 w": ("dp", "B0BWFPKH28"),
    "könighaus p600 eco": ("dp", "B0BWFPKH28"),
    "koenighaus p600 eco 600 w": ("dp", "B0BWFPKH28"),
    "koenighaus p600 eco": ("dp", "B0BWFPKH28"),
    "infrarotheizung 1000 watt": ("sku", "Könighaus P1000 Eco 1000 W Infrarotheizung"),
    "infrarotheizung 1500 watt": ("sku", "Könighaus P1200 Eco 1200 W Infrarotheizung"),
    "infrarotheizung 2000 watt": ("sku", "Trotec IR 2000 S Infrarot-Heizstrahler"),
    "infrarot heizstrahler werkstatt wandmontage": ("sku", "Trotec IR 2000 S Infrarot-Heizstrahler"),
    "infrarotheizung bad": ("sku", "Könighaus Infrarot Spiegelheizung 450W"),
    "spiegelheizung bad": ("sku", "Könighaus Infrarot Spiegelheizung 450W"),
    "handtuchheizkörper elektrisch": ("sku", "Könighaus Infrarot Badheizkörper 600W"),
    "infrarotheizung bild": ("sku", "Könighaus Bildheizung 600W"),
    "infrarotheizung deckenmontage": ("sku", "Könighaus Decken-Infrarotheizung 600W"),
    "infrarotheizung standgerät": ("sku", "Könighaus Standfüße P600 Infrarotheizung"),
    "infrarotheizung mit standfuß": ("sku", "Könighaus Standfüße P600 Infrarotheizung"),
    "steckdosen thermostat heizung": ("dp", "B0193J499Q"),
    "steckdosenthermostat infrarotheizung": ("dp", "B0193J499Q"),
    "frostwächter thermostat": ("sku", "Stiebel Eltron CK 20 Trend LCD Frostwächter"),
    "heizkörperthermostat programmierbar": ("dp", "B0G2T5J493"),
    "fritz smart thermo 302 20003120": ("dp", "B0G2T5J493"),
    "avm fritz!dect 302": ("dp", "B0G2T5J493"),
    "homematic ip heizkörperthermostat evo hmip-etrv-e": ("dp", "B08YDVCBY9"),
    "tado smartes heizkörper thermostat x starter kit bridge x": ("dp", "B0CWPHPNFG"),
    "tado smartes heizkörper thermostat x": ("dp", "B0CWPGN3YG"),
    "bosch heizkörper thermostat ii +m": ("dp", "B0DHGSL6FC"),
    "danfoss ra rav ravl metall adapter m30x1.5": ("dp", "B0H9Y22N91"),
    "heizkörper reflektorfolie": ("sku", "tesamoll Heizkörper-Reflexionsfolie 05490"),
    "heizdecke abschaltautomatik": ("dp", "B08KB3FHGH"),
    "heizdecke abschaltautomatik waschbar": ("dp", "B08KB3FHGH"),
    "beurer hd 75 nordic wärmezudecke": ("dp", "B08KB3FHGH"),
    "waermeunterbett abschaltautomatik": ("dp", "B0CMD7HVS2"),
    "beurer ub 60 wärmeunterbett 60w": ("dp", "B0CMD7HVS2"),
    "miody faltbarer fußwärmer untertisch infrarot heizpaneel": ("dp", "B08F9Y5369"),
    "mi-heat schreibtisch fußwärmer faltbar 260w": ("dp", "B08F9Y5369"),
    "heizkissen abschaltautomatik": ("sku", "Beurer HK Comfort Heizkissen 100W"),
    "fusswaermer elektrisch": ("sku", "Beurer FW 20 Cosy Fußwärmer"),
    "beheizte sitzauflage": ("sku", "Beurer HK 49 Cosy Heizgürtel Sitzwärmer"),
    "beheizte weste akku": ("sku", "Bosch Heated Vest GHV 12+18V XA"),
    "heizlüfter 300 watt": ("dp", "B0CFXXBS9R"),
    "heizlüfter thermostat": ("dp", "B005HGD9J6"),
    "heizlüfter thermostat timer": ("dp", "B07H9KN99Q"),
    "heizlüfter stromsparend": ("dp", "B005HGD9J6"),
    "heizluefter energiesparend thermostat": ("dp", "B005HGD9J6"),
    "heizlüfter thermostat stromsparend": ("dp", "B005HGD9J6"),
    "heizluefter keramik": ("sku", "Midea NTH20-17BR Keramik Heizlüfter"),
    "heizluefter badezimmer": ("dp", "B0CFXSMGZD"),
    "heizstrahler innen stufen": ("dp", "B00MFEHQJ2"),
    "rowenta instant comfort aqua so6510": ("dp", "B00MFEHQJ2"),
    "fensterdichtung profil": ("dp", "B0CL9R5CHL"),
    "tesamoll p-profil gummidichtung 05395": ("dp", "B0CL9R5CHL"),
    "fenster isolierfolie wärme": ("sku", "tesamoll Thermo Cover Fenster-Isolierfolie 05430"),
    "türdichtung zugluftstopper": ("sku", "tesamoll Comfort Türdichtschiene 05422"),
    "zugluftstopper tuer": ("sku", "tesamoll Doppel-Zugluftstopper 05418"),
    "thermovorhang verdunkelung": ("sku", "Deconovo Thermovorhang Verdunkelung Ösen"),
    "thermo verdunkelungsrollo": ("sku", "Lichtblick Thermo-Rollo Klemmfix"),
    "thermo rollo verdunkelung": ("sku", "Lichtblick Thermo-Rollo Klemmfix"),
    "thermo rollo hitzeschutz fenster aussen": ("sku", "VELUX Hitzeschutz-Markise MHL"),
    # Laundry & household
    "waermepumpentrockner": ("dp", "B0F48L5SF7"),
    "beheizter wäscheständer timer": ("sku", "Adler AD 7821 beheizter Wäscheständer"),
    "waeschestaender klappbar": ("sku", "Leifheit Pegasus 180 Solid Classic 81514"),
    "waeschestaender standtrockner": ("sku", "Leifheit Pegasus 180 Solid Classic 81514"),
    "sparduschkopf": ("sku", "hansgrohe Pulsify S 105 EcoSmart 24121000"),
    "duschabzieher abzieher dusche": ("sku", "Wenko Duschabzieher Mola 22580100"),
    "sanitär silikon schimmelresistent": ("sku", "Ceresit Sanitärsilikon CS 25"),
    "silikonfuge erneuern set": ("sku", "Ceresit Fugenglätter & Entferner Set"),
    "schimmelentferner chlorfrei": ("sku", "Mellerud Schimmel Vernichter Aktivsauerstoff 2001001606"),
    "zitronensäure entkalker haushalt": ("sku", "Heitmann Reine Citronensäure Pulver 350g"),
    "zitronensäure pulver entkalken": ("sku", "Heitmann Reine Citronensäure Pulver 350g"),
    "wasserwaage": ("sku", "Stabila Wasserwaage Type 70 30cm 02281"),
    "wasserwaage klein": ("sku", "Stabila Pocket Electric 17775"),
    # Portable AC, fans, air purifiers & summer maintenance
    "tragbare klimaanlage": ("dp", "B07NC5CP6F"),
    "mobile klimaanlage": ("dp", "B07NC5CP6F"),
    "mobiles klimagerät": ("dp", "B07NC5CP6F"),
    "tragbare klimaanlage leise": ("dp", "B0F3XL6LK6"),
    "mobile klimaanlage leise": ("dp", "B0F3XL6LK6"),
    "de'longhi pinguino gentlejet pac ap98": ("dp", "B0F3XL6LK6"),
    "de longhi pinguino gentlejet pac ap98": ("dp", "B0F3XL6LK6"),
    "pinguino gentlejet pac ap98": ("dp", "B0F3XL6LK6"),
    "pac ap98": ("dp", "B0F3XL6LK6"),
    # Keep Schmidbauer Hybrid Pro 600 W & Midea NTH20-17BR as honest exact-model searches
    # (never map to Könighaus B0BWFPKH28 or Stadler Form Anna B005HGD9J6).
    "tragbare klimaanlage energieeffizient": ("dp", "B07NC5CP6F"),
    "tragbare klimaanlage 9000 btu": ("dp", "B07KJYD1ZP"),
    "mobile klimaanlage günstig": ("dp", "B07KJYD1ZP"),
    "comfee mobile klimaanlage": ("dp", "B07KJYD1ZP"),
    "klarstein mobile klimaanlage 12000 btu": ("dp", "B08VWSP8FW"),
    "klarstein mobile klimaanlage": ("dp", "B08VWSP8FW"),
    "klimaanlage mit heizfunktion": ("dp", "B08VWSP8FW"),
    "klimaanlage mit timer": ("dp", "B08VWSP8FW"),
    "split klimaanlage ohne installation": ("sku", "Midea PortaSplit Split-Klimaanlage"),
    "mobile klimaanlage camping": ("sku", "Eurom AC 2401 Camping-Klimaanlage"),
    "dachklimaanlage wohnmobil": ("sku", "Dometic FreshJet 2200 Dachklimaanlage"),
    "mini klimaanlage 12v": ("sku", "Dometic CoolAir RTX 1000"),
    "turmventilator": ("dp", "B0D95ZFVGJ"),
    "turmventilator kindersicherung": ("dp", "B0D95ZFVGJ"),
    "ventilator": ("dp", "B0D1VSHCWV"),
    "ventilator leise": ("dp", "B0D1VSHCWV"),
    "leiser ventilator": ("dp", "B0D1VSHCWV"),
    "leiser ventilator schlafzimmer": ("dp", "B0D1VSHCWV"),
    "leiser ventilator kinderzimmer": ("dp", "B0D1VSHCWV"),
    "leiser tischventilator": ("dp", "B0D1VSHCWV"),
    "usb ventilator leise": ("dp", "B0D1VSHCWV"),
    "standventilator": ("sku", "Rowenta Turbo Silence Extreme VU5690"),
    "standventilator leise": ("sku", "Rowenta Turbo Silence Extreme VU5690"),
    "deckenventilator": ("sku", "Westinghouse Bendan 7255740 Deckenventilator"),
    "campingventilator": ("dp", "B0D1VSHCWV"),
    "campingventilator 12v": ("dp", "B0D1VSHCWV"),
    "auto ventilator 12v": ("sku", "Heyner AeroFan PRO 12V 544100"),
    "luftkühler": ("sku", "Klarstein Maxfresh Luftkühler 10028189"),
    "luftkuehler": ("sku", "Klarstein Maxfresh Luftkühler 10028189"),
    "luftkühler mit wasser": ("sku", "Klarstein Maxfresh Luftkühler 10028189"),
    "mobiler luftkühler leise": ("sku", "Klarstein Maxfresh Luftkühler 10028189"),
    "antikalk luftkühler": ("sku", "Stadler Form Antikalk-Kartusche A-110"),
    "kühlakku luftkühler": ("sku", "Campingaz Freez Pack M20 Kühlakkus"),
    "filtermatte zuschnitt luftkühler": ("sku", "Swirl Universal Dunstfilter Zuschnitt"),
    "luftreiniger hepa": ("dp", "B08L73QL1V"),
    "luftbefeuchter baby": ("sku", "Beurer LB 200 Luftbefeuchter 10069"),
    "klimaanlage fensterabdichtung": ("sku", "HOOMEE Universal Fensterabdichtung 400cm HO-400"),
    "klimaanlage fensterabdichtung klett": ("sku", "HOOMEE Universal Fensterabdichtung 400cm HO-400"),
    "fensterabdichtung mobile klimaanlage klett": ("sku", "HOOMEE Universal Fensterabdichtung 400cm HO-400"),
    "fensterabdichtung klimaanlage klett": ("sku", "HOOMEE Universal Fensterabdichtung 400cm HO-400"),
    "fensterabdichtung mobile klimaanlage": ("sku", "HOOMEE Universal Fensterabdichtung 400cm HO-400"),
    "portable air conditioner window seal kit": ("sku", "HOOMEE Universal Window Seal 400cm HO-400"),
    "window seal kit casement skylight": ("sku", "HOOMEE Dachfenster Abdichtung 400cm"),
    "fensterabdichtung dachfenster klimaanlage": ("sku", "HOOMEE Dachfenster Abdichtung 400cm"),
    "dachfenster abdichtung klimaanlage": ("sku", "HOOMEE Dachfenster Abdichtung 400cm"),
    "klimaanlage türabdichtung abluftschlauch": ("sku", "HOOMEE Türabdichtung Klimaanlage 210x90cm"),
    "fensterabluftdüse kippfenster": ("sku", "Trotec AirLock 100 Fensterabdichtung"),
    "kippfenster abluft panel klimaanlage": ("sku", "Eurom Window Way Out Fensterabdichtung"),
    "fensterdichtung schaumstoffband": ("sku", "tesamoll Schaumstoff Dichtungsband Fenster"),
    "hohlkammerplatte zuschnitt": ("sku", "Röhm Hohlkammerplatte Zuschnitt"),
    "abluftschlauch adapter verbinder": ("sku", "Trotec Abluftschlauch-Adapter 150mm"),
    "abluftschlauch adapter klimaanlage 150mm": ("sku", "Trotec Abluftschlauch-Adapter 150mm"),
    "klimaanlage abluftschlauch 150mm": ("sku", "Trotec Abluftschlauch 150mm 6m"),
    "abluftschlauch verlängerung klimaanlage": ("sku", "Trotec Abluftschlauch 150mm Verbinder"),
    "isolierschlauch mobile klimaanlage": ("sku", "HOOMEE Abluftschlauch Isolierung 150mm"),
    "klimaanlage ersatzfilter universal": ("sku", "Swirl Aktivkohle Universal-Filtermatte"),
    "ersatzfilter klimaanlage": ("sku", "Swirl Aktivkohle Universal-Filtermatte"),
    "filtermatte zuschnitt klimaanlage": ("sku", "Swirl Aktivkohle Universal-Filtermatte"),
    "klimaanlagen reiniger schaum verdampfer": ("sku", "Liqui Moly Klimaanlagen-Reiniger 4087"),
    "klimaanlage reiniger": ("sku", "Liqui Moly Klimaanlagen-Reiniger 4087"),
    "klimaanlagen reiniger schaum": ("sku", "Liqui Moly Klimaanlagen-Reiniger 4087"),
    "klimaanlagen reiniger spray": ("sku", "Liqui Moly Klimaanlagen-Reiniger 4087"),
    "hygienespray klimaanlage": ("sku", "Liqui Moly Klimaanlagen-Reiniger 4087"),
    "air conditioner coil cleaner": ("sku", "Liqui Moly Klimaanlagen-Reiniger 4087"),
    "lamellenkamm kühlrippen bürste": ("sku", "Rothenberger Lamellenkamm Rofrost"),
    "antivibrationsmatte klimaanlage": ("sku", "Bauknecht Antivibrationsmatte Wpro SKA303"),
    "kondensatpumpe klimaanlage": ("sku", "Sauermann Kondensatpumpe SI-27"),
    "kondensatschlauch mobile klimaanlage": ("sku", "Trotec Kondensatschlauch 12mm"),
    "kondensatschlauch klimaanlage": ("sku", "Trotec Kondensatschlauch 12mm"),
    "kondenswasserschlauch klimaanlage": ("sku", "Trotec Kondensatschlauch 12mm"),
    "abdeckhaube klimagerät": ("sku", "Comfee Schutzhülle Mobile Klimaanlage"),
    "alu klebeband hitzebeständig": ("sku", "tesa Aluminiumband 50mm 56223"),
    "acrylglas platte zuschnitt": ("sku", "Röhm Plexiglas XT Platte 4mm"),
    "magnetband selbstklebend": ("sku", "GAUDER Magnetband selbstklebend 3m"),
    "xps platte": ("sku", "Austrotherm XPS TOP 30mm Dämmplatte"),
    "xps platte zuschnitt": ("sku", "Austrotherm XPS TOP 30mm Dämmplatte"),
    "hitzeschutzfolie fenster": ("sku", "3M Sonnenschutzfolie Prestige 70"),
    "sonnenschutzfolie fenster": ("sku", "3M Sonnenschutzfolie Prestige 70"),
    "sonnensegel": ("sku", "Floracord Sonnensegel HDPE 3x3m"),
    "sonnenschutz balkon": ("sku", "Songmics Klemmmarkise GSA202G"),
    "balkon markise": ("sku", "Songmics Klemmmarkise GSA202G"),
    "ampelschirm": ("sku", "Schneider Sonnenschirm Rhodos Twist"),
    "aussenrollo": ("sku", "VELUX Hitzeschutz-Markise MHL"),
    "auto sonnenschutz frontscheibe": ("sku", "Heyner SunShade Pro Frontscheibe 515300"),
    "sonnenschutz seitenscheibe auto": ("sku", "Britax Römer EZ-Cling Sonnenschutz 2000024189"),
    "thermomatte wohnmobil aussen": ("sku", "Hindermann Thermomatte Fahrerhaus Fiat Ducato"),
    "kühlmatte hund": ("sku", "Trixie Kühlmatte 90x50cm 28686"),
    "kühlweste hund": ("sku", "Ruffwear Swamp Cooler Hundekühlweste"),
    "trinkbrunnen katze": ("sku", "Catit Flower Fountain 43742W"),
    # Exact repository-verified product-catalog & PortaSplit / N90 direct /dp/ mappings
    "stadler form anna keramik heizlüfter": ("dp", "B005HGD9J6"),
    "stadler form anna": ("dp", "B005HGD9J6"),
    "stadler form anna big": ("dp", "B07H9KN99Q"),
    "stadler form sam little": ("dp", "B0CFXXBS9R"),
    "stadler form sam": ("dp", "B0CFXSMGZD"),
    "bosch wqg235d00 waermepumpentrockner": ("dp", "B0BK547HL7"),
    "bosch wqg235d00": ("dp", "B0BK547HL7"),
    "bosch wth83v03": ("dp", "B0BK557YJG"),
    "bosch wqg241001": ("dp", "B0F48L5SF7"),
    "bosch air 4000": ("dp", "B0B5D7H7VP"),
    "beurer lr 401": ("dp", "B0BPRX68XV"),
    "stadler form roger little": ("dp", "B08XKMR87X"),
    "trotec bn30 steckdosenthermostat": ("dp", "B0193J499Q"),
    "trotec bn30 steckdosen thermostat": ("dp", "B0193J499Q"),
    "trotec bn30": ("dp", "B0193J499Q"),
    "tfa thermo-hygrometer 30.5055.01": ("dp", "B09T3K8HFN"),
    "tfa dostmann 30.5055.01": ("dp", "B09T3K8HFN"),
    "tfa exacto 30.5047.54": ("dp", "B07KJPBDFS"),
    "tfa comfort control 30.5011": ("dp", "B000JG2RAG"),
    "midea portasplit original 4048164116478": ("dp", "B0D3PP64JS"),
    "midea portasplit 4048164116478": ("dp", "B0D3PP64JS"),
}
BROAD_QUERY_TO_TARGET_CF: dict[str, tuple[str, str]] = {
    k.casefold(): v for k, v in BROAD_QUERY_TO_TARGET.items()
}

# Known brand tokens demonstrating an existing query is already Brand + ExactSKU
KNOWN_BRAND_TOKENS = {
    "aeg", "adler", "austrotherm", "avm", "bauknecht", "beurer", "bosch", "braun",
    "brennenstuhl", "britax", "campingaz", "catit", "ceresit", "clima", "comfee",
    "danfoss", "de'longhi", "delonghi", "deconovo", "dometic", "domo", "dreame",
    "eurom", "floracord", "fritz", "gauder", "govee", "hansgrohe", "heitmann",
    "heyner", "hindermann", "homematic", "hoomee", "kaercher", "kärcher", "kasa",
    "klarstein", "koenighaus", "könighaus", "konstsmide", "leifheit", "levoit",
    "lichtblick", "liqui", "meaco", "meacodry", "meacofan", "mellerud", "midea",
    "miele", "mi-heat", "miody", "ninja", "philips", "pingi", "pro", "remko", "roborock",
    "roehm", "röhm", "rothenberger", "rowenta", "ruffwear", "sauermann",
    "schmidbauer", "schneider", "severin", "songmics", "stabila", "stadler",
    "stiebel", "suntec", "swirl", "switchbot", "tado", "tapo", "tefal", "temppro", "tesa",
    "tesamoll", "tfa", "thermopro", "tineco", "tp-link", "trixie", "trotec",
    "velux", "wenko", "westinghouse", "3m",
}

# Hero 30-second Kurz-Auswahl configurations by winter page topic
HERO_GROUPS = {
    "heating_compare": (
        "Kurz-Auswahl: Heizlüfter, Infrarot & Zonenwärme direkt vergleichen",
        [
            ("ir600", "Infrarot mit Thermostat (600 W)", ["600 W Infrarotpaneel", "Inkl. Steckdosenthermostat", "Schaltet am Sollwert ab"]),
            ("stadler-anna", "Kurzzeit-Heizlüfter mit Thermostat", ["1.200 / 2.000 W PTC-Keramik", "Integriertes Raumthermostat", "Nur für kurze Einsätze (nicht Bad)"]),
            ("hd75", "~60–100 W statt 2.000-W-Dauerlauf", ["~60–100 W Körperwärme", "6 Heizstufen · waschbar", "3h-Abschaltautomatik"]),
        ],
    ),
    "dehum_living": (
        "Kurz-Auswahl: Passende Leistungsklasse nach Raumtemperatur",
        [
            ("meaco-two-12", "Empfehlung: Wohnzimmer & Wäsche", ["136 W bei 20 °C / 60 % RH", "5,40 L/24h realer Entzug", "2,5-L-Tank & Wäschemodus"]),
            ("meaco-one-12", "Leise Kompakt-Klasse (Schlafzimmer)", ["151–165 W Aufnahme", "35–38 dB(A) leiser Lauf", "2,5-L-Tank & 6h-Wäscheprogramm"]),
            ("dd8l-junior", "Für kalte Keller unter 12 °C", ["Adsorption ohne Kompressor", "ca. 8 L/24h auch bei 5–12 °C", "330 / 650 W + Schlauchanschluss"]),
        ],
    ),
    "dehum_cellar": (
        "Kurz-Auswahl: Keller- & Camper-Entfeuchter nach Raumtemperatur",
        [
            ("dd8l-junior", "Unter 12 °C: Keller & Camper (Landstrom)", ["Adsorption ohne Kompressor", "ca. 8 L/24h bei 5–12 °C", "330 / 650 W · Schlauchanschluss"]),
            ("meaco-two-12", "Keller ab 12–15 °C (10-°C-Prüfwert)", ["111 W bei 10 °C / 60 % RH (1,97 L/24h)", "136 W bei 20 °C / 60 % RH", "Sparsamer Kompressorbetrieb"]),
            ("meaco-one-20", "Große Räume ab 12–15 °C (4,8-L-Tank)", ["3,4 L/24h bei 10 °C / 60 % RH", "8,5 L/24h bei 20 °C / 60 % RH", "216 W · Dauerablauf möglich"]),
        ],
    ),
    "ir_mould_compare": (
        "Kurz-Auswahl: Kalte Wand temperieren vs. Raumfeuchte entziehen",
        [
            ("ir600", "Wandzone gezielt temperieren (600 W)", ["600 W Infrarotpaneel", "Inkl. Steckdosenthermostat", "Schaltet am Sollwert ab"]),
            ("meaco-two-12", "Feuchte aktiv entziehen (136 W)", ["5,40 L/24h bei 20 °C / 60 % RH", "136 W mit Hygrostat", "Zieht Wasser aus der Raumluft"]),
            ("tfa-comfort-control-305011", "Taupunkt & Schimmelgrenze messen", ["Direkte Taupunkt-Anzeige (°C)", "Min-/Max-Speicher & Alarm", "Vor jedem Gerätekauf prüfen"]),
        ],
    ),
    "btu_quick_pick": (
        "Kurz-Auswahl nach BTU-Klasse (direkt zum geprüften Modell)",
        [
            ("comfee-mpph-09crn7", "9.000 BTU/h (2,6 kW · kleine Räume)", ["Monoblock mit R290-Kältemittel", "Für Schlaf- & Arbeitszimmer", "Abluftschlauch-Abdichtung prüfen"]),
            ("delonghi-n90", "9.800 BTU/h · Silent-Modus", ["50–52 dB(A) Schalldruck (Datenblatt)", "Kompakte Wohnraum-Klasse", "R290 · ohne Außengerät"]),
            ("klarstein-12k", "12.000 BTU/h (größere Räume)", ["Modell 10034664 · starke Klasse", "App-Steuerung & Timer", "Abluftschlauch-Abdichtung einplanen"]),
        ],
    ),
    "portasplit_alt": (
        "Kurz-Auswahl: Geprüfte Alternativen ohne Außengerät (sofort vergleichbar)",
        [
            ("delonghi-ap98", "Leiser Premium-Monoblock", ["11.500 BTU/h · GentleJet-Luftstrom", "Kein Außengerät vor dem Fenster", "R290 · Timer & Fernbedienung"]),
            ("delonghi-n90", "Monoblock mit Silent-Modus", ["9.800 BTU/h Kühlleistung", "Kompakte Wohnraum-Klasse", "R290 · sofort ohne Halterung"]),
            ("klarstein-12k", "Stärkere 12.000-BTU-Klasse", ["12.000 BTU/h für größere Räume", "App-Steuerung & Timer", "Abluftschlauch-Abdichtung einplanen"]),
        ],
    ),
    "cooling_sleep": (
        "Kurz-Auswahl fürs Schlafzimmer: erst leise Luft & Feuchte, dann Kühlgerät",
        [
            ("stadler-peter-p018", "Leiser Turmventilator mit Timer", ["6 Stufen · Schwenkfunktion", "1–7h-Abschalt-Timer · Fernbedienung", "Stromsparend für die ganze Nacht"]),
            ("meaco-two-12", "Bei schwüler Nachtluft (136 W)", ["5,40 L/24h bei 20 °C / 60 % RH", "Entzieht Schwüle statt nur Luft zu bewegen", "2,5-L-Tank & Abschalt-Hygrostat"]),
            ("delonghi-n90", "Echte Kühlung ohne Bohren (9.800 BTU/h)", ["Silent-Modus · 50–52 dB(A) Datenblatt", "R290 · ohne Außengerät", "Abluftschlauch-Abdichtung einplanen"]),
        ],
    ),
    "laundry": (
        "Kurz-Auswahl: Wäsche trocknen ohne Schimmelrisiko",
        [
            ("meaco-two-12", "Empfehlung: Wohnzimmer & Wäsche", ["136 W bei 20 °C / 60 % RH", "6h-Wäsche-Abschaltprogramm", "2,5-L-Tank + Schlauchoption"]),
            ("meaco-one-20", "Große Familienladungen (4,8-L-Tank)", ["216 W Aufnahme · ≤40 dB(A)", "8,5 L/24h bei 20 °C / 60 % RH", "Seltener Tank leeren"]),
            ("comfee-mddf20", "Preisbewusste 20L-Standardklasse", ["3,0-L-Tank & Hygrostat", "46–49 dB(A) · Timer", "Auto-Restart nach Strompause"]),
        ],
    ),
    "thermostat": (
        "Kurz-Auswahl: Smarte Heizkörperthermostate nach vorhandener Zentrale",
        [
            ("fritz-302", "Empfehlung: FRITZ!Box vorhanden", ["DECT ULE ohne Extra-Bridge", "E-Paper-Display · M30 × 1,5", "Ab FRITZ!OS 6.83 einsatzbereit"]),
            ("tado-x-starter", "Neustart mit Matter & Thread", ["Starter Kit inkl. Bridge X", "USB-C-Akku statt Einwegbatterien", "6 Ventiladapter im Paket"]),
            ("homematic-ip-evo", "Kompakt-Lösung für Schlafzimmer", ["Besonders leiser Schrittmotor", "M30 × 1,5 + Danfoss-RA-Adapter", "Für Homematic IP Access Point"]),
        ],
    ),
    "personal_warmth": (
        "Kurz-Auswahl: Gezielte Zonenwärme statt 2.000-W-Heizlüfter",
        [
            ("hd75", "Empfehlung: Homeoffice & Sofa", ["~60–100 W Körperwärme", "6 Heizstufen · waschbar", "3h-Abschaltautomatik"]),
            ("desk-ir-panel", "Kompakt-Lösung unterm Schreibtisch", ["260 W Bein- & Fußwärme", "3 Heizstufen · faltbar", "Kippschutz & Timer-Abschaltung"]),
            ("ir600", "Fester Sitzplatz mit Thermostat (600 W)", ["600 W Infrarotpaneel", "Inkl. Steckdosenthermostat", "Schaltet am Sollwert ab"]),
        ],
    ),
    "window_seal": (
        "Kurz-Auswahl: Zugluft stoppen & Raumklima überwachen",
        [
            ("tesamoll-p-profil", "Empfehlung: Fensterfugen 2–5 mm", ["EPDM-Hohlprofil selbstklebend", "Für 2–5 mm gemessenes Spaltmaß", "Entwässerungsschlitze freilassen"]),
            ("tp50", "Feuchte nach dem Abdichten prüfen", ["Temperatur & % RH im Blick", "24h-Min-/Max-Speicher", "Vermeidet unbemerkte Kondensation"]),
            ("fritz-302", "Heizkörper zeitgesteuert absenken", ["DECT-ULE für FRITZ!Box", "Fenster-offen-Erkennung", "M30 × 1,5 Standardgewinde"]),
        ],
    ),
    "measure_hygro": (
        "Kurz-Auswahl: Präzise Messgeräte für Feuchte & Stromverbrauch",
        [
            ("tp50", "Kompakt-Lösung: Sofort-Anzeige", ["Temperatur & relative Feuchte", "24h-Min-/Max-Werte", "Aufsteller & Magnetrückseite"]),
            ("govee-h5075", "Empfehlung: Bluetooth-Langzeitkurve", ["App-Verlauf & CSV-Export", "Taupunkt-Anzeige für Keller", "Erkennt nächtliche Feuchtespitzen"]),
            ("pm-231-e", "Steckdosen-Stromkosten real messen", ["Watt, kWh & Euro-Tarifanzeige", "Erfasst Taktung & Standby", "Brennenstuhl Art. 1506600"]),
        ],
    ),
}

# Exact SSR output of components/DealerSupplierCheckBanner.tsx (placed strictly in bottom commercial zone)
DEALER_BANNER_HTML = (
    '<!--EB_PLAN_C_BANNER--><div class="eb-plan-c-zone">'
    '<aside id="ecoback-b2b-art41-supplier-check" lang="de" aria-labelledby="ecoback-b2b-art41-supplier-check-heading" '
    'style="background-color:#F0FDF4;border:2px solid #065F46;border-radius:16px;padding:18px 20px;color:#0F172A;'
    'font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;line-height:1.5;">'
    '<div style="display:flex;flex-direction:column;gap:12px;">'
    '<div style="display:inline-flex;align-self:flex-start;align-items:center;gap:6px;background-color:#DCFCE7;'
    'color:#065F46;border:1px solid #065F46;border-radius:9999px;padding:4px 12px;font-size:0.75rem;font-weight:700;letter-spacing:0.02em;">'
    '<span>EU-Batterieverordnung (EU) 2023/1542 · Pflicht ab 18.02.2027</span></div>'
    '<h2 id="ecoback-b2b-art41-supplier-check-heading" style="margin:0;font-size:1.08rem;font-weight:800;color:#0F172A;line-height:1.35;">'
    'Für Solarteure, E-Bike-Händler &amp; Importeure: Art. 41 EU-Batteriepass Lieferanten-BOM-Check (1–10 Marken kostenlos prüfen)</h2>'
    '<p style="margin:0;font-size:0.9rem;color:#1E293B;">Vermeiden Sie Zollstopps, Verkaufsverbote und §&nbsp;14-BFSG-Abmahnrisiken bei '
    'Heimspeichern (&gt;2&nbsp;kWh) und LMT-E-Bike-Akkus: Prüfen Sie Ihre Lieferanten-Stückliste vor Bestellfreigabe ohne Login '
    'und ohne serverseitigen E-Mail-Versand (§&nbsp;7 UWG-konform).</p>'
    '<div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px;margin-top:2px;">'
    '<a href="https://siteready.agiscorecard.com/de/lieferanten-batteriepass-check?utm_source=getecoback&amp;utm_medium=b2b_banner&amp;utm_campaign=art41_bom_check&amp;icp=PLAN_C_IMPORTER" '
    'rel="noopener" style="display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 18px;'
    'border-radius:10px;background-color:#065F46;color:#FFFFFF;font-weight:700;font-size:0.9rem;text-decoration:none;">'
    'Lieferanten-BOM jetzt kostenlos auf Art. 41 prüfen →</a>'
    '<span style="font-size:0.78rem;color:#334155;">Inkl. dreisprachiger PO-Anforderungsvorlage (DE / EN / ZH) &amp; PDF-Bestellzusatz</span>'
    '</div></div></aside></div><!--/EB_PLAN_C_BANNER-->'
)

WINTER_BRIDGE_HTML = (
    '<!--EB_WINTER_BRIDGE--><aside class="eb-winter-bridge" aria-label="Aktuelle Winter-Entscheidungshilfen">'
    '<strong>❄️ Winter-Check: Mit Klimagerät heizen, Feuchte senken &amp; Stromkosten prüfen</strong>'
    '<div class="eb-winter-bridge-links">'
    '<a href="/guide/klimaanlage-mit-heizfunktion.html#heizkosten-klimaanlage-gas">Klima-Heizfunktion vs. Gas &amp; Strom (COP) →</a>'
    '<a href="/guide/luftentfeuchter-ratgeber.html">Kondenswasser &amp; 10-°C-Keller Entfeuchter →</a>'
    '<a href="/waeschetrockner-oder-luftentfeuchter.html">Wäsche-Stromkosten-Rechner →</a>'
    '<a href="/guide/homeoffice-warm-bleiben.html">60-W-Zonenwärme im Homeoffice →</a>'
    '</div></aside><!--/EB_WINTER_BRIDGE-->'
)

CATEGORY_MATRICES: dict[str, tuple[str, list[tuple[str, str, str, str]]]] = {
    "kategorie/heizen.html": (
        "Schnellvergleich Heizen: Welche Frage willst du zuerst klären?",
        [
            ("Schreibtisch & Homeoffice", "60–600 W gezielt statt 2.000-W-Raumheizung", "/guide/homeoffice-warm-bleiben.html", "Homeoffice-Plan öffnen →"),
            ("Heizkörper-Thermostat", "Gewinde (M30 / Danfoss) & Zentrale prüfen", "/guide/smarte-heizkoerperthermostate-lohnen-sich.html#thermostat-start", "Ventil-Check starten →"),
            ("Heizkosten vergleichen", "Heizlüfter, Infrarot, Klima-COP & Gas rechnen", "/guide/heizkosten-vergleich-rechner.html", "Vergleichsrechner öffnen →"),
            ("Klima zum Zuheizen", "Wann sich Split-COP gegen Gas rechnet", "/guide/klimaanlage-mit-heizfunktion.html#heizkosten-klimaanlage-gas", "COP-Rechner prüfen →"),
        ],
    ),
    "kategorie/luftqualitaet.html": (
        "Schnellvergleich nach Feuchte-Situation (ohne Konto)",
        [
            ("Keller unter 12 °C", "Kompressor vs. Adsorption bei 10 °C prüfen", "/guide/luftentfeuchter-keller.html", "Keller-Check öffnen →"),
            ("Wäsche im Winter", "Trockner gegen Entfeuchter je Ladung rechnen", "/waeschetrockner-oder-luftentfeuchter.html", "Wäsche-Rechner öffnen →"),
            ("Fenster beschlagen", "Innen- & Außentaupunkt gegen kalte Wand prüfen", "/guide/fenster-beschlagen-innen.html", "Kondenswasser-Check →"),
            ("Ersatzfilter & Beutel", "Typenschild mit Original-Teilenummer abgleichen", "/ersatzfilter.html#finder", "Ersatzfilter-Finder →"),
        ],
    ),
    "kategorie/energie-sparen.html": (
        "Direkt zu den Strom- & Energie-Rechnern",
        [
            ("Gerätestrom berechnen", "Watt, Laufzeit & deinen kWh-Tarif einsetzen", "/guide/stromkosten-rechner.html", "Stromkosten-Rechner →"),
            ("Börsenstrom live prüfen", "Stündliche EPEX-Preise & Haushaltstarif vergleichen", "/guide/strompreis-radar.html", "Börsenstrom öffnen →"),
            ("Zugluft an Fenstern", "Spaltmaß messen, bevor Dichtband gekauft wird", "/guide/fenster-zugluft-mietwohnung.html", "Zugluft-Check →"),
            ("Duschen & Warmwasser", "Durchfluss & Sparbrause im eigenen Haushalt rechnen", "/guide/duschen-kosten-rechner.html", "Duschkosten-Rechner →"),
        ],
    ),
    "kategorie/klimaanlagen.html": (
        "Ganzjahres-Check: Sommer-BTU & Winter-Heizfunktion",
        [
            ("BTU nach Raumgröße", "Kühlleistung ehrlich für deinen Raum berechnen", "/rechner.html", "BTU-Rechner öffnen →"),
            ("Im Winter mit Klima heizen", "Split-COP gegen Gas- & Direktstrom vergleichen", "/guide/klimaanlage-mit-heizfunktion.html#heizkosten-klimaanlage-gas", "Heizfunktion rechnen →"),
            ("Dachgeschoss kühlen", "Hitzeschutz von außen vor Gerätekauf prüfen", "/guide/dachgeschoss-kuehlen.html", "Dachgeschoss-Check →"),
            ("Winter-Alternative Feuchte", "Schwüle & Kondenswasser im Winter gezielt senken", "/guide/luftentfeuchter-ratgeber.html", "Entfeuchter-Ratgeber →"),
        ],
    ),
}


def render_category_matrix(rel_path: str) -> str:
    spec = CATEGORY_MATRICES.get(rel_path)
    if not spec:
        return ""
    heading, rows = spec
    cards = "".join(
        f'<div class="eb-cat-card">'
        f'<strong>{escape(title)}</strong>'
        f'<span>{escape(desc)}</span>'
        f'<a href="{escape(href, quote=True)}">{escape(cta)}</a>'
        f'</div>'
        for title, desc, href, cta in rows
    )
    return (
        '<!--EB_CAT_MATRIX--><section class="eb-cat-matrix" aria-label="Entscheidungsmatrix">'
        f'<div class="eb-cat-matrix-h" role="heading" aria-level="2">{escape(heading)}</div>'
        f'<div class="eb-cat-grid">{cards}</div>'
        '</section><!--/EB_CAT_MATRIX-->'
    )


def slug_from_url(url: str) -> str:
    u = urlsplit(url)
    m_dp = re.search(r"/dp/(B0[A-Z0-9]{8})", u.path, re.I)
    if m_dp:
        asin = m_dp.group(1).upper()
        for pid, p in PRODUCTS.items():
            if p.get("asin") == asin:
                return pid
        return asin.lower()
    qs = parse_qs(u.query)
    k = (qs.get("k") or [""])[0].strip()
    if k:
        for pid, p in PRODUCTS.items():
            if p["query"].casefold() == k.casefold():
                return pid
        s = re.sub(r"[^a-z0-9]+", "-", k.lower()).strip("-")
        return s[:48] or "amazon-sku"
    return "amazon-help"


def normalize_amazon_url(raw_href: str) -> str:
    href = unescape(raw_href).strip()
    u = urlsplit(href)
    host = (u.hostname or "").lower()
    if host not in ("amazon.de", "www.amazon.de"):
        return raw_href

    # Convert Prime bounty or empty search to verified Thermo-Hygrometer or exact SKU
    if u.path.startswith("/amazonprime"):
        return f"https://www.amazon.de/dp/B09T3K8HFN?tag={TAG}"

    if u.path.startswith("/gp/help/"):
        qs = parse_qs(u.query)
        node_id = (qs.get("nodeId") or ["201909010"])[0]
        return f"https://www.amazon.de/gp/help/customer/display.html?nodeId={node_id}&tag={TAG}"

    m_dp = re.search(r"/dp/(B0[A-Z0-9]{8})", u.path, re.I)
    if m_dp:
        return f"https://www.amazon.de/dp/{m_dp.group(1).upper()}?tag={TAG}"

    qs = parse_qs(u.query)
    k_raw = " ".join((qs.get("k") or [""])[0].split())
    k_low = k_raw.casefold()

    if k_low in BROAD_QUERY_TO_TARGET_CF:
        kind, val = BROAD_QUERY_TO_TARGET_CF[k_low]
        if kind == "dp":
            return f"https://www.amazon.de/dp/{val}?tag={TAG}"
        return f"https://www.amazon.de/s?k={quote_plus(val.strip())}&tag={TAG}"

    # Never silently hijack unrelated queries (e.g. window seal panels) to a hygrometer ASIN.
    return f"https://www.amazon.de/s?k={quote_plus(k_raw)}&tag={TAG}"


def standardize_anchor_tags(html: str) -> str:
    def repl(match: re.Match[str]) -> str:
        tag_str = match.group(0)
        href_m = re.search(r'\bhref=(["\'])(.*?)\1', tag_str, re.I | re.S)
        if not href_m:
            # Still strip any noreferrer on non-href anchors
            return re.sub(r'\brel=(["\'])([^"\']*)\1', lambda rm: _clean_rel(rm.group(2), False), tag_str, flags=re.I)

        q_char, orig_href = href_m.group(1), href_m.group(2)
        plain_href = unescape(orig_href).strip()
        is_amz_de = bool(re.match(r"^https?://(?:www\.)?amazon\.de(?:/|$)", plain_href, re.I))
        is_any_amz = bool(re.match(r"^https?://(?:www\.)?amazon\.[a-z.]{2,8}(?:/|$)", plain_href, re.I))

        if is_amz_de:
            norm_url = normalize_amazon_url(plain_href)
            escaped_url = escape(norm_url, quote=True)
            # Determine slot
            slot_m = re.search(r'\bdata-slot=["\']([^"\']+)["\']', tag_str, re.I)
            raw_slot = (slot_m.group(1).lower() if slot_m else "")
            if raw_slot in ("hero", "calc", "card", "inline"):
                slot = raw_slot
            elif "hero" in raw_slot or "data-eb-tp" in tag_str or "eb-sc-" in tag_str:
                slot = "hero"
            elif "inline" in raw_slot or "accessory" in raw_slot:
                slot = "inline"
            elif "calc" in raw_slot:
                slot = "calc"
            else:
                slot = "card"

            slug_m = re.search(r'\bdata-slug=["\']([^"\']+)["\']', tag_str, re.I)
            slug = slug_m.group(1) if slug_m else slug_from_url(norm_url)

            # Self-heal legacy baked-in mislabels so unverified models never point to a different model's ASIN.
            if slug == "de-longhi-pinguino-pac-ex105" and "/dp/B0F3XL6LK6" in norm_url:
                norm_url = f"https://www.amazon.de/s?k=De%27Longhi+Pinguino+PAC+EX105&tag={TAG}"
                escaped_url = escape(norm_url, quote=True)
            elif slug.startswith("schmidbauer-hybrid-pro") and "/dp/B0BWFPKH28" in norm_url:
                norm_url = f"https://www.amazon.de/s?k=Schmidbauer+Hybrid+Pro+600+W+Infrarotheizung&tag={TAG}"
                escaped_url = escape(norm_url, quote=True)
            elif slug.startswith("midea-nth20") and "/dp/B005HGD9J6" in norm_url:
                norm_url = f"https://www.amazon.de/s?k=Midea+NTH20-17BR+Heizl%C3%BCfter&tag={TAG}"
                escaped_url = escape(norm_url, quote=True)

            # Remove old attributes we are standardizing
            cleaned = re.sub(r'\s+\b(?:href|rel|target|data-affiliate-event|data-store-tag|data-slot|data-aff-slot|data-slug)=(["\']).*?\1', "", tag_str, flags=re.I | re.S)
            attrs = (
                f' href="{escaped_url}" target="_blank" rel="sponsored nofollow noopener"'
                f' data-affiliate-event="affiliate_outbound_click" data-store-tag="{TAG}"'
                f' data-slot="{escape(slot, quote=True)}" data-slug="{escape(slug, quote=True)}"'
            )
            return cleaned[:-1] + attrs + ">"

        if is_any_amz:
            # Non-DE Amazon markets: enforce rel="sponsored nofollow noopener" (0 noreferrer)
            if re.search(r"\brel=", tag_str, re.I):
                tag_str = re.sub(r'\brel=(["\'])([^"\']*)\1', 'rel="sponsored nofollow noopener"', tag_str, flags=re.I)
            else:
                tag_str = tag_str[:-1] + ' rel="sponsored nofollow noopener">'
            return tag_str

        # Non-Amazon links: ensure zero noreferrer anywhere
        if re.search(r"\bnoreferrer\b", tag_str, re.I):
            tag_str = re.sub(r'\brel=(["\'])([^"\']*)\1', lambda rm: _clean_rel(rm.group(2), False), tag_str, flags=re.I)
        return tag_str

    scripts: list[str] = []

    def _stash_script(m: re.Match[str]) -> str:
        scripts.append(m.group(0))
        return f"__EB_SCRIPT_BLOCK_{len(scripts) - 1}__"

    stashed = re.sub(r"<script\b[^>]*>.*?</script>", _stash_script, html, flags=re.I | re.S)
    rewritten = re.sub(r"<a\b[^>]*>", repl, stashed, flags=re.I | re.S)
    for idx, block in enumerate(scripts):
        rewritten = rewritten.replace(f"__EB_SCRIPT_BLOCK_{idx}__", block)
    return rewritten


def _clean_rel(rel_val: str, is_sponsored: bool) -> str:
    tokens = [t for t in rel_val.split() if t.lower() != "noreferrer"]
    if is_sponsored:
        return 'rel="sponsored nofollow noopener"'
    if not tokens:
        tokens = ["noopener"]
    elif "noopener" not in [t.lower() for t in tokens]:
        tokens.append("noopener")
    return f'rel="{" ".join(tokens)}"'


def clean_uwg_and_friction_copy(html: str, rel_path: str) -> str:
    # 0. Fix misleading Prime anchor copy whose href is normalized to verified TFA 30.5055.01 (/dp/B09T3K8HFN)
    html = re.sub(
        r'<p>Eilig im Winter\?\s*Prime-Versand für berechtigte Artikel lässt sich mit dem\s*'
        r'<a\b[^>]*href=["\']https?://(?:www\.)?amazon\.de/(?:amazonprime\?[^"\']*|dp/B09T3K8HFN\?[^"\']*)["\'][^>]*>'
        r'Amazon Prime-Gratiszeitraum \*</a>\s*testen;\s*Bedingungen und Lieferzeit nennt Amazon\.</p>',
        '<p>Erst Temperatur &amp; Luftfeuchte am Messpunkt prüfen: '
        '<a class="eb-sc-bounty" href="https://www.amazon.de/dp/B09T3K8HFN?tag=getecoback-21" '
        'target="_blank" rel="sponsored nofollow noopener" '
        'data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" '
        'data-slot="hero" data-slug="tfa-thermohygro-30505501">'
        'TFA Dostmann Thermo-Hygrometer 30.5055.01 auf Amazon.de prüfen *</a> '
        '(Basiswert vor jedem Gerätekauf).</p>',
        html,
        flags=re.I | re.S,
    )

    # 0b. Self-heal legacy wrong-product B09T3K8HFN (TFA Thermo-Hygrometer) links on non-hygrometer rows/CTAs.
    if rel_path == "guide/fensterabdichtung-selber-bauen.html":
        html = re.sub(
            r'(<strong>Hohlkammerplatte</strong>\s*\(alternativ Acrylglas\)\s*<a\b[^>]*?href=")https://www\.amazon\.de/dp/B09T3K8HFN\?tag=getecoback-21("[^>]*?data-slug=")b09t3k8hfn(")',
            r'\1https://www.amazon.de/s?k=R%C3%B6hm+Hohlkammerplatte+Zuschnitt&amp;tag=getecoback-21\2roehm-hohlkammerplatte-zuschnitt\3',
            html,
            flags=re.I,
        )
        html = re.sub(
            r'(<strong>Schaumstoff-Dichtungsband</strong>\s*<a\b[^>]*?href=")https://www\.amazon\.de/dp/B09T3K8HFN\?tag=getecoback-21("[^>]*?data-slug=")b09t3k8hfn(")',
            r'\1https://www.amazon.de/s?k=tesamoll+Schaumstoff+Dichtungsband+Fenster&amp;tag=getecoback-21\2tesamoll-schaumstoff-dichtungsband-fenster\3',
            html,
            flags=re.I,
        )
        html = re.sub(
            r'(<a\b[^>]*?href=")https://www\.amazon\.de/dp/B09T3K8HFN\?tag=getecoback-21("[^>]*?data-slug=")b09t3k8hfn("[^>]*?>Hohlkammerplatten\s*→</a>)',
            r'\1https://www.amazon.de/s?k=R%C3%B6hm+Hohlkammerplatte+Zuschnitt&amp;tag=getecoback-21\2roehm-hohlkammerplatte-zuschnitt\3',
            html,
            flags=re.I,
        )
    elif rel_path == "guide/infrarotheizung-standgeraet.html":
        html = re.sub(
            r'(<a\b[^>]*?href=")https://www\.amazon\.de/dp/B09T3K8HFN\?tag=getecoback-21("[^>]*?data-slug=")b09t3k8hfn("[^>]*?>Infrarotheizung mit Standfuß ansehen\s*→</a>)',
            r'\1https://www.amazon.de/s?k=K%C3%B6nighaus+Standf%C3%BC%C3%9Fe+P600+Infrarotheizung&amp;tag=getecoback-21\2koenighaus-standfuesse-p600-infrarotheizung\3',
            html,
            flags=re.I,
        )

    # 1. Remove Auf YouTube ansehen external escape link
    html = re.sub(
        r'<a\b[^>]*href=["\']https://www\.youtube\.com/shorts/[^"\']+["\'][^>]*>\s*Auf YouTube ansehen\s*</a>',
        "",
        html,
        flags=re.I | re.S,
    )

    # 2. Demote 'Modellquelle öffnen' to subtle folded gray footer copy
    html = re.sub(
        r"<details(\s+data-choice-evidence[^>]*)>\s*<summary>\s*Modellquelle\s+öffnen\s*</summary>",
        r'<details class="eb-source-fold"\1><summary>Hersteller-Datenblatt (technische Quelle)</summary>',
        html,
        flags=re.I,
    )
    html = re.sub(r"Modellquelle\s+öffnen", "Hersteller-Datenblatt", html, flags=re.I)

    # 3. Convert first-screen defensive buyer-deterring copy to positive sizing guidance
    html = html.replace(
        "<h1>Luftfeuchtigkeit messen, ohne vorschnell ein Gerät zu kaufen</h1>",
        "<h1>Luftfeuchtigkeit richtig messen — in 2 Minuten zur passenden Geräteklasse</h1>",
    )
    html = re.sub(
        r",\s*ohne\s+vorschnell\s+ein\s+Gerät\s+zu\s+kaufen",
        " — passende Leistungsklasse statt Fehlkauf finden",
        html,
        flags=re.I,
    )
    html = re.sub(
        r"ohne\s+vorschnell\s+ein\s+Gerät\s+zu\s+kaufen",
        "passende Leistungsklasse statt Überdimensionierung wählen",
        html,
        flags=re.I,
    )

    # 4. Eliminate UWG § 5 high-risk words 'Testsieger' and 'Bester' (preserving URL paths!)
    # Protect href/src/url attributes temporarily before text replacement
    protected: list[str] = []

    def stash_url(m: re.Match[str]) -> str:
        protected.append(m.group(0))
        return f"__EB_URL_TOKEN_{len(protected) - 1}__"

    html = re.sub(
        r'(?:href|src|action)=(["\'])[^"\']*(?:bester-|beste-|testsieger)[^"\']*\1|content=(["\'])https?://[^"\']*(?:bester-|beste-|testsieger)[^"\']*\2|"https?://[^"]*(?:bester-|beste-|testsieger)[^"]*"|"/guide/[^"]*(?:bester-|beste-)[^"]*"',
        stash_url,
        html,
        flags=re.I,
    )

    uwg_replacements = [
        (r"„Testsieger\s*/\s*Stiftung\s+Warentest\s+2026“", "„Werbe-Siegel / angeblicher Prüfsieg 2026“"),
        (r"„?Stiftung\s+Warentest\s+Testsieger[^“<]{0,20}“?", "angebliche Prüfinstitut-Auszeichnungen"),
        (r"„Testsieger“-Seiten", "Werbe-Ranglisten"),
        (r"„Testsieger“-Seite", "Werbe-Rangliste"),
        (r"Testsieger-Versprechen", "Pauschal-Ranglisten"),
        (r"Testsieger-Ruf", "bewährte Laufruhe"),
        (r"Testsieger\s+bei\s+Stiftung\s+Warentest", "Im Prüffeld der Stiftung Warentest"),
        (r"oft\s+Testsieger", "bewährte Ausstattung"),
        (r"\bTestsiegern\b", "Spitzenmodellen"),
        (r"\bTestsiegers\b", "Referenzmodells"),
        (r"\bTestsieger\b", "Prüffeld-Vergleich"),
        (r"„Bester\s+Luftkühler\"", "„Idealer Luftkühler\""),
        (r"Bester\s+Luftkühler", "Luftkühler im Vergleich"),
        (r"\bbester\s+Luftkühler\b", "passender Luftkühler"),
        (r"\bBester\b", "Passender"),
        (r"\bbester\b", "passender"),
        (r"4,1\s+von\s+5\s+Sterne[n]?", "gemischte Käuferrückmeldungen"),
    ]
    for pat, rep in uwg_replacements:
        html = re.sub(pat, rep, html)

    for idx, val in enumerate(protected):
        html = html.replace(f"__EB_URL_TOKEN_{idx}__", val)

    # 5. Clean any remaining .pr / .price € badges (including nested spans on en/index.html or fuer-betriebe.html)
    html = re.sub(
        r'(<(?:div|span)\b[^>]*class=["\'](?:pr|price)["\'][^>]*>)(?:(?!</(?:div|span)>).)*(?:€|&euro;|EUR)(?:(?!</(?:div|span)>).)*(</(?:div|span)>)',
        lambda m: m.group(1) + ("Check current price" if rel_path.startswith("en/") else "Aktuelle Konditionen auf Anfrage" if rel_path == "fuer-betriebe.html" else "Tagespreis auf Amazon.de prüfen") + m.group(2),
        html,
        flags=re.I | re.S,
    )
    return html


MOBILE_JUMP_BY_SLUG: dict[str, tuple[str, str, str, str]] = {
    "index": ("#eb-hometool", "↓ Zum Haus-Rechner", "meaco-two-12", "136-W-Entfeuchter prüfen *"),
    "was-bedeutet-btu": ("#eb-sizer", "↓ Zum BTU-Rechner", "comfee-mpph-09crn7", "9.000 BTU prüfen *"),
    "schmidbauer-infrarotheizung-test": ("#modelle", "↓ Wattklassen & Vergleich", "pm-231-e", "kWh-Messer PM 231 E *"),
    "bei-hitze-schlafen": ("#eb-sizer", "↓ Zum BTU-Rechner", "stadler-peter-p018", "Turmventilator prüfen *"),
    "heizung-20-qm": ("#eb-models", "↓ Alle 5 Modelle (20 m²)", "ir600", "600 W Paneel prüfen *"),
    "infrarotheizung-watt-rechner": ("#watt-rechner-raumgroesse-und-daemmung-eingeben", "↓ Zum Watt-Rechner", "ir600", "600 W Paneel prüfen *"),
    "heizluefter-stromverbrauch": ("#eb-heater-cost", "↓ Zum Kostenrechner", "stadler-anna", "Heizlüfter prüfen *"),
    "homeoffice-warm-bleiben": ("#entscheidung", "↓ 4-Schritte-Check", "hd75", "100-W-Wärmedecke prüfen *"),
    "waesche-trocknen-wohnung": ("#eb-moisture-choice", "↓ Zum Feuchte-Check", "meaco-two-12", "136-W-Entfeuchter prüfen *"),
}


def render_kurz_auswahl(group_key: str, slug: str = "") -> str:
    heading, rows = HERO_GROUPS[group_key]
    cards_html = []
    for pid, badge, specs in rows:
        p = PRODUCTS[pid]
        lis = "".join(f"<li>{escape(s)}</li>" for s in specs)
        source_url = p.get("source") or ""
        fold = (
            f'<details class="eb-source-fold"><summary>Hersteller-Datenblatt</summary>'
            f'<a href="{escape(source_url, quote=True)}" target="_blank" rel="noopener">{escape(p["name"])}</a></details>'
            if source_url
            else ""
        )
        cards_html.append(
            f'<div class="eb-kurz-card">'
            f'<div><span class="eb-kurz-badge">{escape(badge)}</span>'
            f'<strong>{escape(p["name"])}</strong>'
            f'<ul class="eb-kurz-specs">{lis}</ul></div>'
            f'<div><a class="eb-amz-btn" href="{escape(p["amazonUrl"], quote=True)}" target="_blank" '
            f'rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" '
            f'data-store-tag="{TAG}" data-slot="hero" data-slug="{escape(pid, quote=True)}">'
            f"{escape(HERO_CTA)}</a>{fold}</div>"
            f"</div>"
        )
    mjump_html = ""
    if slug in MOBILE_JUMP_BY_SLUG:
        j_href, j_label, j_pid, j_cta = MOBILE_JUMP_BY_SLUG[slug]
        jp = PRODUCTS[j_pid]
        mjump_html = (
            '<div class="eb-kurz-mjump">'
            f'<a class="eb-kurz-mjump-calc" href="{escape(j_href, quote=True)}">{escape(j_label)}</a>'
            f'<a class="eb-kurz-mjump-dp" href="{escape(jp["amazonUrl"], quote=True)}" target="_blank" '
            f'rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" '
            f'data-store-tag="{TAG}" data-slot="hero" data-slug="{escape(j_pid, quote=True)}">'
            f"{escape(j_cta)}</a>"
            "</div>"
        )
    if group_key == "btu_quick_pick":
        tco_bridge = (
            '<p class="eb-kurz-disc" style="margin-top:6px">'
            '<a href="#eb-sizer" style="font-weight:700;color:#0f4c81">'
            '→ BTU nach Raumgröße berechnen'
            '</a> · '
            '<a href="/guide/heizkosten-vergleich-rechner.html" style="font-weight:700;color:#0f4c81">'
            'Winter-Heizkosten vergleichen →'
            '</a> · '
            '<a href="/guide/klimaanlage-mit-heizfunktion.html#worauf-beim-kauf-achten" style="font-weight:700;color:#0f4c81">'
            'Klima-Heizfunktion prüfen →'
            '</a></p>'
        )
    elif group_key == "cooling_sleep":
        tco_bridge = (
            '<p class="eb-kurz-disc" style="margin-top:6px">'
            '<a href="#eb-sizer" style="font-weight:700;color:#0f4c81">'
            '→ BTU-Bedarf für dein Schlafzimmer berechnen'
            '</a> · '
            '<a href="/guide/stromkosten-rechner.html" style="font-weight:700;color:#0f4c81">'
            'Ventilator-Stromkosten pro Nacht →'
            '</a> · '
            '<a href="/guide/klimaanlage-vs-luftkuehler.html" style="font-weight:700;color:#0f4c81">'
            'Klimaanlage vs. Luftkühler →'
            '</a></p>'
        )
    elif group_key in ("dehum_living", "dehum_cellar", "laundry", "measure_hygro"):
        tco_bridge = (
            '<p class="eb-kurz-disc" style="margin-top:6px">'
            '<a href="/feuchte-entfeuchtung.html" style="font-weight:700;color:#0f4c81">'
            '→ 3-Jahres-Stromkosten (10 °C vs. 20 °C) &amp; DIN-4108-2-Taupunkt live gegenrechnen'
            '</a> · '
            '<a href="/guide/luftentfeuchter-dauerbetrieb-stromkosten.html" style="font-weight:700;color:#0f4c81">'
            'Stromverbrauch im Dauerbetrieb →'
            '</a></p>'
        )
    elif group_key in ("heating_compare", "portasplit_alt"):
        tco_bridge = (
            '<p class="eb-kurz-disc" style="margin-top:6px">'
            '<a href="/guide/heizkosten-vergleich-rechner.html" style="font-weight:700;color:#0f4c81">'
            '→ Heizkosten-Vergleichsrechner (444 € Direktstrom vs. 148 € Klima-COP)'
            '</a> · '
            '<a href="/guide/infrarotheizung-watt-rechner.html" style="font-weight:700;color:#0f4c81">'
            'Infrarot Watt- &amp; Stromverbrauch →'
            '</a> · '
            '<a href="/guide/klimaanlage-mit-heizfunktion.html#worauf-beim-kauf-achten" style="font-weight:700;color:#0f4c81">'
            'Klima-Heizfunktion prüfen →'
            '</a></p>'
        )
    elif group_key == "ir_mould_compare":
        tco_bridge = (
            '<p class="eb-kurz-disc" style="margin-top:6px">'
            '<a href="/guide/infrarotheizung-watt-rechner.html" style="font-weight:700;color:#0f4c81">'
            '→ Infrarotheizung Stromverbrauch &amp; Watt-Bedarf rechnen'
            '</a> · '
            '<a href="/guide/luftentfeuchter-dauerbetrieb-stromkosten.html" style="font-weight:700;color:#0f4c81">'
            'Luftentfeuchter Stromverbrauch vergleichen →'
            '</a></p>'
        )
    else:
        tco_bridge = ""
    extra_attr = ' data-btu-quick-pick="1"' if group_key == "btu_quick_pick" else ""
    disc_text = (
        "Anzeige · Affiliate-Links — für dich derselbe Preis."
        if group_key == "btu_quick_pick"
        else HERO_DISC
    )
    return (
        f'<!--EB_KURZ_AUSWAHL--><section class="eb-kurz-auswahl"{extra_attr} aria-label="Kurz-Auswahl in 30 Sekunden">'
        '<div class="eb-kurz-head">'
        f'<div class="eb-kurz-h2" role="heading" aria-level="2">{escape(heading)}</div>'
        '<span class="eb-kurz-kicker">30-Sekunden Kurz-Auswahl · Anzeige</span>'
        "</div>"
        f"{mjump_html}"
        f'<div class="eb-kurz-grid">{"".join(cards_html)}</div>'
        f'<p class="eb-kurz-disc">{escape(disc_text)}</p>'
        f"{tco_bridge}"
        "</section><!--/EB_KURZ_AUSWAHL-->"
    )


def render_inline_accessory(pid: str, callout_title: str, callout_text: str) -> str:
    p = PRODUCTS[pid]
    return (
        f'<!--EB_INLINE_ACC:{pid}--><div class="eb-inline-acc">'
        f'<div class="eb-inline-acc-body"><strong>{escape(callout_title)} — {escape(p["name"])}</strong>'
        f"<span>{escape(callout_text)}</span></div>"
        f'<a class="eb-amz-btn" href="{escape(p["amazonUrl"], quote=True)}" target="_blank" '
        f'rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" '
        f'data-store-tag="{TAG}" data-slot="inline" data-slug="{escape(pid, quote=True)}">'
        f"{escape(HERO_CTA)}</a>"
        f'<p class="eb-inline-acc-disc">Anzeige · {escape(HERO_DISC)}</p>'
        f"</div><!--/EB_INLINE_ACC:{pid}-->"
    )


def classify_winter_hero(rel_path: str, slug: str) -> str | None:
    if (
        ("/" + rel_path) in EVIDENCE_ONLY_ROUTES
        or slug in LOCKED_COMMERCE_ORDER_SLUGS
        or slug in EDITORIAL_ZERO_AMAZON_SLUGS
    ):
        return None
    if slug == "was-bedeutet-btu":
        return "btu_quick_pick"
    if slug == "midea-portasplit-ausverkauft-alternativen":
        return "portasplit_alt"
    if slug == "bei-hitze-schlafen":
        return "cooling_sleep"
    if slug == "infrarotheizung-gegen-schimmel":
        return "ir_mould_compare"
    if (
        slug
        in (
            "heizkosten-vergleich-rechner",
            "schmidbauer-infrarotheizung-test",
            "koenighaus-p600-eco-infrarotheizung-test",
            "infrarotheizung-ratgeber",
            "infrarotheizung-watt-rechner",
            "heizluefter-stromsparend",
            "heizluefter-stromverbrauch",
            "stromkosten-rechner",
        )
        or re.fullmatch(r"heizung-\d+-qm", slug)
    ):
        return "heating_compare"
    if rel_path in ("index.html", "winter-energiesparen.html"):
        return "dehum_living"
    if rel_path == "waeschetrockner-oder-luftentfeuchter.html" or slug == "waesche-trocknen-wohnung":
        return "laundry"
    if slug in ("luftentfeuchter-keller", "wohnmobil-feuchtigkeit-winter", "schimmel-im-keller-entfernen", "meaco-dd8l-junior-test"):
        return "dehum_cellar"
    if (
        slug
        in (
            "luftentfeuchter-ratgeber",
            "luftentfeuchter-gegen-schimmel",
            "schimmel-am-fenster",
            "fenster-beschlagen-innen",
            "luftfeuchtigkeit-senken",
            "schimmel-bad-fugen",
            "schimmel-kleiderschrank",
            "schimmel-wand-kommt-wieder",
        )
        or re.fullmatch(r"luftentfeuchter-\d+-qm", slug)
    ):
        return "dehum_living"
    if slug in (
        "luftfeuchtigkeit-richtig-messen",
        "lichterkette-stromkosten",
        "strom-sparen-haushalt",
        "strompreis-radar",
        "stromvergleich-check",
        "duschen-kosten-rechner",
        "luftentfeuchter-dauerbetrieb-stromkosten",
    ):
        return "measure_hygro"
    if slug in ("smarte-heizkoerperthermostate-lohnen-sich", "heizkoerper-wird-nicht-warm", "nachtabsenkung-heizung"):
        return "thermostat"
    if slug in ("fenster-zugluft-mietwohnung", "thermovorhang-ratgeber", "fensterabdichtung-selber-bauen"):
        return "window_seal"
    if slug in (
        "homeoffice-warm-bleiben",
        "infrarotheizung-badezimmer",
        "infrarotheizung-decke-oder-wand",
        "infrarotheizung-garage",
        "infrarotheizung-standgeraet",
        "infrarotheizung-thermostat",
        "heizkosten-senken-als-mieter",
    ):
        return "personal_warmth"
    return None


def is_legacy_summer_guide(rel_path: str, slug: str) -> bool:
    if not rel_path.startswith("guide/"):
        return False
    if ("/" + rel_path) in EVIDENCE_ONLY_ROUTES:
        return False
    return bool(
        re.search(
            r"klimaanlage|kuehl|hitz|btu|ventilator|luftkuehler|portasplit|pinguino|epicooler|abluftschlauch|fensterabdichtung-klimaanlage|dachgeschoss-kuehlen|pc-ueberhitzt|auto-bei-hitze",
            slug,
        )
    )


EN_LEAK_HERO_JUMP_HTML = (
    '<!--EB_EN_LEAK_HERO--><div class="eb-en-leak-hero" style="margin:12px 0 4px;padding:10px 12px;background:rgba(255,255,255,0.12);border:1px solid rgba(255,255,255,0.28);border-radius:10px;display:flex;flex-wrap:wrap;align-items:center;gap:8px;">'
    '<a href="#eb-en-leak-fix" style="display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:8px 13px;border-radius:8px;background:#ffffff;color:#0a4d7a;font-weight:800;font-size:13.5px;text-decoration:none;flex:1 1 170px;text-align:center;">↓ 60-Sec Leak Check &amp; Parts</a>'
    '<a href="https://www.amazon.de/dp/B07KJYD1ZP?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="hero" data-slug="comfee-mpph-09crn7" style="display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:8px 13px;border-radius:8px;background:#f59e0b;color:#1a2733;font-weight:800;font-size:13.5px;text-decoration:none;flex:1 1 190px;text-align:center;">Self-Evaporating 9,000 BTU AC (Amazon.de) *</a>'
    '<span style="flex:1 1 100%;font-size:11.5px;color:rgba(255,255,255,0.88);">Ad · * Affiliate link (same price for you)</span>'
    '</div><!--/EB_EN_LEAK_HERO-->'
)

EN_LEAK_ACCESSORY_HTML = (
    '<!--EB_EN_LEAK_ACC--><section id="eb-en-leak-fix" class="eb-en-leak-acc" aria-label="3-Step Portable AC Leak Diagnostic & Replacement Parts" '
    'style="background:#f8fbff;border:1.5px solid #bfdbfe;border-radius:12px;padding:14px 16px;margin:14px 0 18px;font-size:14px;line-height:1.5;">'
    '<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px;margin-bottom:8px;">'
    '<div style="font-weight:800;color:#0a4d7a;font-size:15px;">Cracked Pan or Daily Tank Overflow? Verified Direct Models &amp; Fix Parts</div>'
    '<span style="font-size:11.5px;font-weight:700;color:#475569;background:#e2e8f0;padding:2px 8px;border-radius:999px;">Ad · Affiliate Links</span></div>'
    '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin-bottom:12px;">'
    '<div style="background:#fff;border:1.5px solid #93c5fd;border-radius:9px;padding:10px 12px;display:flex;flex-direction:column;justify-content:space-between;">'
    '<div><strong style="display:block;color:#0f172a;margin-bottom:3px;">Self-Evaporating 9,000 BTU · Comfee MPPH-09CRN7</strong>'
    '<span style="display:block;color:#475569;font-size:12.5px;margin-bottom:8px;">Sling-evaporates condensate out the exhaust hose; direct EU model page.</span></div>'
    '<a href="https://www.amazon.de/dp/B07KJYD1ZP?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="hero" data-slug="comfee-mpph-09crn7" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:44px;background:#d97706;color:#fff;font-weight:700;padding:8px 12px;border-radius:7px;text-decoration:none;font-size:13px;">Check Comfee 9,000 BTU (Amazon.de) *</a></div>'
    '<div style="background:#fff;border:1.5px solid #93c5fd;border-radius:9px;padding:10px 12px;display:flex;flex-direction:column;justify-content:space-between;">'
    '<div><strong style="display:block;color:#0f172a;margin-bottom:3px;">Quiet Bedroom Pick · De&#x27;Longhi PAC N90 ECO Silent</strong>'
    '<span style="display:block;color:#475569;font-size:12.5px;margin-bottom:8px;">9,800 BTU R290 monobloc with no-drip condensate recycling.</span></div>'
    '<a href="https://www.amazon.de/dp/B07NC5CP6F?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="hero" data-slug="delonghi-n90" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:44px;background:#d97706;color:#fff;font-weight:700;padding:8px 12px;border-radius:7px;text-decoration:none;font-size:13px;">Check De&#x27;Longhi N90 (Amazon.de) *</a></div>'
    '<div style="background:#fff;border:1.5px solid #93c5fd;border-radius:9px;padding:10px 12px;display:flex;flex-direction:column;justify-content:space-between;">'
    '<div><strong style="display:block;color:#0f172a;margin-bottom:3px;">High Humidity Only? 136 W MeacoDry Arete Two 12L</strong>'
    '<span style="display:block;color:#475569;font-size:12.5px;margin-bottom:8px;">Dedicated dehumidifier with hose port uses ~80% less power than AC dry mode.</span></div>'
    '<a href="https://www.amazon.de/dp/B0D2Q8DF1M?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="hero" data-slug="meaco-two-12" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:44px;background:#0a4d7a;color:#fff;font-weight:700;padding:8px 12px;border-radius:7px;text-decoration:none;font-size:13px;">Check Meaco 12L Dehumidifier *</a></div>'
    '</div>'
    '<p style="margin:0 0 8px;color:#334155;font-size:13px;font-weight:700;">DIY Fix Parts (US &amp; EU Storefronts — check floor tilt &amp; rubber plug first):</p>'
    '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;">'
    '<div style="background:#fff;border:1px solid #cbd5e1;border-radius:9px;padding:10px 12px;">'
    '<strong style="display:block;color:#0f172a;margin-bottom:3px;">1. Check 1–2° tilt: Pocket Spirit Level</strong>'
    '<span style="display:block;color:#475569;font-size:12.5px;margin-bottom:8px;">Stops condensation overflowing the internal pan edge.</span>'
    '<a href="https://www.amazon.com/s?k=Stabila+29103+Pocket+Level&amp;tag=ecoback0d-20" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="inline" data-slug="stabila-29103-us" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:44px;background:#d97706;color:#fff;font-weight:700;padding:8px 12px;border-radius:7px;text-decoration:none;font-size:13px;margin:0 6px 6px 0;">Amazon.com (US) *</a>'
    '<a href="https://www.amazon.de/s?k=Stabila+Pocket+Electric+17775&amp;tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="inline" data-slug="stabila-pocket-electric-17775" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:44px;background:#fff;color:#0a4d7a;border:1px solid #93c5fd;font-weight:700;padding:8px 12px;border-radius:7px;text-decoration:none;font-size:13px;margin:0 0 6px 0;">Amazon.de (EU) *</a></div>'
    '<div style="background:#fff;border:1px solid #cbd5e1;border-radius:9px;padding:10px 12px;">'
    '<strong style="display:block;color:#0f172a;margin-bottom:3px;">2. Continuous gravity drain: 1/2&quot; (12 mm) Hose</strong>'
    '<span style="display:block;color:#475569;font-size:12.5px;margin-bottom:8px;">Measure your upper dehumidifying port O.D. (commonly 12 mm / 1/2 in or 3/5 in).</span>'
    '<a href="https://www.amazon.com/s?k=1%2F2+inch+ID+clear+vinyl+condensate+drain+tubing&amp;tag=ecoback0d-20" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="inline" data-slug="condensate-hose-half-inch-us" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:44px;background:#d97706;color:#fff;font-weight:700;padding:8px 12px;border-radius:7px;text-decoration:none;font-size:13px;margin:0 6px 6px 0;">Amazon.com (US) *</a>'
    '<a href="https://www.amazon.de/s?k=Trotec+Kondensatschlauch+12mm&amp;tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="inline" data-slug="trotec-kondensatschlauch-12mm" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:44px;background:#fff;color:#0a4d7a;border:1px solid #93c5fd;font-weight:700;padding:8px 12px;border-radius:7px;text-decoration:none;font-size:13px;margin:0 0 6px 0;">Amazon.de (EU) *</a></div>'
    '<div style="background:#fff;border:1px solid #cbd5e1;border-radius:9px;padding:10px 12px;">'
    '<strong style="display:block;color:#0f172a;margin-bottom:3px;">3. Upward drain only: Mini Condensate Pump</strong>'
    '<span style="display:block;color:#475569;font-size:12.5px;margin-bottom:8px;">Only needed when no floor drain sits lower than the portable AC port.</span>'
    '<a href="https://www.amazon.com/s?k=Little+Giant+VCMA-15ULS+condensate+pump&amp;tag=ecoback0d-20" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="ecoback0d-20" data-slot="inline" data-slug="little-giant-vcma-15uls-us" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:44px;background:#d97706;color:#fff;font-weight:700;padding:8px 12px;border-radius:7px;text-decoration:none;font-size:13px;margin:0 6px 6px 0;">Amazon.com (US) *</a>'
    '<a href="https://www.amazon.de/s?k=Sauermann+Kondensatpumpe+SI-27&amp;tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="inline" data-slug="sauermann-kondensatpumpe-si-27" style="display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box;min-height:44px;background:#fff;color:#0a4d7a;border:1px solid #93c5fd;font-weight:700;padding:8px 12px;border-radius:7px;text-decoration:none;font-size:13px;margin:0 0 6px 0;">Amazon.de (EU) *</a></div>'
    '</div>'
    '<p style="margin:10px 0 0;padding-top:8px;border-top:1px solid #dbeafe;font-size:12.5px;color:#334155;">'
    '<a href="/en/guide/how-many-btu-do-i-need.html" style="display:inline-flex;align-items:center;min-height:44px;color:#065f46;font-weight:700;text-decoration:none;">Size a replacement unit by room m² (BTU calculator) →</a>'
    '</p></section><!--/EB_EN_LEAK_ACC-->'
)

BTU_TABLE_DP_STRIP_HTML = (
    '<!--EB_BTU_TABLE_DP--><div class="eb-table-dp-strip" role="region" aria-label="Direkt zur geprüften BTU-Klasse">'
    '<div class="eb-table-dp-head"><strong>Passendes Modell zur Tabelle direkt auf Amazon.de prüfen</strong>'
    '<span class="eb-kurz-kicker">Anzeige · Affiliate-Links</span></div>'
    '<div class="eb-table-dp-row">'
    '<a class="eb-table-dp-btn" href="https://www.amazon.de/dp/B07KJYD1ZP?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="card" data-slug="comfee-mpph-09crn7">bis 26 m² (9.000 BTU · 2,6 kW): Comfee MPPH-09CRN7 *</a>'
    '<a class="eb-table-dp-btn" href="https://www.amazon.de/dp/B07NC5CP6F?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="card" data-slug="delonghi-n90">Schlafzimmer Silent (9.800 BTU): De&#x27;Longhi N90 *</a>'
    '<a class="eb-table-dp-btn" href="https://www.amazon.de/dp/B08VWSP8FW?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="card" data-slug="klarstein-12k">bis 35 m² (12.000 BTU · 3,5 kW): Klarstein 12K *</a>'
    '</div><p class="eb-kurz-disc">* Affiliate-Links zu Amazon.de: Für dich ändert sich der Preis nicht.</p></div><!--/EB_BTU_TABLE_DP-->'
)

HEIZUNG_20QM_TABLE_DP_HTML = (
    '<!--EB_20QM_TABLE_DP--><div class="eb-table-dp-strip" role="region" aria-label="20-m²-Modelle direkt vergleichen">'
    '<div class="eb-table-dp-head"><strong>20-m²-Auswahl: Zonenwärme, Kurzzeit-Heizlüfter &amp; Schlafzimmer-Entfeuchter</strong>'
    '<span class="eb-kurz-kicker">Anzeige · Affiliate-Links</span></div>'
    '<div class="eb-table-dp-row">'
    '<a class="eb-table-dp-btn" href="https://www.amazon.de/dp/B0BWFPKH28?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="card" data-slug="ir600">Zonenwärme 600 W + Thermostat: Könighaus P600 Eco *</a>'
    '<a class="eb-table-dp-btn" href="https://www.amazon.de/dp/B005HGD9J6?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="card" data-slug="stadler-anna">Kurzzeit 1,2/2 kW Keramik: Stadler Form Anna *</a>'
    '<a class="eb-table-dp-btn" href="https://www.amazon.de/dp/B0D2Q8DF1M?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="card" data-slug="meaco-two-12">Schlafzimmer-Feuchte senken (136 W): Meaco 12L *</a>'
    '</div><p class="eb-kurz-disc">* Affiliate-Links zu Amazon.de: Für dich ändert sich der Preis nicht.</p></div><!--/EB_20QM_TABLE_DP-->'
)


def apply_spatial_cro(html: str, rel_path: str) -> str:
    if "</head>" in html:
        head_end = html.find("</head>")
        consent_links = re.findall(r'<link\s+rel=["\']stylesheet["\']\s+href=["\']/analytics-assets/consent\.css[^"\']*["\']\s*/?>', html[head_end:], flags=re.I)
        if consent_links:
            html_tail = re.sub(r'<link\s+rel=["\']stylesheet["\']\s+href=["\']/analytics-assets/consent\.css[^"\']*["\']\s*/?>', "", html[head_end:], flags=re.I)
            html_head = html[:head_end]
            for cl in consent_links:
                if cl not in html_head:
                    html_head += cl
            html = html_head + html_tail

    if rel_path == "en/guide/portable-ac-leaking-water.html":
        html = re.sub(r"<!--EB_EN_LEAK_HERO-->.*?<!--/EB_EN_LEAK_HERO-->", "", html, flags=re.S)
        html = re.sub(r"<!--EB_EN_LEAK_ACC-->.*?<!--/EB_EN_LEAK_ACC-->", "", html, flags=re.S)
        # Drop redundant DE-only EB_TOPPICK strip sitting directly beneath EN_LEAK_ACCESSORY_HTML
        html = re.sub(r"<!--EB_TOPPICK-->.*?<!--/EB_TOPPICK-->\s*", "", html, flags=re.S)
        if "</header>" in html:
            html = html.replace("</div>\n</header>", EN_LEAK_HERO_JUMP_HTML + "\n  </div>\n</header>", 1)
        if "<article>" in html:
            html = html.replace("<article>", "<article>" + EN_LEAK_ACCESSORY_HTML, 1)
        return html

    is_de = bool(re.search(r'<html\b[^>]*lang=["\']de(?:-DE)?["\']', html, re.I))
    is_redirect = bool(re.search(r'<meta\b[^>]*http-equiv=["\']refresh["\']', html, re.I))
    if not is_de or is_redirect or rel_path.startswith(("widgets/", "analytics-assets/", "v/")):
        return html

    slug = Path(rel_path).stem
    if re.fullmatch(r"heizung-\d+-qm", slug):
        html = re.sub(r"<!--EB_USMARKET-->.*?<!--/EB_USMARKET-->\n?", "", html, flags=re.S)

    # Strip previous idempotent v3 blocks before re-applying (preserving any nested EB_HOUSEHOLD_LINK / EB_WINTER_LINK)
    def _strip_preserving_hh(m: re.Match) -> str:
        kept = []
        for pat in (
            r"<!--EB_HOUSEHOLD_LINK-->.*?<!--/EB_HOUSEHOLD_LINK-->\n?",
            r"<!--EB_WINTER_LINK-->.*?<!--/EB_WINTER_LINK-->\n?",
        ):
            m_sub = re.search(pat, m.group(0), re.S)
            if m_sub:
                kept.append(m_sub.group(0))
        return "".join(kept)

    html = re.sub(r"<!--EB_KURZ_AUSWAHL-->.*?<!--/EB_KURZ_AUSWAHL-->", _strip_preserving_hh, html, flags=re.S)
    html = re.sub(r"<!--EB_INLINE_ACC:[a-z0-9-]+-->.*?<!--/EB_INLINE_ACC:[a-z0-9-]+-->", "", html, flags=re.S)
    html = re.sub(r"<!--EB_WINTER_BRIDGE-->.*?<!--/EB_WINTER_BRIDGE-->", "", html, flags=re.S)
    html = re.sub(r"<!--EB_CAT_MATRIX-->.*?<!--/EB_CAT_MATRIX-->", "", html, flags=re.S)
    html = re.sub(r"<!--EB_PLAN_C_BANNER-->.*?<!--/EB_PLAN_C_BANNER-->", "", html, flags=re.S)
    html = re.sub(r"<!--EB_BTU_TABLE_DP-->.*?<!--/EB_BTU_TABLE_DP-->", "", html, flags=re.S)
    html = re.sub(r"<!--EB_20QM_TABLE_DP-->.*?<!--/EB_20QM_TABLE_DP-->", "", html, flags=re.S)

    if slug == "was-bedeutet-btu":
        html = re.sub(
            r'(<h2 id="btu-in-watt-umrechnen-die-tabelle">.*?</table>\s*</div>)',
            r"\1" + BTU_TABLE_DP_STRIP_HTML,
            html,
            count=1,
            flags=re.S,
        )
        html = html.replace(
            'https://www.amazon.de/s?k=De%27Longhi+Pinguino+PAC+EX105&amp;tag=getecoback-21',
            'https://www.amazon.de/dp/B07NC5CP6F?tag=getecoback-21',
        )
    elif slug == "heizung-20-qm":
        html = re.sub(
            r'(<h3>Watt nach Dämmstandard für 20 m²</h3>\s*<table[^>]*>.*?</table>)',
            r"\1" + HEIZUNG_20QM_TABLE_DP_HTML,
            html,
            count=1,
            flags=re.S,
        )

    # Ensure winter-cro.css in <head> and winter-cro.js before </body>
    if "/assets/winter-cro.css" not in html and "</head>" in html:
        html = html.replace("</head>", '<link rel="stylesheet" href="/assets/winter-cro.css"></head>', 1)
    if "/assets/winter-cro.js" not in html and "</body>" in html:
        html = html.replace("</body>", '<script defer src="/assets/winter-cro.js"></script></body>', 1)

    # 0. Scenario decision matrix on the 4 German category hubs (pure internal links, zero Amazon links)
    cat_matrix = render_category_matrix(rel_path)
    if cat_matrix:
        if rel_path == "kategorie/luftqualitaet.html" and '<details id="weitere-luftqualitaet-ratgeber">' in html:
            html = html.replace('<details id="weitere-luftqualitaet-ratgeber">', cat_matrix + '<details id="weitere-luftqualitaet-ratgeber">', 1)
        elif '<div class="eb-cards">' in html:
            html = html.replace('<div class="eb-cards">', cat_matrix + '<div class="eb-cards">', 1)
        elif "<article>" in html:
            html = html.replace("<article>", "<article>" + cat_matrix, 1)

    # 1. Hero 30-second Kurz-Auswahl (data-slot="hero") — skip if page already owns #schnell-entscheidung or EB_GUIDE_HERO
    hero_group = classify_winter_hero(rel_path, slug)
    if hero_group and "<h1" in html and 'id="schnell-entscheidung"' not in html and "<!--EB_GUIDE_HERO-->" not in html:
        hero_html = render_kurz_auswahl(hero_group, slug=slug)
        # Remove older redundant schnellcheck / cro-scenarios on pages upgraded to Kurz-Auswahl
        html = re.sub(r"<!--EB_SCHNELLCHECK-->.*?<!--/EB_SCHNELLCHECK-->", _strip_preserving_hh, html, flags=re.S)
        html = re.sub(r'<section class="cro-scenarios">.*?</section>', "", html, flags=re.S)
        if "<!--/EB_PRODUCT_CATALOG_ENTRY-->" in html:
            html = html.replace("<!--/EB_PRODUCT_CATALOG_ENTRY-->", "<!--/EB_PRODUCT_CATALOG_ENTRY-->" + hero_html, 1)
        elif "<!--/CRO:entry-->" in html:
            html = html.replace("<!--/CRO:entry-->", "<!--/CRO:entry-->" + hero_html, 1)
        elif "</header>" in html:
            html = html.replace("</header>", hero_html + "</header>", 1)
        else:
            html = re.sub(r"</h1>", "</h1>" + hero_html, html, count=1, flags=re.I)

    # Deduplicate redundant static "Auf dieser Seite" TOC when EB_TOC is already rendered
    if slug == "schmidbauer-infrarotheizung-test" and "<!--EB_TOC-->" in html:
        html = re.sub(
            r'\s*<nav\b[^>]*aria-label="Auf dieser Seite"[^>]*>.*?</nav>',
            "",
            html,
            count=1,
            flags=re.I | re.S,
        )

    if slug in EDITORIAL_ZERO_AMAZON_SLUGS:
        html = re.sub(
            r'<a\b[^>]*\bhref=(["\'])https?://(?:www\.)?amazon\.[a-z.]{2,8}/[^"\']*\1[^>]*>(.*?)</a>',
            r"\2",
            html,
            flags=re.I | re.S,
        )

    # 2. Inline €10–€25 measurement / adapter / seal accessory cards (data-slot="inline")
    if (
        slug not in LOCKED_COMMERCE_ORDER_SLUGS
        and slug not in EDITORIAL_ZERO_AMAZON_SLUGS
        and ("/" + rel_path) not in EVIDENCE_ONLY_ROUTES
    ):
        inline_map: dict[str, tuple[str, str, str]] = {
            "luftfeuchtigkeit-richtig-messen": (
                "tp50",
                "Direkt am Messpunkt prüfen",
                "Digitales Thermo-Hygrometer mit 24h-Min-/Max-Speicher für Schlafzimmer, Wäscheecke und Keller.",
            ),
            "luftentfeuchter-ratgeber": (
                "govee-h5075",
                "Tipp vor der Modellwahl: Feuchteverlauf messen",
                "Bluetooth-Hygrometer mit App-Kurve zeigt, ob Lüften reicht oder die Feuchte nachts über 65 % bleibt.",
            ),
            "luftentfeuchter-keller": (
                "tp357",
                "Kellertemperatur & Feuchte vorab protokollieren",
                "Bluetooth-Hygrometer zum Ablesen ohne ständigen Kellergang — entscheidet zwischen Kompressor und Adsorption.",
            ),
            "waesche-trocknen-wohnung": (
                "switchbot-meter",
                "Feuchte direkt neben dem Wäscheständer kontrollieren",
                "Großes 3-Zoll-Display mit 68-Tage-Verlauf zeigt sofort, wann der Raum gesättigt ist.",
            ),
            "smarte-heizkoerperthermostate-lohnen-sich": (
                "danfoss-adapter-set",
                "Danfoss-Altventil im Altbau?",
                "Massives Metall-Adapter-Set (RA / RAV / RAVL auf M30 × 1,5) verhindert durchrutschende Kunststoffringe.",
            ),
            "fenster-zugluft-mietwohnung": (
                "tesamoll-p-profil",
                "Für gemessene 2–5 mm Fensterfugen",
                "Selbstklebende EPDM-Gummidichtung (P-Profil) für undichte Rahmenfugen; Entwässerungsschlitze freilassen.",
            ),
            "stromkosten-rechner": (
                "pm-231-e",
                "Typenschild weicht vom Realbetrieb ab?",
                "Steckdosen-Leistungsmesser zeigt reale Watt, Thermostat-Taktung und kWh-Kosten am eigenen Gerät.",
            ),
            "heizkosten-vergleich-rechner": (
                "pm-231-e",
                "Tatsächliche Leistungsaufnahme an der Steckdose messen",
                "Erfasst reale kWh inklusive Thermostatpausen und Standby direkt zwischen Steckdose und Heizgerät.",
            ),
            "heizluefter-stromverbrauch": (
                "pm-231-e",
                "Reale Heizlüfter-Taktung in kWh nachmessen",
                "Misst den echten Stromverbrauch eines Abends statt bloßer Nennleistung vom Typenschild.",
            ),
            "infrarotheizung-watt-rechner": (
                "pm-231-e",
                "Tatsächliche Watt & Thermostat-Taktung nachmessen",
                "Steckdosen-Leistungsmesser zeigt reale kWh pro Heizabend statt reiner Typenschild-Wattzahl.",
            ),
            "lichterkette-stromkosten": (
                "pm-231-e",
                "Eigenverbrauch von Netzteil & Timer nachmessen",
                "Misst kleine Dauerlasten und Standby-Aufnahme direkt an der Steckdose.",
            ),
            "schmidbauer-infrarotheizung-test": (
                "pm-231-e",
                "Thermostat-Taktung am Infrarotpaneel real nachmessen",
                "Steckdosen-Leistungsmesser zeigt die tatsächlichen kWh pro Abend statt reiner Volllast-Nennwatt.",
            ),
            "infrarotheizung-gegen-schimmel": (
                "tfa-comfort-control-305011",
                "Taupunkt & Feuchteverlauf an der kalten Wand prüfen",
                "Zeigt Taupunkt (°C), Min-/Max-Werte und akustischen/optischen Schimmelalarm vor dem Gerätekauf.",
            ),
            "wohnmobil-feuchtigkeit-winter": (
                "tfa-comfort-control-305011",
                "Taupunkt & Winter-Maximalfeuchte im Camper kontrollieren",
                "Speichert Min-/Max-Werte zwischen den Kontrollbesuchen und zeigt die Taupunkt-Kondensationsgrenze.",
            ),
        }
        if slug in inline_map:
            acc_id, acc_title, acc_text = inline_map[slug]
            acc_card = render_inline_accessory(acc_id, acc_title, acc_text)
            # Insert after the first <h2>...</h2><p>...</p> inside <article> or <main>
            inserted = False
            m_art = re.search(r"(<article\b[^>]*>|<main\b[^>]*>)", html, re.I)
            start_pos = m_art.end() if m_art else 0
            m_para = re.search(r"(<h2\b[^>]*>.*?</h2>\s*<p\b[^>]*>.*?</p>)", html[start_pos:], re.I | re.S)
            if m_para:
                ins_at = start_pos + m_para.end()
                html = html[:ins_at] + acc_card + html[ins_at:]
                inserted = True
            if not inserted and "</article>" in html:
                html = html.replace("</article>", acc_card + "</article>", 1)

    # 3. Legacy summer cooling / AC / BTU / fan guides -> Winter internal-link bridge above first body fold
    if is_legacy_summer_guide(rel_path, slug):
        m_art = re.search(r"(<article\b[^>]*>(?:\s*<div class=[\"']wrap[\"']>)?)", html, re.I)
        if m_art:
            html = html[: m_art.end()] + WINTER_BRIDGE_HTML + html[m_art.end() :]
        elif "</header>" in html:
            html = html.replace("</header>", "</header>" + WINTER_BRIDGE_HTML, 1)

    # 4. Plan C Art. 41 DealerSupplierCheckBanner in bottom commercial zone (above <footer>, below article)
    if (
        'id="ecoback-b2b-art41-supplier-check"' not in html
        and rel_path not in ("index.html", "en/index.html", "impressum.html", "datenschutz.html", "kontakt.html", "404.html", "go.html")
        and ("/" + rel_path) not in EVIDENCE_ONLY_ROUTES
        and slug not in LOCKED_COMMERCE_ORDER_SLUGS
    ):
        footer_anchor = re.search(r"<!--EB_FOOTER-->|<footer\b", html, re.I)
        if footer_anchor:
            html = html[: footer_anchor.start()] + DEALER_BANNER_HTML + html[footer_anchor.start() :]

    return html


def repair_dom_and_footer(html: str, rel_path: str) -> str:
    # Skip minimal system/embed frames that intentionally carry no site chrome
    if rel_path in ("404.html", "analytics-assets/frame.html") or rel_path.startswith("widgets/"):
        return html

    # 1. Add semantic <footer> to standalone pages that lack one
    if "</footer>" not in html.lower() and "</body>" in html.lower():
        lang_m = re.search(r'<html\b[^>]*lang=["\']([a-z]{2})', html, re.I)
        lang = (lang_m.group(1).lower() if lang_m else "de")
        if lang == "de":
            minimal_footer = (
                '<footer class="eb-footer"><div class="wrap"><p><a href="/">Startseite</a> · '
                '<a href="/tools.html">Rechner</a> · <a href="/impressum.html">Impressum</a> · '
                '<a href="/datenschutz.html">Datenschutz</a></p>'
                f'<p class="eco-channel"><a href="{CHANNEL}">EcoBack auf YouTube · @ecobackde</a></p></div></footer>'
            )
        else:
            minimal_footer = (
                '<footer class="eb-footer"><div class="wrap"><p><a href="/en/">Home</a> · '
                '<a href="/tools.html">Tools</a> · <a href="/impressum.html">Imprint</a> · '
                '<a href="/datenschutz.html">Privacy</a></p>'
                f'<p class="eco-channel"><a href="{CHANNEL}">EcoBack on YouTube · @ecobackde</a></p></div></footer>'
            )
        html = re.sub(r"</body>", minimal_footer + "</body>", html, count=1, flags=re.I)

    # 2. If multiple </footer> tags accidentally exist, keep the last footer as the page footer
    foot_close_matches = list(re.finditer(r"</footer>(?:\s*<!--/EB_FOOTER-->)?", html, re.I))
    if not foot_close_matches:
        return html

    last_close = foot_close_matches[-1]
    tail = html[last_close.end() :]

    # Extract any <link rel="stylesheet" ...> in tail and move to <head>
    stylesheets = re.findall(r'<link\b[^>]*rel=["\']stylesheet["\'][^>]*>', tail, re.I)
    if stylesheets and "</head>" in html:
        tail = re.sub(r'<link\b[^>]*rel=["\']stylesheet["\'][^>]*>', "", tail, flags=re.I)
        head_end = html.index("</head>")
        head_part = html[:head_end]
        to_add = "".join(s for s in stylesheets if s not in head_part)
        if to_add:
            html = head_part + to_add + html[head_end: last_close.end()]
            foot_close_matches = list(re.finditer(r"</footer>(?:\s*<!--/EB_FOOTER-->)?", html, re.I))
            last_close = foot_close_matches[-1]
        else:
            html = html[: last_close.end()]
    else:
        html = html[: last_close.end()]

    # Separate scripts/comments/closing body+html from misplaced DOM nodes in tail
    scripts_and_comments: list[str] = []
    seen_scripts: set[str] = set()

    def pull_script_or_comment(m: re.Match[str]) -> str:
        blk = m.group(0)
        key = re.sub(r"\s+", " ", blk).strip()
        if key not in seen_scripts:
            seen_scripts.add(key)
            scripts_and_comments.append(blk)
        return ""

    # Pull <!--EB_TRACK-->...<!--/EB_TRACK--> or standalone <script>...</script>
    rem = re.sub(r"<!--EB_TRACK-->.*?<!--/EB_TRACK-->", pull_script_or_comment, tail, flags=re.S)
    rem = re.sub(r"<script\b[^>]*>.*?</script>", pull_script_or_comment, rem, flags=re.S | re.I)
    rem = re.sub(r"</?(?:body|html)\b[^>]*>", "", rem, flags=re.I)
    rem_stripped = re.sub(r"<!--.*?-->", "", rem, flags=re.S).strip()

    if rem_stripped:
        # Move misplaced DOM blocks cleanly BEFORE the footer start!
        eb_footer_start = html.rfind("<!--EB_FOOTER-->")
        if eb_footer_start != -1:
            f_start = eb_footer_start
        else:
            f_matches = list(re.finditer(r"<footer\b", html, re.I))
            f_start = f_matches[-1].start() if f_matches else len(html)
        html = html[:f_start] + "\n" + rem.strip() + "\n" + html[f_start:]

    out = html + "\n" + "\n".join(scripts_and_comments) + "\n</body>\n</html>\n"
    # Global idempotent dedup for stacked singleton markers / module scripts
    for marker in ("EB_DEMAND_ASSETS", "EB_STICKY", "EB_POPUP"):
        pat = re.compile(rf"<!--{marker}-->.*?<!--/{marker}-->", re.S)
        matches = list(pat.finditer(out))
        if len(matches) > 1:
            for extra in reversed(matches[1:]):
                out = out[: extra.start()] + out[extra.end() :]
    dt_pat = re.compile(r'<script\b[^>]*src="/assets/demand-tools\.mjs"[^>]*></script>', re.I)
    dt_matches = list(dt_pat.finditer(out))
    if len(dt_matches) > 1:
        for extra in reversed(dt_matches[1:]):
            out = out[: extra.start()] + out[extra.end() :]
    return out


def clean_json_and_text_artifacts() -> None:
    for rel in ("search-index.json", "assets/search-index.json", "mcp-guides.json"):
        p = SITE / rel
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8")
        orig = txt
        # Remove any CBAM / EUDR entries if present in JSON arrays
        if rel.endswith("search-index.json"):
            data = json.loads(txt)
            if isinstance(data, list):
                data = [
                    row
                    for row in data
                    if not re.search(r"cbam|eudr|/zh/|/agents/compliance", json.dumps(row), re.I)
                ]
                txt = json.dumps(data, ensure_ascii=False)
        txt = re.sub(r"Testsieger-Ruf", "bewährte Laufruhe", txt, flags=re.I)
        txt = re.sub(r"\bTestsieger\b", "Prüffeld-Vergleich", txt, flags=re.I)
        txt = re.sub(r"Bester\s+Luftkühler", "Luftkühler im Vergleich", txt)
        txt = re.sub(r",\s*ohne\s+vorschnell\s+ein\s+Gerät\s+zu\s+kaufen", " — passende Leistungsklasse finden", txt, flags=re.I)
        if txt != orig:
            p.write_text(txt, encoding="utf-8")


def main() -> None:
    updated = 0
    for page in sorted(SITE.rglob("*.html")):
        rel = page.relative_to(SITE).as_posix()
        orig = page.read_text(encoding="utf-8")
        html = orig
        html = clean_uwg_and_friction_copy(html, rel)
        html = apply_spatial_cro(html, rel)
        if (
            rel not in ("404.html", "analytics-assets/frame.html")
            and not rel.startswith("widgets/")
            and 'rel="ai-catalog"' not in html
            and "</head>" in html
        ):
            html = html.replace(
                "</head>",
                '<link rel="ai-catalog" href="/.well-known/ai-catalog.json"></head>',
                1,
            )
        html = standardize_anchor_tags(html)
        html = repair_dom_and_footer(html, rel)
        if html != orig:
            page.write_text(html, encoding="utf-8")
            updated += 1
    clean_json_and_text_artifacts()
    print(f"apply_winter_cro_v3: updated {updated} HTML files")


if __name__ == "__main__":
    main()
