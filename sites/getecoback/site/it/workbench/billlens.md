# Confronta le tariffe elettriche — BillLens

Canonical: https://getecoback.com/it/workbench/billlens.html
Language: it
Versione del metodo: 2026-09-19.3

Confronta il costo elettrico del primo anno e degli anni successivi usando le tue tariffe.

## Come funziona lo strumento

Primo anno = kWh annui × prezzo unitario + 12 × quota mensile − bonus una tantum. Negli anni successivi il bonus non viene sottratto.

## Formato dei dati

- Consumo elettrico annuo (kWh): `kwh`
- Tariffe nella stessa valuta: `tariff,currency,unit_price,monthly_fee,one_time_credit`

## Esempio riproducibile

Tutti gli esempi aziendali precompilati sono fittizi. Sostituiscili con dati verificati.

```json
{
  "columns": [
    "Tariffa",
    "Valuta",
    "Costo energia",
    "Quote fisse",
    "Bonus una tantum",
    "Primo anno",
    "Anni successivi"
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

## Limiti e ipotesi

Il prezzo è in unità di valuta per kWh, non in centesimi. Le quote mensili si moltiplicano per 12. I bonus una tantum valgono solo nel primo anno.

Le imposte devono essere incluse nei dati. Scaglioni, requisiti e penali non sono modellati. Nessun cambio di fornitore viene eseguito.

I calcoli avvengono nel browser. I dati vengono caricati solo quando scegli di salvarli nell’area membri.

[RFC 4180 — CSV format](https://www.rfc-editor.org/rfc/rfc4180)
