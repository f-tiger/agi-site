# Stromtarife vergleichen — BillLens

Canonical: https://getecoback.com/workbench/billlens.html
Language: de
Methodenversion: 2026-09-19.3

Vergleichen Sie Stromkosten im ersten Jahr und danach anhand Ihrer eigenen Tarifdaten.

## So funktioniert das Werkzeug

Erstes Jahr = Jahresverbrauch × Arbeitspreis + 12 × monatlicher Grundpreis − Einmalbonus. Im Folgejahr entfällt der Einmalbonus.

## Eingabeformat

- Jährlicher Stromverbrauch (kWh): `kwh`
- Tarife in derselben Währung: `tariff,currency,unit_price,monthly_fee,one_time_credit`

## Nachvollziehbares Beispiel

Alle vorausgefüllten Geschäftsbeispiele sind fiktiv. Ersetzen Sie sie durch geprüfte eigene Eingaben.

```json
{
  "columns": [
    "Tarif",
    "Währung",
    "Verbrauchskosten",
    "Grundgebühren",
    "Einmalbonus",
    "Erstes Jahr",
    "Folgejahr"
  ],
  "rows": [
    [
      "Sample A",
      "EUR",
      "960.00",
      "144.00",
      "100.00",
      "1004.00",
      "1104.00"
    ],
    [
      "Sample B",
      "EUR",
      "864.00",
      "192.00",
      "0.00",
      "1056.00",
      "1056.00"
    ]
  ]
}
```

## Grenzen und Annahmen

Der Arbeitspreis ist in Währungseinheiten je kWh, nicht in Cent. Monatliche Grundgebühren werden mit 12 multipliziert. Einmalboni gelten nur im ersten Jahr.

Steuern müssen in den Eingaben enthalten sein. Staffelpreise, Anspruchsvoraussetzungen und Kündigungsgebühren werden nicht modelliert. Kein Anbieterwechsel wird ausgeführt.

Berechnungen laufen im Browser. Daten werden nur beim ausdrücklichen Speichern im Mitgliederbereich hochgeladen.

[RFC 4180 — CSV format](https://www.rfc-editor.org/rfc/rfc4180)
