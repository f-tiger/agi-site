# PR Pack: `awesomedata/awesome-public-datasets`

- **mode**: `read_only_human_review`
- **auto_submit_allowed**: `false`
- **Target Repo**: `https://github.com/awesomedata/awesome-public-datasets`
- **Default Branch / Target File**: `master` / `README.rst`
- **Target Section**: `Machine Learning`
- **Fleet Site**: `agiscorecard.com` (`F0`)
- **Format Requirement**: **reStructuredText (`.rst`)** — DO NOT use Markdown `[label](url)` syntax!

## Exact `.rst` Insertion Snippet (Alphabetical under `Machine Learning`)

```rst
* `AGI Scorecard Verdict Ledger & 0-100 Progress Index <https://agiscorecard.com/data.json>`_ - CC BY 4.0 machine-readable JSON ledger grading Situational Awareness AGI milestones with dated evidence, pre-registered flip conditions, and daily index history (`index-history.json <https://agiscorecard.com/index-history.json>`_).
```

## Proposed PR Title & Body

- **Title**: `Add AGI Scorecard Verdict Ledger & Progress Index (CC BY 4.0 JSON) to Machine Learning`
- **Body**:
  > Adds the open CC BY 4.0 **AGI Scorecard Verdict Ledger** (`https://agiscorecard.com/data.json`) and time-series history (`https://agiscorecard.com/index-history.json`) under Machine Learning.
  >
  > - Direct machine-readable JSON endpoints (no signup, no API key, no paywall)
  > - Explicit `dateModified` timestamps anchored via OpenTimestamps
  > - Validated reStructuredText link formatting matching `README.rst`

## Anti-Rejection Checklist

- [ ] Confirm `README.rst` link syntax uses backticks + trailing underscore (`` `Title <URL>`_ ``).
- [ ] Confirm `https://agiscorecard.com/data.json` and `https://agiscorecard.com/index-history.json` return HTTP 200 valid JSON.
- [ ] Verify alphabetical placement inside `Machine Learning` on latest `master`.
- [ ] Confirm zero affiliate links, zero promotional claims, and single-line diff.

## Manual Human Submission Commands (Run Interactively Only)

```bash
gh repo fork awesomedata/awesome-public-datasets --clone=true
cd awesome-public-datasets
git checkout -b add-agi-scorecard-dataset
# Insert single .rst line alphabetically in README.rst, inspect `git diff`, then:
git commit -am "Add AGI Scorecard Verdict Ledger dataset"
git push -u origin add-agi-scorecard-dataset
gh pr create --repo awesomedata/awesome-public-datasets --base master
```
