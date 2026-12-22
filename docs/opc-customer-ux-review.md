# OPC Multi-Viewport Customer UX & Config-Drift Audit

- **Generated (UTC)**: `2026-12-22T06:55:41.874Z`
- **Mode**: `live` | **Browser Probe**: `ok`
- **Viewports**: desktop_web (1440x900), mobile_web (375x812), app_webview_360 (360x740)
- **Summary**: `P0=0`, `P1=0`, `P2=2` across `27` rendered viewport checks

## Detected Defects (Prioritized)

1. **[INFO] `SITEREADY_CLOUD_CHROME_UNVERIFIED`** (`siteready.agiscorecard.com` · `static_hygiene` · `all`): SiteChrome.tsx unreadable (siteready-cloud-private unmounted/unavailable); CHECKOUT_HEADER_LEAK unverified
2. **[INFO] `SITEREADY_CLOUD_STORE_UNVERIFIED`** (`siteready.agiscorecard.com` · `static_hygiene` · `all`): scanned-url-store.ts unreadable (siteready-cloud-private unmounted/unavailable); URL store check unverified
3. **[P2] `UNDERSIZED_TAP_TARGET`** (`baipiaoji.com` · `submit_zh` · `mobile_web`): 1 primary control(s) shorter than 42px on mobile_web
4. **[P2] `UNDERSIZED_TAP_TARGET`** (`baipiaoji.com` · `submit_zh` · `app_webview_360`): 1 primary control(s) shorter than 42px on app_webview_360

## Viewport Telemetry Matrix

| Site | Page | Viewport | Overflow | Header H | <16px Inputs | Tap<42px | GA4 Leak | Solid Money/Int | Status |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| `getecoback.com` | `home_de` | `desktop_web` | 0px | 56px | 0 | 0 | 0 | 7/1 | PASS |
| `getecoback.com` | `home_de` | `mobile_web` | 0px | 84px | 0 | 0 | 0 | 7/1 | PASS |
| `getecoback.com` | `home_de` | `app_webview_360` | 0px | 84px | 0 | 0 | 0 | 7/1 | PASS |
| `thedollscout.com` | `home_en` | `desktop_web` | 0px | 92px | 0 | 0 | 0 | 11/0 | PASS |
| `thedollscout.com` | `home_en` | `mobile_web` | 0px | 148px | 0 | 0 | 0 | 11/0 | PASS |
| `thedollscout.com` | `home_en` | `app_webview_360` | 0px | 148px | 0 | 0 | 0 | 11/0 | PASS |
| `baipiaoji.com` | `home_zh` | `desktop_web` | 0px | 69px | 0 | 0 | 0 | 2/4 | PASS |
| `baipiaoji.com` | `home_zh` | `mobile_web` | 0px | 65px | 0 | 0 | 0 | 2/4 | PASS |
| `baipiaoji.com` | `home_zh` | `app_webview_360` | 0px | 63px | 0 | 0 | 0 | 2/4 | PASS |
| `baipiaoji.com` | `cat_coding` | `desktop_web` | 0px | 69px | 0 | 0 | 0 | 1/5 | PASS |
| `baipiaoji.com` | `cat_coding` | `mobile_web` | 0px | 65px | 0 | 0 | 0 | 1/5 | PASS |
| `baipiaoji.com` | `cat_coding` | `app_webview_360` | 0px | 63px | 0 | 0 | 0 | 1/5 | PASS |
| `baipiaoji.com` | `quota_board` | `desktop_web` | 0px | 69px | 0 | 0 | 0 | 0/3 | PASS |
| `baipiaoji.com` | `quota_board` | `mobile_web` | 0px | 65px | 0 | 0 | 0 | 0/3 | PASS |
| `baipiaoji.com` | `quota_board` | `app_webview_360` | 0px | 63px | 0 | 0 | 0 | 0/3 | PASS |
| `baipiaoji.com` | `submit_zh` | `desktop_web` | 0px | 69px | 0 | 0 | 0 | 2/5 | PASS |
| `baipiaoji.com` | `submit_zh` | `mobile_web` | 0px | 65px | 0 | 1 | 0 | 2/4 | P2:UNDERSIZED_TAP_TARGET |
| `baipiaoji.com` | `submit_zh` | `app_webview_360` | 0px | 63px | 0 | 1 | 0 | 2/4 | P2:UNDERSIZED_TAP_TARGET |
| `agiscorecard.com` | `home_en` | `desktop_web` | 0px | 73px | 0 | 0 | 0 | 3/5 | PASS |
| `agiscorecard.com` | `home_en` | `mobile_web` | 0px | 95px | 0 | 0 | 0 | 3/5 | PASS |
| `agiscorecard.com` | `home_en` | `app_webview_360` | 0px | 95px | 0 | 0 | 0 | 3/5 | PASS |
| `agiscorecard.com` | `home_cn` | `desktop_web` | 0px | 73px | 0 | 0 | 0 | 1/3 | PASS |
| `agiscorecard.com` | `home_cn` | `mobile_web` | 0px | 95px | 0 | 0 | 0 | 1/3 | PASS |
| `agiscorecard.com` | `home_cn` | `app_webview_360` | 0px | 95px | 0 | 0 | 0 | 1/3 | PASS |
| `siteready.agiscorecard.com` | `home_marketing` | `desktop_web` | 0px | 65px | 0 | 0 | 0 | 0/0 | PASS |
| `siteready.agiscorecard.com` | `home_marketing` | `mobile_web` | 0px | 65px | 0 | 0 | 0 | 0/0 | PASS |
| `siteready.agiscorecard.com` | `home_marketing` | `app_webview_360` | 0px | 65px | 0 | 0 | 0 | 0/0 | PASS |
