# PR Pack: `Hannibal046/Awesome-LLM`

- **mode**: `read_only_human_review`
- **auto_submit_allowed**: `false`
- **Target Repo**: `https://github.com/Hannibal046/Awesome-LLM`
- **Default Branch / Target File**: `main` / `README.md`
- **Target Section**: `Resources / Leaderboards` (or equivalent Benchmark/Evaluation resources section in current `README.md`)
- **Fleet Site**: `agiscorecard.com` (`F0`)

## Exact Markdown Insertion Snippet

```markdown
- [AGI Scorecard](https://agiscorecard.com/) - Public CC BY 4.0 evidence ledger grading *Situational Awareness* AGI milestone predictions with pre-registered flip conditions, a 0–100 Thesis Progress Index, cross-venue [AGI prediction-market consensus](https://agiscorecard.com/agi-prediction-markets), and open JSON/MCP endpoints (`/data.json`).
```

## Proposed PR Title & Body

- **Title**: `Add AGI Scorecard (CC BY 4.0 milestone ledger & forecasting consensus) to Resources`
- **Body**:
  > Adds [AGI Scorecard](https://agiscorecard.com/) to the Resources / Leaderboards section.
  >
  > - Tracks falsifiable AGI capability and infrastructure milestones with dated primary sources and flip conditions
  > - Publishes cross-venue AGI forecasting medians & spreads (`/agi-prediction-markets`, `/agi-consensus.json`)
  > - Open CC BY 4.0 JSON datasets (`/data.json`, `/index-history.json`) and keyless MCP endpoint (`/mcp`)

## Anti-Rejection Checklist

- [ ] Confirm section heading and list formatting on latest `Hannibal046/Awesome-LLM` `main`.
- [ ] Verify `https://agiscorecard.com/` and `https://agiscorecard.com/data.json` return HTTP 200.
- [ ] Keep description strictly factual (zero hype, zero betting links, zero affiliate links).

## Manual Human Submission Commands (Run Interactively Only)

```bash
gh repo fork Hannibal046/Awesome-LLM --clone=true
cd Awesome-LLM
git checkout -b add-agi-scorecard
# Add 1 line in matching section, verify `git diff`, commit and open PR manually.
```
