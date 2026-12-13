# Amortisation neuer Geräte berechnen — AppliancePayback

Canonical: https://getecoback.com/workbench/appliancepayback.html
Language: de
Methodenversion: 2026-09-19.3

Berechnen Sie, wann sich ein Gerätetausch bei drei Strompreisannahmen amortisiert.

## So funktioniert das Werkzeug

Jährlich gesparte kWh = (alte W − neue W) × Stunden/Tag × Tage/Jahr ÷ 1.000. Amortisation = Mehrpreis ÷ jährliche Ersparnis. Szenarien: 75 %, 100 % und 125 % Ihres Strompreises.

## Eingabeformat

- Mittlere Leistung des alten Geräts (W): `oldwatts`
- Mittlere Leistung des neuen Geräts (W): `newwatts`
- Betriebsstunden pro Tag: `hours`
- Betriebstage pro Jahr: `days`
- Zusätzlicher Kaufpreis (Ihre Währung): `price`
- Strompreis je kWh (dieselbe Währung): `rate`
- Vergleichszeitraum (Jahre): `life`

## Nachvollziehbares Beispiel

Alle vorausgefüllten Geschäftsbeispiele sind fiktiv. Ersetzen Sie sie durch geprüfte eigene Eingaben.

```json
{
  "columns": [
    "Strompreisszenario",
    "Preis je kWh",
    "Jährlich gesparte kWh",
    "Jährliche Ersparnis",
    "Amortisationszeit (Jahre)",
    "Saldo nach Vergleichszeitraum"
  ],
  "rows": [
    [
      "Lower price",
      "0.2250",
      "132.00",
      "29.70",
      "6.1",
      "57.60"
    ],
    [
      "Your price",
      "0.3000",
      "132.00",
      "39.60",
      "4.5",
      "136.80"
    ],
    [
      "Higher price",
      "0.3750",
      "132.00",
      "49.50",
      "3.6",
      "216.00"
    ]
  ]
}
```

## Grenzen und Annahmen

Leistung meint die durchschnittliche Aufnahme, nicht den maximalen Typenschildwert. Betriebszeit und Lebensdauer sind Annahmen. Inflation, Finanzierung und Wartungsunterschiede fehlen.

Eine negative Ersparnis bedeutet unter diesen Annahmen einen höheren Verbrauch des neuen Geräts.

Berechnungen laufen im Browser. Daten werden nur beim ausdrücklichen Speichern im Mitgliederbereich hochgeladen.

[RFC 4180 — CSV format](https://www.rfc-editor.org/rfc/rfc4180)
