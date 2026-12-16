# MCP-Werkzeuge für Raumklima und Haushalt | EcoBack

> MCP-Werkzeuge für Raumklima, Wasser, Stromkosten und Haushaltsgeräte. Mit Eingabeschemata, Messbeispielen und Quellen. Ohne Anmeldung.

Canonical (HTML, zitierfähig): https://getecoback.com/mcp.html

[Kuratiertes 18-Tool-Profil](https://getecoback.com/mcp.html#kuratiert) · [Online verbinden](https://getecoback.com/mcp.html#einrichten) · [EcoBack lokal installieren](https://getecoback.com/mcp.html#offline-installation)

## Werkzeuge nach Aufgabe finden

Aufgabe oder Werkzeugname
Kategorie

Kategorie wählen

Weitere Werkzeuge anzeigen

**Empfohlen für Claude, Cursor, VS Code, Codex & OpenAPI-Agenten (v1.27.0):** https://getecoback.com/mcp/v1?profile=curated (Kurzalias: https://getecoback.com/mcp/curated, Streamable HTTP, ohne API-Key).
Enthält **18 kuratierte DACH-Werkzeuge** mit vollständigen MCP-Annotations (3-Jahres-Entfeuchter-TCO & 10-°C-/20-°C-Bauartwahl, DIN-4108-2-Fensterkondenswasser & EPDM-Schimmelcheck, Keller-Ablauf, Wäschekosten, Thermostat-Ventil, Heizleistung, Strommessung, Tarife, BTU, Luftreiniger-Filter, Typenschild-Ersatzteil-Zuordnung & 12-Kategorien-Modellvergleich plus Vollkatalog-Suche für alle 2.034+ Werkzeuge), **4 Offline-Ressourcen** (resources/list), **6 zweisprachige Prompts** (prompts/list) sowie vorausgefüllte Rechner-Links (interactive_url). Keine Affiliate-Links in MCP-Antworten.

Kuratiertes Profil in Cursor installieren
Kuratiertes Profil in VS Code installieren
Claude-Befehl kopieren

claude mcp add --transport http ecoback 'https://getecoback.com/mcp/curated'
Discovery & OpenAPI 3.1: [ai-catalog.json](https://getecoback.com/.well-known/ai-catalog.json) · [mcp.json](https://getecoback.com/.well-known/mcp.json) · [openapi.json](https://getecoback.com/.well-known/openapi.json) · [SKILL.md](https://getecoback.com/SKILL.md)

**Endpoint:** https://getecoback.com/mcp/v1 (Model Context Protocol, Streamable HTTP, keine Authentifizierung). Die Antworten dokumentieren Einheiten, Annahmen und passende Quellen. Viele Rechner verwenden dieselben Formeln wie die [Website](https://getecoback.com/tools.html). Die Website finanziert sich über gekennzeichnete Affiliate-Links.

- **Vom Messwert zum Geräteeinsatz.** Prüfe zuerst den Standort des Hygrometers. Nutze die Messwerte für die [Entscheidung bei Feuchte](https://getecoback.com/mcp.html#feuchte-beispiele) und prüfe bei Bedarf den [Ablauf des genauen Modells](https://getecoback.com/mcp.html#ablauf-beispiel).

- **Vom Verbrauch zur Kostenentscheidung.** Rechne eine repräsentative Messung hoch, vergleiche Tarife und prüfe die [Kosten des Gerätewechsels](https://getecoback.com/mcp.html#wechsel-beispiel).

- **Vom Raum zur passenden Kühlung.** Schätze die [Kühlleistung](https://getecoback.com/mcp.html#btu-beispiel) ab und prüfe das Fenster und mögliche Abluftwege im [Ratgeber zur Fensterabdichtung](https://getecoback.com/guide/fensterabdichtung-klimaanlage.html).

- **Von der Modellnummer zur Quelle.** Suche im [Katalog für Quellen und Kaufprüfung](https://getecoback.com/api/mcp-tools?category=Quellen%20%26%20Kaufpr%C3%BCfung) und überprüfe den verlinkten Ratgeber. Prüfe, ob die Quelle dieselbe Modellvariante und dieselben Einsatzbedingungen abdeckt.

Der [vollständige Katalog als JSON](https://getecoback.com/api/mcp-tools) enthält Kategorien, Namen und Eingabeschemata. Im Browser wird der Katalog geladen und der Suchtext lokal gefiltert. Der Link „Beispiel und Schema“ öffnet den geprüften Aufruf für das jeweilige Werkzeug.

Als JSON lassen sich auch einzelne Kategorien öffnen: [Wasser & Wäsche](https://getecoback.com/api/mcp-tools?category=Wasser%20%26%20W%C3%A4sche&view=compact), [Gebäude & Fenster](https://getecoback.com/api/mcp-tools?category=Geb%C3%A4ude%20%26%20Fenster&view=compact), [Geräte im Alltag](https://getecoback.com/api/mcp-tools?category=Ger%C3%A4te%20im%20Alltag&view=compact) und [Messpraxis](https://getecoback.com/api/mcp-tools?category=Messpraxis&view=compact).

Weitere Aufgaben findest du unter [Zugang & Alltag](https://getecoback.com/api/mcp-tools?category=Zugang%20%26%20Alltag&view=compact), [Saisonwechsel](https://getecoback.com/api/mcp-tools?category=Saisonwechsel&view=compact), [Kaufpraxis](https://getecoback.com/api/mcp-tools?category=Kaufpraxis&view=compact) und [Ressourcen planen](https://getecoback.com/api/mcp-tools?category=Ressourcen%20planen&view=compact).

Raum und Wetter planen, Geräte im Alltag betreuen und Quellen prüfen. [Raumplanung](https://getecoback.com/api/mcp-tools?category=Raumplanung&view=compact) · [Wetterpraxis](https://getecoback.com/api/mcp-tools?category=Wetterpraxis&view=compact) · [Küchenpraxis](https://getecoback.com/api/mcp-tools?category=K%C3%BCchenpraxis&view=compact) · [Servicevorbereitung](https://getecoback.com/api/mcp-tools?category=Servicevorbereitung&view=compact) · [Belege abgleichen](https://getecoback.com/api/mcp-tools?category=Belege%20abgleichen&view=compact)

Weitere Aufgaben zum Nachschlagen: [Textilpraxis](https://getecoback.com/api/mcp-tools?category=Textilpraxis&view=compact) · [Luftpfade](https://getecoback.com/api/mcp-tools?category=Luftpfade&view=compact) · [Modellunterlagen](https://getecoback.com/api/mcp-tools?category=Modellunterlagen&view=compact) · [Haushaltsbuch](https://getecoback.com/api/mcp-tools?category=Haushaltsbuch&view=compact) · [Praxistests](https://getecoback.com/api/mcp-tools?category=Praxistests&view=compact)

Messwerte, Gerätefolgen und Wohnbedingungen prüfen. [Messunsicherheit](https://getecoback.com/api/mcp-tools?category=Messunsicherheit&view=compact) · [Geräteablauf](https://getecoback.com/api/mcp-tools?category=Ger%C3%A4teablauf&view=compact) · [Weiterverwendung](https://getecoback.com/api/mcp-tools?category=Weiterverwendung&view=compact) · [Raumübergabe](https://getecoback.com/api/mcp-tools?category=Raum%C3%BCbergabe&view=compact) · [Wohnszenarien](https://getecoback.com/api/mcp-tools?category=Wohnszenarien&view=compact)

Verbrauch und Haushaltsabläufe vertiefen. [Verbrauchsverlauf](https://getecoback.com/api/mcp-tools?category=Verbrauchsverlauf&view=compact) · [Fensterbetrieb](https://getecoback.com/api/mcp-tools?category=Fensterbetrieb&view=compact) · [Pflegeabläufe](https://getecoback.com/api/mcp-tools?category=Pflegeabl%C3%A4ufe&view=compact) · [Haushaltskoordination](https://getecoback.com/api/mcp-tools?category=Haushaltskoordination&view=compact) · [Nachweisprüfung](https://getecoback.com/api/mcp-tools?category=Nachweispr%C3%BCfung&view=compact) · [Wasserwege](https://getecoback.com/api/mcp-tools?category=Wasserwege&view=compact)

Geräte im Alltag prüfen und vergleichen. [Raumakustik](https://getecoback.com/api/mcp-tools?category=Raumakustik&view=compact) · [Mehrgerätebetrieb](https://getecoback.com/api/mcp-tools?category=Mehrger%C3%A4tebetrieb&view=compact) · [Gebrauchtgeräte](https://getecoback.com/api/mcp-tools?category=Gebrauchtger%C3%A4te&view=compact) · [Küchenressourcen](https://getecoback.com/api/mcp-tools?category=K%C3%BCchenressourcen&view=compact) · [Klimaverlauf](https://getecoback.com/api/mcp-tools?category=Klimaverlauf&view=compact)

Messwerte für Arbeitsplatz, Haushalt und draußen einordnen. [Wohnmobil](https://getecoback.com/api/mcp-tools?category=Wohnmobil&view=compact) · [Arbeitsplatz-Messpraxis](https://getecoback.com/api/mcp-tools?category=Arbeitsplatz-Messpraxis&view=compact) · [Lokale Wärme](https://getecoback.com/api/mcp-tools?category=Lokale%20W%C3%A4rme&view=compact) · [Luftkühler](https://getecoback.com/api/mcp-tools?category=Luftk%C3%BChler&view=compact) · [Wäsche mit Wärme](https://getecoback.com/api/mcp-tools?category=W%C3%A4sche%20mit%20W%C3%A4rme&view=compact) · [Gartenalltag](https://getecoback.com/api/mcp-tools?category=Gartenalltag&view=compact)

Maße, Typenschilder und Ersatzteilunterlagen vor der Entscheidung prüfen. [Gefrierpraxis](https://getecoback.com/api/mcp-tools?category=Gefrierpraxis&view=compact) · [Geschirrspüler-Einbau](https://getecoback.com/api/mcp-tools?category=Geschirrsp%C3%BCler-Einbau&view=compact) · [Wäschesäule](https://getecoback.com/api/mcp-tools?category=W%C3%A4sches%C3%A4ule&view=compact) · [Lüftungskauf](https://getecoback.com/api/mcp-tools?category=L%C3%BCftungskauf&view=compact) · [Ersatzteilnachweis](https://getecoback.com/api/mcp-tools?category=Ersatzteilnachweis&view=compact).

Zubehör, Herstellerbedingungen und die Rückgabe eines Altgeräts prüfen. [Dunstabzug](https://getecoback.com/api/mcp-tools?category=Dunstabzug&view=compact) · [Backofenzubehör](https://getecoback.com/api/mcp-tools?category=Backofenzubeh%C3%B6r&view=compact) · [Brausenzubehör](https://getecoback.com/api/mcp-tools?category=Brausenzubeh%C3%B6r&view=compact) · [Rollenzubehör](https://getecoback.com/api/mcp-tools?category=Rollenzubeh%C3%B6r&view=compact) · [Altgeräte-Rücknahme](https://getecoback.com/api/mcp-tools?category=Altger%C3%A4te-R%C3%BCcknahme&view=compact).

Kochgeschirr, Ladungen, Programmbelege und elektrische Betriebszustände im Alltag prüfen. [Induktionsgeschirr](https://getecoback.com/api/mcp-tools?category=Induktionsgeschirr&view=compact) · [Betriebszustände](https://getecoback.com/api/mcp-tools?category=Betriebszust%C3%A4nde&view=compact) · [Spülstatus](https://getecoback.com/api/mcp-tools?category=Sp%C3%BClstatus&view=compact) · [Airfryer-Behälter](https://getecoback.com/api/mcp-tools?category=Airfryer-Beh%C3%A4lter&view=compact) · [Kompaktspülen](https://getecoback.com/api/mcp-tools?category=Kompaktsp%C3%BClen&view=compact).

### Vom Messwert zur Entscheidung

- [Mit gemessenem Duschdurchfluss ein eigenes Wasserbudget einhalten](https://getecoback.com/mcp.html#duschbudget-beispiel)

- [Zwei Geräteeinstellungen mit einer gegenläufigen Messfolge vergleichen](https://getecoback.com/mcp.html#strommessung-abba-beispiel)

- [Ein Startfenster für zwei Gerätephasen vergleichen](https://getecoback.com/mcp.html#stromfenster-mehrphasen-beispiel)

- [Stromrechnung mit dem passenden Messzeitraum vergleichen](https://getecoback.com/mcp.html#stromrechnung-messfenster-beispiel)

- [Eine größere Wassermenge auf passende Füllungen aufteilen](https://getecoback.com/mcp.html#wasserkocher-fuellsplitt-beispiel)

### Weitere Fragen zum Ausprobieren

- [Kann mein MeacoDry Arete One 20L in ein höher liegendes Becken abpumpen?](https://getecoback.com/mcp.html#ablauf-beispiel)

- [Wie viel Kühlleistung braucht ein 20 m² großes Zimmer bei normaler Sonne?](https://getecoback.com/mcp.html#btu-beispiel)

- [Was kosten 100 vergleichbare Betriebstage bei 2 kWh pro Tag?](https://getecoback.com/mcp.html#strom-beispiel)

- [Wann rechnet sich ein 300 € teurer Ersatz bei 200 kWh Minderverbrauch im Jahr?](https://getecoback.com/mcp.html#wechsel-beispiel)

- [Was kostet eine gleich trockene Wäscheladung mit dem Trockner oder Entfeuchter?](https://getecoback.com/mcp.html#waesche-beispiel)

### Ausgewählte Werkzeuge und Ratgeber

**entfeuchter_ablaufcheck**Liegt der Abfluss höher als der Auslass des Entfeuchters? Prüfe Schlauchgefälle, mögliche Pumpen und Tankbetrieb für dein genaues Modell. [Beispiel für den Keller](https://getecoback.com/mcp.html#ablauf-beispiel)

**geraet_wahl**Der nächste Schritt bei Hitze, Feuchte, Kälte oder stickiger Luft. Bei Hitze zuerst [Temperatur und sicheres Lüftungsfenster vergleichen](https://getecoback.com/guide/dachgeschoss-kuehlen.html#dachgeschoss-ohne-durchzug). Bei Feuchte nutzt das Tool dieselben sechs Entscheidungszweige wie die Website: erst messen, weiter beobachten, Ursache klären, kalte Räume prüfen, Wäschekosten vergleichen oder gezielt Geräte vergleichen. Eine Raumfläche allein ergibt keine Liter-Empfehlung. Bei Kälte zeigt das Tool die Dämmannahmen und führt bei hoher Schätzung zur Prüfung von Heizlast und Stromkreis. [Beispiel für 60 m²](https://getecoback.com/mcp.html#heizlast-beispiel).

**btu_empfehlung**Empfohlene Kühlleistung (BTU) für einen Raum aus m² und Sonneneinstrahlung, mit passender Geräteklasse. Formel: 340 BTU/m² × Sonnenfaktor.

**fensterabdichtung_laenge**Benötigte Länge einer Fensterabdichtung aus den Flügelmaßen (Umfang = 2 × (Breite + Höhe)), plus passende Konfektionsgröße — für Kipp-, Drehkipp- und Dachfenster.

**hitzewelle_vorschau**Live-Maximaltemperatur der nächsten 3 Tage für Berlin/Frankfurt/München (open-meteo), mit Einordnung ab 28 °C / 32 °C — dieselbe Datenquelle wie das Hitzeband dieser Website.

**klimaanlage_stromkosten**Stromkosten eines Klimageräts: Watt × Stunden × Arbeitspreis × Kompressor-Auslastung.

**heizleistung_watt**Benötigte Heizleistung in Watt für einen Raum (Infrarot/Elektro) aus Fläche und Dämmstandard — 60 W/m² Neubau, 80 Bestand, 100 Altbau — inklusive Betriebskosten pro Volllaststunde und Hinweis, ab wann zwei Panels sinnvoller sind.

**ratgeber_suche**Durchsucht veröffentlichte Ratgeber mit vorhandener Textansicht und liefert Titel, kanonische URL und eine Kurzbeschreibung zur Aufgabe. Jeder Treffer kann mit ratgeber_lesen abgerufen werden. Optional auf Deutsch oder Englisch eingegrenzt.

**ratgeber_lesen**Liest die redaktionelle Textansicht oder einen ausgewiesenen Abschnitt mit Bedingungen und Quellen. Verwende den exakten Seitenpfad oder die HTTPS-URL dieser Website. Eine Abschnitts-URL enthält ihren Anker. Lange Auszüge sind markiert und verlinken die vollständige Textansicht.

**taupunkt_lueften**Vergleicht den Außentaupunkt mit einer Wandtemperatur, die 2 °C unter der Raumluft geschätzt wird. Für die Trocknungswirkung sind die Innenluftfeuchte und die gemessene kälteste Oberfläche nötig.

## Duschdurchfluss messen und ein Wasserbudget planen

- Miss bei üblicher Einstellung. Fließen in 15 Sekunden 2,25 Liter in den Messbehälter, ergibt duschdurchfluss_messen einen Durchfluss von 9 l/min.

- Gib den gemessenen Durchfluss und dein selbst gewähltes Budget in dusche_zeit_bei_wasserbudget ein. Bei 72 Litern sind das rechnerisch 8 Minuten.

{"jsonrpc":"2.0","id":11,"method":"tools/call","params":{"name":"duschdurchfluss_messen","arguments":{"litres":2.25,"seconds":15}}}
{"jsonrpc":"2.0","id":12,"method":"tools/call","params":{"name":"dusche_zeit_bei_wasserbudget","arguments":{"budget_l":72,"durchfluss_l_min":9}}}
Die Zeit gilt bei konstantem Durchfluss. Zieh Wasser zum Anlaufen separat vom Gesamtbudget ab. Ändert sich die Einstellung, miss erneut. Welche Angaben du für Warmwasserkosten brauchst, zeigt der [Duschkosten-Rechner](https://getecoback.com/guide/duschen-kosten-rechner.html).

## Geräteverbrauch mit der Reihenfolge A–B–B–A vergleichen

- Wähle zwei Einstellungen A und B für dieselbe Aufgabe. Miss unter möglichst gleichen Bedingungen in der Reihenfolge A, B, B, A.

- Übertrage die vier kWh-Werte an strommessung_abba_abwechselnd. Die mittlere Differenz im Beispiel beträgt 0,20 kWh pro Lauf zugunsten von B.

{"jsonrpc":"2.0","id":13,"method":"tools/call","params":{"name":"strommessung_abba_abwechselnd","arguments":{"a_anfang_kwh":1.2,"b_anfang_kwh":1,"b_ende_kwh":1.1,"a_ende_kwh":1.3}}}
Die wechselnde Reihenfolge kann einen gleichmäßigen Zeiteffekt ausgleichen. Wiederhole den Vergleich bei schwankenden Bedingungen. Das [Strommess-Protokoll](https://getecoback.com/strommess-protokoll.html) hilft, Messbedingungen festzuhalten.

## Ein Startfenster für zwei Gerätephasen vergleichen

- Notiere den tatsächlichen Preis pro kWh für vier aufeinanderfolgende, gleich lange Zeitfenster und den Verbrauch je Gerätephase. Jede Phase belegt ein Fenster.

- Im Beispiel kosten die Fenster 0,30, 0,20, 0,40 und 0,25 €/kWh. Für die beiden Phasen mit 0,8 und 0,2 kWh ergibt der Start im zweiten Fenster mit 0,24 € die niedrigsten rechnerischen Stromkosten.

{"jsonrpc":"2.0","id":14,"method":"tools/call","params":{"name":"stromfenster_mehrphasen_start","arguments":{"preis_1_eur_kwh":0.3,"preis_2_eur_kwh":0.2,"preis_3_eur_kwh":0.4,"preis_4_eur_kwh":0.25,"phase_1_kwh":0.8,"phase_2_kwh":0.2}}}
Die Preise sind Beispielwerte. Nutze den Arbeitspreis für deinen Tarif und prüfe vorab, in welchen Fenstern das Gerät tatsächlich starten kann. Der [Strompreis-Radar](https://getecoback.com/guide/strompreis-radar.html) erklärt den Unterschied zwischen Börsenpreis und Haushaltstarif.

[Eingabeschema, Beispiel und Quelle als JSON](https://getecoback.com/api/mcp-tools?view=examples&tool=stromfenster_mehrphasen_start).

## Wasser auf mehrere Füllungen aufteilen

Trage den gesamten Bedarf und die Füllgrenzen aus der eigenen Anleitung in Millilitern ein. Im Beispiel sind 1.900 ml nötig. Jede Füllung muss zwischen 400 und 1.700 ml liegen. Zwei gleich große Füllungen à 950 ml decken den Bedarf ohne Überschuss.

{"jsonrpc":"2.0","id":15,"method":"tools/call","params":{"name":"wasserkocher_fuellsplitt_mindestmenge","arguments":{"bedarf_ml":1900,"min_ml":400,"max_ml":1700}}}
[Eingabeschema und erwartete Felder als JSON](https://getecoback.com/api/mcp-tools?view=examples&tool=wasserkocher_fuellsplitt_mindestmenge) · [Füllgrenzen und Modelle im Ratgeber](https://getecoback.com/produkte.html#entscheidung-wasserkocher)

## Stromrechnung mit dem passenden Messzeitraum vergleichen

Von 240 kWh in 40 Messtagen ziehst du 24 kWh für vier Tage vor dem Abrechnungszeitraum und 36 kWh für sechs Tage danach ab. Für die 30 Tage der Rechnung bleiben 180 kWh. Die Rechnung weist 183 kWh aus. Der Unterschied beträgt 3 kWh. Für den Vergleich müssen Zähler und Stichtage übereinstimmen.

{"jsonrpc":"2.0","id":16,"method":"tools/call","params":{"name":"stromrechnung_messfenster_randtage","arguments":{"gesamt_tage":40,"abrechnung_tage":30,"vorlauf_tage":4,"nachlauf_tage":6,"gesamt_kwh":240,"vorlauf_kwh":24,"nachlauf_kwh":36,"rechnung_kwh":183}}}
[Eingabeschema und erwartete Felder als JSON](https://getecoback.com/api/mcp-tools?view=examples&tool=stromrechnung_messfenster_randtage) · [Strommess-Protokoll](https://getecoback.com/strommess-protokoll.html)

## Drei kopierbare Aufrufe mit Messwerten

### Strommessung auf 100 vergleichbare Tage hochrechnen

2 kWh in 24 Stunden ergeben 200 kWh in 100 Tagen. Bei 0,30 €/kWh sind das 60 €. Verwende eine Messung aus einem repräsentativen Betrieb.

{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"strommessung_hochrechnen","arguments":{"kwh":2,"hours":24,"days":100,"price":0.3}}}

### Altgerät behalten oder ersetzen

400 statt 200 kWh im Jahr bedeuten bei 0,30 €/kWh eine Differenz von 60 € pro Jahr. Bei 300 € Anschaffungskosten liegt der einfache Rückfluss bei fünf Jahren. Reparaturen und Restwert kommen in dieser Rechnung nicht vor.

{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"geraetewechsel_rechnen","arguments":{"oldKwh":400,"newKwh":200,"purchase":300,"years":10,"price":0.3}}}

### Wäsche bei gleichem Trocknungsgrad vergleichen

2 kWh für den Trockner und 1 kWh für den Entfeuchter ergeben 0,60 € und 0,30 € pro Ladung. Vergleiche dieselbe Wäschemenge und Endtrockenheit. Setze comparable bei abweichenden Bedingungen auf false.

{"jsonrpc":"2.0","id":9,"method":"tools/call","params":{"name":"waesche_trocknungskosten","arguments":{"dryer":2,"dehum":1,"price":0.3,"comparable":true}}}

## Welcher Ersatzfilter passt zum Beurer LR 401?

Die deutsche Beurer-Zuordnung nennt die Artikelnummer 69309 für den LR 401. Vergleiche die Modellkennung auf dem Typenschild und prüfe die [genaue Zuordnung mit Herstellerquelle](https://getecoback.com/ersatzfilter.html#beurer-lr401). Bei einem anderen Modellzusatz zuerst die passende Herstellerfreigabe prüfen.

{"jsonrpc":"2.0","id":11,"method":"tools/call","params":{"name":"luftreiniger_ersatzfilter_zuordnung","arguments":{"model":"beurer-lr401"}}}

### Welcher Filter passt zu meinem Philips Series 2000?

Die deutsche Philips-Tabelle ordnet dem HU4803/01 den FY2401/30 und dem HU2716/10 den FY3446/30 zu. Prüfe die vollständige Modellnummer einschließlich Schrägstrich am Typenschild. Der [Filterabgleich mit Herstellerquellen](https://getecoback.com/guide/luftbefeuchter-ratgeber.html#philips-verdunsterfilter) zeigt beide Fälle und die Grenzen der Zuordnung.

{"jsonrpc":"2.0","id":12,"method":"tools/call","params":{"name":"philips_verdunsterfilter_zuordnung","arguments":{"model":"HU2716/10","candidate":"FY2401/30"}}}

### Was kostet eine Heizdecke für zwei Stunden?

Bei angenommenen 110 W über zwei Stunden und 0,35 €/kWh ergeben sich 0,22 kWh und rund 0,08 €. Verwende deine eigene Leistung und erlaubte Laufzeit. Im [Heizdecken-Rechner](https://getecoback.com/guide/heizdecke-stromverbrauch.html#waerme-rechner) findest du auch die Messmethode für den tatsächlichen Verbrauch.

{"jsonrpc":"2.0","id":13,"method":"tools/call","params":{"name":"heizdecke_stromkosten_nennleistung","arguments":{"nennleistung_w":110,"laufzeit_h":2,"arbeitspreis_kwh":0.35}}}

### Zwei Hygrometer zeigen 55 % und 60 %

Mit je ±3 Prozentpunkten ergeben sich 52–58 % und 57–63 % relative Feuchte. Die Bereiche überschneiden sich von 57 bis 58 %. Prüfe Messort, Temperatur, Angleichzeit und die Gültigkeit der Geräteangaben vor dem [Vergleich der Messbereiche](https://getecoback.com/guide/luftfeuchtigkeit-richtig-messen.html#hygrometer-vergleichen).

{"jsonrpc":"2.0","id":14,"method":"tools/call","params":{"name":"hygrometer_messbereiche","arguments":{"reading_a_pct":55,"accuracy_a_pp":3,"reading_b_pct":60,"accuracy_b_pp":3}}}

### Welche EAN passt zum De’Longhi PAC N90 ECO Silent?

Gleiche den vollständigen Namen PAC N90 ECO Silent und die EAN 8004399512351 mit Händlerangaben und Typenschild ab. Bei fehlender oder widersprüchlicher Kennung führt der [Modellabgleich](https://getecoback.com/guide/delonghi-pac-n90-test.html#testlage) zuerst zu den Herstellerunterlagen.

{"jsonrpc":"2.0","id":15,"method":"tools/call","params":{"name":"pac_n90_ean_abgleichen","arguments":{"ean":8004399512351,"modell":"PAC N90 ECO Silent"}}}

### Welche schmale Saugdüse passt an die Kärcher WV 6 Plus?

Kärcher Deutschland führt den exakten Namen WV 6 Plus sowohl bei der gelben 2.633-512.0 als auch bei der weißen 2.633-532.0. Die 170 mm helfen bei der Vorauswahl. Vor einer Bestellung [Gerätevariante, Artikelnummer und Angebotsumfang klären](https://getecoback.com/produkte.html#kaercher-170mm-saugduese).

{"jsonrpc":"2.0","id":21,"method":"tools/call","params":{"name":"fenstersauger_170mm_saugduese_geraetezuordnung","arguments":{"geraet":"WV 6 Plus","teilenummer":"2.633-532.0","angebotsart":"komplette_saugduese"}}}

### Passt AquaClean CA6903/10 zur EP2220/10?

Der Check gleicht den vollständigen Modellnamen und die genaue Filterpackung ab. Für Bosch TIE20301 und De’Longhi ECAM22.110.B gelten eigene Kennungen. [Wasserfilter und Originalquellen vergleichen](https://getecoback.com/produkte.html#kaffee-wasserfilter).

{"jsonrpc":"2.0","id":20,"method":"tools/call","params":{"name":"kaffeevollautomat_intenza_aquaclean_filterfamilie_modellpruefung","arguments":{"modell":"EP2220/10","filter":"CA6903/10"}}}

### Passt ein gemeinsamer Beutel für Miele Guard S1 und L1?

Für die beiden genannten Modellreihen ist TU gelistet. Der Guard M1 führt CO. [Den Beuteltyp am eigenen Modell und vorhandenen Vorrat prüfen](https://getecoback.com/produkte.html#miele-staubsaugerbeutel).

{"jsonrpc":"2.0","id":23,"method":"tools/call","params":{"name":"miele_zwei_sauger_vorrat_beutel_abluftfilter_getrennt","arguments":{"erstes_modell":"guard_s1","zweites_modell":"guard_l1","vorrat_soll_hepa_serie_abdecken":false}}}

### Welcher HEPA-Ersatzfilter gehört zum Trotec TTK 70 HEPA Plus?

Beim Artikel 7710000077 widersprechen sich Überschrift und Merkmalliste zur Bauzeit. Lass den Filter für das konkrete Typenschild vom Hersteller bestätigen. [Beide Angaben und den Staubfilter prüfen](https://getecoback.com/guide/trotec-luftentfeuchter-test.html#ttk70-hepa-filter).

{"jsonrpc":"2.0","id":22,"method":"tools/call","params":{"name":"trotec_ttk70_hepa_filter_generation","arguments":{"modell":"TTK 70 HEPA Plus","bauzeit":"nach_dezember_2023","angebot_kennung":"7710000077"}}}

### Wie viel schafft der Trotec TTK 75 ECO bei 10 °C?

20 l/24 h stehen in der Trotec-Anleitung bei 30 °C und 80 %. Bei 10 °C und 60 % liefert der Betriebsbereich allein keinen Literwert. [Prüfpunkte, Anbieterangabe und Kaufgrenze ansehen](https://getecoback.com/guide/trotec-luftentfeuchter-test.html#ttk75-pruefpunkt).

{"jsonrpc":"2.0","id":19,"method":"tools/call","params":{"name":"trotec_ttk75_eco_pruefpunkt","arguments":{"modell":"ttk_75_eco","temperatur_c":10,"luftfeuchte_prozent":60}}}

### Sind 39 und 64 dB bei Klimageräten direkt vergleichbar?

Die originale PortaSplit nennt 39 dB(A) Schalldruck bei 1 m im Silent-Modus. Das Energielabel des PAC N90 ECO Silent nennt 64 dB Schallleistung. Der Vergleich liefert keine Pegeldifferenz. [Messbedingungen und Quellen ansehen](https://getecoback.com/guide/delonghi-pac-n90-test.html#lautstaerke).

{"jsonrpc":"2.0","id":18,"method":"tools/call","params":{"name":"klimaanlage_geraeusch_vergleich","arguments":{"pegel_a_dba":39,"pegel_b_dba":64,"groesse_a":"schalldruck","groesse_b":"schallleistung","gleiche_bedingungen":false}}}

### Welche tesamoll-Fensterdichtung liegt bei 4 mm im Maßbereich?

Für die benannten Klebeprofile liegen bei 4 mm das P- und D-Profil im dokumentierten Spaltbereich. Eine Nut oder eine zweite Dichtungsebene vor dem Kauf klären. [Maße und tesa-Quellen prüfen](https://getecoback.com/guide/fenster-zugluft-mietwohnung.html#dichtungsprofil).

{"jsonrpc":"2.0","id":17,"method":"tools/call","params":{"name":"tesamoll_fensterdichtung_profil_pruefen","arguments":{"dichtungsart":"tesamoll_klebeprofil","spalt_min_mm":4,"spalt_max_mm":4}}}

### Ist ein 60 mm breiter Fensterfalz zu breit?

Die Standardhalterung der originalen Midea PortaSplit ist laut deutscher Zeichnung für den Falz eines nach innen öffnenden Fensters mit höchstens 45 mm Breite und mindestens 20 mm Höhe angegeben. Ein bestätigter Falz von 60 mm Breite liegt 15 mm darüber. Im [Fensterfalz-Abgleich](https://getecoback.com/guide/midea-portasplit-ausverkauft-alternativen.html#fensterfalz) stehen Messstelle und Grenzen der Maßprüfung.

{"jsonrpc":"2.0","id":16,"method":"tools/call","params":{"name":"midea_portasplit_fensterfalz_pruefen","arguments":{"angebot_ean":4048164116478,"halterung":"original_standard","fenster":"nach_innen_oeffnend","messbezug":"falz_nach_zeichnung","falzbreite_mm":60,"falzhoehe_mm":0}}}

## Kann die Außenluft meinen Keller trocknen?

Bei 28 °C und 60 % draußen liegt der Taupunkt bei 19,5 °C. Im Keller ergeben 17 °C und 65 % einen Taupunkt von 10,4 °C. An der gemessenen 15 °C kalten Wand kann die Außenluft kondensieren. Der [Taupunkt-Check mit eigenen Messwerten](https://getecoback.com/guide/keller-lueften-sommer.html#taupunkt) prüft den Feuchtevergleich und die Wandtemperatur zusammen.

{"jsonrpc":"2.0","id":10,"method":"tools/call","params":{"name":"keller_lueften_taupunkt_messwerte","arguments":{"aussen_c":28,"aussen_rh_prozent":60,"innen_c":17,"innen_rh_prozent":65,"wand_c":15}}}

## Kann mein MeacoDry Arete One 20L ins höher liegende Waschbecken abpumpen?

Für eine Schlauchstrecke bergauf brauchst du eine passende Pumpe oder einen anderen Wasserweg. Auch eine kurze Schwelle unterbricht das Gefälle zum tieferen Abfluss. Für das separat angebotene Arete One Pumpenzubehör nennt der deutsche Meaco-Vertrieb bis zu 2,5 m Förderhöhe und einen mitgelieferten 3-m-Schlauch. Prüfe den ganzen Wasserweg vor dem Kauf oder nutze den vorgesehenen Tank. Die Nachweise stehen im [Ablaufvergleich für den Keller](https://getecoback.com/guide/luftentfeuchter-keller.html#ablauf-vor-kauf).

{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"entfeuchter_ablaufcheck","arguments":{"drain":"level_or_uphill","model":"meaco-one-20"}}}

## Kühlleistung für 20 m² abschätzen

Bei normaler Sonne ergibt die Faustformel rund 7.000 BTU/h. Für eine genauere Abschätzung prüfe Deckenhöhe, Personen und offene Küchen im [BTU-Rechner](https://getecoback.com/guide/btu-rechner.html).

{"jsonrpc":"2.0","id":10,"method":"tools/call","params":{"name":"btu_empfehlung","arguments":{"qm":20,"sonne":"normal"}}}

## Heizlast vor dem Gerätekauf prüfen

Bei 60 m² liefert das Rechenmodell 3.600 W bei guter, 4.800 W bei mittlerer und 6.000 W bei schlechter Dämmung. Vor einem Kauf [Raumheizlast und vorhandene Stromkreise prüfen lassen](https://getecoback.com/guide/infrarotheizung-watt-rechner.html#ueber-2-000-watt-besser-zwei-panels). Ohne gemessene Fläche zeigt das Tool ein Beispiel für 20 m² und bittet um die tatsächliche Fläche.

{"jsonrpc":"2.0","id":11,"method":"tools/call","params":{"name":"geraet_wahl","arguments":{"problem":"zu_kalt","qm":60}}}

## Feuchte prüfen: drei kopierbare Aufrufe

Die Beispiele sind JSON-RPC-Nachrichten für tools/call am Endpoint oben. problem und qm bleiben kompatibel. Bei Feuchte sind purpose, humidity und temperature optional; fehlende Messangaben führen zuerst zum Messen.

### 1. Noch keine Messung

{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"geraet_wahl","arguments":{"problem":"feucht_schimmel","qm":20}}}
Ergebnis: Temperatur und Feuchte beobachten. Aus 20 m² allein lässt sich kein Gerätekauf begründen.

### 2. Wiederholt hohe Feuchte im kalten Raum

{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"geraet_wahl","arguments":{"problem":"feucht_schimmel","purpose":"room","humidity":"high","temperature":"cold"}}}
Ergebnis: Leistung bei den tatsächlichen Bedingungen vergleichen. Unter 15 °C ist hier ein Prüfsignal, keine allgemeine Abschaltgrenze. [Kellerbedingungen und Entscheidungshilfe](https://getecoback.com/guide/luftentfeuchter-keller.html#eb-moisture-choice).

### 3. Nasse Wand, Leck oder Schimmel

{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"geraet_wahl","arguments":{"problem":"feucht_schimmel","purpose":"damage"}}}
Ergebnis: Ursache klären; ein Gerät ersetzt die fachliche Prüfung nicht. [Ursachen und Grenzen](https://getecoback.com/guide/luftentfeuchter-gegen-schimmel.html).

purpose: room, laundry oder damage. humidity: unknown, normal (meist 40–60 % oder darunter) oder high (wiederholt über 60 %). temperature: unknown, warm (mindestens 15 °C) oder cold (darunter). Diese Kategorien sind Orientierung, keine Ferndiagnose oder Schimmelfrei-Garantie.

Die [Entscheidungshilfe im Browser](https://getecoback.com/guide/luftentfeuchter-ratgeber.html#eb-moisture-choice) verarbeitet ihre Auswahl lokal. Der MCP-Aufruf übermittelt seine Argumente dagegen an unseren Server. Übermittle keine persönlichen Daten oder freien Beschreibungen.

## Wäschekosten: finden und die Quellen lesen

{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"ratgeber_suche","arguments":{"frage":"Wäsche trocknen Wohnung Stromkosten","sprache":"de","max":3}}}
{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"ratgeber_lesen","arguments":{"pfad":"/waeschetrockner-oder-luftentfeuchter.html"}}}
Die Textansicht erklärt den Vergleich bei gleicher Wäschemenge und gleichem Trocknungsgrad. Sie verlinkt die Originalquellen zum Energielabel. Rechenbeispiele sind keine Produktmessungen.

Für Wärmepumpen-, Kondens- oder Ablufttrockner und Luftentfeuchter nutze den [Kostenvergleich je Ladung](https://getecoback.com/waeschetrockner-oder-luftentfeuchter.html#laundry-check) mit zwei eigenen Messwerten. Wenn du nur den Entfeuchter gemessen hast, öffne die [Einzelrechnung für den Luftentfeuchter](https://getecoback.com/waeschetrockner-oder-luftentfeuchter.html#luftentfeuchter-waesche-kosten).

## Herstellerbelege im passenden Abschnitt lesen

Wenn ratgeber_suche einen Abschnitt ausweist, übergib dessen Link mit Anker an ratgeber_lesen. So erhältst du etwa die [Angaben zum Bosch-Verbindungssatz](https://getecoback.com/produkte.html#waeschesaeule-zubehoer) als Textauszug mit Quellen.

{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"ratgeber_lesen","arguments":{"pfad":"/produkte.html#waeschesaeule-zubehoer"}}}
Im gehosteten Kompaktprofil nutzt du ecoback_werkzeug_ausfuehren mit name: "ratgeber_lesen" und der Abschnitts-URL in eingaben.pfad.

## In deinem Client einrichten

Der vollständige Katalog bietet direkten Zugriff auf einzelne Werkzeuge, die Ratgebersuche und die Wettervorschau. Öffne den Installationsdialog deines Editors oder trage die Verbindungsadresse manuell ein. Für Clients mit wenigen Werkzeugplätzen gibt es das [Kompaktprofil](https://getecoback.com/mcp.html#kompaktprofil).

In Cursor installieren
In VS Code installieren

### Claude (claude.ai / Desktop) — als Connector

Einstellungen → Connectors → „Custom Connector" hinzufügen und diese URL eintragen:

https://getecoback.com/mcp/v1

### Claude Code

claude mcp add --transport http getecoback https://getecoback.com/mcp/v1

### Cursor

{"mcpServers":{"getecoback":{"url":"https://getecoback.com/mcp/v1"}}}

### VS Code

{"servers":{"getecoback":{"type":"http","url":"https://getecoback.com/mcp/v1"}}}

### EcoBack lokal installieren (MCPB)

[Downloadseite und Installationsanleitung öffnen](https://github.com/f-tiger/getecoback-mcp#connect) · [Aktuelle Version im offiziellen MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.f-tiger%2Fecoback-local-tools/versions/latest)

Öffne die heruntergeladene MCPB-Datei in einem Client, der dieses Format unterstützt. Das Paket benötigt Node.js 22 oder neuer und rechnet auf deinem Gerät. Live-Wetter und Online-Ratgeber werden im vollständigen Modus nur bei einem entsprechenden Werkzeugaufruf abgerufen.

#### Erste Rechnung ohne Internet

Starte im entpackten Ordner das geprüfte Beispiel für die Taupunktprüfung:

node src/find-tools.mjs --example fenster_oberflaeche_taucheck
Bei **20 °C Raumtemperatur, 60 % relativer Luftfeuchte und 10 °C an der Innenscheibe** gibt das Beispiel einen Taupunkt von **rund 12 °C** aus. Die Scheibe liegt 2 °C darunter, sodass Kondenswasser möglich ist. Für dein Fenster brauchst du die drei Messwerte vom selben Zeitpunkt. [Messwerte prüfen und die Anleitung teilen](https://getecoback.com/guide/fenster-beschlagen-innen.html#fenstersauger-gegen-kondenswasser).

Im lokalen Kompaktmodus mit --compact kannst du dieselbe Aufgabe suchen. Sende die Frage „Im Schlafzimmer sind 20 Grad bei 60 % Luftfeuchtigkeit. Morgens hat die Innenscheibe 10 Grad. Warum wird sie nass?“ an ecoback_werkzeug_finden. Der Treffer fenster_oberflaeche_taucheck zeigt die drei benötigten Eingaben.

Für ein anderes Beispiel suche nach EAN 4048164116478, um die [Fensterfalzprüfung für die originale Midea PortaSplit](https://getecoback.com/guide/midea-portasplit-ausverkauft-alternativen.html#fensterfalz) zu finden.

### Zwei Werkzeuge für deinen Assistenten

Wähle im MCP-Client „Streamable HTTP“ und kopiere diese Adresse in das URL-Feld. Für die Verbindung brauchst du keine Anmeldung.

https://getecoback.com/mcp/v1?profile=compact
Für Claude Code kannst du den Anschluss so anlegen:

claude mcp add --transport http ecoback-kompakt 'https://getecoback.com/mcp/v1?profile=compact'
tools/list zeigt zwei Werkzeuge. Übergib deine Frage als frage an ecoback_werkzeug_finden. Der Treffer enthält einen Namen und sein Eingabeschema. Sende diesen Namen als name und deine Werte als eingaben an ecoback_werkzeug_ausfuehren.

Das HTTP-Kompaktprofil kann auch geprüfte Ratgeberabschnitte zurückgeben. Steht ein Link unter guides, öffne guide_url für die genaue Stelle und zitiere die Seite unter citation_url. [Rechenbeispiel mit 30 Cent Strom und 12 Cent Gas ansehen](https://getecoback.com/guide/klimaanlage-mit-heizfunktion.html#heizkosten-klimaanlage-gas).

#### Beispiel für einen kalten Keller

„Was schafft der Meaco Arete One 20L bei 10 Grad und 60 Prozent im kalten Keller?“ Der passende Treffer heißt kellerentfeuchter_pruefpunkt_abgleichen. So sieht der zweite Aufruf für wiederholt gemessene Werte und auffällige Feuchte aus:

{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"ecoback_werkzeug_ausfuehren","arguments":{"name":"kellerentfeuchter_pruefpunkt_abgleichen","eingaben":{"modell":"meaco-one-20","temperatur_c":10,"relative_feuchte_pct":60,"wiederholt_gemessen":true,"befund":"feuchte_auffaellig"}}}}
Für 10 °C und 60 % relative Feuchte nennt Meaco 3,4 Liter pro Tag bei 180 W. Das sind Herstellerwerte für diesen Prüfpunkt. Beim Comfee MDDF-20DEN7 ohne WF stehen die angegebenen 20 Liter pro Tag bei 30 °C und 80 %. Entzugsleistung und Leistungsaufnahme bei den gemessenen Kellerbedingungen bleiben dort offen. [Meaco Deutschland, Leistungstabelle](https://eu.meaco.com/products/meacodry-arete-one-20l-luftentfeuchter-luftreiniger) · [Comfee Deutschland, Datenblatt Seite 2](https://www.feelcomfee.com/content/dam/comfee-aem/de/produkte/klimatisieren-heizen/mddf-20den7/comfee-MDDF-20DEN7-Datenblatt.pdf#page=2).

Bei einem passenden, wiederholt gemessenen Meaco-Prüfpunkt führt entry_url zum vorhandenen Modellvergleich. Übernimm beim Verlinken die vollständige Adresse aus der Antwort.

Unterstützt dein Client MCP-Ressourcen, öffne mit resources/read die URI ecoback://evidence/de/kellerentfeuchter. Sie bündelt Modellquellen und Hinweise zum Wasserablauf. Miss Temperatur und Luftfeuchte mehrere Tage am selben Ort. Bei unauffälligen Werten kannst du auf einen Kauf verzichten. Bei nassen Wänden zuerst die Ursache klären. [Kellerbedingungen und Gerätewahl prüfen](https://getecoback.com/guide/luftentfeuchter-keller.html#kalter-keller).

### Werkzeuge im vollständigen Katalog finden

tools/list liefert bis zu 100 Werkzeuge pro Seite. Enthält das Ergebnis nextCursor, sende seinen unveränderten Wert im nächsten tools/list-Aufruf als params.cursor. Ohne nextCursor ist die Liste vollständig.

Der [JSON-Katalog](https://getecoback.com/api/mcp-tools) unterstützt q für Suchbegriffe und category für Kategorien. Für eine knappe Übersicht kannst du view=compact ergänzen. Diese Ansicht liefert Namen, Beschreibung, Kategorie und verfügbare Quellenlinks. [Kompakte Liste für Messpraxis](https://getecoback.com/api/mcp-tools?category=Messpraxis&view=compact).

Für kurze Suchlisten ergänze limit=24. Zulässig sind ganze Zahlen von 1 bis 100. Wenn nextOffset zurückkommt, sende diesen Wert als offset mit denselben Suchfiltern und derselben Seitengröße. Ändert sich zwischen den Abrufen version, beginne bei der ersten Seite. Ein offset braucht ein limit und muss eine nichtnegative ganze Zahl sein. total zählt alle Treffer, returned die Einträge auf dieser Seite und catalogueTotal alle aufrufbaren Katalognamen. [Zweite Seite der Suche zu Strom](https://getecoback.com/api/mcp-tools?view=compact&q=Strom&limit=24&offset=24).

Sobald du den Werkzeugnamen kennst, liefert tool=EXAKTER_NAME ohne den Kompaktmodus das zugehörige Eingabeschema. [Vertrag für duschdurchfluss_messen](https://getecoback.com/api/mcp-tools?tool=duschdurchfluss_messen).

view=examples zusammen mit tool=EXAKTER_NAME zeigt das Eingabeschema, geprüfte Beispielargumente, erwartete Ergebnismerkmale und die Quelle. Wetterdaten und Ratgeber-Treffer ändern sich. Sende deine Eingaben dann mit tools/call. [Beispieldaten für das Stromfenster](https://getecoback.com/api/mcp-tools?view=examples&tool=stromfenster_mehrphasen_start) · [Beispiel für Klimaanlagen-Stromkosten](https://getecoback.com/api/mcp-tools?view=examples&tool=klimaanlage_stromkosten).

In der vollständigen Liste zählt total die aufrufbaren Namen. distinctTotal zählt die unterschiedlichen Aufgaben. equivalent_task verweist bei einem zusätzlichen Namen auf die gleichwertige Aufgabe.

Zitiere die kanonische Seite aus citation_url. Wenn citation_markdown_url vorhanden ist, kannst du darüber die Textfassung lesen. Bei ausgewählten Werkzeugen führt guide_url im Katalog und im Ergebnis von tools/call direkt zum passenden Abschnitt. Übernimm die Einheiten und Annahmen aus dem Ergebnis.

### Offizieller MCP-Registry-Eintrag

Verwende https://getecoback.com/mcp/v1 für die Einrichtung. Der [offizielle Registry-Eintrag](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.f-tiger%2Fhvac-btu-heat-klimaanlage/versions/latest) und die [Discovery-Datei von EcoBack](https://getecoback.com/.well-known/mcp.json) führen zu dieser Adresse. Die bisherigen Adressen /mcp und /mcp/ erreichen denselben Dienst. Ältere Registry-Einträge können eine frühere Version anzeigen.

Der [Quellcode des Online-Dienstes](https://github.com/f-tiger/agi-site/tree/main/sites/getecoback) und der [Quellcode des lokalen Pakets](https://github.com/f-tiger/getecoback-mcp) sind öffentlich einsehbar. Die [Lizenz des Dokumentationsspiegels](https://github.com/f-tiger/getecoback-mcp/blob/main/LICENSE) nennt CC BY 4.0 für die Dokumentation und zusätzlich MIT für das Synchronisationsskript.

## Quellen und Datenschutz

Die Antworten enthalten Quellen zum Nachlesen; ob ein Assistent sie zitiert, entscheidet der Client. Die Nutzungsstatistik erfasst ausgeführte Fachwerkzeuge mit Werkzeugname und vorgegebenem Ergebniscode. Das Kompaktprofil zählt ausgeführte Werkzeuge und die Ausgabe eines festen Einstiegs zum Modellvergleich. Für diesen Einstieg werden Seitenaufrufe und Klicks zur passenden Modellsuche getrennt zusammengefasst. Die übermittelten Eingaben werden für die Antwort verarbeitet und nicht in der Nutzungsstatistik gespeichert. Wir erfassen außerdem begrenzte Client-Angaben zur Einordnung automatisierter Aufrufe. Keine IP-Adresse, Nutzerkennung oder MCP-Cookies. Einzelheiten stehen in der [Datenschutzerklärung](https://getecoback.com/datenschutz.html). Die Website finanziert sich über Amazon-Affiliate-Links auf HTML-Seiten; die MCP-Antworten enthalten keine solchen Kauflinks. Wir testen Geräte nicht selbst.

**Für Menschen statt Maschinen**
[Alle Rechner & Checks im Browser →](https://getecoback.com/tools.html)
[Rechner als Widget für deine Website →](https://getecoback.com/widgets.html)
[llms.txt — Maschinenlesbare Übersicht dieser Website →](https://getecoback.com/llms.txt)

## Haushalt: Modell, Messung und Etikett prüfen
[Filterkannen](https://getecoback.com/api/mcp-tools?category=Filterkannen&view=compact) · [Textilzeichen](https://getecoback.com/api/mcp-tools?category=Textilzeichen&view=compact) · [Türbodenspalt](https://getecoback.com/api/mcp-tools?category=T%C3%BCrbodenspalt&view=compact) · [Roboterpflege](https://getecoback.com/api/mcp-tools?category=Roboterpflege&view=compact) · [Kühlgerätekauf](https://getecoback.com/api/mcp-tools?category=K%C3%BChlger%C3%A4tekauf&view=compact) · [LED-Kaufprüfung](https://getecoback.com/api/mcp-tools?category=LED-Kaufpr%C3%BCfung&view=compact)

## Haushaltsgeräte im Gebrauch und beim Kauf
[Kaffeemaschinenpflege](https://getecoback.com/api/mcp-tools?category=Kaffeemaschinenpflege&view=compact) · [Waschmitteldosierung](https://getecoback.com/api/mcp-tools?category=Waschmitteldosierung&view=compact) · [Spülmittel und Wasserhärte](https://getecoback.com/api/mcp-tools?category=Sp%C3%BClmittel%20und%20Wasserh%C3%A4rte&view=compact) · [Bodenstaubsaugerpflege](https://getecoback.com/api/mcp-tools?category=Bodenstaubsaugerpflege&view=compact) · [Dampfbügelgeräte](https://getecoback.com/api/mcp-tools?category=Dampfb%C3%BCgelger%C3%A4te&view=compact) · [Stabmixer und Zubehör](https://getecoback.com/api/mcp-tools?category=Stabmixer%20und%20Zubeh%C3%B6r&view=compact) · [Mikrowellenbelege](https://getecoback.com/api/mcp-tools?category=Mikrowellenbelege&view=compact) · [Küchenwaagen](https://getecoback.com/api/mcp-tools?category=K%C3%BCchenwaagen&view=compact) · [Wasserkocherbelege](https://getecoback.com/api/mcp-tools?category=Wasserkocherbelege&view=compact) · [Toasterbelege](https://getecoback.com/api/mcp-tools?category=Toasterbelege&view=compact) · [Fenstersauger](https://getecoback.com/api/mcp-tools?category=Fenstersauger&view=compact)

---
Maschinenlesbare Übersicht: https://getecoback.com/for-agents.html · Sizing-Datensatz (CC BY 4.0): https://getecoback.com/sizing-data.json
MCP-Server für Assistenten: https://getecoback.com/mcp
Hinweis: Redaktionelle Einordnung anhand der verlinkten Quellen, keine eigenen Gerätetests. Die Website finanziert sich über Amazon-Affiliate-Links auf den HTML-Seiten — diese Markdown-Ansicht enthält bewusst keine.
