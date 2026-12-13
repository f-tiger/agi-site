# Stromzähler-Verbrauch berechnen — HomeEnergy Log

Canonical: https://getecoback.com/workbench/homeenergy-log.html
Language: de
Methodenversion: 2026-09-19.3

Berechnen Sie aus kumulierten Zählerständen den Intervallverbrauch und Tagesdurchschnitt.

## So funktioniert das Werkzeug

Intervallverbrauch = aktueller − vorheriger Zählerstand desselben Zählers. Tagesverbrauch = Intervallverbrauch ÷ vergangene Tage. Sinkende Stände müssen geprüft werden.

## Eingabeformat

- Zählerstände: `date,meter,reading_kwh`

## Nachvollziehbares Beispiel

Alle vorausgefüllten Geschäftsbeispiele sind fiktiv. Ersetzen Sie sie durch geprüfte eigene Eingaben.

```json
{
  "columns": [
    "Datum",
    "Zähler",
    "Zählerstand (kWh)",
    "Intervallverbrauch (kWh)",
    "kWh pro Tag"
  ],
  "rows": [
    [
      "2026-08-01",
      "Main",
      12000,
      "Baseline",
      "Not comparable"
    ],
    [
      "2026-09-01",
      "Main",
      12220,
      "220.000",
      "7.097"
    ],
    [
      "2026-09-19",
      "Main",
      12360,
      "140.000",
      "7.778"
    ]
  ]
}
```

## Grenzen und Annahmen

Ein sinkender Zählerstand gilt als Rücksetzung oder Fehler, nie als negativer Verbrauch. Die erste Lesung ist der Ausgangswert. Intervalle werden auf tatsächliche Tage normiert.

Daten bleiben nur nach dem Speichern auf diesem Gerät. Vor dem Löschen des Browserspeichers eine Sicherung exportieren.

Berechnungen laufen im Browser. Daten werden nur beim ausdrücklichen Speichern im Mitgliederbereich hochgeladen.

[RFC 4180 — CSV format](https://www.rfc-editor.org/rfc/rfc4180)
