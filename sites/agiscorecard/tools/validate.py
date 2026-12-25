# -*- coding: utf-8 -*-
"""Site-wide validator for agiscorecard.com. Run before every ship:
    python3 tools/validate.py
Exit code 0 = safe to ship. Checks:
  - every JSON-LD block parses on every page
  - template FAQ pages: visible .faq-q count == FAQPage mainEntity count
    (two-year-scorecard.html uses different markup; checked by text instead)
  - no broken internal links (root-relative <a>/<link> hrefs at any depth)
  - <div> balance per page
  - sitemap.xml well-formed; every sitemap URL has a matching file
"""
import glob
import json
import os
import re
import sys
import subprocess
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KNOWN_EXTENSIONLESS = {"two-year-scorecard", "agi-questions"}

problems = []

# Community pages are rendered by the Worker, not static HTML files. Exercise the
# actual routes against a temporary SQLite fixture; never exempt arbitrary paths.
try:
    DYNAMIC_ROUTES = set(json.loads(subprocess.check_output(
        ['node', os.path.join(ROOT, 'tools/community/validate-routes.mjs')], text=True)))
    DYNAMIC_ROUTES.update(json.loads(subprocess.check_output(
        ['node', os.path.join(ROOT, 'tools/portfolio/validate-route.mjs')], text=True)))
    DYNAMIC_ROUTES.update(json.loads(subprocess.check_output(
        ['node', os.path.join(ROOT, 'tools/capital-radar/validate-route.mjs')], text=True)))
    DYNAMIC_ROUTES.update(json.loads(subprocess.check_output(
        ['node', os.path.join(ROOT, 'tools/skillshield/validate-route.mjs')], text=True)))
except Exception as exc:
    DYNAMIC_ROUTES = set()
    problems.append('Community route validation failed: %r' % (exc,))

# Root pages plus the language/section subdirectories (zh/, invest/, agi-type/ ...).
# These used to be unvalidated: 43 live pages with no FAQ/JSON-LD/link checking.
PAGES = sorted(
    glob.glob(os.path.join(ROOT, "*.html"))
    + glob.glob(os.path.join(ROOT, "*", "*.html"))
    + glob.glob(os.path.join(ROOT, "*", "*", "*.html"))
)
PAGES = [p for p in PAGES if os.sep + "tools" + os.sep not in p and os.sep + "." not in p]

PAGES = sorted(set(PAGES + glob.glob(os.path.join(ROOT, "zh", "earn", "cases", "*.html"))))

for f in PAGES:
    name = os.path.relpath(f, ROOT)
    html = open(f, encoding="utf-8").read()
    faq_schema = None
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            d = json.loads(block)
        except Exception as e:
            problems.append(f"{name}: JSON-LD parse error: {e}")
            continue
        if d.get("@type") == "FAQPage":
            faq_schema = d["mainEntity"]
    if faq_schema is not None:
        visible = html.count('class="faq-q"')
        if visible:
            if visible != len(faq_schema):
                problems.append(f"{name}: FAQ mismatch schema={len(faq_schema)} visible={visible}")
        else:  # non-template page: every schema question must appear in the text
            for q in faq_schema:
                if q["name"] not in html:
                    problems.append(f"{name}: FAQ question not visible: {q['name'][:60]}")
    # Root-relative links at any depth (/zh/foo, /agi-type/, /data.json), scoped to
    # <a>/<link> tags with <script> blocks stripped — JS string literals and regex
    # sources otherwise produce false positives. Anchors/query strings never match
    # the character class, so they are skipped rather than mis-resolved.
    no_script = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    for href in set(re.findall(r"<(?:a|link)\b[^>]*?href=[\"']/([a-z0-9\-/\.]+?)[\"']", no_script)):
        base = href[:-5] if href.endswith(".html") else href.rstrip("/")
        if not base or base in KNOWN_EXTENSIONLESS or base in DYNAMIC_ROUTES:
            continue
        if (os.path.exists(os.path.join(ROOT, base + ".html"))
                or os.path.exists(os.path.join(ROOT, base, "index.html"))
                or os.path.isfile(os.path.join(ROOT, href))):
            continue
        problems.append(f"{name}: broken internal link /{href}")
    if html.count("<div") != html.count("</div>"):
        problems.append(f"{name}: div imbalance {html.count('<div')}/{html.count('</div>')}")

sm_path = os.path.join(ROOT, "sitemap.xml")
sm = open(sm_path, encoding="utf-8").read()
try:
    xml.dom.minidom.parseString(sm)
except Exception as e:
    problems.append(f"sitemap.xml: not well-formed: {e}")
for loc in re.findall(r"<loc>https://agiscorecard\.com/([^<]*)</loc>", sm):
    if not loc:  # homepage
        continue
    base = loc[:-5] if loc.endswith(".html") else loc.rstrip("/")
    if not (os.path.exists(os.path.join(ROOT, base + ".html"))
            or os.path.exists(os.path.join(ROOT, base, "index.html"))):
        problems.append(f"sitemap.xml: no file for URL /{loc}")

count = sm.count("<loc>")
# 判定型高引用页必须带**首屏**活数字区块(CLAUDE.md「定位深化」第 ⑥ 条)。
# 8-16 我用「页面里有没有提到 62.5」这种松检查放过了两页,8-17 才发现。
# 所以改成硬校验:正文里提一句不算,必须有首屏区块的标记串。
# 名单按 Bing 引用明细维护——新页进前十引用就加进来。
for _slug in ("situational-awareness-summary", "what-is-agi", "how-close-is-agi",
              "when-will-agi-arrive", "ai-orders-of-magnitude-explained"):
    _p = os.path.join(ROOT, _slug + ".html")
    if os.path.exists(_p) and "goes stale on" not in open(_p, encoding="utf-8").read():
        problems.append(f"{_slug}: 高引用页缺首屏活数字区块(定位深化第 ⑥ 条)")

# 首屏「活数字」钩子必须与 data.json 一致(2026-09-10)。这些钩子存在的唯一理由就是
# 「一个聊天答案装不下的、带日期会变的数」——所以一个自己过期了一个月的活数字比没有更糟,
# 而且它过期时看起来完全正常。6/7 个钩子曾停在 2026-08-08 而 data.json 已是 2026-09-06。
# 修法是 tools/sync_live_hooks.py(gen_index.py 每次调用),这里是让漂移无法悄悄发版的闸门。
try:
    import sync_live_hooks as _hooks
    for _c in _hooks.check():
        problems.append("活数字钩子过期 — " + _c)
except Exception as _e:  # 缺文件/改名不该让整个校验静默通过
    problems.append("活数字钩子检查无法运行: %r" % (_e,))

# 可见「Last updated」必须与 JSON-LD 的 dateModified 一致。
# 2026-08-18 实测有 7 页不一致,且**全部是可见日期更旧**——读者看到过期日期、
# 引擎看到新日期。这类漂移不会报错、不会被人注意,只能靠校验拦。
_MON = {"January":"01","February":"02","March":"03","April":"04","May":"05","June":"06",
        "July":"07","August":"08","September":"09","October":"10","November":"11","December":"12"}
for _f in sorted(glob.glob(os.path.join(ROOT, "*.html"))):
    _s = open(_f, encoding="utf-8").read()
    _ld = re.search(r'"dateModified": *"([0-9-]{10})"', _s)
    _vis = re.search(r"Last updated: ([A-Za-z]+) (\d+), (\d{4})", _s)
    if not _ld or not _vis:
        continue
    _v = f"{_vis.group(3)}-{_MON.get(_vis.group(1), '??')}-{int(_vis.group(2)):02d}"
    if _v != _ld.group(1):
        problems.append(f"{os.path.basename(_f)}: 可见日期 {_v} 与 dateModified {_ld.group(1)} 不一致")

# data.json 的 flip / resolves / watch / pending_reason 必须与首页判定行逐字相同(2026-09-26)。
# /for-agents 与 MCP 描述从 7 月起就宣称 data.json 带翻转条件,而它直到今天才真的带上——
# 一个自述数据集内容却与页面不一致的信任层,是信誉缺陷。这道门让两处永远不能再分开漂。
try:
    _d = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8"))
    _h = open(os.path.join(ROOT, "scorecard.html"), encoding="utf-8").read()
    _dets = re.findall(r"<tr class=\"pred-detail\"><td colspan=\"4\">(.*?)</td></tr>", _h, re.S)
    _LAB = {"Flips if": "flip", "Flips back if": "flip", "Watch": "watch", "Resolves": "resolves", "Why pending": "pending_reason"}
    if len(_dets) != len(_d["predictions"]):
        problems.append(f"scorecard.html has {len(_dets)} prediction detail rows, data.json has {len(_d['predictions'])}")
    for _p, _det in zip(_d["predictions"], _dets):
        _page = {}
        for _lab, _txt in re.findall(r"<span class='pd-label'>([^<]+)</span>\s*(.*?)</p>", _det):
            if _lab in _LAB:
                _page[_LAB[_lab]] = re.sub(r"<[^>]+>", "", _txt).strip()
        for _k in ("flip", "watch", "resolves", "pending_reason"):
            if _page.get(_k) != _p.get(_k):
                problems.append(f"data.json {_p['id']}.{_k} != scorecard.html detail row ({(_p.get(_k) or '∅')[:40]!r} vs {(_page.get(_k) or '∅')[:40]!r})")
except Exception as _e:
    problems.append("flip-condition parity check could not run: %r" % (_e,))

if problems:
    print(f"FAIL — {len(problems)} problem(s):")
    for p in problems:
        print("  -", p)
    sys.exit(1)
print(f"OK — {len(PAGES)} pages valid, sitemap {count} URLs")
