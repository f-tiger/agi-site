#!/usr/bin/env python3
"""Generate site/llms.txt + site/llms-full.txt (llmstxt.org format).

AI 搜索层：给 ChatGPT/Perplexity/Claude 等一个免渲染、可直接解析的站点索引
（llms.txt）与全文层（llms-full.txt — 每页正文纯文本，LLM 一次抓取可读全站，
是被 AI 引擎引用的最大可提取面）。幂等，随构建同步。
"""
import os, re, html, datetime, sys, json
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_season import season_of
from build_agent_md import to_markdown, DISCLOSURE

ROOT = os.path.join(os.path.dirname(__file__), "..", "site")
BASE = "https://getecoback.com"
HOSTED_MCP_REGISTRY = "https://registry.modelcontextprotocol.io/v0.1/servers/io.github.f-tiger%2Fhvac-btu-heat-klimaanlage/versions/latest"
LOCAL_MCP_REGISTRY = "https://registry.modelcontextprotocol.io/v0.1/servers/io.github.f-tiger%2Fecoback-local-tools/versions/latest"


ENERGY_PATHS = {row['path'] for row in json.loads(
    (Path(__file__).resolve().parents[1] / 'data/energy-workbench.json').read_text()).values()}
NOINDEX = re.compile(r'<meta\b[^>]*name=["\']robots["\'][^>]*content=["\'][^"\']*noindex', re.I)
URL_RE = re.compile(r'https?://[^\s<>\])]+')


def assert_no_commerce(text, route):
    if re.search(r'https?://[^\s)]*(?:amazon\.|amzn\.)|tag=getecoback-21|ecoback0d-20', text, re.I):
        raise ValueError(f'{route}: affiliate link in agent text')


def checked_mirror(path, source, route):
    """Dedicated locale/tool generators already emit their own Markdown.

    Reuse it only when its identity, references, dates and prose are supported
    by current HTML. This prevents a stale checkout mirror from silently
    replacing newly generated content; no mtime or deploy-date freshness claim.
    """
    mirror = path.with_suffix('.md')
    if not mirror.is_file():
        raise ValueError(f'{route}: required Markdown mirror is missing; run its page generator first')
    text = mirror.read_text(encoding='utf-8')
    if BASE + route not in text or not text.startswith('# '):
        raise ValueError(f'{route}: mirror identity does not match current HTML')
    assert_no_commerce(text, route)
    urls = {urljoin(BASE + route, html.unescape(href))
            for href in re.findall(r'\bhref=["\']([^"\']+)', source, re.I)}
    urls.add(BASE + route)
    # Dedicated tools render some source lists/checklist explanations from
    # embedded JSON. Validate against that current payload as well, without
    # executing scripts, fetching references or accepting arbitrary JS strings.
    configured = []
    def collect(value):
        if isinstance(value, str):
            configured.append(value)
            if value.startswith(('https://', 'http://')):
                urls.add(value)
        elif isinstance(value, list):
            for item in value:
                collect(item)
        elif isinstance(value, dict):
            for item in value.values():
                collect(item)
    for payload in re.findall(r'<script\b[^>]*type=["\']application/json["\'][^>]*>(.*?)</script>', source, re.S | re.I):
        collect(json.loads(payload))
    for url in URL_RE.findall(text):
        if html.unescape(url) not in urls:
            raise ValueError(f'{route}: mirror citation absent from current HTML: {url}')
    def normalize(value):
        return re.sub(r'[^\w]+', '', html.unescape(value)).casefold()
    visible = re.sub(r'<(?:script|style)\b[^>]*>.*?</(?:script|style)>', '', source, flags=re.S | re.I)
    metadata = ' '.join(re.findall(r'<meta\b[^>]*content=["\']([^"\']+)', source, re.I))
    visible = normalize(re.sub(r'<[^>]+>', ' ', visible) + metadata + ' '.join(configured))
    for line in text.splitlines():
        if not line.strip() or line.startswith(('<!--', 'Canonical')):
            continue
        # Bare URL/list labels identify links; their destinations were checked
        # above. Linked prose and all ordinary sentences still need a match.
        if URL_RE.search(line) and '](' not in line:
            continue
        plain = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', line)
        fragment = normalize(plain)
        if fragment and fragment not in visible:
            raise ValueError(f'{route}: stale mirror text absent from current HTML: {plain[:100]}')
    return text


def body_text(path):
    """Use the same cited, commerce-free document as the per-page agent view."""
    path = Path(path)
    source = path.read_text(encoding='utf-8')
    if NOINDEX.search(source):
        return ''
    relative = path.resolve().relative_to(Path(ROOT).resolve()).as_posix()
    route = '/' + relative
    if relative in ENERGY_PATHS or relative.startswith(('fr/', 'es/', 'zh/agents/', 'en/agents/')):
        return checked_mirror(path, source, route)
    language = re.search(r'<html\b[^>]*lang=["\']([^"\']+)', source, re.I)
    lang = language.group(1) if language else ''
    # These English sections already use the English disclosure in the
    # per-page builder. Retain their country-specific text and canonical URL.
    lang = {'en-GB': 'en', 'en-US': 'en'}.get(lang, lang)
    if lang not in DISCLOSURE:
        raise ValueError(f'{route}: unsupported agent language {lang!r}; do not invent a translation')
    result = to_markdown(source, route, lang)
    assert_no_commerce(result, route)
    return result


def meta(path):
    s = open(path, encoding="utf-8").read()
    t = re.search(r"<title>(.*?)</title>", s, re.S)
    d = re.search(r'name="description" content="([^"]*)"', s)
    return (html.unescape(t.group(1)).strip() if t else "",
            html.unescape(d.group(1)).strip() if d else "")


def indexable(path):
    page = Path(path)
    return page.is_file() and not NOINDEX.search(page.read_text(encoding='utf-8'))


def suppress_excluded_links(text):
    """Keep archived pages addressable, without recommending them in the AI index."""
    excluded = set()
    for page in Path(ROOT).rglob('*.html'):
        if not indexable(page):
            route = '/' + page.relative_to(ROOT).as_posix()
            excluded.update((route, route[:-5] + '.md'))
            if route.endswith('/index.html'):
                excluded.add(route[:-10])

    def is_excluded(url):
        parsed = urlsplit(html.unescape(url))
        return parsed.hostname == urlsplit(BASE).hostname and unquote(parsed.path) in excluded

    def strip_link(match):
        return match[1] if is_excluded(match[2]) else match[0]

    text = re.sub(r'\[([^\[\]\n]+)\]\((https?://[^\s)]+)\)', strip_link, text)
    return URL_RE.sub(lambda m: '' if is_excluded(m[0].rstrip('.,;:')) else m[0], text)


def pages(subdir):
    out = []
    d = os.path.join(ROOT, subdir)
    if not os.path.isdir(d):
        return out
    for fn in sorted(os.listdir(d)):
        if fn.endswith(".html"):
            if not indexable(Path(d, fn)):
                continue
            t, desc = meta(os.path.join(d, fn))
            out.append((f"{BASE}/{subdir}/{fn}", t, desc))
    return out


# The blockquote is the one paragraph an assistant reads to decide what this
# site is for, and it described a cooling-only site all year — while the
# homepage, nav and footer have rotated through the seasons since 2026-08.
# Heading into autumn that meant the AI-citation channel (chatgpt/perplexity/
# copilot, ~9 % of arrivals and the one channel that spreads without anyone
# forwarding a link) was told this site answers heatwave questions, at the exact
# moment the demand moves to Schimmel, Luftentfeuchter and Heizen — all of which
# this site already covers in depth. Season comes from build_season.season_of so
# there is one definition of "which season is it", not two that drift apart.
SEASON_FOCUS = {
    "sommer": "Schwerpunkt in dieser Jahreszeit: Hitzewelle, mobile Klimaanlagen, Fensterabdichtung, Luftkühler.",
    "herbst": "Schwerpunkt in dieser Jahreszeit: Feuchte und Schimmel, Luftentfeuchter nach Raumgröße, Klimagerät einlagern, Heiz-Check vor dem Winter.",
    "winter": "Schwerpunkt in dieser Jahreszeit: Heizkosten, Infrarotheizung, stromsparende Heizlüfter, Schimmel durch Kondens an kalten Wänden.",
    "fruehjahr": "Schwerpunkt in dieser Jahreszeit: Luftreiniger gegen Pollen, Hitzeschutz am Fenster, Kühlung planen vor der ersten Hitzewelle.",
}


def main():
    season = season_of(datetime.date.today().month)
    lines = [
        "# EcoBack — Kühlen, Heizen & Energie sparen",
        "",
        "> Unabhängiger deutschsprachiger Ratgeber rund ums Raumklima",
        "> in Wohnungen ohne feste Installation — das ganze Jahr: Kühlen (tragbare Klimaanlagen,",
        "> Fensterabdichtung für Kippfenster/Dachfenster, Luftkühler, Ventilatoren), Luftqualität",
        "> (Luftentfeuchter, Schimmel, Taupunkt, Luftreiniger), Heizen (Infrarotheizung, Heizlüfter,",
        "> Heizkosten) und Stromkosten. Feuchte-Entscheidungshilfen und Rechner für BTU, Heizleistung und",
        "> Taupunkt mit offengelegten Formeln. Finanziert über Amazon-Affiliate-Links;",
        "> Empfehlungen fassen öffentliche Tests zusammen (kein eigenes Labor).",
        "",
        f"{SEASON_FOCUS[season]}",
        "",
        f"Volltext der für die Suche freigegebenen Ratgeber: {BASE}/llms-full.txt",
        "",
        "## Interaktive Tools & Widgets",
        "",
        f"- [Alle Rechner & Checks (Tool-Übersicht)]({BASE}/tools.html): BTU-Rechner, Hitze-Check, Stromkosten- und Heizkostenvergleich, Taupunkt- und Wäsche-Checks.",
        f"- [Kostenlose Rechner-Widgets zum Einbinden]({BASE}/widgets.html): Stromkosten-, BTU- und Taupunkt-Rechner als kostenloses iframe-Widget für fremde Websites — ohne Registrierung, mit eigener Akzentfarbe und eigenem Ergebnis-Button; einzige Bedingung ist der Quellenlink.",
        "",
        "## Für KI-Agenten (MCP & offene APIs)",
        "",
        f"- MCP-Server (Model Context Protocol, Streamable HTTP, keine Authentifizierung): {BASE}/mcp/v1",
        f"  Optionales Kompaktprofil mit Suche, Ausführung und einer deutschsprachigen Keller-Quellenübersicht: {BASE}/mcp/v1?profile=compact. Einrichtung und Beispiel: {BASE}/mcp.html#kompaktprofil.",
        f"  JSON-Katalog: {BASE}/api/mcp-tools. q und category filtern die Liste. limit=24 liefert eine Seite der Trefferliste. Wenn nextOffset zurückkommt, diesen Wert als offset mit den gleichen Filtern und dem gleichen limit senden. Ein offset braucht ein limit. total zählt alle Treffer, returned die Einträge dieser Seite und catalogueTotal die aufrufbaren Katalognamen. view=compact zeigt Namen, Beschreibungen, Kategorien und verfügbare Quellenlinks. tool=EXAKTER_NAME liefert ohne Kompaktmodus ein einzelnes Eingabeschema.",
        f"  Einzelbeispiel per view=examples und tool=EXAKTER_NAME: {BASE}/api/mcp-tools?view=examples&tool=wasserkocher_fuellsplitt_mindestmenge. Zeigt geprüfte Eingaben, erwartete Ergebnismerkmale und Quellen. Bei Wetter und Ratgebersuche können die Ergebnisse zur Laufzeit abweichen. Den Aufruf sendet der Client mit tools/call.",
        "  Bei tools/list jeden zurückgegebenen nextCursor als params.cursor an den nächsten Aufruf übergeben, bis kein Cursor mehr zurückkommt.",
        f"  Beispiel Stromrechnung: {BASE}/api/mcp-tools?view=examples&tool=stromrechnung_messfenster_randtage. Gemessenen Verbrauch vor und nach dem Abrechnungszeitraum abziehen und mit dem Rechnungswert vergleichen.",
        "  Werkzeuge zu Feuchte, Kühlung, Heizung, Strom, Wasser & Wäsche, Gebäude & Fenster, Geräte im Alltag, Messpraxis, Zugang & Alltag, Saisonwechsel, Kaufpraxis, Ressourcenplanung, Raumplanung, Wetterpraxis, Küchenpraxis, Servicevorbereitung, Belegabgleich, Textilpraxis, Luftpfade, Modellunterlagen, Haushaltsbuch, Praxistests, Messunsicherheit, Geräteablauf, Weiterverwendung, Raumübergabe, Wohnszenarien, Verbrauchsverlauf, Fensterbetrieb, Pflegeabläufe, Haushaltskoordination, Nachweisprüfung, Wasserwege, Raumakustik, Mehrgerätebetrieb, Gebrauchtgeräte, Küchenressourcen, Klimaverlauf, Wohnmobil, Arbeitsplatz-Messpraxis, lokale Wärme, Luftkühler, Wäschetrocknung, Gartenalltag, Gefrierpraxis, Geschirrspüler-Einbau, Wäschesäule, Lüftungskauf, Ersatzteilnachweis, Dunstabzug, Backofenzubehör, Brausenzubehör, Rollenzubehör, Altgeräte-Rücknahme, Induktionsgeschirr, Betriebszustände, Spülstatus, Airfryer-Behälter, Kompaktspülen, Filterkannen, Textilzeichen, Türbodenspalt, Roboterpflege, Kühlgerätekauf, LED-Kaufprüfung, Kaffeemaschinenpflege, Waschmitteldosierung, Spülmittel und Wasserhärte, Bodenstaubsaugerpflege, Dampfbügelgeräte, Stabmixer und Zubehör, Mikrowellenbelege, Küchenwaagen, Wasserkocherbelege und Toasterbelege. citation_url in strukturierten Ergebnissen verweist auf die Quelle. ratgeber_suche und ratgeber_lesen führen zu den Ratgebern.",
        f"  Arbeitsablauf zum Duschbudget mit duschdurchfluss_messen und dusche_zeit_bei_wasserbudget: {BASE}/mcp.html#duschbudget-beispiel",
        f"  Zwei Geräteeinstellungen mit strommessung_abba_abwechselnd vergleichen: {BASE}/mcp.html#strommessung-abba-beispiel",
        f"  Startfenster für zwei Gerätephasen mit eigenen Strompreisen vergleichen: {BASE}/mcp.html#stromfenster-mehrphasen-beispiel",
        f"  Beispielaufrufe für strommessung_hochrechnen, geraetewechsel_rechnen und waesche_trocknungskosten: {BASE}/mcp.html#haushalt-beispiele",
        "  Veröffentlichte Formeln und Entscheidungsregeln mit Annahmen und Grenzen; Antworten enthalten Quell-URLs und Finanzierungshinweis.",
        f"  entfeuchter_ablaufcheck: Beispiel MeacoDry Arete One 20L, Waschbecken über dem Auslass. drain=level_or_uphill, model=meaco-one-20. Deutsche Modellnachweise und Tankoption: {BASE}/guide/luftentfeuchter-keller.html#ablauf-vor-kauf",
        "  geraet_wahl: problem=feucht_schimmel; optionale Kategorien purpose=room|laundry|damage, humidity=unknown|normal|high, temperature=unknown|warm|cold. Fehlende Messangaben führen zuerst zum Messen, nicht zur Liter-Empfehlung.",
        f"  Entscheidungshilfe im Browser: {BASE}/guide/luftentfeuchter-ratgeber.html#eb-moisture-choice — MCP-Argumente werden dagegen auf dem Server verarbeitet.",
        f"  [Offizieller Registry-Eintrag für den Online-Dienst]({HOSTED_MCP_REGISTRY}) mit der Kennung `io.github.f-tiger/hvac-btu-heat-klimaanlage`.",
        f"  Doku & Client-Konfiguration: {BASE}/mcp.html — Discovery: {BASE}/.well-known/mcp.json",
        f"- Lokales EcoBack-MCPB (stdio, Node.js 22 oder neuer): {BASE}/mcp.html#offline-installation. Berechnungen laufen lokal. Im vollständigen Modus werden Wetter und Online-Ratgeber nur auf Anfrage abgerufen.",
        f"  [Offizieller Registry-Eintrag für das lokale MCPB]({LOCAL_MCP_REGISTRY}) mit der Kennung `io.github.f-tiger/ecoback-local-tools`.",
        "- Markdown statt HTML: Jeder Ratgeber hat einen direkt verlinkbaren Markdown-Zwilling unter",
        "  derselben URL mit .md statt .html (z. B. /guide/btu-rechner.md) — Navigation, Shop-Karten und",
        "  Skripte entfernt, interne Links erhalten, gedacht zum Zitieren. Zusätzlich liefert jede Seite",
        "  dasselbe Markdown per Content Negotiation, wenn der Request `Accept: text/markdown` sendet",
        "  (`Vary: Accept`).",
        f"  Beispiel: curl -H 'Accept: text/markdown' {BASE}/guide/btu-rechner.html",
        f"- Offene Aggregat-APIs (JSON, keine personenbezogenen Daten): {BASE}/api/heat (Live-Hitze- und Frostvorschau DE: 3-Tage-Maximum und 7-Tage-Minimum, beides mit Warnstufen), "
        f"{BASE}/api/feuchte (aktueller Taupunkt DE, ungünstigster von drei Orten, stündlich, mit Lüftungsurteil gegen kalte Wand ~15 °C und Kellerwand ~13 °C; ok:false = keine Messung, nie geraten), "
        f"{BASE}/api/strom (heutige Börsen-Stundenpreise DE, EPEX über aWATTar/SMARD), "
        f"{BASE}/api/top (meistgelesene Ratgeber), {BASE}/api/trend (Wochentrends), "
        f"{BASE}/search-index.json (Titel + Beschreibung + Sprache aller Seiten, ein Array).",
        f"- Original-Datensatz (CC BY 4.0): {BASE}/sizing-data.json — BTU-/Watt-Faustregeln"
        " mit Annahmen und dateModified. Keine Entfeuchter-Literzahl aus Fläche allein; wiederholt über 60 % RH ist ein Prüfsignal, keine Schimmelsicherheitsgrenze.",
        f"- Überblick aller Maschinen-Schnittstellen: {BASE}/for-agents.html",
        "",
    ]
    de = pages("guide")
    en = pages("en/guide")
    it = pages("it/guide")
    fr = pages("fr")
    es = pages("es")
    kat = pages("kategorie")
    checks = [(url, t, d) for subdir in ("en/agents", "zh/agents")
              for url, t, d in pages(subdir)
              if 'cbam-supplier-data' in url or 'eudr-geolocation-evidence' in url]
    if checks:
        lines += ["## EU product evidence checks / 欧盟产品证据检查", ""]
        lines += [f"- [{t}]({url}): {d}" for url, t, d in checks]
        lines += ["", "These checks prepare local supplier questions. They do not verify evidence or submit official declarations. Paid evidence-service checkout is not available.", ""]
    lines.append("## Ratgeber (Deutsch)")
    lines.append("")
    for url, t, d in de:
        lines.append(f"- [{t}]({url}): {d}")
    if en:
        lines += ["", "## Guides (English)", ""]
        lines += [f"- [{t}]({url}): {d}" for url, t, d in en]
    catalog = os.path.join(ROOT, 'produkte.html')
    if indexable(catalog):
        title, description = meta(catalog)
        lines += ['', '## Produkte und passende Auswahlhilfen (Deutschland)', '',
                  f'- [{title}]({BASE}/produkte.html): {description}',
                  f'  Commerce-free facts, examples and exact sources: {BASE}/produkte.md']
    care = os.path.join(ROOT, 'ersatzfilter.html')
    if indexable(care):
        title, description = meta(care)
        lines += ['', '## Ersatzfilter und lokale Pflege (Deutschland)', '',
                  f'- [{title}]({BASE}/ersatzfilter.html): {description}',
                  f'  Commerce-free manufacturer evidence: {BASE}/ersatzfilter.md']
    finder = os.path.join(ROOT, "en", "filter-finder.html")
    if indexable(finder):
        title, description = meta(finder)
        lines += ["", "## US air purifier replacement filters", "",
                  f"- [{title}]({BASE}/en/filter-finder.html): {description}",
                  "  Exact US model names and dated manufacturer sources; no inference between model variants."]
    if it:
        lines += ["", "## Guide (Italiano)", ""]
        for url, t, d in it:
            lines.append(f"- [{t}]({url}): {d}")
    if fr:
        lines += ["", "## Calculateur (Français)", ""]
        for url, t, d in fr:
            lines.append(f"- [{t}]({url}): {d}")
    if es:
        lines += ["", "## Calculadora (Español)", ""]
        for url, t, d in es:
            lines.append(f"- [{t}]({url}): {d}")
    for sub, label in (("nl", "Wonen in Nederland"), ("au", "Australian home comfort")):
        rows = pages(sub)
        if rows:
            lines += ["", "## " + label, ""]
            lines += [f"- [{t}]({url}): {d}" for url, t, d in rows]
    lines += ["", f"- [Wohnen in Deutschland]({BASE}/wohnen.html): Messen, Wäsche und Wärme — lokale Kauf-Checklisten.", ""]
    lines += ["", "## Kategorien", ""]
    for url, t, d in kat:
        lines.append(f"- [{t}]({url}): {d}")
    lines += [
        "",
        "## Über die Website",
        "",
        f"- [Über uns]({BASE}/ueber-uns.html): Wer hinter EcoBack steht und wie wir uns finanzieren.",
        f"- [Wie wir empfehlen]({BASE}/wie-wir-empfehlen.html): Auswahl-Methodik der Produktempfehlungen.",
        f"- [Kontakt]({BASE}/kontakt.html): Kontaktmöglichkeit.",
        "",
    ]
    from build_household import PAGES
    from build_family_workshop import DATA as FAMILY
    family = [t for t in FAMILY.values() if indexable(Path(ROOT, t['path']))]
    if family:
        lines += ["## Pool, Garten und kleine Reparaturen", ""]
        lines += [f"- [{t['title']}]({BASE}/{t['path']}): {t['desc']}" for t in family]
    lines += ["", "## Haushaltswerkstatt", ""]
    for slug, (title, desc) in PAGES.items():
        if indexable(Path(ROOT, slug + ".html")):
            lines.append(f"- [{title}]({BASE}/{slug}.html): {desc}")
    lines.append("")
    energy = json.load(open(os.path.join(ROOT, "..", "data", "energy-workbench.json"), encoding="utf-8"))
    workbenches = [t for t in energy.values() if indexable(Path(ROOT, t['path']))]
    if workbenches:
        lines += ["## Stromtarif-Werkstatt", ""]
        lines += [f"- [{t['title']}]({BASE}/{t['path']}): {t['meta']}" for t in workbenches]
    lines.append("")
    out = os.path.join(ROOT, "llms.txt")
    open(out, "w", encoding="utf-8").write(suppress_excluded_links("\n".join(lines)))
    print(f"llms.txt: {len(de)} DE + {len(en)} EN + {len(it)} IT guides, {len(kat)} categories")

    # ---- llms-full.txt: full readable text of every guide, one fetch for LLMs ----
    full = ["# EcoBack — Volltext der für die Suche freigegebenen Ratgeber (llms-full.txt)",
            "",
            "> Vollständiger Text der für die Suche freigegebenen EcoBack-Ratgeber für KI-Assistenten. Quelle und",
            "> zitierfähige URL steht über jedem Abschnitt. Stand: siehe sitemap.xml.",
            ""]
    n = 0
    for subdir in ("guide", "en/guide", "fr", "es", "it/guide", "nl", "au", "en/agents", "zh/agents"):
        for url, t, d in pages(subdir):
            if subdir.endswith("agents") and not any(slug in url for slug in ("cbam-supplier-data", "eudr-geolocation-evidence")):
                continue
            fn = os.path.join(ROOT, subdir, url.rsplit("/", 1)[1])
            txt = body_text(fn)
            if not txt:
                continue
            full += [txt.rstrip(), "", "---", ""]
            n += 1
    for lang in ("de", "en", "it"):
        t = energy[lang]
        if indexable(Path(ROOT, t["path"])):
            full += [body_text(os.path.join(ROOT, t["path"])).rstrip(), "", "---", ""]
            n += 1
    if indexable(catalog):
        full += [body_text(catalog).rstrip(), '', '---', '']
        n += 1
    if indexable(finder):
        title, _ = meta(finder)
        full += [body_text(finder).rstrip(), "", "---", ""]
        n += 1
    open(os.path.join(ROOT, "llms-full.txt"), "w", encoding="utf-8").write(suppress_excluded_links("\n".join(full)))
    size = os.path.getsize(os.path.join(ROOT, "llms-full.txt"))
    print(f"llms-full.txt: {n} pages, {size//1024} KB")


if __name__ == "__main__":
    main()
