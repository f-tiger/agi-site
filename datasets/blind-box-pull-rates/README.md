# Blind-Box Pull-Rates, Authenticity Signals & Series Checklist Dataset (CC BY 4.0)

- **Live Interactive Leaderboard**: [https://thedollscout.com/leaderboard/pull-odds](https://thedollscout.com/leaderboard/pull-odds)
- **Secret Odds Calculator**: [https://thedollscout.com/rarity](https://thedollscout.com/rarity)
- **8-Point Real vs Fake Check**: [https://thedollscout.com/fake-check](https://thedollscout.com/fake-check)
- **Keyless Streamable HTTP MCP**: `https://thedollscout.com/mcp` ([A2A Card](https://thedollscout.com/.well-known/agent-card.json) · [SKILL.md](https://thedollscout.com/SKILL.md))
- **Workflow Template**: [`n8n-pull-odds-tracker.json`](./n8n-pull-odds-tracker.json)
- **License**: CC BY 4.0 — attribute `The Doll Scout (thedollscout.com)`
- **Commercial Hygiene**: Strictly zero affiliate links or fabricated prices in dataset files.

## Pull-Odds Matrix (`datasets/pull-odds-matrix.csv`)

| Odds Tier | Series Format | 1 Box | 6 Boxes | 12 Boxes | 24 Boxes | 72 Boxes | 50% Boxes | 90% Boxes |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `1:72` | Standard 6-figure series | 1.39% | 8.05% | 15.45% | 28.51% | 63.47% | 50 | 165 |
| `1:120` | Some collab series (low end) | 0.83% | 4.90% | 9.55% | 18.20% | 45.26% | 83 | 276 |
| `1:144` | Extended 12-figure series | 0.69% | 4.09% | 8.02% | 15.40% | 39.45% | 100 | 331 |
| `1:168` | Some collab series (high end) | 0.60% | 3.52% | 6.91% | 13.35% | 34.94% | 117 | 386 |
| `1:720` | Glow / ultra variants | 0.14% | 0.83% | 1.65% | 3.28% | 9.52% | 499 | 1657 |

## Included Datasets (`datapackage.json`)

- `datasets/pull-odds-matrix.csv`: 25 rows (5 formats x 5 purchase sizes + 50%/90% thresholds)
- `datasets/fake-risk-signals.csv`: 8 sourced physical & seal authenticity checkpoints
- `datasets/series-checklist-matrix.csv`: 28 verified series (228 regular figures across SMISKI and Sonny Angel)
- `datasets/*.json`: Raw canonical JSON mirrors with SHA-256 hashes in `datapackage.json`
