#!/usr/bin/env python3
"""Attach the authored winter paths after generic chrome; no new nav category."""
from pathlib import Path
import re
SITE=Path(__file__).resolve().parents[1]/'site'
TARGETS={
 'index.html':('/winter-energiesparen.html','Dein Wintercheck: einstellen, messen, entscheiden','Heizkörper, Zugluft, Warmwasser und Beleuchtung: passende nächste Schritte statt pauschaler Sparversprechen.'),
 'wohnen.html':('/winter-energiesparen.html','Wohnung auf den Winter vorbereiten','Sieben konkrete Aufgaben mit drei kostenlosen Kostenrechnern.'),
 'wohnkosten-werkstatt.html':('/guide/duschen-kosten-rechner.html','Auch Warmwasser kostet Energie','Duschzeit, gemessenen Durchfluss und deinen Tarif vergleichen.'),
 'tools.html':('/winter-energiesparen.html','Winterrechner nach Aufgabe finden','Thermostat-Amortisation, Duschkosten und Lichterketten mit eigenen Annahmen rechnen.'),
 'guide/heizkosten-senken-als-mieter.html':('/guide/smarte-heizkoerperthermostate-lohnen-sich.html','Thermostatwechsel konkret prüfen','Anschluss, Tagesablauf, Kaufpreis und laufende Kosten vor einer Entscheidung abgleichen.'),
 'guide/infrarotheizung-thermostat.html':('/guide/nachtabsenkung-heizung.html','Zeitplan passend zum Heizsystem wählen','Nachtabsenkung und die Trägheit verschiedener Heizsysteme getrennt beurteilen.'),
 'guide/thermovorhang-ratgeber.html':('/guide/fenster-zugluft-mietwohnung.html','Erst klären, woher die Kälte kommt','Undichte Fuge oder kalte Scheibe? Die Ursache entscheidet über die Maßnahme.'),
 'guide/heizdecke-stromverbrauch.html':('/guide/homeoffice-warm-bleiben.html','Wärme am Arbeitsplatz sinnvoll kombinieren','Persönliche Wärme und ausreichende Raumtemperatur sind unterschiedliche Aufgaben.'),
 'guide/strom-sparen-haushalt.html':('/guide/lichterkette-stromkosten.html','Winterbeleuchtung samt Timer durchrechnen','Auch der zusätzliche Timer-Eigenverbrauch gehört in die Rechnung.'),
 'guide/richtig-lueften-im-winter.html':('/guide/nachtabsenkung-heizung.html','Absenken, ohne die Raumfeuchte zu vergessen','Gebäude, Heizsystem und Komfort am Morgen gemeinsam prüfen.'),
 'guide/luftbefeuchter-ratgeber.html':('/winter-energiesparen.html','Raumklima und Winterkosten zusammen betrachten','Heizungsregelung, Lüften und Messen kommen vor einem weiteren Gerät.'),
 'strommess-protokoll.html':('/guide/lichterkette-stromkosten.html','Gemessene Watt in Winterkosten übersetzen','Beleuchtungsdauer und Timer-Eigenverbrauch gegenüberstellen.')}
def inject_winter_entry(s, name):
 """Install just this page’s winter route, replacing its previous copy."""
 url,title,desc=TARGETS[name]
 s=re.sub(r'<!--EB_WINTER_LINK-->.*?<!--/EB_WINTER_LINK-->\n?','',s,flags=re.S)
 block=f'<!--EB_WINTER_LINK--><aside style="max-width:1000px;margin:24px auto;padding:20px;border-left:5px solid #376548;background:#edf3e6;box-sizing:border-box;"><strong><a href="{url}">{title}</a></strong><p>{desc}</p></aside><!--/EB_WINTER_LINK-->\n'
 if name=='index.html':
  marker='<!--/EB_HOUSEHOLD_LINK-->'
  if marker not in s:raise ValueError('Homepage household entry missing')
  s=s.replace(marker,marker+'\n'+block,1)
 else:
  match=re.search(r'</article>|</main>|</body>',s)
  if not match:raise ValueError(name)
  s=s[:match.start()]+block+s[match.start():]
 return s

INDEX_BRIDGE_WINTER_HUB = (
 '<!--EB_INDEX_CRAWL_BRIDGE--><aside style="max-width:1000px;margin:18px auto 22px;padding:16px 18px;border:1.5px solid #0a4d7a;border-left:5px solid #065f46;border-radius:12px;background:#f4fbf8;box-sizing:border-box;">'
 '<strong style="display:block;color:#064e3b;margin-bottom:6px;">⚡ Direkt zu den meistgenutzten Stromverbrauch- &amp; Heizkosten-Rechnern</strong>'
 '<p style="margin:0 0 8px;font-size:14.5px;color:#1e293b;">Reale kWh-Kosten mit eigenem Arbeitspreis berechnen und geprüfte Einzelmodelle vergleichen:</p>'
 '<p style="margin:0;font-size:14.5px;line-height:1.65;">'
 '🔥 <a href="/guide/heizkosten-vergleich-rechner.html" style="font-weight:700;">Heizkosten-Vergleichsrechner (444 € vs. 148 € COP)</a> · '
 '📐 <a href="/guide/infrarotheizung-watt-rechner.html" style="font-weight:700;">Infrarotheizung Stromverbrauch &amp; Watt-Rechner</a> · '
 '💧 <a href="/guide/luftentfeuchter-dauerbetrieb-stromkosten.html" style="font-weight:700;">Luftentfeuchter Stromverbrauch (Dauerbetrieb)</a> · '
 '🧺 <a href="/waeschetrockner-oder-luftentfeuchter.html" style="font-weight:700;">Wäschetrockner oder Luftentfeuchter (Rechner)</a> · '
 '📊 <a href="/guide/luftentfeuchter-stromkosten-3-jahre-tco.html" style="font-weight:700;">Luftentfeuchter 3-Jahres-Stromkosten</a> · '
 '🔎 <a href="/guide/meaco-dd8l-junior-test.html" style="font-weight:700;">Meaco DD8L Junior Check</a> / '
 '<a href="/guide/meacodry-arete-one-test.html" style="font-weight:700;">MeacoDry Arete One Check</a> · '
 '💨 <a href="/guide/luftbefeuchter-ratgeber.html" style="font-weight:700;">Luftbefeuchter-Ratgeber</a> · '
 '⚡ <a href="/stromtarif-werkstatt.html" style="font-weight:700;">Stromtarif-Werkstatt (EnWG § 20a)</a> · '
 '🏠 <a href="/guide/heizung-20-qm.html" style="font-weight:700;">20 m²</a> / '
 '<a href="/guide/heizung-30-qm.html" style="font-weight:700;">30 m²</a> / '
 '<a href="/guide/heizung-40-qm.html" style="font-weight:700;">40 m²</a> / '
 '<a href="/guide/heizung-50-qm.html" style="font-weight:700;">50 m² Heizleistung</a> · '
 '🧱 <a href="/guide/infrarotheizung-gegen-schimmel.html" style="font-weight:700;">Infrarot gegen Schimmel (Taupunkt-Check)</a> · '
 '🚐 <a href="/guide/wohnmobil-feuchtigkeit-winter.html" style="font-weight:700;">Wohnmobil Winterfeuchte</a>'
 '</p></aside><!--/EB_INDEX_CRAWL_BRIDGE-->\n'
)

INDEX_BRIDGE_HEIZUNG_20 = (
 '<!--EB_INDEX_CRAWL_BRIDGE--><aside style="margin:16px 0 18px;padding:15px 17px;border:1.5px solid #0a4d7a;border-left:5px solid #065f46;border-radius:12px;background:#f4fbf8;box-sizing:border-box;">'
 '<strong style="display:block;color:#064e3b;margin-bottom:5px;">🧮 20-m²-Schnellrechner: Heizkosten, Infrarot-Stromverbrauch &amp; Schlafzimmer-Feuchte</strong>'
 '<p style="margin:0;font-size:14.5px;line-height:1.6;color:#1e293b;">'
 '🔥 <a href="/guide/heizkosten-vergleich-rechner.html" style="font-weight:700;">Heizlüfter vs. Infrarot vs. Klima-COP vergleichen →</a> · '
 '⚡ <a href="/guide/infrarotheizung-watt-rechner.html" style="font-weight:700;">Infrarotheizung Stromverbrauch &amp; Watt-Bedarf →</a> · '
 '💧 <a href="/guide/luftentfeuchter-dauerbetrieb-stromkosten.html" style="font-weight:700;">Luftentfeuchter Stromverbrauch bei Kondenswasser →</a> · '
 '🧺 <a href="/waeschetrockner-oder-luftentfeuchter.html" style="font-weight:700;">Wäschetrockner oder Luftentfeuchter →</a> · '
 '📌 <a href="/guide/koenighaus-p600-eco-infrarotheizung-test.html" style="font-weight:700;">Könighaus P600 Eco (600 W) Check →</a> · '
 '🔎 <a href="/guide/meaco-dd8l-junior-test.html" style="font-weight:700;">Meaco DD8L Junior →</a> · '
 '<a href="/guide/meacodry-arete-one-test.html" style="font-weight:700;">MeacoDry Arete One →</a> · '
 '💨 <a href="/guide/luftbefeuchter-ratgeber.html" style="font-weight:700;">Luftbefeuchter bei trockener Heizungsluft →</a> · '
 '🧱 <a href="/guide/infrarotheizung-gegen-schimmel.html" style="font-weight:700;">Infrarot gegen Schimmel prüfen →</a>'
 '</p></aside><!--/EB_INDEX_CRAWL_BRIDGE-->\n'
)


def inject_indexed_hub_bridges():
 hub_p=SITE/'winter-energiesparen.html'
 if hub_p.is_file():
  s=re.sub(r'<!--EB_INDEX_CRAWL_BRIDGE-->.*?<!--/EB_INDEX_CRAWL_BRIDGE-->\n?','',hub_p.read_text(),flags=re.S)
  anchor='<h2 id="aufgaben">'
  if anchor in s:
   s=s.replace(anchor,INDEX_BRIDGE_WINTER_HUB+anchor,1)
   hub_p.write_text(s)
 h20_p=SITE/'guide/heizung-20-qm.html'
 if h20_p.is_file():
  s=re.sub(r'<!--EB_INDEX_CRAWL_BRIDGE-->.*?<!--/EB_INDEX_CRAWL_BRIDGE-->\n?','',h20_p.read_text(),flags=re.S)
  anchor='<!--EB_MODELS-->'
  if anchor in s:
   s=s.replace(anchor,INDEX_BRIDGE_HEIZUNG_20+anchor,1)
   h20_p.write_text(s)


def main():
 from build_winter_guides import PAGES
 from demand_tools import inject
 for slug in [*PAGES, 'winter-energiesparen']:
  p=SITE/('winter-energiesparen.html' if slug=='winter-energiesparen' else 'guide/'+slug+'.html')
  p.write_text(inject(p.read_text(),slug))
 for name in TARGETS:
  p=SITE/name
  p.write_text(inject_winter_entry(p.read_text(),name))
 inject_indexed_hub_bridges()
 print('Winter paths linked from',len(TARGETS),'existing entries + 2 Google-indexed crawl hubs.')
if __name__=='__main__':main()
