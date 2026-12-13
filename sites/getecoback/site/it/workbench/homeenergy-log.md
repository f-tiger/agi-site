# Calcola il consumo dal contatore — HomeEnergy Log

Canonical: https://getecoback.com/it/workbench/homeenergy-log.html
Language: it
Versione del metodo: 2026-09-19.3

Trasforma letture cumulative in consumi per intervallo e medie giornaliere.

## Come funziona lo strumento

Consumo intervallo = lettura attuale − lettura precedente dello stesso contatore. Media giornaliera = consumo ÷ giorni trascorsi. Una lettura in calo richiede verifica.

## Formato dei dati

- Letture del contatore: `date,meter,reading_kwh`

## Esempio riproducibile

Tutti gli esempi aziendali precompilati sono fittizi. Sostituiscili con dati verificati.

```json
{
  "columns": [
    "Data",
    "Contatore",
    "Lettura cumulativa (kWh)",
    "Consumo intervallo (kWh)",
    "kWh al giorno"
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

## Limiti e ipotesi

Una lettura in calo indica azzeramento o errore, mai consumo negativo. La prima lettura è la base. Gli intervalli sono normalizzati per i giorni trascorsi.

I dati restano sul dispositivo solo scegliendo Salva. Esporta una copia prima di cancellare la memoria del browser.

I calcoli avvengono nel browser. I dati vengono caricati solo quando scegli di salvarli nell’area membri.

[RFC 4180 — CSV format](https://www.rfc-editor.org/rfc/rfc4180)
