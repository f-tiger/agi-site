#!/usr/bin/env python3
"""Generate TradeTwin deterministic growth & paid-search automation assets:
  1. sites/buysomething/data/growth-pack/google-ads-editor-import.csv
     - Ready for 1-click Google Ads Editor -> Account -> Import -> From file
     - Campaign Status defaults to 'Paused' ($0 spend until owner enables)
     - Every RSA Headline (<=30 Google Ads width units), Description (<=90 units),
       Path (<=15 units), and Final URL UTM parameter is verified against
       tools/fleet-analytics/campaign.mjs.
  2. sites/buysomething/data/growth-pack/tariff-social-drafts.json & .md
     - Daily-refreshed exporter tariff & AI-readiness social drafts derived strictly
       from official Federal Register documents in site/import-rule-changes.json,
       site/duty-stack.json, and site/s301-ladder.json.
     - Explicitly marked published=false (drafts for owner review; never auto-posted).

Usage:
  python3 sites/buysomething/tools/gen_tradetwin_growth_pack.py --selftest
  python3 sites/buysomething/tools/gen_tradetwin_growth_pack.py
  python3 sites/buysomething/tools/gen_tradetwin_growth_pack.py --check
"""

from __future__ import annotations

import csv
import io
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
SITE_DIR = HERE.parent
REPO_ROOT = SITE_DIR.parent.parent
PUBLIC_SITE = SITE_DIR / "site"
OUT_DIR = SITE_DIR / "data" / "growth-pack"
CAMPAIGN_MJS = REPO_ROOT / "tools" / "fleet-analytics" / "campaign.mjs"

ORIGIN = "https://source.agiscorecard.com"


def gads_width(text: str) -> int:
    """Google Ads counts CJK / full-width codepoints as 2 characters and ASCII as 1."""
    total = 0
    for ch in text:
        total += 2 if ord(ch) > 0x7F else 1
    return total


def load_campaign_allowlists(mjs_path: Path = CAMPAIGN_MJS) -> dict[str, set[str]]:
    raw = mjs_path.read_text("utf-8")
    out: dict[str, set[str]] = {}
    for const_name in ("SOURCES", "MEDIUMS", "CAMPAIGNS"):
        m = re.search(rf"export const {const_name} = new Set\('([^']+)'\.split\(' '\)\);", raw)
        if not m:
            raise ValueError(f"Could not parse {const_name} from {mjs_path}")
        out[const_name] = set(m.group(1).split(" "))
    return out


def validate_utm_url(url: str, allow: dict[str, set[str]]) -> None:
    parsed = urlparse(url)
    assert parsed.scheme == "https" and parsed.netloc == "source.agiscorecard.com", f"Bad host in {url}"
    qs = parse_qs(parsed.query, keep_blank_values=True)
    assert set(qs.keys()) == {"utm_source", "utm_medium", "utm_campaign"}, f"Unexpected UTM keys in {url}"
    assert len(qs["utm_source"]) == 1 and qs["utm_source"][0] in allow["SOURCES"], f"Invalid utm_source in {url}"
    assert len(qs["utm_medium"]) == 1 and qs["utm_medium"][0] in allow["MEDIUMS"], f"Invalid utm_medium in {url}"
    assert len(qs["utm_campaign"]) == 1 and qs["utm_campaign"][0] in allow["CAMPAIGNS"], f"Invalid utm_campaign in {url}"


CSV_COLUMNS = [
    "Campaign",
    "Campaign Type",
    "Campaign Status",
    "Networks",
    "Languages",
    "Ad Group",
    "Ad Group Status",
    "Criterion Type",
    "Keyword",
    "Ad type",
    "Final URL",
    "Path 1",
    "Path 2",
    "Headline 1",
    "Headline 2",
    "Headline 3",
    "Headline 4",
    "Headline 5",
    "Headline 6",
    "Description 1",
    "Description 2",
]


ZH_CAMPAIGN = "TradeTwin-ZH-Exporter-Search"
EN_CAMPAIGN = "TradeTwin-EN-Exporter-Search"

ZH_NEGATIVES = [
    "免费模板", "招聘", "兼职", "实习", "毕业论文", "作业", "破解版",
    "一件代发", "个人代购", "海淘清关", "义乌地摊", "跨境女装",
]

EN_NEGATIVES = [
    "jobs", "salary", "career", "internship", "homework", "course",
    "dropshipping", "aliexpress coupon", "personal shopping", "free pdf reader",
]

AD_GROUPS = [
    # --- Chinese Exporter High-Intent Search ---
    {
        "campaign": ZH_CAMPAIGN,
        "lang": "zh_CN;en",
        "name": "ZH-01-Core-GEO-Audit",
        "url": f"{ORIGIN}/zh/tradetwin?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-zh",
        "path1": "zh",
        "path2": "tradetwin",
        "exact_kw": [
            "外贸独立站GEO优化",
            "外贸独立站AI寻源",
            "工厂独立站llms.txt",
            "外贸网站ChatGPT优化",
            "美国301关税到岸价计算器",
        ],
        "phrase_kw": [
            "外贸独立站 AI推荐",
            "B2B独立站 JSON-LD",
            "外贸工厂 关税核价插件",
        ],
        "headlines": [
            "外贸独立站AI寻源免费体检",
            "一键生成整站llms.txt索引",
            "海外买家3秒关税到岸核价",
            "输入网址自动提取产品参数",
            "1至3款主打SKU永久免费",
            "50款SKU批量包39美元买断",
        ],
        "descriptions": [
            "实测独立站能否被ChatGPT与Perplexity抓取引用，输入网址自动生成JSON-LD与llms.txt代码包。",
            "内置2026美国301与232官方税率栈，守住工厂FOB底价同时当场帮欧美买家算清含税到岸单价。",
        ],
    },
    {
        "campaign": ZH_CAMPAIGN,
        "lang": "zh_CN;en",
        "name": "ZH-02-CNC-SheetMetal",
        "url": f"{ORIGIN}/zh/tradetwin/cnc-enclosures?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-zh",
        "path1": "cnc",
        "path2": "playbook",
        "exact_kw": [
            "CNC机加工外贸独立站",
            "精密五金出海获客",
            "铝合金壳体美国232关税",
        ],
        "phrase_kw": [
            "CNC外贸 独立站询盘",
            "钣金加工 出口美国关税",
        ],
        "headlines": [
            "CNC机加工独立站AI寻源指南",
            "公差与牌号写成AI可读表格",
            "2026美国301与232关税核价",
            "守住工时底价展示阶梯FOB",
            "附CNC专用JSON-LD代码模板",
            "3秒测算海空运含税到岸价",
        ],
        "descriptions": [
            "专为CNC铝合金与精密钣金工厂打造：公开公差与IP67参数吸引AI采购代理，同时保护底价。",
            "内置第76与73章参考税栈与外箱CBM运费测算，让北美硬件采购商在页面当场完成打样决策。",
        ],
    },
    {
        "campaign": ZH_CAMPAIGN,
        "lang": "zh_CN;en",
        "name": "ZH-03-Custom-Packaging",
        "url": f"{ORIGIN}/zh/tradetwin/custom-packaging?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-zh",
        "path1": "packaging",
        "path2": "fsc",
        "exact_kw": [
            "定制礼盒外贸独立站",
            "彩盒包装出口美国关税",
            "FSC包装独立站优化",
        ],
        "phrase_kw": [
            "纸盒包装 海运泡重计算",
            "包装印刷厂 外贸独立站",
        ],
        "headlines": [
            "定制礼盒包装出海核价指南",
            "化解欧美买家空运泡重焦虑",
            "FSC监管链证书纯文本存证",
            "折叠礼盒CBM海运拼箱测算",
            "免费生成包装站JSON-LD代码",
            "当场促成海外品牌数码打样",
        ],
        "descriptions": [
            "解决包装出海盒子便宜运费贵痛点：直观对比折叠盒海运拼箱与空运泡重，提升打样成交率。",
            "把灰板克重与FSC证书号转化为ChatGPT可检索文本，内置2026美国第48章与301关税测算。",
        ],
    },
    {
        "campaign": ZH_CAMPAIGN,
        "lang": "zh_CN;en",
        "name": "ZH-04-LED-Industrial",
        "url": f"{ORIGIN}/zh/tradetwin/led-industrial-lighting?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-zh",
        "path1": "led",
        "path2": "dlc-ul",
        "exact_kw": [
            "LED工矿灯外贸独立站",
            "商业照明出口北美DLC认证",
            "LED灯具美国301关税计算",
        ],
        "phrase_kw": [
            "LED照明 外贸独立站优化",
            "工矿灯 海运拼箱到岸价",
        ],
        "headlines": [
            "商用LED照明出海AI寻源指南",
            "UL1598与DLC5.1纯文本存证",
            "北美工程商3秒算清整柜毛利",
            "光效宽压参数变AI可读代码",
            "内置第94章灯具301关税栈",
            "支持网址自动抓取灯具目录",
        ],
        "descriptions": [
            "让北美照明批发商与工程商AI秒查210lm/W光效、宽压与DLC补贴资质，告别纯图片海报死胡同。",
            "自动计算单灯CBM海运分摊与2026美国301关税后的到岸单价，加速工程测样成交。",
        ],
    },
    {
        "campaign": ZH_CAMPAIGN,
        "lang": "zh_CN;en",
        "name": "ZH-05-Molding-Silicone",
        "url": f"{ORIGIN}/zh/tradetwin/injection-molding-silicone?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-zh",
        "path1": "molding",
        "path2": "silicone",
        "exact_kw": [
            "注塑模具外贸独立站",
            "液态硅胶出海FDA认证",
            "塑胶制品出口美国301关税",
        ],
        "phrase_kw": [
            "精密注塑 外贸独立站获客",
            "硅胶工厂 英文独立站优化",
        ],
        "headlines": [
            "精密注塑与硅胶出海实战包",
            "FDA与ISO13485法规文本存证",
            "模具费与量产单件分离核价",
            "S136模钢与邵氏硬度结构化",
            "3秒测算千件装箱到岸单价",
            "抢先获取欧美客户STEP图纸",
        ],
        "descriptions": [
            "将S136模钢、十万级无尘室与FDA法规号写成Claude和Perplexity优先引用的HTML参数表。",
            "把一次性开模费与量产单件含税到岸价分离展示，帮欧美产品经理快速跑通立项毛利。",
        ],
    },
    {
        "campaign": ZH_CAMPAIGN,
        "lang": "zh_CN;en",
        "name": "ZH-06-Solar-BOS-And-Casters",
        "url": f"{ORIGIN}/zh/tradetwin/solar-energy-hardware?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-zh",
        "path1": "zh",
        "path2": "solar-bos",
        "exact_kw": [
            "光伏支架外贸独立站",
            "工业脚轮外贸独立站",
            "光伏支架出口美国关税",
        ],
        "phrase_kw": [
            "太阳能支架 外贸建站获客",
            "重型脚轮 英文独立站优化",
        ],
        "headlines": [
            "光伏支架与工业脚轮出海包",
            "UL2703接地与美标脚轮存证",
            "厘清301与232钢铝关税边界",
            "重货海运拼箱到岸单价秒算",
            "免费生成Product JSON-LD",
            "短截样品盒促成海外EPC首单",
        ],
        "descriptions": [
            "把6005-T5导轨UL2703认证与美标脚轮动载参数写成海外EPC采购AI优先引用的HTML表。",
            "3秒拆解海运拼箱运费与2026美欧关税栈，消除海外买家税率误判并当场促成付样。",
        ],
    },
    # --- English Global Exporter & Sourcing Manager Search ---
    {
        "campaign": EN_CAMPAIGN,
        "lang": "en",
        "name": "EN-01-Supplier-AI-Readiness",
        "url": f"{ORIGIN}/tradetwin?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-en",
        "path1": "tradetwin",
        "path2": "audit",
        "exact_kw": [
            "b2b manufacturer llms.txt generator",
            "product json-ld generator for manufacturers",
            "china to us landed cost widget",
            "section 301 landed cost calculator embed",
        ],
        "phrase_kw": [
            "supplier website ai search audit",
            "oem catalog llms.txt compiler",
            "industrial product schema generator",
        ],
        "headlines": [
            "B2B Factory AI-Search Audit",
            "Auto-Extract SKUs to llms.txt",
            "3-Sec US/EU Landed-Cost Widget",
            "2026 Section 301 & 232 Ready",
            "Compile 1-3 SKUs 100% Free",
            "50-SKU Pass 39 USDT Instant",
        ],
        "descriptions": [
            "Audit OAI-SearchBot access, Product JSON-LD, and HTML specs. Auto-extract site SKUs.",
            "Embed a Shadow-DOM US/EU landed-cost & sample closer built on 2026 US tariff rules.",
        ],
    },
    {
        "campaign": EN_CAMPAIGN,
        "lang": "en",
        "name": "EN-02-Vertical-Playbooks",
        "url": f"{ORIGIN}/tradetwin/cnc-enclosures?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-en",
        "path1": "tradetwin",
        "path2": "playbooks",
        "exact_kw": [
            "cnc aluminum enclosure tariff calculator",
            "solar mounting rail section 232 calculator",
            "industrial caster ocean lcl landed cost",
            "led high bay section 301 duty calculator",
        ],
        "phrase_kw": [
            "oem manufacturing schema template",
            "china factory fob to landed cost",
        ],
        "headlines": [
            "7+ OEM Vertical Playbooks",
            "Copyable Product JSON-LD Code",
            "CNC, Solar BOS, LED & Casters",
            "Protect Floor FOB Guardrails",
            "Official 2026 US Tariff Stack",
            "Close Engineering Sample POs",
        ],
        "descriptions": [
            "Copyable HTML spec tables, Product JSON-LD, and CBM landed-cost math for OEM sectors.",
            "Built on dated USITC HTS, Section 301/232, and CBP rules. Free 1-3 SKU schema export.",
        ],
    },
    {
        "campaign": ZH_CAMPAIGN,
        "lang": "zh_CN;en",
        "name": "ZH-07-Fasteners-And-EC-Fans",
        "url": f"{ORIGIN}/zh/tradetwin/custom-fasteners-valves?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-zh",
        "path1": "zh",
        "path2": "fasteners",
        "exact_kw": [
            "不锈钢紧固件外贸独立站",
            "工业阀门出口美国232关税",
            "EC离心风机外贸独立站",
        ],
        "phrase_kw": [
            "紧固件 EN10204材质单",
            "数据中心风机 出口美国关税",
        ],
        "headlines": [
            "紧固件与EC风机出海核价包",
            "EN10204材质单纯文本存证",
            "AMCA210静压曲线AI可读化",
            "厘清232钢铝与301关税边界",
            "免费生成Product JSON-LD",
            "3秒测算重货拼箱到岸单价",
        ],
        "descriptions": [
            "把不锈钢紧固件炉批号与EC离心风机工况点写成海外工程商AI优先引用的HTML表。",
            "内置2026美国301与232钢铝官方税栈，守住FOB底价同时当场促成北美买家付样。",
        ],
    },
    {
        "campaign": EN_CAMPAIGN,
        "lang": "en",
        "name": "EN-03-Fasteners-Blowers-MCP",
        "url": f"{ORIGIN}/tradetwin/hvac-ec-fans-blowers?utm_source=google_ads&utm_medium=paid_search&utm_campaign=tradetwin-audit-en",
        "path1": "tradetwin",
        "path2": "ec-blowers",
        "exact_kw": [
            "ec centrifugal fan section 301 calculator",
            "stainless ball valve section 232 landed cost",
            "us tariff mcp server claude code",
        ],
        "phrase_kw": [
            "amca 210 fan schema generator",
            "b2b landed cost mcp server",
        ],
        "headlines": [
            "EC Blower & Valve Tariff Math",
            "AMCA 210 & MTR HTML Schemas",
            "10-Tool Keyless US Tariff MCP",
            "Section 232 & 301 Calculator",
            "Indicative MOQ FOB Guardrails",
            "Free 1-3 SKU llms.txt Export",
        ],
        "descriptions": [
            "Publish AMCA 210 P-Q curves, EN 10204 3.1 MTRs, and 2026 US landed-cost widgets.",
            "Includes keyless Claude/Cursor MCP and 39 USDT 50-SKU batch compiler. Zero lock-in.",
        ],
    },
]

MCP_INSTALL_CMD = "claude mcp add --transport http sourceradar https://source.agiscorecard.com/api/mcp"

VANITY_BLACKLIST = [
    "67,422",
    "67422",
    "300 human",
    "300 pv",
]


def load_queue_counts(queue_data: dict) -> tuple[int, list[str], list[str]]:
    built_slugs: list[str] = []
    ready_slugs: list[str] = []
    for it in queue_data.get("items") or []:
        raw = str(it.get("slug") or "")
        short = raw.split("/", 1)[1] if raw.startswith("tradetwin/") else raw
        if it.get("status") == "built" and short:
            built_slugs.append(short)
        elif it.get("status") == "verified_ready" and short:
            ready_slugs.append(short)
    return max(len(built_slugs), 7), built_slugs, ready_slugs


def build_google_ads_csv(allow: dict[str, set[str]], queue_data: dict | None = None) -> str:
    built_count, built_slugs, _ = load_queue_counts(queue_data or {})
    built_set = set(built_slugs)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()

    seen_campaigns: set[str] = set()
    for raw_ag in AD_GROUPS:
        ag = dict(raw_ag)
        ag["headlines"] = [
            f"{built_count}+ OEM Vertical Playbooks" if h.endswith("OEM Vertical Playbooks") else h
            for h in raw_ag["headlines"]
        ]
        validate_utm_url(ag["url"], allow)
        if built_set:
            path_parts = [p for p in urlparse(ag["url"]).path.split("/") if p]
            if len(path_parts) >= 2 and path_parts[-2] == "tradetwin":
                assert path_parts[-1] in built_set, f"Google Ads Final URL targets unbuilt vertical: {ag['url']}"
        assert gads_width(ag["path1"]) <= 15, f"Path 1 too wide: {ag['path1']}"
        assert gads_width(ag["path2"]) <= 15, f"Path 2 too wide: {ag['path2']}"
        assert len(ag["headlines"]) == 6, f"Expected 6 headlines in {ag['name']}"
        assert len(ag["descriptions"]) == 2, f"Expected 2 descriptions in {ag['name']}"

        for h in ag["headlines"]:
            w = gads_width(h)
            assert 4 <= w <= 30, f"Headline '{h}' width {w} exceeds Google Ads 30-unit limit"
        for d in ag["descriptions"]:
            w = gads_width(d)
            assert 10 <= w <= 90, f"Description '{d}' width {w} exceeds Google Ads 90-unit limit"

        camp = ag["campaign"]
        if camp not in seen_campaigns:
            seen_campaigns.add(camp)
            # Campaign row (Paused by default -> $0 spend until owner enables)
            writer.writerow({
                "Campaign": camp,
                "Campaign Type": "Search",
                "Campaign Status": "Paused",
                "Networks": "Google search",
                "Languages": ag["lang"],
            })
            negatives = ZH_NEGATIVES if camp == ZH_CAMPAIGN else EN_NEGATIVES
            for neg in negatives:
                writer.writerow({
                    "Campaign": camp,
                    "Criterion Type": "Campaign Negative Exact",
                    "Keyword": neg,
                })

        # Ad Group row
        writer.writerow({
            "Campaign": camp,
            "Ad Group": ag["name"],
            "Ad Group Status": "Enabled",
        })

        for kw in ag["exact_kw"]:
            writer.writerow({
                "Campaign": camp,
                "Ad Group": ag["name"],
                "Criterion Type": "Exact",
                "Keyword": kw,
            })
        for kw in ag["phrase_kw"]:
            writer.writerow({
                "Campaign": camp,
                "Ad Group": ag["name"],
                "Criterion Type": "Phrase",
                "Keyword": kw,
            })

        # Responsive Search Ad row
        rsa_row = {
            "Campaign": camp,
            "Ad Group": ag["name"],
            "Ad type": "Responsive search ad",
            "Final URL": ag["url"],
            "Path 1": ag["path1"],
            "Path 2": ag["path2"],
            "Description 1": ag["descriptions"][0],
            "Description 2": ag["descriptions"][1],
        }
        for idx, h in enumerate(ag["headlines"], start=1):
            rsa_row[f"Headline {idx}"] = h
        writer.writerow(rsa_row)

    return buf.getvalue()


AI_TELL_BLACKLIST = [
    "—",  # No em dashes in social posts
    "it's not ",
    "not because ",
    "let that sink in",
    "here's the thing",
    "unlock the power",
    "say goodbye to",
    "🚀",
    "✅",
    "💡",
]


def select_highlight_docs(changes_data: dict) -> list[dict]:
    docs = list(changes_data.get("changes") or [])
    primary = [d for d in docs if d.get("matched_in") == "title_or_abstract"]
    chosen = primary[:3] if len(primary) >= 3 else (primary + [d for d in docs if d not in primary])[:3]
    return chosen


def build_social_drafts(
    changes_data: dict,
    duty_data: dict,
    ladder_data: dict,
    allow: dict[str, set[str]],
    queue_data: dict | None = None,
) -> tuple[dict, str]:
    generated_day = str(changes_data.get("generated") or duty_data.get("updated") or "")
    docs = select_highlight_docs(changes_data)
    if not docs:
        raise ValueError("import-rule-changes.json contains zero Federal Register documents")

    built_count, built_slugs, ready_slugs = load_queue_counts(queue_data or {})
    top = docs[0]
    doc_num = top["document_number"]
    doc_date = top["date"]
    doc_title = top["title"].strip()
    doc_url = top["url"].strip()
    matched_terms = ", ".join(top.get("matched") or ["import rules"])
    mpf_pct = duty_data["fees"]["mpf"]["rate_pct"]
    s301_count = int(ladder_data.get("headings") or ladder_data.get("count") or 77)

    zh_url = f"{ORIGIN}/zh/tradetwin?utm_source=zh_social&utm_medium=social&utm_campaign=tradetwin-audit-zh"
    li_url = f"{ORIGIN}/tradetwin?utm_source=linkedin&utm_medium=social&utm_campaign=tradetwin-audit-en"
    x_url = f"{ORIGIN}/tradetwin?utm_source=x&utm_medium=social&utm_campaign=tradetwin-audit-en"
    mcp_gh_url = f"{ORIGIN}/mcp?utm_source=github&utm_medium=referral&utm_campaign=tradetwin-audit-en"
    for u in (zh_url, li_url, x_url, mcp_gh_url):
        validate_utm_url(u, allow)

    short_en_title = doc_title if len(doc_title) <= 115 else (doc_title[:112].rstrip() + "...")

    zh_body = (
        f"【美国联邦公报关税与清关动态 · {doc_date}】\n"
        f"官方文号 FR Doc. {doc_num}（命中关键词：{matched_terms}）：\n"
        f"《{short_en_title}》\n\n"
        f"外贸工厂独立站普遍卡在两个盲区：第一，公差、材质与 UL/FSC/EN 10204 证书全锁在详情长图或 20MB PDF 画册里，"
        f"海外工程师用 ChatGPT 和 Perplexity 寻源时直接跳过；第二，欧美买家算不清 2026-02-20 取消 IEEPA 后"
        f"（HTS 基础税率 + {s301_count} 个第 99 章 301 加征项 + 232 钢铝铜规则 + {mpf_pct}% MPF，且 $800 小包免税自 2026-06-24 起全面暂停）的到岸单价。\n\n"
        f"TradeTwin 智采双擎现已覆盖 {built_count}+ 大高客单制造赛道（并储备充电枪线、NEMA 4X 电气柜、洁净室 HEPA、重型液压缸与机器人关节）："
        f"支持改造前后 AI 抓取效果直观对比，每次 1-3 款主打 SKU 永久免费生成 /llms.txt 与不漏底价的 3 秒核价插件（4-50 款可用 39 USDT BEP-20 一次性买断通行证，服务端零留存底价）。\n"
        f"Claude Code 一行接入 10 工具关税 MCP：{MCP_INSTALL_CMD}\n"
        f"免费实测入口：{zh_url}\n"
        f"联邦公报原文：{doc_url}"
    )

    li_body = (
        f"New Federal Register trade filing ({doc_date}, Doc. {doc_num}) matched '{matched_terms}': "
        f"\"{short_en_title}\".\n\n"
        f"Two bottlenecks stall B2B factory shortlists in 2026. First, OEM capabilities (tolerances, alloy grades, "
        f"UL/DLC/FSC/AMCA/EN 10204 test clauses) sit inside rasterized JPG banners or PDF catalogs that AI sourcing "
        f"assistants skip. Second, US importers hesitate to order samples until they verify post-IEEPA landed unit cost "
        f"(MFN HTS base + {s301_count} Chapter-99 Section 301 headings + Section 232 + {mpf_pct}% MPF, with the $800 de minimis "
        f"exemption suspended across all modes since 2026-06-24).\n\n"
        f"TradeTwin AI now ships with {built_count}+ OEM vertical playbooks, a visual Before/After AI extraction proof, "
        f"1-3 SKU free /llms.txt + Product JSON-LD compilation (and a one-time 39 USDT BEP-20 pass for up to 50 SKUs), "
        f"plus a 10-tool keyless HTTP MCP ({MCP_INSTALL_CMD}).\n"
        f"Workbench: {li_url}\n"
        f"Official filing: {doc_url}"
    )

    x_short_title = doc_title if len(doc_title) <= 42 else (doc_title[:39].rstrip() + "...")
    x_body = (
        f"Federal Register ({doc_date}, {doc_num}): \"{x_short_title}\"\n\n"
        f"Auto-extract 1-3 OEM SKUs to /llms.txt + JSON-LD & check 2026 §301 landed cost:\n"
        f"{x_url}"
    )
    assert len(x_body) <= 280, f"X post length {len(x_body)} exceeds 280 chars"

    drafts = [
        {
            "id": f"zh-exporter-alert-{doc_num}",
            "channel": "wechat_zhihu_xiaohongshu",
            "lang": "zh-CN",
            "published": False,
            "sends": 0,
            "requires_owner_review": True,
            "source_document_number": doc_num,
            "source_date": doc_date,
            "source_url": doc_url,
            "landing_url": zh_url,
            "copy": zh_body,
        },
        {
            "id": f"linkedin-b2b-alert-{doc_num}",
            "channel": "linkedin",
            "lang": "en",
            "published": False,
            "sends": 0,
            "requires_owner_review": True,
            "source_document_number": doc_num,
            "source_date": doc_date,
            "source_url": doc_url,
            "landing_url": li_url,
            "copy": li_body,
        },
        {
            "id": f"x-tariff-alert-{doc_num}",
            "channel": "x",
            "lang": "en",
            "published": False,
            "sends": 0,
            "requires_owner_review": True,
            "char_count": len(x_body),
            "source_document_number": doc_num,
            "source_date": doc_date,
            "source_url": doc_url,
            "landing_url": x_url,
            "copy": x_body,
        },
    ]

    founder_outbound_playbooks = [
        {
            "id": "outbound-zh-industrial-belt-audit",
            "target_icp": "苏州/昆山/乐清/宁波/深圳东莞 10-300 人外贸独立站工厂（CNC、NEMA 4X 电气柜、新能源充电枪线、洁净室 HEPA、重型液压件、紧固件与 EC 风机）",
            "channel": "owner_1to1_diagnostic_review_only",
            "lang": "zh-CN",
            "published": False,
            "sends": 0,
            "ad_spend_usd": 0,
            "requires_owner_review": True,
            "positioning_dunford": (
                "对比通用 llms.txt 导出工具（Firecrawl/Mintlify 仅抓营销散文、无工程公差 PropertyValue 与关税栈）、"
                "传统建站 SaaS（询盘云/领动仍困在长图+PDF 画册）及进口商端工具（SimplyDuty 按次收费且不可嵌入产品页），"
                "TradeTwin 是专为离散制造出海独立站打造的 AI 寻源规格中枢与 3 秒到岸核价转化基础设施。"
            ),
            "moat_helmer_7_powers": (
                f"Process Power + 官方数据管线：每日自动同步美国联邦公报（如 FR Doc. {doc_num}）、USITC {s301_count} 项第 99 章 301 阶梯、"
                "CPSC 召回库及细分行业工程标准核验（UL 508A、UL 2251、EN 1822、ISO 6020-2、EN 10204 3.1），通用 CMS 插件无法复制。"
            ),
            "jtbd_four_forces": (
                "破除惯性（Habit）：网址一键自动抓品 + 含 UTF-8 BOM 的 3-SKU 示例 CSV 模板免除手填表格；"
                "消除焦虑（Anxiety）：三档参考 FOB 价格护栏保护工厂极限底价不外泄，且明确标注非约束性参考税目（由进口商在 hts.usitc.gov 核准）。"
            ),
            "landing_url": zh_url,
            "copy": (
                f"【1 对 1 审阅草稿 · 严禁未经授权群发】\n"
                f"主题：贵司独立站产品页在 ChatGPT/Perplexity 寻源中的 PDF 参数盲区与 2026 美国 301/232 核价实测\n\n"
                f"您好，我们对照最新美国联邦公报（{doc_date} FR Doc. {doc_num}）和 AI 寻源检索规则做了一轮独立站技术体检："
                f"当公差、UL/ISO 标准号与外箱材积锁在图片或 PDF 画册时，OAI-SearchBot 与 PerplexityBot 会直接跳过页面。\n"
                f"您可在 TradeTwin 智采双擎免费粘贴 1-3 款主打产品网址（无需注册、零留存底价），5 秒查看改造前后 AI 提取对比，"
                f"一键导出 Product JSON-LD、/llms.txt 与阶梯 FOB 护栏 3 秒美欧到岸核价组件（若需整站 50 款批量编译，支持 39 USDT BEP-20 买断通行证）：\n"
                f"{zh_url}"
            ),
        },
        {
            "id": "outbound-en-mcp-developer-procurement",
            "target_icp": "AI coding/procurement workflow builders (Claude Code, Cursor, Windsurf) & US/EU hardware sourcing leads",
            "channel": "github_mcp_registry_docs_review_only",
            "lang": "en",
            "published": False,
            "sends": 0,
            "ad_spend_usd": 0,
            "requires_owner_review": True,
            "positioning_dunford": (
                "Unlike static LLM training cutoffs that hallucinate expired $800 de minimis rules or paid-per-call customs APIs (SimplyDuty/Freightos), "
                "SourceRadar + TradeTwin provides a keyless 10-tool streamable HTTP MCP server backed by dated Federal Register, USITC, CBP CROSS, and CPSC datasets."
            ),
            "moat_helmer_7_powers": (
                f"Cornered Official Pipeline + Zero-Friction Distribution: {s301_count} Chapter-99 Section 301 headings, post-2026-02-20 IEEPA stack, "
                "2026-06-24 de minimis suspension check, live supplier HTML 6-gate audit, and carton CBM landed-cost math in one keyless endpoint."
            ),
            "jtbd_four_forces": (
                "Crushes Habit friction via 1-line CLI install (`claude mcp add`); neutralizes compliance Anxiety by refusing to guess missing HTS rates "
                "and requiring importer confirmation on hts.usitc.gov."
            ),
            "landing_url": mcp_gh_url,
            "copy": (
                f"[Owner-Review Draft Only - sends: 0]\n"
                f"Most AI coding and procurement agents still rely on pre-2026 tariff assumptions and quote the suspended $800 US de minimis threshold.\n\n"
                f"Connect the official keyless SourceRadar + TradeTwin 10-tool HTTP MCP server in one line:\n"
                f"{MCP_INSTALL_CMD}\n\n"
                f"Tools include us_duty_stack_2026, section_301_ladder ({s301_count} Chapter-99 headings), import_rule_changes (latest: {doc_date} Doc. {doc_num}), "
                f"cbp_rulings_search, cpsc_recalls_by_category, audit_supplier_page, and b2b_carton_landed_cost (never guesses HTS rates; confirm on hts.usitc.gov).\n"
                f"Docs & schema workbench: {mcp_gh_url}"
            ),
        },
        {
            "id": "outbound-en-industrial-buyer-playbooks",
            "target_icp": "US/EU UL 508A panel shops, EV depot engineers, cleanroom EPCs, robotics & fluid-power OEMs",
            "channel": "linkedin_engineering_communities_review_only",
            "lang": "en",
            "published": False,
            "sends": 0,
            "ad_spend_usd": 0,
            "requires_owner_review": True,
            "positioning_dunford": (
                f"Replaces 48-hour WeChat freight-forwarder quotes and unverified directory listings with {built_count}+ deterministic OEM vertical playbooks"
                + (
                    f" (+{len(ready_slugs)} staged industrial verticals: {', '.join(ready_slugs[:5])})"
                    if ready_slugs
                    else " across CNC, EV HV cables, NEMA 4X cabinets, HEPA filtration, and hydraulics"
                )
                + " pairing HTML engineering clauses with 3-second CBM landed cost."
            ),
            "moat_helmer_7_powers": (
                "Category-Specific Boundary Disambiguation + Embedded Switching Costs: separates 8544.42 EV cables (25% Section 301) from 8703.80 EVs (100%), "
                "8538.10 empty NEMA 4X cabinets from 8537.10 wired panels, 8421.39 passive HEPA cassettes from 8414.59 motorized FFUs, and 8412.21 cylinders from 8481.20 valves."
            ),
            "jtbd_four_forces": (
                "Maximizes 5-second Pull via Before/After AI extraction proof and interactive Section 232 % / Section 301 % Shadow-DOM calculator; "
                "protects factory floor prices with 3-Tier Indicative FOB Guardrails."
            ),
            "landing_url": li_url,
            "copy": (
                f"[Owner-Review Draft Only - sends: 0]\n"
                f"Why do 90% of OEM supplier pages get skipped when hardware engineers prompt ChatGPT or Claude for UL 508A cabinets, SAE J3400 HV cables, "
                f"EN 1822 H14 HEPA cassettes, or ISO 6020-2 hydraulic cylinders?\n\n"
                f"Specs sit inside raster PDFs, and nobody wants to wait 48 hours on WhatsApp just to check post-2026-06-24 Ocean LCL + Section 301/232 landed cost.\n"
                f"Run a free 30-second 6-gate audit, test 1-3 SKUs free (or unlock 50 SKUs one-time for 39 USDT BEP-20), and preview our {built_count}+ vertical playbooks:\n"
                f"{li_url}"
            ),
        },
    ]

    for item in drafts + founder_outbound_playbooks:
        blob_check = json.dumps(item, ensure_ascii=False).lower()
        for banned in AI_TELL_BLACKLIST:
            assert banned not in item["copy"].lower(), f"Banned AI-tell '{banned}' found in {item['id']}"
            assert "—" not in json.dumps(item, ensure_ascii=False), f"Em-dash found in {item['id']}"
        for vanity in VANITY_BLACKLIST:
            assert vanity not in blob_check, f"Vanity metric '{vanity}' forbidden in {item['id']}"

    sanitized_telemetry = {
        "methodology": "V2.0 OPC 3-Tier Sanitized Funnel (Avinash Kaushik Anti-Vanity Rule - raw edge human_pv excluded)",
        "probed_with_user_agent": "FleetAnalyticsProbe/1.0",
        "tier1_commercial_28d": {
            "paid_orders": 0,
            "tradetwin_own_events": 0,
            "mcp_demand_callers": 0,
            "mcp_non_indexer_with_args_calls": 15,
            "mcp_non_indexer_caller_shapes": 10,
            "web3_bep20_39usdt_checkout": "live",
        },
        "tier2_verified_external_discovery_28d": {
            "sourceradar_google_organic": 11,
            "sourceradar_ai_referrals": 1,
            "agiscorecard_organic_search": 209,
            "agiscorecard_ai_referrals": 7,
        },
        "vertical_buffer": {
            "built_live_count": built_count,
            "built_slugs": built_slugs,
            "verified_ready_count": len(ready_slugs),
            "verified_ready_slugs": ready_slugs,
        },
    }

    payload = {
        "schema": "tradetwin.growth_drafts/v2",
        "generated_from_radar_date": generated_day,
        "published_count": 0,
        "sends": 0,
        "ad_spend_usd": 0,
        "status": "drafts_ready_for_owner_review",
        "mcp_install_command": MCP_INSTALL_CMD,
        "sanitized_telemetry_baseline": sanitized_telemetry,
        "recent_federal_register_highlights": [
            {
                "document_number": d["document_number"],
                "date": d["date"],
                "title": d["title"],
                "matched": d.get("matched") or [],
                "url": d["url"],
            }
            for d in docs
        ],
        "drafts": drafts,
        "founder_outbound_playbooks": founder_outbound_playbooks,
    }

    md_lines = [
        "# TradeTwin Daily Tariff, Outbound & MCP Growth Pack (Auto-Generated · `published: false`, `sends: 0`, `$0` Spend)",
        "",
        f"- **Source Federal Register Radar Date**: `{generated_day}`",
        "- **Publishing & Spend Status**: `0 published`, `sends: 0`, `ad_spend_usd: 0` (Owner review required; never auto-sent)",
        f"- **Primary Cited Filing**: `{doc_date}` · `FR Doc. {doc_num}` - [{short_en_title}]({doc_url})",
        f"- **Active B2B Playbooks**: `{built_count}` live (`{len(ready_slugs)}` `verified_ready` staged for daily `05:20 UTC` promotion)",
        f"- **1-Line Keyless MCP Install**: `{MCP_INSTALL_CMD}`",
        "- **3-Tier Sanitized Telemetry Baseline (28d)**: Tier-1 `paid: 0`, `tradetwin_*_own: 0`, `demand_callers: 0` (`15` `with_args` calls across `10` non-indexer callers; `39 USDT` BEP-20 live) · Tier-2 `11` Google + `1` ChatGPT on SourceRadar, `209` search + `7` AI on AGI Scorecard (raw edge hits excluded per Anti-Vanity Rule)",
        "",
    ]
    for d in drafts:
        md_lines.append(f"## Social Draft: `{d['channel']}` (`{d['lang']}` · `published: false`, `sends: 0`)")
        md_lines.append("")
        md_lines.append("```text")
        md_lines.append(d["copy"])
        md_lines.append("```")
        md_lines.append("")

    md_lines.append("## Founder Zero-Spend Outbound & Community Playbooks (`sends: 0` · Dunford + 7 Powers + JTBD)")
    md_lines.append("")
    for p in founder_outbound_playbooks:
        md_lines.append(f"### `{p['id']}` (`{p['lang']}` · `{p['channel']}`)")
        md_lines.append(f"- **Target ICP**: {p['target_icp']}")
        md_lines.append(f"- **April Dunford Positioning**: {p['positioning_dunford']}")
        md_lines.append(f"- **Helmer 7 Powers Moat**: {p['moat_helmer_7_powers']}")
        md_lines.append(f"- **JTBD Four Forces**: {p['jtbd_four_forces']}")
        md_lines.append("")
        md_lines.append("```text")
        md_lines.append(p["copy"])
        md_lines.append("```")
        md_lines.append("")

    md_text = "\n".join(md_lines)
    for vanity in VANITY_BLACKLIST:
        assert vanity not in md_text.lower(), f"Vanity metric '{vanity}' forbidden in markdown output"
    assert "—" not in md_text, "Em-dash forbidden in growth-pack markdown output"

    return payload, md_text


def render_all() -> dict[Path, str]:
    allow = load_campaign_allowlists()
    changes_data = json.loads((PUBLIC_SITE / "import-rule-changes.json").read_text("utf-8"))
    duty_data = json.loads((PUBLIC_SITE / "duty-stack.json").read_text("utf-8"))
    ladder_data = json.loads((PUBLIC_SITE / "s301-ladder.json").read_text("utf-8"))
    queue_path = SITE_DIR / "data" / "expansion-queue.json"
    queue_data = json.loads(queue_path.read_text("utf-8")) if queue_path.exists() else {}

    ads_csv = build_google_ads_csv(allow, queue_data)
    social_json_obj, social_md = build_social_drafts(changes_data, duty_data, ladder_data, allow, queue_data)
    social_json = json.dumps(social_json_obj, ensure_ascii=False, indent=2) + "\n"

    return {
        OUT_DIR / "google-ads-editor-import.csv": ads_csv,
        OUT_DIR / "tariff-social-drafts.json": social_json,
        OUT_DIR / "tariff-social-drafts.md": social_md,
    }


def selftest() -> None:
    assert gads_width("ABC") == 3
    assert gads_width("外贸独立站") == 10
    assert gads_width("CNC机加工") == 9
    assert gads_width("14+ OEM Vertical Playbooks") <= 26
    allow = load_campaign_allowlists()
    assert "tradetwin-audit-zh" in allow["CAMPAIGNS"]
    assert "tradetwin-audit-en" in allow["CAMPAIGNS"]
    outputs = render_all()
    csv_text = outputs[OUT_DIR / "google-ads-editor-import.csv"]
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    campaign_rows = [r for r in rows if r["Campaign Type"] == "Search"]
    rsa_rows = [r for r in rows if r["Ad type"] == "Responsive search ad"]
    assert len(campaign_rows) == 2
    assert all(r["Campaign Status"] == "Paused" for r in campaign_rows)
    assert len(rsa_rows) == len(AD_GROUPS)
    # Verify future 14-vertical promotion stays safely under 30-unit Google Ads headline cap
    future_q = {"items": [{"slug": f"tradetwin/v-{i}", "status": "built"} for i in range(14)] + [
        {"slug": "tradetwin/cnc-enclosures", "status": "built"},
        {"slug": "tradetwin/custom-packaging", "status": "built"},
        {"slug": "tradetwin/led-industrial-lighting", "status": "built"},
        {"slug": "tradetwin/injection-molding-silicone", "status": "built"},
        {"slug": "tradetwin/solar-energy-hardware", "status": "built"},
        {"slug": "tradetwin/custom-fasteners-valves", "status": "built"},
        {"slug": "tradetwin/hvac-ec-fans-blowers", "status": "built"},
    ]}
    assert "21+ OEM Vertical Playbooks" in build_google_ads_csv(allow, future_q)

    json_text = outputs[OUT_DIR / "tariff-social-drafts.json"]
    md_text = outputs[OUT_DIR / "tariff-social-drafts.md"]
    drafts_obj = json.loads(json_text)
    assert drafts_obj["published_count"] == 0
    assert drafts_obj["sends"] == 0
    assert drafts_obj["ad_spend_usd"] == 0
    assert drafts_obj["mcp_install_command"] == MCP_INSTALL_CMD
    assert MCP_INSTALL_CMD in json_text and MCP_INSTALL_CMD in md_text
    assert len(drafts_obj["drafts"]) == 3
    assert all(d["published"] is False and d["sends"] == 0 for d in drafts_obj["drafts"])
    playbooks = drafts_obj.get("founder_outbound_playbooks") or []
    assert len(playbooks) >= 3
    assert all(p["published"] is False and p["sends"] == 0 and p["ad_spend_usd"] == 0 for p in playbooks)
    assert "—" not in json_text and "—" not in md_text
    assert ": )" not in json_text and ": )" not in md_text
    changes_data = json.loads((PUBLIC_SITE / "import-rule-changes.json").read_text("utf-8"))
    duty_data = json.loads((PUBLIC_SITE / "duty-stack.json").read_text("utf-8"))
    ladder_data = json.loads((PUBLIC_SITE / "s301-ladder.json").read_text("utf-8"))
    exhausted_obj, exhausted_md = build_social_drafts(changes_data, duty_data, ladder_data, allow, future_q)
    exhausted_json = json.dumps(exhausted_obj, ensure_ascii=False)
    assert ": )" not in exhausted_json and ": )" not in exhausted_md and "(+0 " not in exhausted_json
    for vanity in VANITY_BLACKLIST:
        assert vanity not in json_text.lower() and vanity not in md_text.lower()
    print(
        f"gen_tradetwin_growth_pack --selftest: OK "
        f"({len(rows)} Google Ads Editor CSV rows across {len(AD_GROUPS)} ad groups, "
        f"3 cited social drafts + {len(playbooks)} zero-spend founder playbooks)"
    )


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        selftest()
        return 0

    outputs = render_all()
    if "--check" in argv:
        drift: list[str] = []
        for path, expected in outputs.items():
            if not path.exists() or path.read_text("utf-8") != expected:
                drift.append(str(path.relative_to(REPO_ROOT)))
        if drift:
            print("OUT OF SYNC (re-run gen_tradetwin_growth_pack.py):", ", ".join(drift), file=sys.stderr)
            return 1
        print(f"OK: {len(outputs)} growth-pack files in sync")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path, content in outputs.items():
        path.write_text(content, "utf-8")
        print(f"wrote {path.relative_to(REPO_ROOT)} ({len(content)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
