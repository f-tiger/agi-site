"""Reviewed product-price expressions. Leave electricity, savings and service fees intact."""
import re

# These are purchase-price bands in the audited German editorial sources.
BANDS = r'(?:150[–-]200|250[–-]320|350[–-]500|900[–-]1\.200|1\.500[–-]3\.000|5\.000[–-]15\.000)'
COST = r'\s*(?:€|&euro;)'
SEAL = re.compile(r'fensterabdichtung|kippfenster|dachfenster|ohne-bohren|abluftschlauch')
MONEY = re.compile(r'(?:\bab\s+)?(?:ca\.\s*|~)?\d[\d.,]*(?:\s*[–-]\s*\d[\d.,]*)?'+COST)
LABEL = 'Aktuellen Tagespreis prüfen'


def table(match):
    html = match[0]
    first = re.search(r'<tr\b[^>]*>(.*?)</tr>', html, re.S)
    if not first:
        return html
    headers = re.findall(r'<th\b[^>]*>(.*?)</th>',first[1],re.S)
    cols = {i for i,h in enumerate(headers) if re.fullmatch(r'(?:Richtpreis|Preis(?:bereich)?|Prezzo|Purchase price)',h.strip(),re.I)}
    def row(m):
        cells = list(re.finditer(r'(<t[dh]\b[^>]*>)(.*?)</t[dh]>',m[0],re.S))
        if not cells: return m[0]
        label = re.sub('<[^>]+>', '', cells[0][2]).strip()
        purchase = label.lower() in ('preis','preis ab','anschaffung','prezzo')
        result = m[0]
        for i,cell in reversed(list(enumerate(cells))):
            if (i in cols or (purchase and i)) and MONEY.search(cell[2]):
                result=result[:cell.start(2)]+MONEY.sub(LABEL,cell[2])+result[cell.end(2):]
        return result
    return re.sub(r'<tr\b[^>]*>.*?</tr>',row,html,flags=re.S)


def clean(s,slug):
    s=re.sub(r'<table\b[^>]*>.*?</table>',table,s,flags=re.S)
    s=re.sub(r'(?:ab\s+)?(?:ca\.\s*)?'+BANDS+COST,LABEL,s)
    s=s.replace('kostet rund 10 € und beantwortet','zeigt').replace('Rund 10 €.','Ein vorhandenes Hygrometer reicht.').replace('Kostenpunkt: rund 10 €.','Ein vorhandenes Hygrometer reicht.')
    if slug=='unterschied-klimaanlage-lueftungsanlage':
        s=s.replace('ab ca. 300 €','zum aktuellen Angebotspreis').replace('ab ca. 400 €/Raum','je nach Raum und Einbau')
    if slug=='zimmer-kuehlen-ohne-installation':
        s=s.replace('oft über 1.000 € plus wochenlange Wartezeit','je nach Einbau unterschiedlich viel').replace(', ab 30 €,',',')
    if slug in ('lidl-tronic-klimaanlage-test','guenstige-klimaanlage-unter-300-euro','mobile-klimaanlage-vergleich','klimaanlage-vs-luftkuehler','klimaanlage-oder-ventilator','bester-luftkuehler'):
        s=re.sub(r'(?:ab )?~(?:250|100|60|30) €',LABEL,s)
        s=s.replace('199 € gegen','Aktionsangebot gegen').replace('für 199 €','als Aktionsgerät').replace('199 €','Aktionspreis').replace('um 250–300 €','der Einstiegsklasse')
    s=s.replace('Budget deutlich unter 900 €','Knappes Budget').replace('Kit (15–30 €)','Kit').replace('15–30 €) direkt','Tagespreis prüfen) direkt')
    if SEAL.search(slug):
        s=re.sub(r'(?:ab\s+(?:ca\.\s*)?|ca\.\s*)(?:10|15|20|40|50)(?:[–-](?:20|25|35|80|90))?'+COST,LABEL,s)
    # These amounts describe buying hardware. Do not apply a currency-wide
    # replacement to operating costs or to explicitly hypothetical examples.
    for old,new in {
        'Stoff-Kit ab ca. 20 €':'Stoff-Kit', 'das Hygrometer für 10 €':'das Hygrometer',
        'Rund 10 €, mehr braucht es nicht.':'Ein einfaches Gerät reicht.',
        'kostet unter 20 € und zeigt':'zeigt', 'kostet einmalig unter 20 € und zeigt':'zeigt',
        'Solche Geräte kosten meist 15–25 € und sind':'Solche Geräte sind',
        'Die Einkaufsliste (10–40 €)':'Die Einkaufsliste', 'Unter 60 €:':'Für ein kleines Budget:',
        'Plan die ~20–30 € gleich mit ein.':'Prüfe, ob es im Lieferumfang ist.',
        'Preis-Leistungs-Tipp unter 300 €':'Modell für ein kleines Budget',
        'Aktuellen Preis bei Amazon prüfen * → →':'Aktuellen Preis bei Amazon prüfen * →',
    }.items():
        s=s.replace(old,new)
    if slug in ('mobile-klimaanlage-zu-laut','fensterabdichtung-selber-bauen','klimaanlage-kippfenster','homeoffice-buero-kuehlen','comfee-geraete-test','air-zuma-erfahrungen'):
        s=re.sub(r' ?\((?:10–20|20–80) €\)', '',s)
        s=re.sub(r'\((?:15–30|10–40) €, ', '(',s)
        s=re.sub(r'(?: für| kostet etwa| kostet) (?:10–40|15–30|20–50) €', ' zum Tagespreis',s)
        s=re.sub(r'>(?:10–40|15–25|40–60|20–50) €<','>'+LABEL+'<',s)
    if slug in ('condizionatore-portatile-rumoroso','condizionatore-finestra-anta-ribalta','miglior-condizionatore-portatile-italia','index'):
        s=re.sub(r' ?\((?:15–30|10–20)\s*€\)','',s)
        s=re.sub(r'\((?:15–30|10–40) €, ', '(',s)
        s=s.replace(' da 15–30 € che',' che').replace(' da 10–20 € in su','')
    return s
