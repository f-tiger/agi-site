# Calcola il rientro del nuovo apparecchio — AppliancePayback

Canonical: https://getecoback.com/it/workbench/appliancepayback.html
Language: it
Versione del metodo: 2026-09-19.3

Stima il tempo di rientro di una sostituzione con tre ipotesi sul prezzo elettrico.

## Come funziona lo strumento

kWh risparmiati annui = (W vecchi − W nuovi) × ore/giorno × giorni/anno ÷ 1.000. Anni di rientro = costo aggiuntivo ÷ risparmio annuo. Scenari: 75%, 100% e 125% del tuo prezzo.

## Formato dei dati

- Potenza media attuale (W): `oldwatts`
- Potenza media del nuovo apparecchio (W): `newwatts`
- Ore di utilizzo al giorno: `hours`
- Giorni di utilizzo annui: `days`
- Costo aggiuntivo di acquisto (tua valuta): `price`
- Prezzo elettrico per kWh (stessa valuta): `rate`
- Periodo di confronto (anni): `life`

## Esempio riproducibile

Tutti gli esempi aziendali precompilati sono fittizi. Sostituiscili con dati verificati.

```json
{
  "columns": [
    "Scenario prezzo elettrico",
    "Prezzo per kWh",
    "Risparmio annuo (kWh)",
    "Risparmio annuo",
    "Tempo di rientro (anni)",
    "Saldo a fine periodo"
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

## Limiti e ipotesi

La potenza è l'assorbimento medio, non necessariamente il massimo di targa. Ore e durata sono ipotesi. Inflazione, finanziamento e manutenzione non sono inclusi.

Un risparmio negativo indica che, con questi dati, il nuovo apparecchio consuma di più.

I calcoli avvengono nel browser. I dati vengono caricati solo quando scegli di salvarli nell’area membri.

[RFC 4180 — CSV format](https://www.rfc-editor.org/rfc/rfc4180)
