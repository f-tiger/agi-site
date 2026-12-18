# CASE-FAIL-001: GetEcoBack Self-Sabotage: strip_decision_promotions & 14/18 /s?k= Toppick Leaks

- **Track**: `internal` (Internal Anti-Regression Floor (40% Guardrail))
- **Archetype**: `SILENT_FAILURE`
- **Target Engines**: `E1_getecoback`
- **Linked Eval Tasks**: `EVAL-F2-005`, `EVAL-F3-004`

## 1. Context
GetEcoBack DE earned €30.83 (20 shipped items) yet 0 Direct orders because 14/18 real D1 human clicks dumped shoppers onto amazon.de/s?k= search pages, and strip_decision_promotions() wiped product shelves off high-dwell legacy guides.

## 2. Core Mechanism / Trigger
Generator logic stripped EB_MODELS/EB_TOPPICK on key decision guides while Google.de only indexed 2/10 top winter pages (Bing IndexNow masked the Google gap).

## 3. Quantified Benchmark / Evidence
Fixed /dp/ shelf injection across active buyer guides + built internal crawl links from Google-indexed heizung-20-qm & winter-energiesparen.

## 4. How It Pulls Our 3 Chambers
Audit clicked D1 pages directly; follow exact EcoBack build order (build_winter_guides -> link_winter_guides -> build_go_hub -> build_structure -> coverage --write -> apply_winter_cro_v3 -> coverage -> checks).

## 5. Applicability Constraints & Hard Red Lines
Preserve fenster-beschlagen-aussen zero-Amazon editorial guard and storage_veto.txt.

## Verified Sources
- sites/getecoback/tools/build_structure.py
- data/fleet-master-run.json
