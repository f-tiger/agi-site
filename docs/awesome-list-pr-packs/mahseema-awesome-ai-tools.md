# PR Pack: `mahseema/awesome-ai-tools`

- **mode**: `read_only_human_review`
- **auto_submit_allowed**: `false`
- **Target Repo**: `https://github.com/mahseema/awesome-ai-tools`
- **Default Branch / Target File**: `main` / `README.md`
- **Target Section**: `Directories / Free tools` (verify exact subsection heading on latest `main`)
- **Fleet Site**: `baipiaoji.com` (`E5`)

## Exact Markdown Insertion Snippet

```markdown
- [BaiPiaoJi Verified AI Free Tiers](https://baipiaoji.com/en/) - Source-verified directory of genuine AI free-tier quotas with official check dates, commercial-use license verdicts, an interactive [AI Video Quota Planner](https://baipiaoji.com/en/video-quota-planner), a live [Free-Tier Shrinkflation Index](https://baipiaoji.com/en/leaderboard/shrinkflation), CC BY 4.0 datasets, and a keyless MCP server.
```

## Proposed PR Title & Body

- **Title**: `Add BaiPiaoJi Verified AI Free Tiers directory`
- **Body**:
  > Adds [BaiPiaoJi Verified AI Free Tiers](https://baipiaoji.com/en/) under Directories / Free tools.
  >
  > - Every listed free-tier allowance links directly to the vendor's official pricing/docs page with a verification date
  > - Tracks verified free-tier cuts and pricing-page drift in the public Shrinkflation Index (`/en/leaderboard/shrinkflation`)
  > - Includes an interactive AI Video Quota Planner (`/en/video-quota-planner`), CC BY 4.0 open CSV/JSON mirror (`f-tiger/verified-ai-free-tiers`), and a keyless MCP server (`/api/mcp`)

## Anti-Rejection Checklist

- [ ] Confirm English landing page `https://baipiaoji.com/en/` and `/en/leaderboard/shrinkflation` return HTTP 200 with zero CJK leaks.
- [ ] Confirm exact section & bullet style in `mahseema/awesome-ai-tools` `README.md`.
- [ ] Verify strictly factual description with zero fabricated tool counts and `auto_submit_allowed: false`.

## Manual Human Submission Commands (Run Interactively Only)

```bash
gh repo fork mahseema/awesome-ai-tools --clone=true
cd awesome-ai-tools
git checkout -b add-baipiaoji-free-tiers
# Insert single line in matching section, review `git diff`, commit and open PR manually.
```
