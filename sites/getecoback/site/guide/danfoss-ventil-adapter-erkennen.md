# Danfoss-Ventil erkennen: RA (23 mm), RAV (34 mm) oder RAVL?

> Welcher Danfoss-Adapter passt auf deinen Heizkörper? RA (23 mm), RAV (34 mm) und RAVL (26 mm) mit Lineal messen, von M30×1,5 unterscheiden und Fehlkauf vermeiden.

Canonical (HTML, zitierfähig): https://getecoback.com/guide/danfoss-ventil-adapter-erkennen.html

Live-Daten auf dieser Seite (stündlich, JavaScript-gerendert, in dieser Markdown-Ansicht nicht enthalten): https://getecoback.com/api/heat

Raumgröße (m²)
SonneneinstrahlungWenig (Nord, schattig)NormalStark (Süd/West, Dachlage)
Berechnen

## Interaktiver Ventil-Flansch-Rechner (Millimeter → Adaptertyp)

Standard M30 × 1,5 mm (z. B. Heimeier). FRITZ!Smart Thermo 302, tado° X und Homematic IP passen direkt ohne Adapter.

Ergebnis-Link kopieren

**Technische Übersicht:** Maßvergleich am Ventilflansch: Vor der Thermostat-Bestellung alten Kopf abnehmen und Außendurchmesser sowie Kerben prüfen (Quellen: Danfoss / tado° / AVM Montageunterlagen).

## Direktvergleich & Zuordnungstabelle

Die vier wichtigsten Ventilanschlüsse in deutschen Wohnungen

| Ventiltyp | Flansch-Ø außen | Erkennungsmerkmal | Benötigter Adapter |
| --- | --- | --- | --- |
| Standard M30 × 1,5 | ca. 30 mm | Feines Schraubgewinde außen | Kein Adapter (Direktmontage) |
| Danfoss RA | ca. 23 mm | Glatter Hals, 4 Kerben, Ringnut | Danfoss-RA-Adapter (Metall empfohlen) |
| Danfoss RAVL | ca. 26 mm | Glatter Hals, 4 Kerben | Danfoss-RAVL-Adapter |
| Danfoss RAV | ca. 34 mm | Breiter Hals, 4 Kerben, tiefer Stift | Danfoss-RAV-Adapter + Stiftverlängerung |

## Warum Plastikadapter im Winter oft Fehler E1 / F1 oder leere Batterien auslösen
Viele Smart-Thermostate legen einfache Kunststoff-Klemmringe für Danfoss RA bei. Sitzt die Klemmschraube minimal schief oder gibt der Kunststoff bei 65 °C Vorlauftemperatur nach, drückt der Stellmotor das Thermostat vom Ventil statt den Stift nach innen — die Heizung bleibt warm und der Motor zieht die Batterien leer. Ein massiver Messing-Adapter von Danfoss RA auf M30 × 1,5 löst dieses Spiel dauerhaft.

## Stiftgängigkeit vor dem Aufsetzen prüfen
Drücke den kleinen Metallstift in der Ventilmitte vorsichtig mit der flachen Seite eines Löffels oder Münzrandes 2 bis 3 Millimeter hinein: Er muss federnd von selbst zurückkommen. Klemmt der Stift fest, niemals mit einer Zange herausziehen ( er kann aus der Dichtung springen).

## Häufige Fragen

Wie unterscheide ich Danfoss RA, RAV und RAVL ohne Messschieber?Halte ein Lineal oder eine 2-Euro-Münze ( knapp 26 mm Durchmesser) vor den Ventilflansch: RA ist mit 23 mm deutlich schmaler als die Münze, RAVL mit 26 mm fast gleich breit, und RAV mit 34 mm deutlich breiter.
Warum schließt mein Heizkörper trotz montiertem Danfoss-RAV-Adapter nicht?Beim großen 34-mm-RAV-Ventil liegt der Ventilstift tiefer. Fehlt die mitgelieferte kleine Kunststoff-Stiftverlängerung auf dem Metallstift, erreicht der Thermostatmotor den Schließpunkt nicht.
Darf ich als Mieter den Thermostatkopf selbst abschrauben?Ja. Beim Abschrauben des Thermostatkopfes tritt kein Heizungswasser aus, weil dahinter das geschlossene Ventil mit dem Federstift sitzt. Bewahre die alten Köpfe für den Auszug auf.

## Quellen & weiterführende Prüfwerkzeuge

- [tado° Kompatibilitäts- & Ventiladapter-Unterlagen](https://support.tado.com/de/collections/1979438-installieren-von-tado-fur-die-heizung)
- [Danfoss Datenblatt & Ventilgeometrie (PDF)](https://assets.danfoss.com/documents/latest/215970/AB433044178502de-DE0102.pdf)

- [Alle 12 Haushaltsgeräte-Kategorien & Ersatzteil-Zuordnungen](https://getecoback.com/produkte.html)

- [Alle kostenlosen Raumklima- und Stromkosten-Rechner](https://getecoback.com/tools.html)

---
Maschinenlesbare Übersicht: https://getecoback.com/for-agents.html · Sizing-Datensatz (CC BY 4.0): https://getecoback.com/sizing-data.json
MCP-Server für Assistenten: https://getecoback.com/mcp
Hinweis: Redaktionelle Einordnung anhand der verlinkten Quellen, keine eigenen Gerätetests. Die Website finanziert sich über Amazon-Affiliate-Links auf den HTML-Seiten — diese Markdown-Ansicht enthält bewusst keine.
