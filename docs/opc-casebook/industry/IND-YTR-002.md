# IND-YTR-002: Ahrefs 260M-Prompt Citation Law (r=0.75) & SEJ Dec 2026 Study: Ranked-Thread SERP Capture & Multi-Subreddit Moat

- **Track**: `industry` (Industry Commercialization Pull (60% Ceiling Anchor))
- **Archetype**: `INDUSTRY_GOLD_PLAYBOOK`
- **Target Engines**: `E2_siteready`, `E1_getecoback`, `E4_buysomething`, `E3_thedollscout`, `E5_baipiaoji`
- **Linked Eval Tasks**: `EVAL-C2-006`, `EVAL-C2-007`

## 1. Context
Ahrefs' Nov 2026 study (10K brands, 260M prompts) found Reddit mentions correlate r=0.75 with AI answer brand visibility — the #1 factor measured (vs r=0.22 for backlinks and r=0.66 for branded web mentions), while 97% of 137,210 standalone llms.txt files received zero monthly requests without off-site citations. Search Engine Journal's Dec 23, 2026 study showed B2B subreddits grew median +93% organic traffic since Nov 2024 (r/smallbusiness $3.9M/mo CPC value, r/sales $459K/mo, ranking top-3 on $35 CPC buying/pricing queries while HubSpot fell -56%).

## 2. Core Mechanism / Trigger
Treat already-ranking Google Page-1 and AI-Overview-cited Reddit threads (<6 months old, unarchived) as high-intent landing pages: audit category buying terms via site:reddit.com monthly, contribute full empirical answers with numbers and trade-offs, and spread presence across a 3-5 subreddit portfolio per product so single-board volatility (e.g. r/CRM -50% in 3mo) never stalls acquisition.

## 3. Quantified Benchmark / Evidence
Ahrefs Nov 2026: Reddit mentions r=0.75 with AI visibility (#1 factor vs backlinks r=0.22); SEJ Dec 2026: B2B subreddits +93% median organic growth (r/smallbusiness $3.9M/mo search value, $35 CPC buying SERPs).

## 4. How It Pulls Our 3 Chambers
Align tools/fleet/reddit_watchlist.json and startup_radar.mjs across all 5 active engines + agiscorecard Use-Case Directory (3-5 buyer subreddits each, retiring frozen gridlings) and generate a 1-Hour site:reddit.com Ranked-Thread BOFU Audit Matrix in docs/opc-community-combat-card.md.

## 5. Applicability Constraints & Hard Red Lines
Never scrape or spoof browser User-Agents against blocked reddit.com endpoints (use official REDDIT_CLIENT_ID OAuth when configured, or human Google site:reddit.com SERP audits); disclose role honestly when mentioning own tools.

## Verified Sources
- https://www.searchenginejournal.com/why-reddit-still-matters-for-organic-discovery-even-with-ai-in-the-mix/600948/
- https://humanai.news/blog/ai-search-citation-statistics-2026
