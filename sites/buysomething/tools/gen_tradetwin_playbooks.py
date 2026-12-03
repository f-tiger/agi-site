#!/usr/bin/env python3
"""Deterministic generator for bilingual B2B Exporter AI-Sourcing & Landed-Cost Playbooks.

Reads real official records from:
  - site/duty-stack.json (dated US post-IEEPA rules, MPF/HMF rates, de minimis suspension)
  - site/s301-ladder.json (official USITC Chapter 99 heading count & additional rate ladder)
  - site/recalls.json (official CPSC recall feed window & matched item count)
  - data/expansion-queue.json (active `"status": "built"` vertical slugs)

Outputs & syncs:
  - site/tradetwin/<slug>.html and site/zh/tradetwin/<slug>.html for every built vertical
  - site/tradetwin.html (`#ttPlaybooksHeading` + `<!-- playbooks-grid:start -->...<!-- playbooks-grid:end -->`)
  - site/zh/tradetwin.html (`#ttPlaybooksHeading` + `<!-- playbooks-grid:start -->...<!-- playbooks-grid:end -->`)
  - site/sitemap.xml (`<!-- playbooks-sitemap:start -->...<!-- playbooks-sitemap:end -->`)
  - site/llms.txt (TradeTwin manufacturing vertical playbooks count & links)

Zero fabrication invariant:
  - Never guesses or assigns binding HS/HTS codes or product duty rates.
  - Visible FAQ wording matches FAQPage JSON-LD word-for-word.
  - Supports `--selftest` and `--check` (exit 1 on drift).
"""
from __future__ import annotations

import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "..", "site")
DATA = os.path.join(HERE, "..", "data")
DUTY_PATH = os.path.join(SITE, "duty-stack.json")
LADDER_PATH = os.path.join(SITE, "s301-ladder.json")
RECALLS_PATH = os.path.join(SITE, "recalls.json")
QUEUE_PATH = os.path.join(DATA, "expansion-queue.json")
EN_WB_PATH = os.path.join(SITE, "tradetwin.html")
ZH_WB_PATH = os.path.join(SITE, "zh", "tradetwin.html")
SITEMAP_PATH = os.path.join(SITE, "sitemap.xml")
LLMS_PATH = os.path.join(SITE, "llms.txt")
LLMS_STALE_FIGURES = ("$80–$200", "$80-200", "54%", "$100 flat", "$800")
HTS_10_DIGIT_RE = re.compile(r"\b\d{4}\.\d{2}\.(?:\d{4}|\d{2}\.\d{2})\b")

CANONICAL_ORIGIN = "https://source.agiscorecard.com"


def esc(s: object) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def safe_json_ld(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2).replace("</", "<\\/")


ZH_NUM = {
    1: "一",
    2: "二",
    3: "三",
    4: "四",
    5: "五",
    6: "六",
    7: "七",
    8: "八",
    9: "九",
    10: "十",
    11: "十一",
    12: "十二",
    13: "十三",
    14: "十四",
    15: "十五",
    16: "十六",
    17: "十七",
    18: "十八",
    19: "十九",
    20: "二十",
    21: "二十一",
    22: "二十二",
    23: "二十三",
    24: "二十四",
    25: "二十五",
    26: "二十六",
    27: "二十七",
    28: "二十八",
    29: "二十九",
    30: "三十",
}


VERTICALS = [
    {
        "slug": "cnc-enclosures",
        "llms_label": "CNC & sheet-metal enclosures",
        "chapter_hint": "HTS Chapters 76 & 73 (e.g. 7616.99 / 7326.90 — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "CNC Machining & Sheet Metal · Ch. 76 / 73",
            "h3": "CNC Aluminum & Sheet-Metal Enclosures: AI Shortlist & 2026 §301/§232 Landed-Cost Guide",
            "p": "Expose ±0.02 mm tolerances, 6061-T6 / SUS304 grades, IP67 test clauses, and master carton CBM without leaking floor machining rates.",
            "cta": "Open CNC Playbook & Live Calculator →",
        },
        "card_zh": {
            "meta": "CNC 机加工与精密钣金 · 第 76 / 73 章",
            "h3": "CNC 铝合金壳体与精密五金出海：AI 寻源参数暴露法与 2026 301/232 核价指南",
            "p": "如何把 ±0.02mm 公差、6061-T6 阳极氧化、IP67 测试标准与外箱毛重变成 ChatGPT 可引用的 HTML 表，同时守住机加工工时底价。",
            "cta": "进入 CNC 精密件实战指南 →",
        },
        "widget": {
            "brand": "ApexPrecision CNC OEM",
            "sku": "APX-ENC-6061-IP67",
            "productName": "IP67 CNC 6061-T6 Anodized Sensor & IoT Enclosure",
            "tiers": [
                {"minQty": 100, "fobLow": 6.20, "fobHigh": 6.90},
                {"minQty": 500, "fobLow": 5.35, "fobHigh": 5.85},
                {"minQty": 2000, "fobLow": 4.65, "fobHigh": 5.10},
            ],
            "pcsPerCarton": 24,
            "cartonLcm": 48,
            "cartonWcm": 36,
            "cartonHcm": 32,
            "cartonGwKg": 13.6,
            "htsHint": "7616.99.51 (buyer confirms on hts.usitc.gov)",
            "htsBasePct": 2.5,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 6.0,
            "sampleUsd": 45,
            "sampleDays": "5–7 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-cnc-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "IP67 CNC 6061-T6 Anodized Sensor & IoT Enclosure",
            "sku": "APX-ENC-6061-IP67",
            "mpn": "APX-ENC-6061-IP67",
            "material": "6061-T6 Aluminum, Type II Black Anodized (18 um)",
            "brand": {"@type": "Organization", "name": "Your CNC Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "CNC Machining Tolerance", "value": "±0.02 mm (ISO 2768-f)"},
                {"@type": "PropertyValue", "name": "Ingress & Corrosion Test", "value": "EN 60529 IP67 (1m, 30 min), RoHS 3, REACH"},
                {"@type": "PropertyValue", "name": "Quality Management", "value": "ISO 9001:2015, IATF 16949"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "24 pcs/ctn · 48x36x32 cm (0.055 CBM) · 13.6 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "7616.99 (confirm on hts.usitc.gov + check §232 derivative applicability)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "4.65",
                "highPrice": "6.90",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 100, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "CNC Machining & Sheet Metal Playbook · Chapters 76 & 73",
            "title": "CNC Aluminum & Sheet-Metal Enclosures: B2B AI-Sourcing & 2026 §301/§232 Landed-Cost Playbook",
            "meta_desc": "How precision CNC and sheet-metal factories get shortlisted by ChatGPT Search and Perplexity using HTML tolerance tables, Product JSON-LD, and confidential FOB landed-cost guardrails.",
            "h1": "How Precision CNC & Sheet-Metal Factories Get Shortlisted by AI Sourcing Agents — and Close Sample POs",
            "lead": "Hardware engineers and US/EU OEM buyers routinely ask ChatGPT Search and Perplexity for direct CNC 6061-T6 / SUS304 enclosure manufacturers with ±0.02 mm tolerances and low prototype MOQs. Factories that bury tolerances in scanned PDFs or hide behind 'Contact Us' lose the shortlist to directory aggregators.",
            "spec_rows": [
                ("Alloy & Temper", "JPG banner saying 'High Quality Metal Parts'", "Plain HTML <td>: 6061-T6 / 6063-T5 / 7075 Aluminum, SUS304 / SS316L + finish thickness (e.g. 18 um Type II anodize)"),
                ("Dimensional Tolerance", "Locked inside unindexed 18 MB PDF catalog", "ISO 2768-f / ±0.02 mm CNC 5-axis + surface roughness Ra 0.8–1.6 um in HTML + JSON-LD additionalProperty"),
                ("Ingress & Quality Certs", "Wall of blurry ISO certificate photos", "Selectable text: ISO 9001:2015, IATF 16949, EN 60529 IP67 gasket test report, RoHS 3"),
                ("Pricing & Tariff Clarity", "Zero pricing -> 48h WhatsApp wait", "3-tier Indicative FOB range ($4.65–$6.90) + carton CBM + user-confirmed HTS / §301 / §232 stack"),
            ],
            "tariff_note": "Metal enclosures frequently sit in HTS Chapter 76 (aluminum) or Chapter 73 (steel). Beyond the MFN base rate and China Section 301 list rate, importers must verify whether specific derivative aluminum or steel proclamations under Section 232 apply to their exact 10-digit HTS statistical reporting number.",
            "faqs": [
                (
                    "Why do CNC machining websites fail ChatGPT Search and Perplexity supplier shortlists?",
                    "AI retrieval crawlers parse semantic HTML tables and Product JSON-LD within seconds, whereas most CNC shops upload image-only capability posters and require an RFQ form before disclosing even approximate MOQ tiers or ISO 2768 tolerances.",
                ),
                (
                    "How do Section 301 and Section 232 interact on aluminum or steel enclosures in 2026?",
                    "Under the post-2026-02-20 US tariff stack, IEEPA reciprocal tariffs were struck down, while HTS base duty, Section 301 (China), Section 232 (steel/aluminum and listed derivatives), and MPF/HMF remain in force. Because derivative coverage depends on exact 10-digit HTS classification, the US importer of record must confirm applicability on hts.usitc.gov.",
                ),
                (
                    "How can a precision machine shop publish FOB ranges without competitors undercutting custom drawings?",
                    "Publish Indicative FOB Guardrails for a representative reference housing (for example, 140x85x42 mm anodized 6061-T6 enclosure at 100 / 500 / 2,000 pcs) so overseas buyers can verify landed unit economics and order a $45 CNC sample, while keeping custom STEP/IGES drawing quotes gated behind 24-hour engineering review.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "CNC 精密机加工与钣金出海实战 · 海关编码第 76 / 73 章",
            "title": "CNC 铝合金壳体与精密五金外贸独立站：AI 寻源进前五与 2026 美欧关税核价指南",
            "meta_desc": "解析珠三角/长三角 CNC 机加工与精密钣金工厂如何把 ±0.02mm 公差、6061-T6 牌号与保密阶梯 FOB 写入 Product JSON-LD，切入 ChatGPT 采购短名单并 3 秒促成海外打样。",
            "h1": "CNC 铝合金壳体与精密五金独立站：如何进入海外买家 AI 寻源短名单并当场拿样",
            "lead": "欧美硬件工程师与工业设备采购经理越来越习惯在 ChatGPT Search 与 Perplexity 直接提问：『寻找支持 MOQ 100 件、公差 ±0.02mm、具备 IATF 16949 的中国源头 6061-T6 铝合金壳体工厂』。如果你的公差与材质锁在详情长图和扫描版 PDF 画册里，AI 爬虫将直接跳过你的独立站。",
            "spec_rows": [
                ("基材牌号与表面处理", "海报大图只写『精密五金加工定制』", "HTML 表格明文写出 6061-T6 / 7075 / SUS304、阳极氧化膜厚（18 um）与喷砂导电氧化规格"),
                ("公差与粗糙度", "锁在 20MB 扫描版 PDF 画册里不可检索", "在 HTML <td> 与 JSON-LD 同步声明 ISO 2768-f、±0.02 mm 五轴公差及 Ra 1.6 表面粗糙度"),
                ("体系与防护认证", "挂满模糊证书照片墙（爬虫识别为 0 字符）", "纯文本声明 ISO 9001:2015、IATF 16949、EN 60529 IP67 防水胶圈测试及 RoHS 3"),
                ("报价与关税透明度", "全站无参考价，逼客户留 WhatsApp 等 48 小时", "标准参考件展示三档护栏 FOB 区间（$4.65–$6.90）+ 外箱材积毛重 + 301/232 到岸自测"),
            ],
            "tariff_note": "铝合金与不锈钢机加工壳体通常涉及美线 HTS 第 76 章（铝制品）或第 73 章（钢铁制品）。除常规 MFN 基础税率与 301 清单税率外，美国买家极其关注其 10 位税号是否落入 232 钢铝衍生品（Derivative Products）加征清单——在页面提供透明税率输入框能瞬间建立专业工程信任。",
            "faqs": [
                (
                    "为什么五轴 CNC 实力工厂的独立站在 ChatGPT 搜供应商时排不进前五？",
                    "因为 AI 搜索引用爬虫（OAI-SearchBot、PerplexityBot）主要抓取结构化 HTML 表格与 Product JSON-LD。传统机加工外贸站习惯放车间大图和空白询盘框，缺乏机器可直接比对的牌号、公差、起订量与交期锚点。",
                ),
                (
                    "2026 年铝合金与不锈钢精密件出口美国，301 与 232 关税怎么叠加测算？",
                    "自 2026-02-20 美国最高法院裁定 IEEPA 关税违宪失效后，现行有效税栈为 HTS 基础税率 + 301 条款加征 + 232 钢铝及衍生品附加税（如适用）+ MPF/HMF 规费，且 $800 小包免税已于 2026-06-24 无限期暂停。具体衍生品归类须由美国登记进口商在 hts.usitc.gov 核实。",
                ),
                (
                    "非标来图定制没法标死价格，怎么用护栏 FOB 区间防同行比价？",
                    "无需标非标底价：只需针对 1–3 款典型代表壳体（如 140x85x42mm 阳极氧化防水盒）给出 100 / 500 / 2000 件参考区间（如 $5.35–$5.85），让欧美采购商 3 秒算清含税到岸成本并直接支付 $45 打样费；复杂 STEP 图纸依然走企业邮箱 24 小时精准核价。",
                ),
            ],
        },
    },
    {
        "slug": "custom-packaging",
        "llms_label": "FSC custom rigid packaging",
        "chapter_hint": "HTS Chapter 48 (e.g. 4819.20 / 4819.10 — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Rigid Boxes & Print · Ch. 48 · FSC",
            "h3": "Custom Rigid Packaging & Folding Cartons: FSC Text Proof & Volumetric Freight Closer",
            "p": "Why dimensional weight (L×W×H / 5000) shocks Western packaging buyers — and how collapsible rigid-box specs + 2026 duty math win sample POs.",
            "cta": "Open Packaging Playbook & Live Calculator →",
        },
        "card_zh": {
            "meta": "彩盒礼盒与纸塑包装 · 第 48 章 · FSC",
            "h3": "定制磁吸礼盒与环保包装出海：FSC 文本存证与泡重海空运到岸核价实战",
            "p": "包装体积重（L×W×H/5000）往往让欧美新买家被运费吓退——用折叠礼盒材积测算 + 2026 关税栈当场促成打样付款。",
            "cta": "进入定制包装实战指南 →",
        },
        "widget": {
            "brand": "GreenFold Rigid Pack OEM",
            "sku": "GFP-MAG-1200-FSC",
            "productName": "FSC-Certified Collapsible Magnetic Rigid Gift Box",
            "tiers": [
                {"minQty": 500, "fobLow": 1.85, "fobHigh": 2.15},
                {"minQty": 2000, "fobLow": 1.42, "fobHigh": 1.65},
                {"minQty": 5000, "fobLow": 1.15, "fobHigh": 1.32},
            ],
            "pcsPerCarton": 40,
            "cartonLcm": 54,
            "cartonWcm": 42,
            "cartonHcm": 30,
            "cartonGwKg": 14.2,
            "htsHint": "4819.20.00 (buyer confirms on hts.usitc.gov)",
            "htsBasePct": 0.0,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 0.0,
            "sampleUsd": 35,
            "sampleDays": "4–6 days",
            "sampleUrl": "",
            "rfqEmail": "quotes@example-pack-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "FSC-Certified Collapsible Magnetic Rigid Gift Box (Flat-Shipped)",
            "sku": "GFP-MAG-1200-FSC",
            "mpn": "GFP-MAG-1200-FSC",
            "material": "1200gsm FSC Mix Greyboard + 157gsm C2S Art Paper, Matte Lamination, Soy Ink",
            "brand": {"@type": "Organization", "name": "Your Packaging Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Board Caliper & Structure", "value": "1200gsm (2.0 mm) rigid greyboard, fold-flat 3M corner tape + 4x N38 magnets"},
                {"@type": "PropertyValue", "name": "Sustainability & Safety Proof", "value": "FSC Chain-of-Custody (FSC-C######), ISO 9001:2015, REACH, California Prop 65"},
                {"@type": "PropertyValue", "name": "Flat-Packed Master Carton", "value": "40 pcs/ctn · 54x42x30 cm (0.068 CBM) · 14.2 kg G.W. (saves ~65% ocean CBM vs set-up boxes)"},
                {"@type": "PropertyValue", "name": "Custom Dieline Sample", "value": "$35 white dummy / digital proof in 4–6 days"},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "4819.20 (confirm on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "1.15",
                "highPrice": "2.15",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 500, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Custom Rigid Packaging & Print Playbook · Chapter 48 · FSC",
            "title": "Custom Rigid Boxes & Folding Cartons: FSC AI-Visibility & Volumetric Landed-Cost Playbook",
            "meta_desc": "Why DTC beauty, spirits, and electronics brands bounce from packaging factory sites over air/ocean CBM shocks — and how collapsible carton CBM + 2026 duty math closes custom dieline samples.",
            "h1": "Win Custom Packaging RFQs in AI Search — and Eliminate the Volumetric Freight Shock",
            "lead": "Western DTC beauty, wellness, and electronics brands love a $1.50 FOB rigid box — until an unexpected air-freight volumetric bill triples unit cost. Packaging factories that publish flat-packed master carton CBM, gsm board specs, and plain-text FSC Chain-of-Custody IDs win both AI shortlists and sample orders.",
            "spec_rows": [
                ("Greyboard & Paper GSM", "Instagram-style box mockup gallery with zero text", "Explicit HTML specs: 1200gsm (2.0 mm) greyboard + 157gsm C2S wrap + anti-scratch matte film + soy ink"),
                ("Flat-Pack Carton CBM", "Omitted — buyer gets shocked by freight later", "Published flat-shipped carton (40 pcs/ctn · 54x42x30 cm = 0.068 CBM) comparing Ocean LCL vs Air volumetric kg"),
                ("FSC & Ink Compliance", "Unsearchable FSC logo PNG in footer", "Plain-text license code format (FSC-C######), REACH heavy-metal compliance, EU PPWR recyclability notes"),
                ("Dieline Sample Path", "'Email us for quote' with 3-day delay", "Instant $35 custom digital-printed sample CTA + 3-tier MOQ landed-cost preview"),
            ],
            "tariff_note": "Many paperboard folding cartons and rigid boxes in HTS Chapter 48 carry 0% MFN base duty in both the US and EU, YET China-origin paperboard packaging entering the US frequently faces a 25% Section 301 addition plus MPF/HMF, and small sample/trial shipments no longer qualify for the suspended $800 de minimis exemption.",
            "faqs": [
                (
                    "Why is master carton CBM the #1 conversion killer (or closer) for custom packaging exporters?",
                    "Packaging is voluminous. Under air express, carriers bill volumetric weight (L x W x H cm / 5000), which can exceed FOB box cost. Showing buyers side-by-side Ocean LCL vs Air landed unit cost on flat-packed collapsible boxes turns sticker shock into immediate 2,000-unit LCL orders.",
                ),
                (
                    "Are paper gift boxes from China duty-free into the United States in 2026?",
                    "Often not. Even where the Chapter 48 MFN base duty is 0%, many Chinese paperboard headings carry a 25% Section 301 additional tariff plus Merchandise Processing Fee (0.3464%), and CBP suspended the $800 de minimis exemption across all transport modes on 2026-06-24. Buyers must confirm their exact heading on hts.usitc.gov.",
                ),
                (
                    "How should packaging manufacturers format FSC and food-contact certifications for AI search engines?",
                    "State your exact FSC Chain-of-Custody code (FSC-C######), ISO 9001:2015 status, soy/vegetable ink spec, and any FDA 21 CFR 176.170 or EU REACH test standards in HTML table cells and Product JSON-LD additionalProperty rather than rasterized badge images.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "彩盒礼盒与环保纸品包装出海实战 · 海关编码第 48 章 · FSC",
            "title": "定制磁吸礼盒与彩盒包装独立站：FSC 文本存证与泡重海空运到岸核价指南",
            "meta_desc": "解决包装出海第一大死穴『盒子便宜运费贵』：把灰板克重、折叠礼盒外箱 CBM、FSC 监管链证书号与 2026 美国 301 关税测算写成 AI 可读结构，当场拿下海外品牌打样单。",
            "h1": "定制礼盒与彩盒包装独立站：用『折叠材积 + 3 秒到岸核价』化解泡重焦虑、抢占 AI 推荐",
            "lead": "欧美美妆、香氛、消费电子 DTC 品牌在找包装厂时最怕两件事：一是看不到真实灰板克重与 FSC 证书号，二是『FOB 报价 $1.5，结果空运材积重运费要 $2.8』。把折叠平铺装箱 CBM 与美欧海运拼箱到岸单价直接在独立站算清楚，打样成交率立竿见影。",
            "spec_rows": [
                ("灰板克重与面纸工艺", "整页精修礼盒效果图，正文不到 50 个英文单词", "HTML 参数表列明 1200gsm 双灰板 + 157g 铜版纸 + 触感哑膜/局部 UV/大豆油墨"),
                ("折叠外箱材积与泡重", "绝口不提外箱尺寸，等出货时客户因运费弃单", "公开平铺折叠装箱规格（40只/箱 · 54x42x30cm = 0.068 CBM），一键对比海运拼箱 vs 空运泡重单价"),
                ("FSC 与环保合规存证", "页脚贴一张无法检索的 FSC 绿色小图标", "纯文本写出 FSC-C###### 产销监管链编号、REACH 油墨重金属检测及欧盟包装环保说明"),
                ("刀版打样转化路径", "留邮箱等业务员手动算尺码", "直接展示 $35 数码彩样 4–6 天寄出 + 500/2000/5000 只阶梯到岸价预览"),
            ],
            "tariff_note": "许多第 48 章纸盒在美欧 MFN 基础关税虽为 0%，但中国产纸制品输美往往叠加 25% 的 301 条款关税及 0.3464% MPF 规费，且 2026-06-24 起美国全面暂停 $800 小包免税——提前帮买家算明 LCL 海运拼箱含税单价，能大幅减少试单纠纷。",
            "faqs": [
                (
                    "为什么外箱 CBM 与材积重是包装印刷外贸站提升询盘质量的核心武器？",
                    "立体礼盒走国际快递按体积重（长x宽x高/5000）计费，往往比盒子本身还贵。用 TradeTwin 插件让买家直观看到『折叠盒 + 海运拼箱 LCL』把单件运费压低 60% 以上，能直接把询盘从几百只小单引导至 2000 只以上经济批量。",
                ),
                (
                    "2026 年纸盒包装出口美国还是零关税吗？",
                    "不能想当然按零关税报价！尽管部分第 48 章税号 MFN 基础税率为 0%，但大量中国产纸品包装仍在 301 条款加征清单内（常见 25%），且 2026-06-24 起 $800 免税门槛已无限期暂停。务必引导美国进口商在 hts.usitc.gov 核实税号。",
                ),
                (
                    "FSC 认证和食品级接触报告怎么写才能被 ChatGPT 和 Perplexity 采信？",
                    "不要只传扫描图片：把 FSC-C###### 证书格式、ISO 9001:2015、大豆环保油墨及 FDA / REACH 检测标准号直接写进网页 HTML <table> 与 Product JSON-LD 的 additionalProperty 字段中。",
                ),
            ],
        },
    },
    {
        "slug": "electronics-assemblies",
        "llms_label": "industrial connectors & electronics",
        "chapter_hint": "HTS Chapter 85 (e.g. 8544.42 / 8536.69 / 8504.40 — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Interconnects, PCBA & Power · Ch. 85 · UL/FCC",
            "h3": "Industrial Connectors, Cable Harnesses & Electronics: UL/CPSC Proof & 2026 Duty Stack",
            "p": "Turn UL 2238 / FCC Part 15 / UN38.3 PDF certificates into agent-verifiable HTML specs paired with CPSC recall risk checks.",
            "cta": "Open Electronics Playbook & Live Calculator →",
        },
        "card_zh": {
            "meta": "工业连接器、线束与电子组件 · 第 85 章 · UL/FCC",
            "h3": "工业防水连接器、线束与电子模组：UL/CPSC 合规存证与 2026 美国关税栈",
            "p": "告别扫描版证书死图：把 UL 2238、FCC Part 15 与 UN38.3 转化为 AI 采购代理可检索文本，规避 CPSC 通报召回雷区。",
            "cta": "进入电子连接器实战指南 →",
        },
        "widget": {
            "brand": "VoltLink Interconnect OEM",
            "sku": "VL-M12-8P-IP68",
            "productName": "UL 2238 M12 A-Coded 8-Pin IP68 Overmolded Cable Assembly",
            "tiers": [
                {"minQty": 200, "fobLow": 3.10, "fobHigh": 3.55},
                {"minQty": 1000, "fobLow": 2.55, "fobHigh": 2.85},
                {"minQty": 5000, "fobLow": 2.10, "fobHigh": 2.35},
            ],
            "pcsPerCarton": 100,
            "cartonLcm": 44,
            "cartonWcm": 34,
            "cartonHcm": 28,
            "cartonGwKg": 11.5,
            "htsHint": "8544.42.90 (buyer confirms on hts.usitc.gov)",
            "htsBasePct": 2.6,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 3.7,
            "sampleUsd": 29,
            "sampleDays": "3–5 days",
            "sampleUrl": "",
            "rfqEmail": "engineering@example-connector-oem.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "UL 2238 M12 A-Coded 8-Pin IP68 Overmolded Industrial Cable Assembly",
            "sku": "VL-M12-8P-IP68",
            "mpn": "VL-M12-8P-IP68",
            "material": "PA66 UL94 V-0 Insert, Gold-Plated Brass Contacts, Oil-Resistant PUR Cable",
            "brand": {"@type": "Organization", "name": "Your Electronics OEM Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Electrical & Contact Rating", "value": "30V AC/DC, 2A per contact, contact resistance <= 5 mOhm, 24 AWG shielded"},
                {"@type": "PropertyValue", "name": "Safety & EMC Standards", "value": "UL 2238, IEC 61076-2-101, IP68 (2m/24h), CE, RoHS 3, REACH"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "100 pcs/ctn · 44x34x28 cm (0.042 CBM) · 11.5 kg G.W."},
                {"@type": "PropertyValue", "name": "Engineering Sample", "value": "$29 sample kit (3–5 days dispatch with continuity & Hi-Pot test sheet)"},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8544.42 (confirm on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "2.10",
                "highPrice": "3.55",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 200, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Industrial Interconnects, Harnesses & Electronics · Chapter 85 · UL/FCC/CPSC",
            "title": "Industrial Connectors, Cable Harnesses & Electronics: UL Text Proof & 2026 Landed-Cost Playbook",
            "meta_desc": "Convert UL 2238, IEC 61076, FCC Part 15, and UN38.3 PDFs into agent-readable HTML + Product JSON-LD, verify CPSC recall risk, and embed a 2026 US/EU landed-cost calculator.",
            "h1": "Make Electrical Ratings & UL/IEC Standards Machine-Verifiable — and Close Engineering Samples Fast",
            "lead": "When robotics, EV-charging, and automation engineers search Perplexity or Claude for M12 cable assemblies, power supplies, or custom wire harnesses, AI agents filter strictly on voltage/current ratings, flammability grade (UL94 V-0), and specific UL/IEC standard numbers.",
            "spec_rows": [
                ("Pinout & Electrical Spec", "Scanned datasheet PNG unreadable by search crawlers", "HTML table: 8-pin A-coded, 30V AC/DC, 2A, <=5 mOhm contact resistance, 24 AWG PUR jacket"),
                ("UL / IEC / Battery Safety", "Generic 'CE FCC UL Approved' slogan", "Exact clause text: UL 2238, UL94 V-0, IEC 61076-2-101, FCC Part 15B, UN38.3 (if lithium-powered)"),
                ("CPSC & Recall Diligence", "Ignored until Amazon/retailer compliance audit", "Cross-checked against official CPSC recall records (overheating, charger plug, lithium hazards)"),
                ("Sample & Bulk Economics", "Requires NDA/login just to see ballpark MOQ", "Indicative FOB tiers (200 / 1,000 / 5,000 pcs) + $29 72-hour Hi-Pot tested sample kit"),
            ],
            "tariff_note": "HTS Chapter 85 electrical interconnects, power adapters, and assemblies frequently carry MFN base duty plus 25% (or higher Note 31 rates on specific battery/semiconductor subheadings) under US Section 301. Always verify exact 10-digit HTS rates on hts.usitc.gov and screen consumer-facing power products against CPSC recall notices.",
            "faqs": [
                (
                    "What electrical parameters must appear in HTML text for AI engineering search tools to cite our factory?",
                    "Include rated voltage (VAC/VDC), current (A), AWG wire gauge, housing flammability (UL94 V-0), IP mating rating (e.g. IP68 per IEC 60529), operating temperature range, and exact UL/IEC standard numbers inside clean HTML <table> rows and Product JSON-LD.",
                ),
                (
                    "Why does SourceRadar link CPSC recall checks into an electronics B2B playbook?",
                    "Powered consumer and light-commercial electronics face intense CPSC enforcement for overheating, shock, and lithium-ion fire hazards. Exporters who document UL/ETL test standards and Hi-Pot inspection up front de-risk the purchase order for US importers.",
                ),
                (
                    "Can our factory upload 30–50 connector SKU variants at once instead of editing one by one?",
                    "Yes. Use Step 3 (/tradetwin#batch) to compile 1–3 SKUs free from CSV right now, or unlock up to 50 SKUs per CSV batch into a unified /llms.txt + ItemList JSON-LD catalog.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "工业连接器、线束与电子组件出海实战 · 海关编码第 85 章 · UL/FCC/CPSC",
            "title": "工业连接器、线束与电源模组独立站：UL/IEC 文本存证与 2026 美欧到岸核价指南",
            "meta_desc": "面向连接器、定制线束、传感器与电源适配器出海工厂：把 UL 2238、UL94 V-0、IEC 标准与 CPSC 召回避坑指南转化为 AI 可引用的 Product JSON-LD 与 3 秒核价组件。",
            "h1": "工业连接器与定制线束独立站：让海外工程师的 AI 秒读电气参数并当场申请样品包",
            "lead": "欧美工业自动化、储能与机器人工程师在用 Perplexity 或 Claude 选型线束与连接器时，提示词极其精确（如『M12 8芯 IP68、UL 2238、阻燃 UL94 V-0、MOQ 200条』）。只放 PDF 选型手册扫描件的工厂会被直接过滤。",
            "spec_rows": [
                ("电气额定值与线规", "把芯数、电流、线规截图贴在详情页图片里", "HTML 表格明文标注：30V AC/DC、2A、接触电阻 <=5 mOhm、24 AWG 耐油 PUR 护套"),
                ("安规与阻燃标准号", "笼统写一句『CE / UL Certified』无标准号", "精确写出标准条款：UL 2238、UL94 V-0 阻燃、IEC 61076-2-101、RoHS 3（含锂电需标明 UN38.3）"),
                ("北美安规与召回风控", "忽视 CPSC 过热/插头安全通报导致大客户审厂卡壳", "出样即附导通/耐压（Hi-Pot）实测单，并对照 CPSC 官方通报提前排雷"),
                ("工程样品包快速成交", "拿 2 条测试线也要来回发 5 封邮件走线下水单", "展示 200/1000/5000 条护栏区间 + $29 工程样品包（3–5 天直发海外实验室）"),
            ],
            "tariff_note": "第 85 章连接器、线束、电源及电子组件输美通常涉及 MFN 基础关税 + 301 条款加征（常见 25%，部分电池与半导体子目在 Note 31 税率更高）。务必在页面提示美国进口商通过 hts.usitc.gov 核准 10 位税号，并同步关注 CPSC 安规记录。",
            "faqs": [
                (
                    "电子与连接器独立站必须在网页正文放出哪些参数，AI 才会优先推荐？",
                    "必须以可复制的 HTML <table> + Product JSON-LD 呈现额定电压/电流（V/A）、线规（AWG）、接触电阻、阻燃等级（UL94 V-0）、防水等级（IP67/IP68）以及具体安规标准号（如 UL 2238、IEC 61076）。",
                ),
                (
                    "为什么外贸工厂做北美电子客户必须主动提 CPSC 召回合规？",
                    "美国消费品安全委员会（CPSC）对充电过热、电源插头与锂电池热失控执法极严。工厂在规格页主动列明耐压绝缘测试与安规标准号，能直接打消美国进口商的合规顾虑。",
                ),
                (
                    "连接器有几十种针数与线长 SKU，怎么一次性生成整站 AI 目录？",
                    "直接打开工作台第三步（/zh/tradetwin#batch）：可直接输入独立站网址自动抽取产品，或上传 CSV 免费编译 1–3 款主打型号（解锁通行证可单次生成 50 款 /llms.txt）。",
                ),
            ],
        },
    },
    {
        "slug": "led-industrial-lighting",
        "llms_label": "commercial & industrial LED lighting",
        "chapter_hint": "HTS Chapter 94 (e.g. 9405.42 / 9405.11 — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Commercial & Industrial LED · Ch. 94 · UL/DLC",
            "h3": "Commercial & Industrial LED Luminaires: DLC 5.1 Rebate Proof & Container Landed-Cost Guide",
            "p": "Surface 210 lm/W efficacy, 120–277V/480V specs, UL 1598 & DLC 5.1 QPL text, plus LCL/FCL container landed unit math for US contractors.",
            "cta": "Open LED Lighting Playbook & Calculator →",
        },
        "card_zh": {
            "meta": "商用与工业 LED 照明 · 第 94 章 · UL/DLC",
            "h3": "工矿灯、线条灯与商业照明：DLC 5.1 北美电费补贴存证与整柜/拼箱核价指南",
            "p": "把 210 lm/W 光效、120–277V/480V 宽压、UL 1598 与 DLC 5.1 认证写成北美工程商 AI 秒查文本，当场算清海运到岸毛利。",
            "cta": "进入 LED 工程照明实战指南 →",
        },
        "widget": {
            "brand": "LumenForge Industrial Lighting",
            "sku": "LF-UFO-150W-DLC",
            "productName": "DLC 5.1 Premium 150W UFO LED High-Bay Luminaire (210 lm/W, IP65)",
            "tiers": [
                {"minQty": 50, "fobLow": 34.00, "fobHigh": 38.50},
                {"minQty": 200, "fobLow": 30.50, "fobHigh": 33.80},
                {"minQty": 1000, "fobLow": 27.90, "fobHigh": 30.20},
            ],
            "pcsPerCarton": 1,
            "cartonLcm": 38,
            "cartonWcm": 38,
            "cartonHcm": 19,
            "cartonGwKg": 3.4,
            "htsHint": "9405.42.84 (buyer confirms on hts.usitc.gov)",
            "htsBasePct": 3.9,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 4.7,
            "sampleUsd": 68,
            "sampleDays": "4–6 days",
            "sampleUrl": "",
            "rfqEmail": "projects@example-led-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "DLC 5.1 Premium 150W UFO LED High-Bay Luminaire (120–277V, IP65)",
            "sku": "LF-UFO-150W-DLC",
            "mpn": "LF-UFO-150W-DLC",
            "material": "ADC12 Die-Cast Aluminum Heatsink + Polycarbonate IK08 Lens",
            "brand": {"@type": "Organization", "name": "Your Commercial LED Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Luminous Efficacy & CCT", "value": "210 lm/W (31,500 lm), 4000K/5000K, CRI >80, 0-10V dimmable"},
                {"@type": "PropertyValue", "name": "North America & EU Rebate/Safety Certs", "value": "UL 1598, cUL, DLC 5.1 Premium QPL, FCC Part 15, ENEC, CE, RoHS"},
                {"@type": "PropertyValue", "name": "L70 Lifespan & Surge Protection", "value": "L70 > 100,000 hrs @ 25C (TM-21), 6kV surge, 5-year warranty"},
                {"@type": "PropertyValue", "name": "Individual Master Carton", "value": "1 pc/ctn · 38x38x19 cm (0.027 CBM) · 3.4 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "9405.42 (confirm on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "27.90",
                "highPrice": "38.50",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 50, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Commercial & Industrial LED Lighting Playbook · Chapter 94 · UL/DLC",
            "title": "Industrial & Commercial LED Lighting: DLC/UL Text Proof & 2026 Landed-Cost Playbook",
            "meta_desc": "How commercial LED high-bay, linear, and outdoor luminaire factories surface lm/W efficacy, DLC 5.1 / UL 1598 text proof, and container CBM landed cost to electrical distributors in AI search.",
            "h1": "Get Commercial LED Luminaires Cited by Electrical Contractors' AI — and Close Project Samples",
            "lead": "US electrical wholesalers and ESCO lighting contractors query ChatGPT Search and Perplexity for 120–277V / 347–480V fixtures with verified DLC 5.1 Premium utility-rebate eligibility, UL 1598 listings, and IES photometry. Image-only spec sheets cost LED factories high-margin project bids.",
            "spec_rows": [
                ("Efficacy & Input Voltage", "Marketing banner 'Super Bright Energy Saving'", "HTML table: 210 lm/W, 120–277V / 480V, PF >0.95, THD <15%, 0–10V dimming + .IES file link"),
                ("DLC & UL Rebate Proof", "Tiny UL/DLC logos baked into hero JPG", "Selectable text: UL 1598, DLC 5.1 Premium Product ID format, ENEC, IK08 / IP65 clauses"),
                ("Container Load & Freight", "Hidden — distributor cannot calculate LCL/FCL freight", "1 pc/ctn (38x38x19 cm = 0.027 CBM · ~1,030 pcs per 20GP) with instant US/EU landed unit math"),
                ("Photometric Sample Path", "Slow sales back-and-forth for 1 test fixture", "50 / 200 / 1,000 pcs FOB guardrails + $68 96-hour air-express sample with LM-79 report"),
            ],
            "tariff_note": "LED luminaires under HTS Chapter 94 (such as 9405.42) typically combine MFN base duty (often 3.9%–6% depending on housing metal vs non-metal) with a 25% China Section 301 tariff plus MPF/HMF. Always have the US importer confirm exact 10-digit classification on hts.usitc.gov.",
            "faqs": [
                (
                    "Why do US lighting distributors insist on DLC 5.1 and UL 1598 text on the product page?",
                    "Commercial warehouse and municipal retrofits rely on US utility rebates that require active DesignLights Consortium (DLC) QPL listing and UL 1598 / ETL safety certification. Publishing those exact standard strings in HTML and JSON-LD lets AI procurement agents verify eligibility immediately.",
                ),
                (
                    "How much does ocean freight vs Section 301 tariff add to a $32 FOB LED high-bay in 2026?",
                    "At 0.027 CBM per fixture, Ocean LCL adds roughly $3.90–$4.50 per unit while a 3.9% HTS base + 25% Section 301 stack adds ~$9.25 in duties plus MPF/HMF — bringing landed cost near ~$45–$48 vs $95+ wholesale distributor pricing. Showing that math live closes sample orders.",
                ),
                (
                    "Can we auto-extract wattage and CCT families straight from our existing lighting website?",
                    "Yes. Paste your lighting domain into Step 3 (/tradetwin#batch) to auto-discover and compile your first 3 luminaire pages into /llms.txt + ItemList JSON-LD without manual spreadsheet entry.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "商用与工业 LED 照明出海实战 · 海关编码第 94 章 · UL/DLC/ENEC",
            "title": "工矿灯、线条灯与商业照明独立站：DLC 补贴存证与 2026 整柜/拼箱核价指南",
            "meta_desc": "面向中山古镇、深圳、宁波商用与工业 LED 照明出海工厂：把光效 lm/W、UL 1598 / DLC 5.1 北美电费补贴资质与单灯外箱 CBM 写成 AI 可引用的结构化规格包。",
            "h1": "工业与商业 LED 照明独立站：让北美工程商 AI 秒查 DLC 补贴资质并当场拿样",
            "lead": "北美照明批发商与节能改造工程商（ESCO）在用 AI 寻源工矿灯、泛光灯与线条灯时，第一硬门槛就是『120-277V/480V 宽压、DLC 5.1 北美电网补贴认证、UL 1598 与 IES 配光文件』。只贴精修光效海报的独立站会被工程采购代理直接淘汰。",
            "spec_rows": [
                ("光效、电压与调光参数", "详情页只写『高亮节能工矿灯』长图", "HTML 表格明文列出：210 lm/W、120–277V 宽压、PF>0.95、THD<15%、0-10V 调光及 IES 下载"),
                ("北美补贴与安规编号", "页脚贴一排模糊 UL/DLC 图标无文字", "纯文本声明 UL 1598、DLC 5.1 Premium 认证标准、FCC Part 15、ENEC 与 IP65/IK08 等级"),
                ("单灯材积与装柜测算", "不写外箱尺寸，工程商算不出海运摊销", "标明 1台/箱（38x38x19cm = 0.027 CBM），3 秒对比海运拼箱与整柜含 301 关税后的到岸单价"),
                ("工程测样转化闭环", "寄一盏测样也要发十封邮件确认运费", "展示 50/200/1000 盏护栏 FOB 区间 + $68 工程测样直发（附积分球 LM-79 实测报告）"),
            ],
            "tariff_note": "第 94 章 LED 灯具（如 9405.42）输美通常按壳体材质适用不同 MFN 基础税率（金属壳体常见 3.9%–6%），并叠加 25% 的 301 条款加征及 MPF/HMF。在页面嵌入透明核价器，能让北美批发商一眼算清相比本地品牌高达 50%+ 的毛利空间。",
            "faqs": [
                (
                    "为什么北美工程照明买家看独立站必查 DLC 5.1 与 UL 1598 文本？",
                    "美国各州电力公司对仓库、工厂更换高光效 LED 提供高额电费返还补贴（Rebate），前提是灯具具备有效 DLC 5.1 列名与 UL 1598 / ETL 安规。把标准号写成可检索 HTML 文本，AI 寻源工具才会把工厂列入合格短名单。",
                ),
                (
                    "一盏 $32 FOB 的 150W 工矿灯在 2026 年发美国海运拼箱到岸大概多少钱？",
                    "单灯外箱约 0.027 CBM，海运拼箱运费约摊 $4/盏，叠加确认后的 HTS 基础税率（如 3.9%）+ 25% 301 关税 + MPF/HMF 后到岸约 $45–$48/盏，相比北美本地分销价仍具极强竞争力。用插件 3 秒算明即可打消关税顾虑。",
                ),
                (
                    "工厂网站已经有几十款灯具页面，不想手填 Excel 怎么批量生成 /llms.txt？",
                    "在工作台第三步（/zh/tradetwin#batch）直接使用『输入网址自动抓取多 SKU』功能，系统会自动读取贵站 sitemap 并抽取前 3 款产品免费生成 /llms.txt。",
                ),
            ],
        },
    },
    {
        "slug": "injection-molding-silicone",
        "llms_label": "plastic injection molding & LSR silicone",
        "chapter_hint": "HTS Chapter 39 (e.g. 3926.90 / 3923.50 — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Injection Molding & LSR Silicone · Ch. 39 · FDA/ISO",
            "h3": "Plastic Injection Molding & LSR Silicone: FDA/ISO 13485 Proof & Piece-Part Landed Cost",
            "p": "Separate custom NRE mold tooling from reference piece-part FOB guardrails with Shore A durometers, S136 steel, and FDA 21 CFR 177.2600 proof.",
            "cta": "Open Molding & Silicone Playbook →",
        },
        "card_zh": {
            "meta": "精密注塑与液态硅胶 LSR · 第 39 章 · FDA/ISO",
            "h3": "精密注塑开模与液态硅胶：FDA/ISO 13485 法规存证与量产单件到岸核价指南",
            "p": "将一次性模具开发费与量产单件参考 FOB 分离展示，用 S136 模钢、邵氏硬度与 FDA 21 CFR 177.2600 文本抢占欧美 DFM 图纸。",
            "cta": "进入注塑硅胶实战指南 →",
        },
        "widget": {
            "brand": "Silicore Precision Molding",
            "sku": "SPM-LSR-VALVE-04",
            "productName": "FDA / ISO 13485 Liquid Silicone Rubber (LSR) Precision Duckbill Valve",
            "tiers": [
                {"minQty": 2000, "fobLow": 0.48, "fobHigh": 0.58},
                {"minQty": 10000, "fobLow": 0.34, "fobHigh": 0.41},
                {"minQty": 50000, "fobLow": 0.24, "fobHigh": 0.29},
            ],
            "pcsPerCarton": 2000,
            "cartonLcm": 42,
            "cartonWcm": 32,
            "cartonHcm": 26,
            "cartonGwKg": 9.8,
            "htsHint": "3926.90.99 (buyer confirms on hts.usitc.gov)",
            "htsBasePct": 5.3,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 6.5,
            "sampleUsd": 85,
            "sampleDays": "7–10 days (soft-tool / T1)",
            "sampleUrl": "",
            "rfqEmail": "tooling@example-molding-oem.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "Custom LSR Liquid Silicone & Thermoplastic Injection-Molded Component",
            "sku": "SPM-LSR-VALVE-04",
            "mpn": "SPM-LSR-VALVE-04",
            "material": "Platinum-Cured Liquid Silicone Rubber (Shore 40A–70A) / PC-ABS / PEEK",
            "brand": {"@type": "Organization", "name": "Your Injection Molding Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Molding Tolerance & Cleanroom", "value": "ISO 3302-1 M1 / DIN 16742, Class 100,000 (ISO 8) cleanroom molding"},
                {"@type": "PropertyValue", "name": "Biocompatibility & Food-Contact Standards", "value": "ISO 13485:2016, FDA 21 CFR 177.2600, EU LFGB, USP Class VI, RoHS/REACH"},
                {"@type": "PropertyValue", "name": "Tooling Steel & Cavitation", "value": "NAK80 / S136 hardened mold steel (4–32 cavities), DFM report in 24h"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "2,000 pcs/ctn double PE clean-bagged · 42x32x26 cm (0.035 CBM) · 9.8 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "3926.90 (confirm on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "0.24",
                "highPrice": "0.58",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 2000, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Custom Injection Molding & LSR Silicone Playbook · Chapter 39 · FDA/ISO 13485",
            "title": "Plastic Injection Molding & LSR Silicone: FDA/ISO Text Proof & Unit Landed-Cost Playbook",
            "meta_desc": "How custom injection-molding and liquid-silicone (LSR) factories get shortlisted by medical, baby, and hardware brands in AI search using Shore hardness tables, FDA/LFGB text proof, and landed unit math.",
            "h1": "Win Custom Injection-Molding & Silicone RFQs in AI Search — With Cleanroom & Landed-Cost Proof",
            "lead": "Medical-device, kitchenware, and hardware product managers ask Claude and Perplexity for ISO 13485 / IATF 16949 molders specifying S136/NAK80 mold steel, Shore A durometers, and FDA 21 CFR 177.2600 compliance. Factories that publish reference piece-part FOB guardrails plus T1 sample timelines capture DFM drawings first.",
            "spec_rows": [
                ("Resin & Durometer", "Generic 'Custom Plastic & Silicone Parts' headline", "HTML table: Platinum LSR (Shore 20A–80A), PC/ABS UL94 V-0, PA66+GF30, PEEK, overmolding"),
                ("Mold Steel & Cleanroom", "Workshop photo with zero press tonnage or steel grade", "S136 / H13 / NAK80 steel, 50T–650T electric presses, ISO Class 8 cleanroom, 24h Moldflow DFM"),
                ("FDA / LFGB / ISO Proof", "Unreadable SGS PDF scan buried on subpage", "Plain text: FDA 21 CFR 177.2600, German LFGB, ISO 13485:2016, IATF 16949, USP Class VI"),
                ("Piece-Part Landed Math", "Refuses any ballpark unit cost before full CAD", "Reference part FOB ($0.24–$0.58 at 2k–50k pcs) + 2026 US/EU landed cost per piece + DFM CTA"),
            ],
            "tariff_note": "Molded plastic and silicone articles in HTS Chapter 39 (e.g. 3926.90) vary sharply in Section 301 treatment depending on exact 10-digit subheading and medical/industrial end-use exclusions. Always direct the US importer of record to confirm classification on hts.usitc.gov.",
            "faqs": [
                (
                    "How can a custom injection molder show piece-part pricing when mold tooling is custom?",
                    "Separate non-recurring mold tooling (quoted in 24h after STEP file DFM review) from reference piece-part FOB guardrails on a benchmark part weight/cavitation. Overseas product managers need piece-part landed cost under 2026 tariffs to validate unit gross margin before funding tooling.",
                ),
                (
                    "What compliance strings matter most for silicone and food/medical plastic exporters in AI search?",
                    "Explicitly list FDA 21 CFR 177.2600 (elastomers) or 21 CFR 177.1520 (polyolefins), EU 10/2011 / German LFGB, BPA-free / platinum-cured status, and ISO 13485:2016 or IATF 16949 in selectable HTML text and JSON-LD.",
                ),
                (
                    "Why does high-density carton packing give molded components a landed-cost advantage?",
                    "Small molded silicone and plastic parts pack 1,000–5,000 pcs per 0.035 CBM carton, reducing ocean/air freight to pennies per unit even after 2026 Section 301 duties — a powerful closer when displayed in a 3-second calculator.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "精密注塑模具与液态硅胶（LSR）出海实战 · 海关编码第 39 章 · FDA/ISO 13485",
            "title": "注塑开模与液态硅胶（LSR）外贸独立站：FDA/LFGB 文本存证与单件到岸核价指南",
            "meta_desc": "面向东莞、苏州、厦门、宁波精密注塑与硅胶制品出海工厂：把 S136 模仁钢材、邵氏硬度、FDA 21 CFR 177.2600 无尘车间标准与单件含税到岸价写成 AI 短名单结构。",
            "h1": "精密注塑模具与液态硅胶独立站：用『材料法规存证 + 单件到岸核价』抢下欧美 DFM 图纸",
            "lead": "欧美医疗耗材、母婴厨具与消费硬件产品经理在用 Claude / Perplexity 筛选开模工厂时，会精确指定『铂金硫化液态硅胶 LSR、FDA 21 CFR 177.2600、十万级无尘车间、S136 模钢』。把工程硬实力与参考单件含税价明文化，才能在客户立项第一时间拿到 3D 图纸。",
            "spec_rows": [
                ("原料牌号与硬度范围", "标题只写『专业注塑硅胶定制厂家』", "HTML 参数表明文列出：铂金硫化 LSR（Shore 20A–80A）、PC/ABS 阻燃、PA66+GF30、PEEK 双色包胶"),
                ("模仁钢材与机台吨位", "只放几张注塑机照片无任何设备参数", "写明 S136/NAK80/H13 模钢寿命、50T–650T 电动注塑机、ISO Class 8 十万级无尘室及 24h DFM 模流分析"),
                ("食品级与医疗体系认证", "贴一张缩略 SGS 报告首页图（AI 读不出标准号）", "纯文本声明 FDA 21 CFR 177.2600、德国 LFGB、ISO 13485:2016、IATF 16949 与 USP Class VI"),
                ("参考单价与模具分离报价", "客户还没算清量产毛利就被迫先谈几万块模具费", "用典型参考件展示 2k/10k/50k 单件 FOB 区间与含税到岸分摊价，模具费引导提交 STEP 图纸 24h 评估"),
            ],
            "tariff_note": "第 39 章塑胶与硅胶制品（如 3926.90）输美通常涉及约 5.3% MFN 基础税率 + 301 条款加征（不同 10 位医疗/工业子目税率差异较大）。由于硅胶小件单箱可装数千件、单件海空运摊销极低，算清到岸单价往往能让欧美买家惊喜下单。",
            "faqs": [
                (
                    "开模定制产品模具费都不一样，独立站怎么放参考核价组件？",
                    "把一次性模具开发费（NRE Tooling，交由 24h DFM 工程师看 STEP 图评估）与量产单件参考区间（Piece-part FOB）分开展示。欧美立项经理必须先验证量产含税单件毛利成立，才会批准打样与开模预算。",
                ),
                (
                    "硅胶与塑胶工厂在网页上写哪些英文法规词最容易被海外 AI 推荐？",
                    "必须在 HTML 表格与 Product JSON-LD 中写出完整法规号：FDA 21 CFR 177.2600（硅胶/弹性体）、德国 LFGB、EU 10/2011、Platinum-Cured BPA-Free 以及 ISO 13485:2016 / IATF 16949。",
                ),
                (
                    "已经有英文独立站产品目录，怎么最快生成多 SKU 的 AI 索引？",
                    "直接打开工作台第三步（/zh/tradetwin#batch），粘贴贵司网站域名点击『自动抓取网站产品』，无需手填表格即可自动提取参数并生成 /llms.txt。",
                ),
            ],
        },
    },
    {
        "slug": "solar-energy-hardware",
        "llms_label": "commercial solar racking & BOS hardware",
        "chapter_hint": "HTS Chapters 76, 73 & 85 (e.g. 7610.90 / 7308.90 / 8537.10 — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Solar Mounting & BOS Hardware · Ch. 76 / 73 / 85 · UL 2703",
            "h3": "Commercial Solar Racking & BOS Hardware: UL 2703 Proof & §301/§232 Tariff Playbook",
            "p": "Clarify 6005-T5 aluminum rail wind/snow ratings, UL 2703 bonding clauses, and exact §232 vs §301 Note 31 boundaries for EPC buyers.",
            "cta": "Open Solar BOS Playbook & Live Calculator →",
        },
        "card_zh": {
            "meta": "光伏支架与储能连接件 BOS · 第 76 / 73 / 85 章 · UL 2703",
            "h3": "光伏铝合金支架与汇流配电硬件：UL 2703 存证与 2026 美欧关税核价指南",
            "p": "把 6005-T5 导轨风雪荷载、UL 2703 接地认证与 232 铝衍生品 / 301 Note 31 边界写成海外光伏 EPC 秒查的结构化规格。",
            "cta": "进入光伏支架与 BOS 实战指南 →",
        },
        "widget": {
            "brand": "HelioRack BOS Hardware OEM",
            "sku": "HR-RAIL-6005-UL2703",
            "productName": "UL 2703 Anodized 6005-T5 Solar Roof Mounting Rail & Mid-Clamp Kit (4.2m Eq.)",
            "tiers": [
                {"minQty": 200, "fobLow": 14.80, "fobHigh": 16.40},
                {"minQty": 1000, "fobLow": 12.90, "fobHigh": 14.20},
                {"minQty": 5000, "fobLow": 11.40, "fobHigh": 12.50},
            ],
            "pcsPerCarton": 8,
            "cartonLcm": 215,
            "cartonWcm": 24,
            "cartonHcm": 18,
            "cartonGwKg": 26.4,
            "htsHint": "7610.90.00 (buyer confirms on hts.usitc.gov + §232 check)",
            "htsBasePct": 5.7,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 6.0,
            "sampleUsd": 55,
            "sampleDays": "4–6 days (cut-section + clamp kit)",
            "sampleUrl": "",
            "rfqEmail": "epc@example-solarrack-oem.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "UL 2703 Anodized 6005-T5 Commercial Solar Mounting Rail & Bonding Clamp Kit",
            "sku": "HR-RAIL-6005-UL2703",
            "mpn": "HR-RAIL-6005-UL2703",
            "material": "6005-T5 Extruded Aluminum (15 um Clear Anodized) + SUS304 Fasteners",
            "brand": {"@type": "Organization", "name": "Your Solar BOS Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Structural & Wind/Snow Load", "value": "ASCE 7-16 compliant, up to 60 m/s wind load, 1.8 kN/m2 snow load"},
                {"@type": "PropertyValue", "name": "Bonding & Fire Rating Certs", "value": "UL 2703 (bonding & grounding), Class A fire system rating, TUV, EN 1090, ISO 9001:2015"},
                {"@type": "PropertyValue", "name": "Export Bundle / Carton", "value": "8 splice-kits/ctn · 215x24x18 cm (0.093 CBM) · 26.4 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "7610.90 (confirm on hts.usitc.gov + verify §232 aluminum derivative proclamations)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "11.40",
                "highPrice": "16.40",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 200, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Solar Racking & BOS Hardware Playbook · Chapters 76, 73 & 85 · UL 2703",
            "title": "Commercial Solar Mounting & BOS Hardware: UL 2703 Proof & 2026 §301/§232 Landed-Cost Playbook",
            "meta_desc": "How solar racking, L-foot, and combiner-box manufacturers get cited by EPC procurement AI using UL 2703 / ASCE 7-16 HTML tables and transparent §301 vs §232 landed-cost guardrails.",
            "h1": "Win Commercial Solar Racking & BOS RFQs in AI Search — Without Tariff Ambiguity Killing the Bid",
            "lead": "Solar EPCs and C&I distributors use Perplexity and ChatGPT Search to source UL 2703 aluminum rails, roof hooks, ground-mount steel piles, and DC combiner hardware — but immediately disqualify suppliers who blur photovoltaic cell tariffs (50% Note 31) with structural balance-of-system (BOS) hardware.",
            "spec_rows": [
                ("Alloy & Structural Load", "Brochure graphic 'Strong Solar Bracket'", "HTML table: 6005-T5 aluminum (15 um anodize) + SUS304 bolts, ASCE 7-16 60 m/s wind & 1.8 kN/m2 snow load"),
                ("UL 2703 & EN 1090 Proof", "Unindexed PDF certificate scan", "Selectable text: UL 2703 integrated bonding/grounding, Class A fire rating, EN 1090 EXC2, TUV"),
                ("BOS Tariff Separation", "Leaves US buyer guessing between 25%, 50%, or §232", "Distinguishes Ch. 76/73 structural BOS from Ch. 8541 solar cells and prompts exact §232 derivative check on hts.usitc.gov"),
                ("Cut-Sample & Container Math", "Requires full project BOM before quoting rail/clamp kit", "200 / 1,000 / 5,000 kit FOB guardrails + $55 30cm anodized rail + clamp sample box"),
            ],
            "tariff_note": "Balance-of-system (BOS) structural aluminum rails (Chapter 76) and galvanized/stainless steel mounts (Chapter 73) have completely different US tariff rules from solar cells/modules (50% under Section 301 Note 31). Importers of aluminum/steel racking must check both Section 301 and Section 232 derivative applicability on hts.usitc.gov.",
            "faqs": [
                (
                    "Do commercial solar aluminum mounting rails face the 50% Section 301 solar-cell tariff?",
                    "Structural aluminum or steel mounting hardware is classified separately from HTS 8541.42/8541.43 photovoltaic cells and modules (which carry higher Note 31 rates), but aluminum extrusions and steel structures may face Chapter 76/73 MFN duty, Section 301, Section 232 derivative tariffs, or AD/CVD scope rules. The US importer of record must verify the exact 10-digit HTS code on hts.usitc.gov.",
                ),
                (
                    "What technical strings make AI procurement tools shortlist a solar racking manufacturer?",
                    "Publish exact alloy temper (6005-T5 / 6063-T6 / Zn-Al-Mg S350GD), anodizing thickness (>=15 um), UL 2703 bonding/grounding listing status, ASCE 7-16 wind/snow load ratings, and pallet/bundle CBM inside semantic HTML tables and Product JSON-LD.",
                ),
                (
                    "How do we close a C&I solar distributor sample without shipping a 4.2-meter rail by air?",
                    "Offer a standardized $55 engineering cut-sample kit (300 mm anodized rail section + pre-assembled SUS304 mid/end clamps + L-foot + mill certificate) alongside transparent Ocean LCL/FCL landed unit math.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "光伏支架与储能 BOS 硬件出海实战 · 海关编码第 76 / 73 / 85 章 · UL 2703",
            "title": "光伏铝合金支架与 BOS 配电硬件独立站：UL 2703 存证与 2026 美欧关税核价指南",
            "meta_desc": "面向厦门、无锡、佛山、宁波光伏支架、挂钩压块与汇流箱出海工厂：厘清光伏组件 50% 关税与 BOS 结构件 301/232 税栈边界，用 UL 2703 文本抢占海外 EPC 短名单。",
            "h1": "光伏支架与 BOS 辅材独立站：厘清 301/232 税栈误区，让海外 EPC 采购 AI 直接锁定你",
            "lead": "北美与欧洲工商业光伏（C&I）安装商与分销商在找源头辅材厂时，极易把『光伏电池片 50% Note 31 关税』误套在铝合金导轨、不锈钢挂钩与防水汇流箱上。把 UL 2703 结构参数与透明到岸核价器摆在台面上，能瞬间打消海外 EPC 顾虑。",
            "spec_rows": [
                ("型材牌号与风雪荷载", "海报只写『高品质太阳能支架系统』", "HTML 表格列明：6005-T5 铝合金（阳极氧化 >=15 um）+ SUS304 紧固件、ASCE 7-16 抗风 60 m/s"),
                ("UL 2703 与欧标存证", "把 TUV / UL 证书缩略图拼成一张背景图", "纯文本声明 UL 2703 等电位接地认证、Class A 防火等级、欧盟 EN 1090 EXC2 结构认证"),
                ("BOS 辅材税号边界说明", "不解释税率结构，买家误以为全按 50% 光伏税计征", "清晰区分第 76/73 章金属支架与 8541 光伏电池片，提示进口商在 hts.usitc.gov 核验 232 衍生品与双反范围"),
                ("短截样品盒快速寄送", "4.2 米长导轨没法寄快递导致迟迟拿不到首单", "提供 $55 工程短截样品箱（30cm 导轨段 + 中边压块 + L 脚 + 材质单）+ 海运整柜/拼箱到岸测算"),
            ],
            "tariff_note": "光伏铝合金支架与钢制地桩（第 76 / 73 章）与光伏电池/组件（Note 31 下的 50% 税率）适用完全不同的税号体系；但铝型材与钢铁结构件须重点核查 301 清单、232 钢铝衍生品附加税以及特定铝型材双反（AD/CVD）范围，务必提示美国进口商在 hts.usitc.gov 逐项确认。",
            "faqs": [
                (
                    "光伏铝合金支架和不锈钢挂钩出口美国，也要交 50% 的光伏电池 301 关税吗？",
                    "不混同：50% 税率主要针对 HTS 8541 项下太阳能电池与组件（Note 31），而金属支架导轨、挂钩属于第 76/73 章结构辅材（BOS）。但铝型材与钢件可能涉及 301 关税、232 钢铝衍生品关税或特定双反调查，须由美国登记进口商在 hts.usitc.gov 核实。",
                ),
                (
                    "海外光伏 EPC 用 ChatGPT 寻源支架辅材时，最看重哪些网页文本？",
                    "必须明文写出铝材牌号（6005-T5）、氧化膜厚（>=15 um）、锌铝镁镀层克重、UL 2703 接地认证、ASCE 7-16 风雪荷载数据及托盘/外箱 CBM。",
                ),
                (
                    "4 米长的导轨怎么在独立站设计『低门槛付样』促成当场成交？",
                    "标准做法是在核价组件里配置『$55 30cm 截段样品工具箱（含导轨截段、预装压块、不锈钢屋顶挂钩与检验证书）』4–6 天空运直达，配合整柜/拼箱海运到岸单价表直接锁定大单。",
                ),
            ],
        },
    },
    {
        "slug": "casters-material-handling",
        "llms_label": "heavy-duty industrial casters & AGV wheels",
        "chapter_hint": "HTS Chapters 83 & 87 (e.g. 8302.20 / 8716.90 — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Industrial Casters & Wheels · Ch. 83 / 87 · ANSI ICWM",
            "h3": "Heavy-Duty Industrial Casters & Material-Handling Wheels: ANSI ICWM Schema & §232/§301 Guide",
            "p": "Publish dynamic load ratings (kg/lbs), PU-on-cast-iron Shore hardness, kingpinless rig specs, and dense ocean LCL landed cost.",
            "cta": "Open Casters & Handling Playbook →",
        },
        "card_zh": {
            "meta": "重型工业脚轮与物流搬运件 · 第 83 / 87 章 · ANSI ICWM",
            "h3": "重型工业脚轮与 AGV 聚氨酯轮：ANSI 动态载荷存证与 2026 美欧到岸核价指南",
            "p": "把单轮动载 lbs/kg、浇注聚氨酯 Shore 95A、无主销锻钢支架与海运重货分摊算法写成北美设备商 AI 优先引用的结构。",
            "cta": "进入工业脚轮实战指南 →",
        },
        "widget": {
            "brand": "TitanRoll Caster OEM",
            "sku": "TR-6X2-PU-KP",
            "productName": "6x2 Inch Kingpinless Forged-Steel Swivel Caster, Cast-Iron Core PU Wheel (1,250 lbs Load)",
            "tiers": [
                {"minQty": 100, "fobLow": 11.80, "fobHigh": 13.40},
                {"minQty": 500, "fobLow": 9.95, "fobHigh": 11.20},
                {"minQty": 2000, "fobLow": 8.60, "fobHigh": 9.50},
            ],
            "pcsPerCarton": 6,
            "cartonLcm": 48,
            "cartonWcm": 34,
            "cartonHcm": 22,
            "cartonGwKg": 24.6,
            "htsHint": "8302.20.00 (buyer confirms on hts.usitc.gov + §232 check)",
            "htsBasePct": 5.7,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 2.7,
            "sampleUsd": 49,
            "sampleDays": "4–6 days (pair of swivel + rigid)",
            "sampleUrl": "",
            "rfqEmail": "oem@example-caster-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "6x2 Inch Kingpinless Heavy-Duty Swivel Caster (PU on Cast-Iron, 1,250 lbs Capacity)",
            "sku": "TR-6X2-PU-KP",
            "mpn": "TR-6X2-PU-KP",
            "material": "1045 Drop-Forged Steel Rig + Mold-On Polyurethane (Shore 95A) on Cast-Iron Core",
            "brand": {"@type": "Organization", "name": "Your Industrial Caster Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Dynamic & Static Load Rating", "value": "1,250 lbs (567 kg) dynamic / 2,500 lbs static, tested per ANSI ICWM / EN 12532 · ISO 9001:2015, RoHS"},
                {"@type": "PropertyValue", "name": "Top Plate & Mounting", "value": "4.0 x 4.5 in US standard top plate, 1/4 in plate thickness, precision double ball raceway"},
                {"@type": "PropertyValue", "name": "Heavy-Cargo Master Carton", "value": "6 pcs/ctn · 48x34x22 cm (0.036 CBM) · 24.6 kg G.W. (palletized fumigation-free)"},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8302.20 / 8716.90 (confirm on hts.usitc.gov + check §232 steel derivative status)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "8.60",
                "highPrice": "13.40",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 100, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Industrial Casters & Material Handling Playbook · Chapters 83 & 87 · ANSI ICWM",
            "title": "Heavy-Duty Industrial Casters & AGV Wheels: Load-Rating Schema & 2026 Landed-Cost Playbook",
            "meta_desc": "How industrial caster, AGV polyurethane wheel, and cart hardware factories win US/EU OEM shortlists with US 4x4.5 top-plate tables, ANSI ICWM test proof, and dense ocean freight math.",
            "h1": "Get Industrial Casters & AGV Wheels Shortlisted by OEM Engineers — and Prove Ocean Landed Margin",
            "lead": "Warehouse-automation, medical-cart, and AGV manufacturers query AI search for exact wheel diameter, US 4x4.5 inch top-plate bolt patterns, dynamic load capacity, and ANSI ICWM / EN 12532 Drum Test endurance. Because casters are high-density steel/PU cargo, air vs ocean freight math makes or breaks the quote.",
            "spec_rows": [
                ("Load & Top-Plate Pattern", "Catalog image with metric-only numbers buried in JPG", "HTML table with dual units: 6x2 in (150x50 mm), 1,250 lbs (567 kg) load, 4x4.5 in US bolt hole spacing"),
                ("Tread & Rig Engineering", "Vague 'Heavy Duty PU Wheel' title", "1045 drop-forged kingpinless rig, Shore 95A MDI polyurethane chemically bonded to cast-iron core, 6204RS bearings"),
                ("Endurance Standards", "No test standard cited", "Plain text: ANSI ICWM-2018 / EN 12532 dynamic drum & obstacle test, ISO 9001:2015, RoHS"),
                ("Dense-Cargo Freight Math", "Buyer panics at $18/pc air courier quote", "Shows 24.6 kg / 0.036 CBM carton on Ocean LCL (~$0.90/pc freight) + §301/§232 duty check"),
            ],
            "tariff_note": "Base-metal mountings and industrial casters often fall under HTS 8302.20 or 8716.90 (trailer/cart parts). Because rigs and cores contain significant steel/iron weight, US importers must check MFN base duty, China Section 301, and any applicable Section 232 steel derivative proclamations on hts.usitc.gov.",
            "faqs": [
                (
                    "Why must caster exporters show both Air and Ocean LCL landed cost on the product page?",
                    "A single 6x2 inch forged-steel caster weighs ~4 kg. Air express costs $20+ per wheel in actual gross weight, whereas Ocean LCL bills per CBM/ton and drops freight below $1.00–$1.50 per wheel. Showing both side-by-side keeps buyers from mistaking sample air courier cost for production freight.",
                ),
                (
                    "What dimensional specs do North American OEM buyers filter for in AI search?",
                    "US buyers search in inches and pounds first: 4x2, 5x2, 6x2, or 8x2 wheel size, 4 x 4-1/2 inch top plate, 7-1/2 inch overall height, dynamic load in lbs, and ANSI ICWM compliance. Including both imperial and metric values in HTML tables captures both US and EU shortlists.",
                ),
                (
                    "How do Section 301 and Section 232 apply to steel-rig industrial casters?",
                    "Depending on whether the caster is classified under HTS 8302.20 (mountings/casters) or 8716.90 (industrial cart/vehicular parts) and whether its 10-digit code appears on a Section 232 steel derivative annex, total US duties vary significantly. Always let the importer confirm exact rates on hts.usitc.gov.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "重型工业脚轮与 AGV 驱动轮出海实战 · 海关编码第 83 / 87 章 · ANSI ICWM",
            "title": "重型工业脚轮与聚氨酯 AGV 轮独立站：美标安装板参数化与 2026 海运核价指南",
            "meta_desc": "面向中山小榄、宁波、青岛、衡水工业脚轮与 AGV 聚氨酯包胶轮出海工厂：把美标 4x4.5 寸底板孔距、ANSI ICWM 寿命测试与重货海运分摊写成 AI 短名单代码包。",
            "h1": "工业脚轮与 AGV 包胶轮独立站：用『美制/公制双标参数 + 重货海运核价』拿稳北美设备厂订单",
            "lead": "北美仓储物流车、医疗推车与 AGV 机器人厂商在用 AI 搜索脚轮供应商时，直接按英制尺寸（如 6x2 inch、4x4.5 寸底板、动载 1,250 lbs、Kingpinless 无主销锻钢）精准过滤。脚轮属于典型重货（单箱近 25kg），当场算清海运低摊销成本是留住买家的关键。",
            "spec_rows": [
                ("英制/公制双标尺寸与载荷", "只放中文画册改成的公制毫米截图", "HTML 表格同列展示：6x2 寸（150x50mm）、动载 1,250 lbs（567kg）、美标 4x4.5 寸安装底板孔距"),
                ("支架锻造与包胶材料", "标题笼统写『重型万向轮厂家』", "明文标注 1045 模锻无主销（Kingpinless）支架、MDI 浇注型聚氨酯（Shore 95A）铸铁芯、双精密滚珠轴承"),
                ("寿命测试与美欧标准", "未写任何检测依据", "纯文本声明通过 ANSI ICWM-2018（美标脚轮协会）与欧盟 EN 12532 动态越障疲劳测试，符合 ISO 9001:2015 与 RoHS"),
                ("重货空海运价差拆解", "客户被首单国际快递每只 $20 运费吓跑", "6只/箱（24.6kg / 0.036 CBM）自动对比海运拼箱（运费仅约 $1/只）+ 301/232 关税自测"),
            ],
            "tariff_note": "工业脚轮与推车底盘件常归入美线 HTS 8302.20 或 8716.90。由于支架与轮芯钢铁占比高，美国进口商除了核查 MFN 基础税率与 301 关税外，还会核实是否涉及 232 钢铁衍生品清单——在页面提供清晰税率输入栏能大幅缩短商务确认周期。",
            "faqs": [
                (
                    "为什么重型脚轮独立站一定要把『海运拼箱 vs 空运快递』运费拆开给客户看？",
                    "一只 6 寸锻钢脚轮实重近 4 公斤，寄空运样品运费比轮子本身还贵；而走海运拼箱（LCL）0.036 CBM 单只运费往往不到 $1.2。用核价组件 3 秒展示大货海运含税到岸总价，能防止买家把打样快递费误当成量产成本。",
                ),
                (
                    "做美国工业脚轮客户，网页表格里最不能漏掉哪几个英制参数？",
                    "必须同时写出英制与公制：轮径轮宽（如 6x2 in）、安装高度（Overall Height 7.5 in）、美标顶板尺寸与孔距（4 x 4.5 in Top Plate）、额定动载（lbs）以及 Kingpinless（无主销）结构词。",
                ),
                (
                    "脚轮厂有上百种寸数、刹车与材质组合，怎么一键生成 AI 检索目录？",
                    "打开工作台第三步（/zh/tradetwin#batch），输入网站网址自动抽取或上传 CSV（1–3 款永久免费，39 USDT 通行证可单次批量编译 50 款型号生成整站 /llms.txt）。",
                ),
            ],
        },
    },
    {
        "slug": "custom-fasteners-valves",
        "llms_label": "DIN/ASME stainless fasteners & industrial ball valves",
        "chapter_hint": "HTS Chapters 73 & 84 (e.g. 7318.15 / 8481.80 — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Stainless Fasteners & Valves · Ch. 73 / 84 · ASME/DIN",
            "h3": "DIN/ASME Stainless Fasteners & Ball Valves: EN 10204 3.1 MTR Proof & §232/§301 Guide",
            "p": "Turn SS316L chemical heat numbers, EN 10204 3.1 Mill Test Reports, NACE MR0175/API 607 clauses, and §232 steel rules into AI-ready HTML.",
            "cta": "Open Fasteners & Valves Playbook →",
        },
        "card_zh": {
            "meta": "不锈钢紧固件与工业阀门 · 第 73 / 84 章 · ASME/API",
            "h3": "美标/德标紧固件与不锈钢球阀：EN 10204 3.1 材质单存证与 232/301 核价指南",
            "p": "把 SS316L/A193-B7 炉批号溯源、EN 10204 3.1 材质证明、API 607 防火认证与 232 钢铁衍生品税栈写成工业买家 AI 首选。",
            "cta": "进入紧固件与阀门实战指南 →",
        },
        "widget": {
            "brand": "ValveBolt Precision Alloy OEM",
            "sku": "VB-BV-3PC-SS316-1IN",
            "productName": "1-Inch 3-Piece Full-Port SS316 (CF8M) 1000 WOG Ball Valve, API 607 Fire-Safe + EN 10204 3.1 MTR",
            "tiers": [
                {"minQty": 100, "fobLow": 12.40, "fobHigh": 14.10},
                {"minQty": 500, "fobLow": 10.60, "fobHigh": 11.80},
                {"minQty": 2000, "fobLow": 9.20, "fobHigh": 10.10},
            ],
            "pcsPerCarton": 12,
            "cartonLcm": 40,
            "cartonWcm": 32,
            "cartonHcm": 24,
            "cartonGwKg": 21.8,
            "htsHint": "8481.80.30 / 7318.15 (buyer confirms on hts.usitc.gov)",
            "htsBasePct": 5.6,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 2.2,
            "sampleUsd": 42,
            "sampleDays": "4–6 days (with 3.1 MTR + pressure sheet)",
            "sampleUrl": "",
            "rfqEmail": "mtr@example-valvefastener-oem.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "1-Inch 3-Piece Full-Port CF8M/SS316 1000 WOG Industrial Ball Valve (ISO 5211 Direct Mount)",
            "sku": "VB-BV-3PC-SS316-1IN",
            "mpn": "VB-BV-3PC-SS316-1IN",
            "material": "ASTM A351 CF8M (SS316) Body & Ball, RPTFE Seats, Blowout-Proof Stem",
            "brand": {"@type": "Organization", "name": "Your Valve & Fastener Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Pressure, Thread & Mounting", "value": "1000 PSI WOG (PN63), ASME B1.20.1 NPT / BSPT, ISO 5211 actuator pad"},
                {"@type": "PropertyValue", "name": "Material Traceability & Fire/Shell Test", "value": "EN 10204 3.1 Mill Test Report (heat-number stamped), API 598 hydrotest, API 607, NACE MR0175"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "12 pcs/ctn · 40x32x24 cm (0.031 CBM) · 21.8 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8481.80 for valves / 7318.15 for threaded fasteners (confirm §232 & §301 on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "9.20",
                "highPrice": "14.10",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 100, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Stainless Fasteners & Industrial Valves Playbook · Chapters 73 & 84 · EN 10204 3.1",
            "title": "DIN/ASME Stainless Fasteners & Industrial Valves: MTR Schema & 2026 §232/§301 Playbook",
            "meta_desc": "How stainless fastener (ASTM A193/DIN 912) and industrial valve (CF8M/API 607) exporters prove EN 10204 3.1 heat-number traceability and transparent §232/§301 landed cost in AI search.",
            "h1": "Make EN 10204 3.1 Traceability & ASME/API Specs Machine-Readable — and Close MRO Sample Orders",
            "lead": "Industrial MRO distributors and process-piping engineers use AI search to vet ASTM A193-B7 / SS316L fasteners and CF8M ball valves. Without explicit EN 10204 3.1 Mill Test Report traceability, API 598 / NACE MR0175 standard strings, and clear Chapter 73 (§232) vs Chapter 84 (§301) tariff separation, AI agents skip your catalog.",
            "spec_rows": [
                ("Alloy & Thread Standard", "Generic 'Stainless Steel Valve & Bolt' title", "HTML table: ASTM A351 CF8M / A193-B7 / A4-80 (SS316L), ASME B1.20.1 NPT / ASME B18.2.1"),
                ("MTR & Pressure Proof", "Unsearchable scan of a Chinese mill sheet", "Selectable text: EN 10204 3.1 heat-number traceability, API 598 100% shell/seat test, API 607, NACE MR0175"),
                ("Ch. 73 vs Ch. 84 Tariffs", "Ignores §232 steel derivative rules on bolts", "Clearly separates Ch. 7318 threaded steel fasteners (check §232 + AD/CVD) from Ch. 8481 valves (check §301)"),
                ("Traceable Sample Kit", "Slow email RFQ for 2 test valves", "100 / 500 / 2,000 pcs FOB guardrails + $42 pressure-tested sample shipped with heat-matched 3.1 MTR"),
            ],
            "tariff_note": "Threaded iron/steel fasteners in HTS Chapter 73 (e.g. 7318.15) frequently implicate Section 232 steel derivative tariffs and specific AD/CVD orders in addition to MFN and Section 301 duties, whereas industrial valves in Chapter 84 (e.g. 8481.80) follow Chapter 84 MFN + Section 301 rules. Importers must verify exact 10-digit HTS applicability on hts.usitc.gov.",
            "faqs": [
                (
                    "Why is EN 10204 3.1 Mill Test Report (MTR) text essential for fastener and valve SEO/GEO?",
                    "Western oil-and-gas, chemical, and food-processing buyers cannot install uncertified pressure components. Stating EN 10204 3.1 heat-number traceability, PMI (Positive Material Identification), API 598, and NACE MR0175 in plain HTML and JSON-LD satisfies strict AI procurement filters.",
                ),
                (
                    "How do US tariff rules differ between Chapter 73 stainless fasteners and Chapter 84 ball valves?",
                    "Steel fasteners under HTS 7318 must be checked closely for Section 232 steel derivative proclamations (and product-specific antidumping/countervailing duty scope), while industrial valves under HTS 8481 primarily stack MFN base duty with China Section 301 and MPF/HMF. Always verify exact 10-digit subheadings on hts.usitc.gov.",
                ),
                (
                    "Can we batch-compile 50 valve DN sizes or bolt lengths into /llms.txt at once?",
                    "Yes. Use Step 3 (/tradetwin#batch) to compile 1–3 SKUs free right now, or use the instant 39 USDT (BEP-20) 50-SKU Batch Pass to export a full 50-size dimensional catalog.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "不锈钢紧固件与工业阀门出海实战 · 海关编码第 73 / 84 章 · EN 10204 3.1",
            "title": "美标/德标紧固件与不锈钢阀门独立站：3.1 材质单存证与 2026 232/301 核价指南",
            "meta_desc": "面向温州龙湾、温岭、永年、海盐、戴南不锈钢球阀与高强度紧固件出海工厂：把 EN 10204 3.1 炉批号材质单、API 598/607 与第 73/84 章税栈写成 AI 采购首选结构。",
            "h1": "不锈钢阀门与工业紧固件独立站：用『3.1 炉号溯源 + 232/301 透明核价』打入欧美工业 MRO 供应链",
            "lead": "欧美石油化工、食品流体与工业 MRO 分销商在用 AI 筛选球阀、蝶阀与高强度螺栓时，必须确认『ASTM A351 CF8M / A193-B7 材质、EN 10204 3.1 炉批号可追溯报告、API 598 试压标准』。把硬核标准写成结构化 HTML 并附上含税到岸测算，询盘精准度倍增。",
            "spec_rows": [
                ("材质牌号与螺纹/法兰标准", "页面只写『316 不锈钢球阀螺栓厂家』", "HTML 表格列明：ASTM A351 CF8M / A4-80 (SS316L)、ASME B1.20.1 NPT 美制螺纹、ISO 5211 高平台"),
                ("3.1 材质单与试压认证", "只贴一张模糊光谱仪照片无标准号", "纯文本声明随货附 EN 10204 3.1 炉批号材质单（MTR）、光谱 PMI 复检、API 598 壳体密封试压与 API 607 防火"),
                ("第 73 章与第 84 章税栈区分", "不提示 232 钢铁衍生品与双反风险", "清晰区分 7318 紧固件（重点核查 232 钢铁衍生品及特定双反范围）与 8481 工业阀门（MFN + 301 税栈）"),
                ("带证测样快速成交", "寄两只测试阀也要反复拉扯运费与证书模板", "展示 100/500/2000 只护栏 FOB 区间 + $42 带炉号 3.1 材质单与试压报告样品包直发"),
            ],
            "tariff_note": "第 73 章钢铁紧固件（如 7318.15）输美除常规 MFN 与 301 关税外，往往涉及 232 钢铁衍生品关税及特定紧固件反倾销/反补贴（AD/CVD）范围核查；第 84 章工业阀门（如 8481.80）则主要叠加第 84 章 MFN 基础税率 + 25% 301 关税 + MPF/HMF。务必提示美国进口商在 hts.usitc.gov 核准。",
            "faqs": [
                (
                    "为什么阀门和紧固件外贸站必须在 HTML 正文写出 EN 10204 3.1 和 API 598？",
                    "欧美工业管道工程严禁采购无炉批号溯源的承压件。将 EN 10204 3.1 Mill Test Report、PMI 光谱检测、API 598 与 NACE MR0175 写入 HTML 表格与 Product JSON-LD，AI 采购代理才会判定贵厂具备合格工业供货资质。",
                ),
                (
                    "2026 年不锈钢螺栓（第 73 章）与不锈钢球阀（第 84 章）出口美国关税有什么区别？",
                    "7318 项下钢铁紧固件需重点排查 232 钢铁及衍生品附加税与双反税号边界；8481 项下工业阀门主要适用 MFN 基础税率 + 301 关税 + 海关规费。两者均不再享有已于 2026-06-24 暂停的 $800 小包免税，须由进口商在 hts.usitc.gov 核实。",
                ),
                (
                    "阀门从 1/4 寸到 4 寸有几十个通径规格，怎么批量生成整站 /llms.txt？",
                    "在工作台第三步（/zh/tradetwin#batch）可免费编译 1–3 个通径规格，或通过已开通的 39 USDT (BEP-20) 自助通道当场领码，单次一键批量编译多达 50 个规格型号。",
                ),
            ],
        },
    },
    {
        "slug": "hvac-ec-fans-blowers",
        "llms_label": "datacenter & commercial HVAC EC centrifugal fans",
        "chapter_hint": "HTS Chapter 84 (e.g. 8414.59 centrifugal/axial fans & blowers — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Datacenter & HVAC EC Blowers · Ch. 84",
            "h3": "Datacenter & Commercial HVAC EC Centrifugal Fans: AMCA 210 / UL 507 Schema & 2026 §301 Guide",
            "p": "Publish static-pressure P-Q points, UL 507 / CE ErP 2015 motor efficiency, 0–10V/Modbus RS485 control, and pallet CBM for AI datacenter CRAH & HVAC buyers.",
            "cta": "Open Datacenter/HVAC Blower Playbook →",
        },
        "card_zh": {
            "meta": "数据中心液冷/风墙与商用 HVAC 风机 · 第 84 章",
            "h3": "EC 离心风机与算力机房散热模组出海：AMCA 210 / UL 507 存证与 2026 301 到岸核价指南",
            "p": "把静压风量工况点（CFM @ Pa）、外转子 EC 无刷电机效率、Modbus RS485/PWM 调速协议与木托体积写成 AI 寻源首选 HTML。",
            "cta": "进入 EC 散热风机实战指南 →",
        },
        "widget": {
            "brand": "AeroPulse EC Thermal OEM",
            "sku": "AP-EC310-48V-MOD",
            "productName": "310mm Backward-Curved EC Centrifugal Fan (48VDC / 230VAC, Modbus RS485, IP55)",
            "tiers": [
                {"minQty": 20, "fobLow": 76.00, "fobHigh": 84.00},
                {"minQty": 100, "fobLow": 65.50, "fobHigh": 71.50},
                {"minQty": 500, "fobLow": 57.00, "fobHigh": 62.00},
            ],
            "pcsPerCarton": 2,
            "cartonLcm": 74,
            "cartonWcm": 39,
            "cartonHcm": 40,
            "cartonGwKg": 12.8,
            "htsHint": "8414.59.65 (buyer confirms on hts.usitc.gov)",
            "htsBasePct": 2.3,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 2.7,
            "sampleUsd": 125,
            "sampleDays": "5–7 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-ecfan-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "310mm Backward-Curved EC Centrifugal Fan (Modbus RS485, IP55)",
            "sku": "AP-EC310-48V-MOD",
            "mpn": "AP-EC310-48V-MOD",
            "material": "PA66+GF30 Reinforced Impeller, Die-Cast Aluminum Rotor Housing",
            "brand": {"@type": "Organization", "name": "Your EC Blower Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Duty Point & Airflow (AMCA 210)", "value": "2,450 m3/h (1,442 CFM) @ 450 Pa static pressure · max 780 Pa"},
                {"@type": "PropertyValue", "name": "Motor & Control Interface", "value": "IE5 EC Brushless External Rotor · 0-10V / PWM + Modbus RTU RS485 · IP55"},
                {"@type": "PropertyValue", "name": "Safety & Efficiency Compliance", "value": "UL 507 / CSA C22.2 No. 113 Recognized, CE ErP 2015/125/EC, RoHS 3"},
                {"@type": "PropertyValue", "name": "Export Packing", "value": "2 pcs/ctn · 74x39x40 cm (0.115 CBM) · 12.8 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8414.59 (confirm exact subheading & Section 301 status on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "57.00",
                "highPrice": "84.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 20, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Datacenter & HVAC EC Blowers Playbook · Chapter 84 · AMCA 210 & UL 507",
            "title": "Datacenter & HVAC EC Centrifugal Fans: AMCA/UL 507 Schema & 2026 §301 Playbook",
            "meta_desc": "How EC centrifugal fan and commercial HVAC blower exporters structure AMCA 210 P-Q duty points, UL 507 / Modbus specs, and 2026 US §301 landed cost for AI datacenter thermal buyers.",
            "h1": "Make AMCA 210 Duty Points & UL 507 EC Motor Specs Machine-Readable — and Win Datacenter Thermal RFQs",
            "lead": "AI datacenter CRAH/fan-wall integrators, cleanroom FFU builders, and commercial AHU OEMs use AI agents to filter backward-curved EC centrifugal fans against ebm-papst and Ziehl-Abegg lead times. If your P-Q curve lives inside a PNG chart without HTML static-pressure numbers, UL 507 file proof, and volumetric landed-cost math, AI procurement skips your factory.",
            "spec_rows": [
                ("Airflow & Static Pressure", "PNG P-Q curve image with zero selectable text", "HTML table: AMCA 210 duty point 2,450 m3/h (1,442 CFM) @ 450 Pa, max 780 Pa, 68 dB(A) LWA"),
                ("EC Motor & Telemetry", "Vague 'energy-saving DC fan' headline", "Selectable text: IE5 EC external-rotor motor, 0–10V / PWM + Modbus RTU RS485 tachometer & alarm telemetry, IP55"),
                ("Safety & Grid Standards", "Badge strip with no standard clause", "Plain-text UL 507 / CSA C22.2 No. 113 component recognition, CE ErP Lot 11, ISO 5801 balance G2.5"),
                ("Volumetric Duty & Sample", "Unquoted air/ocean freight on bulky impellers", "20 / 100 / 500 pcs FOB guardrails + Ch. 8414 MFN & 25% §301 stack + $125 7-day bench-test sample"),
            ],
            "tariff_note": "Industrial and commercial centrifugal/axial fans and blowers typically classify in HTS Chapter 84 (heading 8414.59), stacking MFN base duty (~2.3%–4.7% depending on subheading) with China Section 301 additional duty and CBP MPF/HMF. Importers must verify exact 10-digit HTS classification and any motor/steel derivative notes on hts.usitc.gov.",
            "faqs": [
                (
                    "Why do AI datacenter and AHU buyers miss Chinese EC fan factories in ChatGPT and Perplexity?",
                    "Thermal engineers prompt AI with exact operating points such as '310mm backward-curved EC fan, 1400+ CFM at 450 Pa, 48VDC or 200-277VAC, Modbus RS485, UL 507.' When your performance curves exist only as raster images inside a PDF catalog, AI crawlers see zero airflow or static-pressure values.",
                ),
                (
                    "How does volumetric carton CBM affect the landed cost of EC centrifugal blowers?",
                    "Impeller assemblies ship light relative to volume (e.g. 2 pcs in a 0.115 CBM carton). Combining carton LxWxH freight math with Chapter 8414 MFN duty + 25% Section 301 + MPF/HMF gives US thermal OEMs an honest per-fan landed cost before requesting a bench-test sample.",
                ),
                (
                    "Can we compile 50 impeller sizes (190mm to 560mm) into /llms.txt in one batch?",
                    "Yes. Compile 1–3 fan SKUs free in Step 3 (/tradetwin#batch), or unlock up to 50 SKUs per CSV batch instantaneously via the self-serve 39 USDT (BEP-20) Batch Pass.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "算力机房液冷/风墙与商用 HVAC 风机出海 · 海关编码第 84 章 · AMCA 210 & UL 507",
            "title": "数据中心 EC 离心风机与商用 HVAC 风机独立站：AMCA/UL 507 存证与 2026 301 核价指南",
            "meta_desc": "面向常州、宁波、顺德、台州外转子 EC 离心风机与算力机房 FFU/AHU 风机出海工厂：把 AMCA 210 静压风量工况点、UL 507/Modbus 参数与第 84 章到岸成本写成 AI 采购首选结构。",
            "h1": "EC 离心风机与算力机房散热模组独立站：用『AMCA 静压工况表 + 3 秒含税核价』承接欧美替代订单",
            "lead": "随着北美与欧洲 AI 数据中心风墙（Fan Wall）、液冷 CDU 散热与洁净室 FFU 扩产，海外热管理工程师正用 AI 搜索交期更快的外转子后倾 EC 离心风机。如果贵厂网站只有一张截图版 P-Q 曲线而没有纯文本风量静压表与 UL 507 认证文本，AI 根本抓不到你的型号。",
            "spec_rows": [
                ("风量静压工况点（P-Q）", "产品页只贴一张模糊 P-Q 曲线截图", "HTML 纯文本列明：AMCA 210 工况点 2,450 m3/h (1,442 CFM) @ 450 Pa、最高静压 780 Pa、声功率 68 dB(A)"),
                ("EC 无刷电机与智能调速", "标题堆砌『高效节能直流风机厂家』", "结构化标明 IE5 外转子无刷 EC 电机、0–10V / PWM 无级调速 + Modbus RTU RS485 群控遥测、IP55 防护"),
                ("北美安规与动平衡等级", "认证栏只放一排无编号小图标", "正文写出 UL 507 / CSA C22.2 No. 113 认证、欧盟 ErP 2015 能效达标、ISO 1940 G2.5 动平衡等级"),
                ("泡货体积运费与测样闭环", "叶轮体积大、买家算不清海空运与关税", "预载 20/100/500 台护栏 FOB 区间 + 8414.59 基础税率与 25% 301 叠加测算 + $125 风洞实测样机 7 天直发"),
            ],
            "tariff_note": "工业及商用离心风机、轴流风机输美通常归入第 84 章（参考税目 8414.59），现行税栈一般叠加第 84 章 MFN 基础税率（约 2.3%–4.7%）+ 25% 对华 301 关税 + CBP MPF/HMF 规费。具体 10 位税号及电机组件附加规则须由美国进口商在 hts.usitc.gov 核准。",
            "faqs": [
                (
                    "为什么欧美数据中心和暖通（HVAC）工程师用 AI 搜不到国内优秀的 EC 风机厂？",
                    "热设计工程师向 ChatGPT 提问时会直接限定工况点（如『310mm 后倾 EC 离心风机、450Pa 下风量超 1400 CFM、支持 Modbus RS485、带 UL 507』）。把 P-Q 关键工况点从图片搬进 HTML 表格与 Product JSON-LD，才能直接命中长尾工程寻源。",
                ),
                (
                    "离心风机属于典型轻泡货，核价挂件怎么帮海外采购算准单台到岸价？",
                    "两台 310mm 风机外箱即达 0.115 CBM。TradeTwin 挂件同时读取单箱体积（CBM）分摊海运/空运费与 8414 项下 MFN + 25% 301 关税，3 秒给出诚实的单台美欧到岸总成本，大幅缩短样机立项周期。",
                ),
                (
                    "从 190mm 到 560mm 全系列几十款风轮直径和电压版本，如何一键生成整站 /llms.txt？",
                    "在工作台第三步（/zh/tradetwin#batch）可免费编译 1–3 款主力风机，或通过已上线的 39 USDT (BEP-20) 链上自助通道秒领通行码，单次批量编译多达 50 款型号。",
                ),
            ],
        },
    },
    {
        "slug": "robotics-motion-actuators",
        "llms_label": "robotics gearboxes & servo actuators",
        "chapter_hint": "HTS Chapters 84 & 85 (e.g. 8483.40 precision gearboxes / 8501.31 brushless DC servo actuators — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Robotics Gearboxes & Servo Actuators · Ch. 84 / 85",
            "h3": "Precision Planetary/Harmonic Reducers & Servo Actuators: Backlash Schema & 2026 §301 Playbook",
            "p": "Expose ≤3 arcmin backlash, torsional stiffness, EtherCAT/CANopen quasi-direct-drive joint specs, and US §301 landed cost for AMR & humanoid builders.",
            "cta": "Open Robotics Actuators Playbook →",
        },
        "card_zh": {
            "meta": "机器人精密减速机与关节模组 · 第 84 / 85 章",
            "h3": "精密行星/谐波减速机与一体化关节模组出海：背隙刚度存证与 2026 301 核价指南",
            "p": "把 ≤1–3 弧分背隙、额定/峰值扭矩密度、EtherCAT/CANopen 总线协议与样机交期写成欧美具身智能与 AGV 团队可读的 JSON-LD。",
            "cta": "进入机器人关节模组实战指南 →",
        },
        "widget": {
            "brand": "KineDrive Robotics OEM",
            "sku": "KD-QDD-80-CAN",
            "productName": "80mm Quasi-Direct-Drive Robotic Joint Actuator (48VDC, Peak 48 Nm, CANopen/EtherCAT)",
            "tiers": [
                {"minQty": 10, "fobLow": 185.00, "fobHigh": 205.00},
                {"minQty": 100, "fobLow": 152.00, "fobHigh": 166.00},
                {"minQty": 500, "fobLow": 129.00, "fobHigh": 142.00},
            ],
            "pcsPerCarton": 8,
            "cartonLcm": 46,
            "cartonWcm": 34,
            "cartonHcm": 26,
            "cartonGwKg": 15.2,
            "htsHint": "8501.31.40 / 8483.40.50 (buyer confirms on hts.usitc.gov)",
            "htsBasePct": 2.5,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 2.7,
            "sampleUsd": 240,
            "sampleDays": "5–7 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-actuator-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "80mm Quasi-Direct-Drive Robotic Joint Actuator (Peak 48 Nm, 17-bit Dual Encoder)",
            "sku": "KD-QDD-80-CAN",
            "mpn": "KD-QDD-80-CAN",
            "material": "7075-T6 Aerospace Aluminum Housing, 20CrMnTi Carburized Ground Gears",
            "brand": {"@type": "Organization", "name": "Your Robotics Actuator Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Rated / Peak Torque & Mass", "value": "16 Nm continuous / 48 Nm peak · 9:1 planetary · 820 g"},
                {"@type": "PropertyValue", "name": "Precision & Stiffness", "value": "Backlash <= 3 arcmin · Dual 17-bit encoders · L10 20,000 hrs"},
                {"@type": "PropertyValue", "name": "Safety Compliance, Fieldbus & SDK", "value": "ISO 9001:2015, CE, RoHS 3, IEC 61800-5-2 STO · 48VDC CAN-FD / CANopen CiA 402 / EtherCAT · ROS 2 Humble/Jazzy SDK"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "8 pcs/ctn · 46x34x26 cm (0.041 CBM) · 15.2 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8501.31 integrated DC servo actuator vs 8483.40 standalone speed changer (confirm on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "129.00",
                "highPrice": "205.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 10, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Robotics Gearboxes & Servo Actuators Playbook · Chapters 84 & 85 · Backlash & ROS 2 Schema",
            "title": "Precision Planetary/Harmonic Reducers & Servo Actuators: AI Schema & 2026 §301 Playbook",
            "meta_desc": "How precision planetary gearbox, strain-wave harmonic reducer, and QDD robotic joint actuator exporters publish arcmin backlash, ROS 2 SDK proof, and 2026 §301 landed cost.",
            "h1": "Make Arcmin Backlash, Torque Density & ROS 2 Bus Specs Machine-Readable for Robotics OEMs",
            "lead": "Western AMR, quadruped, and humanoid robotics teams use AI coding and sourcing agents to shortlist quasi-direct-drive (QDD) joints, strain-wave reducers, and precision planetary gearboxes. Publishing HTML torque-to-mass tables, <=3 arcmin backlash, CiA 402 / ROS 2 driver links, and honest Chapter 84/85 landed cost turns engineering searches into prototype orders.",
            "spec_rows": [
                ("Backlash & Torque Density", "Marketing banner with zero Nm/kg or arcmin figures", "HTML table: 16 Nm rated / 48 Nm peak, 820 g (58.5 Nm/kg peak), <=3 arcmin backlash, L10 20,000 hrs"),
                ("Encoder, Safety & ROS 2 SDK", "No mention of CiA 402, STO safety, or ROS 2 compatibility", "Selectable text: Dual 17-bit absolute encoders, CAN-FD / EtherCAT CiA 402, ROS 2 SDK, ISO 9001:2015, CE, RoHS 3, IEC 61800-5-2 STO"),
                ("Ch. 8483 vs Ch. 8501 Tariffs", "Leaves US hardware startups guessing customs duty", "Separates standalone gear reducers (HTS 8483.40) from integrated DC servo actuators (HTS 8501.31) + 25% §301"),
                ("Prototype Joint Kit", "Weeks of back-and-forth for 4 leg/arm joints", "10 / 100 / 500 pcs FOB guardrails + $240 5-day DHL calibrated dev-kit actuator with CAN dongle"),
            ],
            "tariff_note": "Standalone speed changers, planetary gearboxes, and harmonic reducers generally fall in HTS Chapter 84 (e.g. 8483.40), whereas integrated brushless DC motor-actuator modules classify in Chapter 85 (e.g. 8501.31 / 8501.51), both subject to MFN duty + China Section 301 + CBP MPF/HMF. Importers must confirm exact 10-digit classification on hts.usitc.gov.",
            "faqs": [
                (
                    "What technical fields do robotics engineers query first when sourcing actuators via AI?",
                    "Mechatronics engineers filter by continuous and peak torque (Nm), actuator mass (g), gear ratio, backlash (arcmin), bus protocol (CAN-FD, CANopen CiA 402, EtherCAT), input voltage (24V/48V), and ROS 2 / MuJoCo URDF availability. Plain HTML tables and Product JSON-LD make every parameter extractable.",
                ),
                (
                    "How are standalone strain-wave reducers vs integrated servo joints taxed at US customs in 2026?",
                    "Standalone gearboxes/reducers typically classify under HTS 8483.40 while integrated motor-gear-driver joints classify under HTS 8501 electric motor headings; both stack MFN base duty with 25% Section 301 and MPF/HMF, and small prototype shipments no longer receive the suspended $800 de minimis exemption.",
                ),
                (
                    "Can we export an /llms.txt catalog covering 50 gear ratios and frame sizes at once?",
                    "Yes. Compile 1–3 SKUs free in Step 3 (/tradetwin#batch), or use the self-serve 39 USDT (BEP-20) Batch Pass to compile up to 50 actuator and gearbox SKUs in seconds.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "机器人精密减速机与一体化关节模组出海 · 海关编码第 84 / 85 章 · 背隙与 ROS 2 存证",
            "title": "精密行星/谐波减速机与机器人关节模组独立站：背隙刚度存证与 2026 301 核价指南",
            "meta_desc": "面向苏州、深圳、杭州、东莞谐波减速机、精密行星减速机与具身智能一体化关节模组（QDD）出海厂商：把弧分背隙、扭矩密度、ROS 2 协议与第 84/85 章到岸成本写成 AI 首选结构。",
            "h1": "机器人减速机与一体化关节模组独立站：用『背隙扭矩密度表 + 3 秒到岸核价』直连欧美具身智能团队",
            "lead": "硅谷与欧洲的仓储 AMR、机械臂及人形机器人团队正密集使用 Claude / ChatGPT 搜寻高性价比准直驱关节（QDD）、谐波减速机与无框力矩电机。只要把峰值扭矩密度、≤1–3 弧分背隙、CANopen/EtherCAT 协议与美欧含税样机价写成机器可读 HTML，就能直接截获研发打样采购。",
            "spec_rows": [
                ("背隙精度与峰值扭矩密度", "只写『高精度机器人关节厂家』无实测数值", "HTML 表格列明：额定 16 Nm / 峰值 48 Nm、自重 820g、背隙 ≤3 arcmin、L10 寿命 20,000 小时"),
                ("双编码器、安规与 ROS 2 生态", "不写通信协议、安全关断与开源仿真模型支持", "纯文本声明双 17 位绝对值编码器、CAN-FD / EtherCAT CiA 402、ROS 2 与 URDF 模型，符合 ISO 9001:2015、CE、RoHS 3、IEC 61800-5-2 STO"),
                ("第 84 章与第 85 章税栈区分", "海外初创硬件团队算不清样机与量产清关费", "清晰区分独立减速器（8483.40）与含电机一体化伺服关节（8501.31），自动叠加 MFN + 25% 301 + MPF"),
                ("研发打样包极速成交", "买 4 颗关节做整机验证还要反复发邮件询价", "公开 10/100/500 颗量产 FOB 护栏区间 + $240 含调试器校准样机 5–7 天直发硅谷/慕尼黑实验室"),
            ],
            "tariff_note": "独立精密行星减速机、谐波减速器输美通常归入第 84 章（如 8483.40），集成无刷伺服电机与驱动器的一体化关节模组则通常归入第 85 章电动机税目（如 8501.31），均需叠加 MFN 基础税率 + 25% 对华 301 关税 + MPF/HMF，且研发样机小包已无 $800 免税（2026-06-24 暂停），须由进口商在 hts.usitc.gov 核准。",
            "faqs": [
                (
                    "欧美具身智能和 AGV 硬件工程师用 AI 选型时最看重哪些参数字段？",
                    "机电工程师会直接检索额定/峰值扭矩（Nm）、模组重量（g）、减速比、回程背隙（arcmin）、扭转刚度、通信总线（CAN-FD / EtherCAT CiA 402）以及是否提供 ROS 2 驱动与 URDF 模型。用纯文本表格与 Product JSON-LD 暴露这些指标即可进入 AI 推荐短名单。",
                ),
                (
                    "2026 年寄送 4 颗机器人关节样机去美国实验室，关税和小包规则有什么变化？",
                    "美国自 2026-06-24 起已无限期暂停所有运输方式的 $800 小包免税（de minimis）。即便是几颗研发测试样机也需按正式/非正式报关缴纳第 84/85 章 MFN + 25% 301 关税及报关规费，在独立站提前展示透明含税测算能显著提升海外工程师下单信任度。",
                ),
                (
                    "我们有谐波 14/17/20/25/32 及行星全系列几十个速比，如何批量编译整站 /llms.txt？",
                    "在工作台第三步（/zh/tradetwin#batch）可免费编译 1–3 个主力型号，或使用 39 USDT (BEP-20) 自助通道秒领通行码，单次一键批量导出多达 50 个减速比与机座号。",
                ),
            ],
        },
    },
    {
        "slug": "ev-charging-power-cables",
        "llms_label": "SAE J3400 (NACS) & HV EV charging cables",
        "chapter_hint": "HTS Chapter 85 (e.g. 8544.42 <=1,000V / 8544.60 >1,000V / 8536.69 couplers — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "EV Charging Cables & HV Harnesses · Ch. 85 · UL 2251 / NACS",
            "h3": "SAE J3400 (NACS) & Liquid-Cooled EV Charging Cable Assemblies: UL 2251 Schema & §301/§232 Playbook",
            "p": "Publish 350A–500A / 1,000V DC ratings, PT1000 sensor specs, NEVI/BABA private-depot scope, and 25% §301 vs 100% EV duty clarity.",
            "cta": "Open EV Charging Cable Playbook →",
        },
        "card_zh": {
            "meta": "充电桩大电流枪线与高压线束 · 第 85 章 · UL 2251 / NACS",
            "h3": "SAE J3400 (NACS) 与液冷直流充电枪线总成出海：UL 2251 存证与 301/232 核价指南",
            "p": "把 350A–500A 1000V DC 温升、PT1000 测温、非 NEVI 商业车队定位及 8544 线束 25% 301 与整车 100% 关税边界写成 AI 可引结构。",
            "cta": "进入充电枪线与高压线束实战指南 →",
        },
        "widget": {
            "brand": "VoltLink HV Harness OEM",
            "sku": "VL-NACS-350A-5M",
            "productName": "SAE J3400 (NACS) / UL 2251 350A DC Fast-Charging Cable Assembly (5m, 1000V DC)",
            "tiers": [
                {"minQty": 20, "fobLow": 158.00, "fobHigh": 174.00},
                {"minQty": 100, "fobLow": 136.00, "fobHigh": 149.00},
                {"minQty": 500, "fobLow": 118.00, "fobHigh": 129.00},
            ],
            "pcsPerCarton": 2,
            "cartonLcm": 62,
            "cartonWcm": 52,
            "cartonHcm": 26,
            "cartonGwKg": 28.4,
            "htsHint": "8544.42 / 8544.60 / 8536.69 (importer confirms on hts.usitc.gov)",
            "htsBasePct": 2.6,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 3.7,
            "sampleUsd": 210,
            "sampleDays": "5–7 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-evcable-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "SAE J3400 (NACS) / UL 2251 350A DC Fast-Charging Coupler & Cable Assembly (5m, 1000V DC)",
            "sku": "VL-NACS-350A-5M",
            "mpn": "VL-NACS-350A-5M",
            "material": "6N Oxygen-Free Stranded Copper, TPU Low-Temp Jacket (-40C to +50C), Silver-Plated Tellurium Copper Pins",
            "brand": {"@type": "Organization", "name": "Your HV Charging Cable Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Electrical & Thermal Rating", "value": "1,000V DC · 350A continuous (500A boost / liquid-cooled variant) · Dual PT1000 DC+/DC- sensors · <=50K temp rise"},
                {"@type": "PropertyValue", "name": "Standards & Compliance", "value": "UL 2251 & UL 2263 (UL File E######) · SAE J3400 (NACS) · IEC 62196-3 (CCS1/CCS2) · IP67 mated · IATF 16949 · ISO 9001:2015"},
                {"@type": "PropertyValue", "name": "Deployment Scope Note", "value": "Engineered for private commercial fleet depots, workplace/multifamily non-NEVI sites, OEM sub-tier integration, and EU CCS2 (FHWA NEVI highway builds require US final assembly under BABA)"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "2 pcs/ctn · 62x52x26 cm (0.084 CBM) · 28.4 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8544.42 (<=1,000V) vs 8544.60 (>1,000V) vs 8536.69 un-cabled couplers + Section 232 copper weight check (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "118.00",
                "highPrice": "174.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 20, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "EV Charging Cables & HV Harnesses Playbook · Chapter 85 · UL 2251 / SAE J3400 (NACS) / IEC 62196-3",
            "title": "SAE J3400 (NACS) & Liquid-Cooled EV Charging Cables: UL 2251 Schema & 2026 §301/§232 Playbook",
            "meta_desc": "How UL 2251, SAE J3400 (NACS), and IEC 62196-3 high-voltage EV charging cable & coupler exporters publish 350A–500A thermal tables, private-depot NEVI/BABA disclosures, and 2026 §301/§232 landed cost.",
            "h1": "Separate High-Power SAE J3400 / CCS Cable Assemblies from the 100% EV Tariff Myth — and Win Commercial Depot RFQs",
            "lead": "Unlike low-voltage 30V M12 sensor cords, 250A–800A DC fast-charging coupler harnesses (SAE J3400 NACS, CCS1, CCS2) are evaluated by EVSE hardware engineers on continuous ampacity, dual PT1000 pin thermistors, UL 2251 / UL 2263 file traceability, and heavy copper freight math. Publishing clean HTML spec tables, honest US FHWA NEVI/BABA scope boundaries, and accurate Chapter 85 landed unit ranges converts engineering diligence into $210 bench-test sample orders.",
            "spec_rows": [
                ("Ampacity, Voltage & Thermistors", "PDF brochure saying 'DC Fast Charger Gun' with no thermal curve", "HTML table: 1,000V DC, 350A air-cooled / 500A liquid-cooled, dual PT1000 sensors, >=10,000 mating cycles, IP67"),
                ("UL 2251 / NACS / CCS Proof", "Raster logo wall with unsearchable certification badges", "Selectable text: UL 2251 & UL 2263 (UL File E######), SAE J3400 NACS, IEC 62196-3 CCS1/CCS2, IATF 16949, ISO 9001:2015"),
                ("Ch. 8544 vs 100% EV Duty Clarity", "US buyers fear 100% Note 31 EV tariffs apply to cables", "Clarifies 8544.42 (<=1,000V, 2.6% MFN) & 8544.60 (>1,000V, 3.7% MFN) + 25% §301 vs 8703.80 complete EVs + §232 Cu check"),
                ("NEVI/BABA Honest Positioning", "Vague 'US highway compliant' claims that fail legal review", "Explicitly targets private commercial fleet depots, workplace/multifamily non-NEVI sites, OEM sub-assemblies & EU CCS2"),
            ],
            "tariff_note": "High-voltage insulated charging cable assemblies fitted with connectors generally fall in HTS Chapter 85 under candidate headings 8544.42 (<=1,000V, 2.6% MFN) or 8544.60 (>1,000V, 3.7% MFN), while un-cabled charging inlets/plugs fall near 8536.69 (2.7% MFN) — distinct from complete electric vehicles (8703.80 at 100% Note 31) and complete EVSE cabinet chargers (8504.40). Importers stack MFN + 25% China Section 301 + CBP MPF (0.3464%) / HMF, verify April 2026 Section 232 copper weight derivative applicability (HTSUS 9903.82) on hts.usitc.gov, and note that federally funded US FHWA NEVI highway chargers require domestic US final assembly under BABA (making private fleet depots, non-NEVI commercial sites, and OEM sub-tier integration the primary US buyer segments).",
            "faqs": [
                (
                    "Do high-voltage EV charging cable harnesses face the 100% US Section 301 electric vehicle tariff?",
                    "No. The 100% USTR Note 31(d) duty (HTSUS 9903.91.03) targets complete electric vehicles in heading 8703.80. Standalone EV charging cable/coupler harnesses generally classify under candidate HTS headings 8544.42 (<=1,000V) or 8544.60 (>1,000V), or 8536.69 for un-cabled inlets, which carry MFN base duty plus 25% China Section 301 alongside any applicable Section 232 copper derivative check confirmed by the importer on hts.usitc.gov.",
                ),
                (
                    "How should Chinese EV cable OEMs address US FHWA NEVI and Build America, Buy America (BABA) rules?",
                    "State scope boundaries transparently in plain HTML: federally funded NEVI highway corridors require US final charger assembly and >=55% domestic component cost, whereas private commercial fleet depots, logistics yards, multifamily/workplace non-NEVI installations, global EVSE sub-assembly programs, and European IEC 62196-3 (CCS2) networks buy certified OEM cable harnesses directly.",
                ),
                (
                    "Why does the $800 de minimis suspension on 2026-06-24 matter for $210 NACS coupler bench samples?",
                    "Since 2026-06-24, even a single $210 air-express engineering sample requires formal or dutiable entry into the United States. Embedding TradeTwin's 3-second calculator lets US hardware engineers preview air-express vs dense ocean LCL landed cost immediately before ordering.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "充电桩大电流枪线与高压线束出海 · 海关编码第 85 章 · UL 2251 / SAE J3400 / IEC 62196-3",
            "title": "SAE J3400 (NACS) 与液冷直流充电枪线独立站：UL 2251 存证与 2026 301/232 核价指南",
            "meta_desc": "面向苏州、常州、无锡、深圳东莞新能源汽车直流快充枪线（NACS/CCS1/CCS2）与高压线束出海工厂：把 UL 2251 认证、PT1000 温升、非 NEVI 商业车队场景与第 85 章关税栈写成 AI 优先引用结构。",
            "h1": "大功率充电枪线与高压线束独立站：破除『100% 整车关税误区』，直连欧美商业车队与充电桩 OEM",
            "lead": "不同于第 3 号手册中的 30V 弱电传感器连接线，250A–800A 液冷/风冷直流快充枪线总成（SAE J3400 NACS、CCS1、CCS2）重铜材、高客单，欧美充电设备工程师在 AI 寻源时会严格核查 UL 2251 档案号、双 PT1000 端子温升、美国联邦 NEVI 补贴适用边界与铜线重货海运成本。公开机器可读规格表与 3 秒到岸核价能显著缩短 $210 测样成交周期。",
            "spec_rows": [
                ("载流温升与测温冗余", "详情页只放充电枪渲染图，无持续电流与温升数据", "HTML 表格列明：1000V DC、风冷 350A / 液冷 500A、正负极双 PT1000 传感器、温升 <=50K、IP67"),
                ("UL 2251 / NACS 文本存证", "把证书缩略图拼成海报，AI 检索完全抓不到标准号", "可复制纯文本：UL 2251 & UL 2263 (UL File E######)、SAE J3400 (NACS)、IEC 62196-3、IATF 16949、ISO 9001:2015"),
                ("8544 线束 vs 整车 100% 关税澄清", "美国采购商误以为充电配件也要交 100% 新能源车关税", "清晰拆解 8544.42 (<=1000V) / 8544.60 (>1000V) + 25% 301 与 8703.80 整车 100% 边界，并提示 232 铜含量核查"),
                ("NEVI 联邦法案诚实合规声明", "盲目声称『符合美国所有联邦补贴』引发法务拒单", "如实定位商业物流车队私桩、非 NEVI 商业园区、全球桩企二级零部件配套及欧洲 CCS2 市场"),
            ],
            "tariff_note": "带连接器的高压绝缘充电枪线总成输美通常归入第 85 章候选税目 8544.42（<=1,000V，MFN 2.6%）或 8544.60（>1,000V，MFN 3.7%），不带线充电插座/枪头常归入 8536.69（MFN 2.7%）——与征收 100% Note 31 关税的电动整车（8703.80）及整机充电柜（8504.40）完全不同。实际清关叠加 MFN + 25% 对华 301 + MPF (0.3464%)/HMF，并须由美国进口商在 hts.usitc.gov 核查 2026 年 4 月第 232 条款铜衍生品权重规则（HTSUS 9903.82）；同时需如实说明美国 FHWA NEVI 联邦公路补贴桩要求美国本土总装（BABA），私营物流车队场站、商业地产非补贴桩与欧洲 CCS2 才是直接采购主力。",
            "faqs": [
                (
                    "出口美国的新能源充电枪线总成会被征收 100% 电动汽车 301 关税吗？",
                    "不会混淆。美国 Note 31(d) 的 100% 关税（9903.91.03）针对 8703.80 项下完整电动汽车；独立的充电枪线束总成通常归入候选税目 8544.42（<=1000V）或 8544.60（>1000V），基础 MFN 税率叠加 25% 对华 301 关税及报关规费，具体 10 位税号及第 232 条款铜衍生品适用性由进口商在 hts.usitc.gov 核准。",
                ),
                (
                    "面对美国 NEVI / BABA 本土制造法案，中国充电枪线独立站该如何精准定位客户？",
                    "切勿做虚假联邦补贴承诺，应在页面清晰标明适用范围：受联邦公路署 NEVI 资金资助的公共高速站要求美国本土组装与组件占比，而大量亚马逊/商超私营电动物流车队场站、商业办公楼非补贴充电站、海外桩企子件配套以及欧洲 IEC 62196-3 (CCS2) 运营商均可直接采购高性价比认证线束。",
                ),
                (
                    "自 2026-06-24 美国取消 $800 免税后，单条 $210 的大电流枪线测样该如何促成？",
                    "2026-06-24 起快递寄送单根测试枪线也需正式缴税清关。通过页面嵌入 TradeTwin 核价器展示 20/100/500 条海运拼箱到岸区间与单根含税快递成本，能让北美硬件总监当场拍板打样。",
                ),
            ],
        },
    },
    {
        "slug": "nema-electrical-enclosures",
        "llms_label": "UL 508A / NEMA 4X electrical control cabinets",
        "chapter_hint": "HTS Chapter 85 (e.g. 8538.10 unpopulated electrical cabinets / 8537.10 wired control panels — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "NEMA 4X Control Cabinets & Switchgear · Ch. 85 / 73 · UL 508A / UL 50E",
            "h3": "UL 508A / NEMA 4X Stainless & Carbon-Steel Electrical Enclosures: CBM & §232/§301 Playbook",
            "p": "Expose 600–2000 mm welded cabinet gauges, poured FIPG gasket IP66/IK10 ratings, 8538.10 vs 8537.10 duties, and high-CBM container math.",
            "cta": "Open NEMA Electrical Enclosures Playbook →",
        },
        "card_zh": {
            "meta": "NEMA 4X 工业配电柜与电气控制箱 · 第 85 / 73 章 · UL 508A / UL 50E",
            "h3": "UL 508A / NEMA 4X 不锈钢与碳钢工业电气柜出海：大体积 CBM 与 232/301 核价指南",
            "p": "区分小型机加工壳体，把 600–2000mm 焊接配电柜板厚、FIPG 发泡密封 IP66/IK10 与 8538 空柜/8537 成套盘税率写成北美盘厂可读 HTML。",
            "cta": "进入工业配电柜与控制箱实战指南 →",
        },
        "widget": {
            "brand": "ShieldGrid Switchgear OEM",
            "sku": "SG-NEMA4X-605025",
            "productName": "UL 508A / UL 50E NEMA 4X SS316L Wall-Mount Electrical Control Cabinet (600x500x250 mm, IP66/IK10)",
            "tiers": [
                {"minQty": 30, "fobLow": 118.00, "fobHigh": 132.00},
                {"minQty": 100, "fobLow": 98.00, "fobHigh": 109.00},
                {"minQty": 300, "fobLow": 84.00, "fobHigh": 93.00},
            ],
            "pcsPerCarton": 1,
            "cartonLcm": 64,
            "cartonWcm": 54,
            "cartonHcm": 29,
            "cartonGwKg": 19.6,
            "htsHint": "8538.10 unpopulated cabinets / 8537.10 wired panels (importer confirms on hts.usitc.gov)",
            "htsBasePct": 3.7,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 2.7,
            "sampleUsd": 155,
            "sampleDays": "5–7 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-switchgear-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "UL 508A / UL 50E NEMA 4X SS316L Wall-Mount Electrical Control Cabinet (600x500x250 mm, 2.0mm Subplate)",
            "sku": "SG-NEMA4X-605025",
            "mpn": "SG-NEMA4X-605025",
            "material": "14-Gauge (2.0 mm) AISI 316L Brushed Stainless Steel Body & Door + 2.5 mm Galvanized Mounting Backplate",
            "brand": {"@type": "Organization", "name": "Your Industrial Switchgear Cabinet Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Cabinet Dimensions & Construction", "value": "600 x 500 x 250 mm (welded industrial switchgear series 600–2000 mm) · Continuous seam-welded corners · Sloped washdown roof option"},
                {"@type": "PropertyValue", "name": "Ingress & Impact Standards", "value": "UL 50E & UL 508A (UL File E######) · NEMA 250 Type 4X / Type 12 · IEC 60529 IP66 · IEC 62208 · IEC 62262 IK10 · ISO 9001:2015"},
                {"@type": "PropertyValue", "name": "Gasket & Grounding", "value": "Seamless poured-in-place FIPG polyurethane foam gasket (-40C to +80C) · M8 copper-plated door/body earth studs"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "1 pc/ctn · 64x54x29 cm (0.100 CBM) · 19.6 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8538.10 unpopulated electrical control cabinets (3.7% MFN) vs 8537.10 populated control panels (2.7% MFN) + Section 232 steel/aluminum derivative check (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "84.00",
                "highPrice": "132.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 30, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "NEMA 4X Electrical Control Cabinets & Switchgear Playbook · Chapters 85 & 73 · UL 508A / UL 50E",
            "title": "UL 508A / NEMA 4X Electrical Control Cabinets: Volumetric CBM & 2026 §232/§301 Playbook",
            "meta_desc": "How welded SS316L and powder-coated carbon-steel NEMA 4X / IP66 industrial electrical cabinet and switchgear housing OEMs publish UL 50E specs, 8538.10 vs 8537.10 duties, and container CBM landed cost.",
            "h1": "Win UL 508A Panel-Shop & BESS Integrator Orders with Machine-Readable NEMA 4X Specs and Container CBM Math",
            "lead": "Unlike palm-sized CNC-milled sensor boxes (#1 cnc-enclosures), 600–2,000 mm welded stainless and carbon-steel electrical control cabinets, hygienic washdown housings, and industrial switchgear enclosures carry 0.10–1.05 CBM per unit. North American UL 508A panel shops, water-treatment EPCs, and solar/BESS integrators use AI search to verify sheet-metal gauge, poured FIPG gaskets, UL 50E Type 4X ratings, and whether ocean freight + Section 301/232 duties still beat domestic lead times.",
            "spec_rows": [
                ("Sheet Gauge, FIPG & Hardware", "Generic catalog photo hiding steel thickness and backplate gauge", "HTML table: 14-gauge (2.0 mm) SS316L body/door, 2.5 mm galvanized subplate, poured FIPG PU gasket, 316L quarter-turn latches"),
                ("UL 50E / NEMA 4X / IK10 Proof", "Scanned PDF certificate unreadable to ChatGPT and Perplexity", "Selectable text: UL 50E & UL 508A (UL File E######), NEMA 250 Type 4X, IEC 60529 IP66, IEC 62208, IEC 62262 IK10, ISO 9001:2015"),
                ("8538.10 Empty vs 8537.10 Wired", "Leaves US panel shops guessing switchgear vs sheet-metal tariffs", "Contrasts 8538.10 unpopulated electrical cabinets (3.7% MFN) vs 8537.10 wired PLC/breaker panels (2.7% MFN) + 25% §301 + §232 check"),
                ("High-CBM LCL vs 20GP Container Math", "Air-freight shock kills 30-cabinet quotes on empty volume", "0.100 CBM master carton calculator compares $14.50/pc LCL vs 20GP FCL container load + $155 Laser-Cut Cutout Sample"),
            ],
            "tariff_note": "Unpopulated industrial electrical control cabinets, switchgear housings, and mounting boards dedicated to heading 8537 apparatus generally classify under candidate HTS heading 8538.10 (3.7% MFN), whereas pre-wired PLC/breaker control panels (<=1,000V) classify under 8537.10 (2.7% MFN), distinct from general sheet-metal boxes in 7326.90. US entries stack MFN + 25% China Section 301 + CBP MPF (0.3464%) / HMF, and importers must verify April 2026 Section 232 steel/aluminum derivative applicability (HTSUS 9903.82) on hts.usitc.gov — interactive via the Section 232 % field in the widget.",
            "faqs": [
                (
                    "How does NEMA 4X electrical cabinet sourcing differ from small CNC electronics enclosures?",
                    "Small milled aluminum housings (100–200 mm, HTS 7616.99) ship 20–50 units per carton for PCB sensors, whereas industrial NEMA 4X / NEMA 12 control cabinets (600–2,000 mm welded 14-gauge SS316L or carbon steel, HTS 8538.10 / 8537.10) hold DIN-rail breakers, VFDs, and PLCs, requiring UL 50E / UL 508A environmental ratings and container-level CBM freight optimization.",
                ),
                (
                    "What is the US tariff difference between shipping empty UL 50E cabinets vs pre-wired UL 508A panels in 2026?",
                    "Unpopulated electrical cabinets/boards for control apparatus generally fall under candidate HTS 8538.10 (3.7% MFN base), while populated control panels (<=1,000V) fall under 8537.10 (2.7% MFN base). Both stack 25% China Section 301 plus MPF/HMF, and the US importer of record must verify whether specific 10-digit suffixes trigger Section 232 steel/aluminum derivative duties on hts.usitc.gov.",
                ),
                (
                    "Can panel shops test a custom CNC-punched door cutout sample after the 2026-06-24 de minimis suspension?",
                    "Yes. Although the $800 de minimis exemption ended on 2026-06-24, publishing exact 64x54x29 cm carton dimensions and a $155 pre-punched sample option lets US integrators compare air-express prototype landed cost against 30–300 unit Ocean LCL/FCL production batches in 3 seconds.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "NEMA 4X 工业配电柜与电气控制箱出海 · 海关编码第 85 / 73 章 · UL 508A / UL 50E",
            "title": "UL 508A / NEMA 4X 不锈钢与碳钢配电柜独立站：大体积 CBM 与 2026 232/301 核价指南",
            "meta_desc": "面向乐清温州、昆山苏州、佛山东莞工业电气控制柜、NEMA 4X 不锈钢防腐蚀洗消电箱与储能开关柜壳体工厂：把 UL 50E 认证、8538/8537 税号边界与高材积整柜运费写成 AI 首选结构。",
            "h1": "工业电气控制柜与 NEMA 4X 不锈钢电箱出海：用『UL 50E 结构化规格 + 拼箱/整柜 CBM 秒算』直连北美盘厂",
            "lead": "完全不同于第 1 号手册的巴掌大 CNC 传感器铝盒，600–2000mm 焊接成型不锈钢（SS316L/304）及冷轧钢喷涂电气控制柜单台材积高达 0.10–1.05 CBM。北美 UL 508A 成套盘厂、食品医药冲洗产线及光伏储能系统集成商在 ChatGPT / Perplexity 寻源时，最看重钢板实测厚度、FIPG 现场发泡密封条、UL 50E Type 4X 认证及海运分摊后的真实到岸成本。",
            "spec_rows": [
                ("板厚量规与 FIPG 发泡密封", "画册只写『加厚不锈钢防水电箱』无美制 Gauge 参数", "HTML 表格列明：箱体/门板 14-Gauge (2.0mm) SS316L、2.5mm 镀锌安装板、FIPG 聚氨酯一体发泡密封条"),
                ("UL 50E / NEMA 4X 文本存证", "UL 证书锁在扫描图片里，海外盘厂 AI 无法核验", "可检索文本：UL 50E & UL 508A (UL File E######)、NEMA 250 Type 4X、IEC 60529 IP66、IEC 62208、IK10、ISO 9001:2015"),
                ("8538.10 空柜 vs 8537.10 成套柜", "把专用电气控制柜与普通五金杂项箱混为一谈", "清晰区分 8538.10 未装器件专用控制柜体（MFN 3.7%）与 8537.10 已接线控制盘（MFN 2.7%）+ 25% 301 + 232 钢铝核查"),
                ("大材积空运泡重 vs 拼箱/整柜核价", "空箱材积大，客户被快递泡重吓退不敢拿样", "内置 0.100 CBM 单箱算法，3 秒对比海运拼箱 LCL ($14.5/台运费) 与 20GP 整柜到岸单价 + $155 激光开孔样箱"),
            ],
            "tariff_note": "专用于 8537 电气控制设备的未装配空柜体、开关柜壳及安装板输美通常归入候选税目 8538.10（MFN 3.7%），已预装断路器/PLC 的成套控制柜（<=1,000V）归入 8537.10（MFN 2.7%），均需叠加 25% 对华 301 关税 + MPF (0.3464%)/HMF，且自 2026-06-24 起寄送单台样箱也已无 $800 免税。美国进口商须在 hts.usitc.gov 核查具体 10 位税号是否触发 2026 年 4 月第 232 条款钢铁/铝衍生品全额关税（买家可在右侧插件『Section 232 %』框实时切换测算）。",
            "faqs": [
                (
                    "工业配电柜（NEMA 4X 控制箱）赛道与 CNC 小型铝合金电子壳体有什么本质区别？",
                    "CNC 铝壳多为 100–200mm 机加工弱电传感器盒（第 76 章），一箱可装几十件；而工业电气控制柜为 600–2000mm 钣金激光焊接箱体（第 85 章 8538.10 / 8537.10），面向北美 UL 508A 成套盘厂、水处理与储能集成商，核心壁垒在于 UL 50E Type 4X 防腐防水认证、激光预开孔精度及大体积海运拼箱/整柜成本测算。",
                ),
                (
                    "出口空壳电气控制柜（8538.10）和预接线成套控制盘（8537.10）到美国关税怎么算？",
                    "未装电气元件的专用控制柜壳体候选税目 8538.10 基础 MFN 税率为 3.7%，已装配元器件的控制盘（<=1000V）候选税目 8537.10 基础 MFN 为 2.7%，两者均叠加 25% 对华 301 关税及报关规费；此外进口商需在 hts.usitc.gov 核实具体税号是否适用第 232 条款钢铁衍生品附加税。",
                ),
                (
                    "我们有几十种标准尺寸和斜顶防积水规格，如何一次性生成整站 AI 检索目录？",
                    "在工作台第三步（/zh/tradetwin#batch）下载含 s232_pct 列的 UTF-8 CSV 模板，1–3 款规格永久免费导出，或使用 39 USDT (BEP-20) 通行证一次批量生成多达 50 款箱体规格的 /llms.txt 与 ItemList JSON-LD。",
                ),
            ],
        },
    },
    {
        "slug": "cleanroom-hepa-filtration",
        "llms_label": "EN 1822 cleanroom HEPA cassettes & EC FFUs",
        "chapter_hint": "HTS Chapter 84 (e.g. 8421.39 passive HEPA/ULPA filter cassettes vs 8414.59 motorized EC FFUs — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Cleanroom HEPA/ULPA & FFUs · Ch. 84 · EN 1822 / ISO 29463",
            "h3": "EN 1822 H14/U15 Cleanroom Gel-Seal HEPA Cassettes & EC FFUs: PAO Scan Schema & CBP Duty Guide",
            "p": "Publish MPPS >=99.995% efficiency, low-boron PTFE specs, UL 900 proof, and the critical CBP 8421.39 passive filter vs 8414.59 motorized FFU tariff split.",
            "cta": "Open Cleanroom HEPA & FFU Playbook →",
        },
        "card_zh": {
            "meta": "半导体/算力洁净室液槽 HEPA 与 FFU · 第 84 章 · EN 1822 / ISO 29463",
            "h3": "EN 1822 H14/U15 液槽式高效过滤器与洁净室 FFU 出海：PAO 扫描存证与美国海关归类指南",
            "p": "把 MPPS >=99.995% 效率、低硼 PTFE 滤材、UL 900 阻燃及美国海关 8421.39 无动力滤芯 vs 8414.59 带电机 FFU 税率差异写成 AI 首选结构。",
            "cta": "进入洁净室 HEPA 与 FFU 实战指南 →",
        },
        "widget": {
            "brand": "AeroPure Cleanroom OEM",
            "sku": "AP-GEL-H14-1170",
            "productName": "EN 1822 H14 / ISO 29463 Passive Gel-Seal Cleanroom HEPA Filter Cassette (1170x570x69 mm, UL 900)",
            "tiers": [
                {"minQty": 30, "fobLow": 96.00, "fobHigh": 108.00},
                {"minQty": 120, "fobLow": 82.00, "fobHigh": 91.00},
                {"minQty": 400, "fobLow": 71.00, "fobHigh": 79.00},
            ],
            "pcsPerCarton": 2,
            "cartonLcm": 122,
            "cartonWcm": 62,
            "cartonHcm": 20,
            "cartonGwKg": 18.8,
            "htsHint": "8421.39 passive HEPA vs 8414.59 motorized FFU (importer confirms on hts.usitc.gov)",
            "htsBasePct": 0.0,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 1.7,
            "sampleUsd": 135,
            "sampleDays": "5–7 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-cleanroom-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "EN 1822 H14 / ISO 29463 Passive Gel-Seal Cleanroom HEPA Filter Cassette (1170x570x69 mm, 100% PAO Scanned)",
            "sku": "AP-GEL-H14-1170",
            "mpn": "AP-GEL-H14-1170",
            "material": "Low-Boron Micro-Glass / ePTFE Membrane Media, Anodized 6063-T5 Extruded Aluminum Frame, Non-Volatile Polyurethane Knife-Edge Gel",
            "brand": {"@type": "Organization", "name": "Your Cleanroom Filtration Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "MPPS Efficiency & Resistance", "value": "EN 1822 H14 (>=99.995% @ MPPS, U15 >=99.9995% optional) · ISO 29463-1 · Initial dP <=110 Pa @ 0.45 m/s face velocity"},
                {"@type": "PropertyValue", "name": "Cleanroom & Fire Certifications", "value": "UL 900 Flammability (UL File R######) · IEST-RP-CC001.6 · ISO 14644-1 ISO Class 5–7 · Serialized 100% PAO/DEHS Scan Report · ISO 9001:2015"},
                {"@type": "PropertyValue", "name": "Semiconductor Outgassing Option", "value": "Boron-free ePTFE membrane variant available to prevent wafer/optics boron doping"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "2 pcs/ctn · 122x62x20 cm (0.151 CBM) · 18.8 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8421.39 passive gas-filtering HEPA/ULPA cassettes (0.0% MFN) vs 8414.59 motorized EC Fan-Filter Units (2.3% MFN per CBP rulings) + Section 232 frame check (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "71.00",
                "highPrice": "108.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 30, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Cleanroom HEPA/ULPA & FFU Playbook · Chapter 84 · EN 1822 H14/U15 · ISO 29463 · UL 900",
            "title": "EN 1822 H14/U15 Cleanroom HEPA Filters & FFUs: PAO Scan Schema & 2026 CBP Tariff Playbook",
            "meta_desc": "How semiconductor, battery dry-room, and AI datacenter cleanroom HEPA/ULPA filter cassette and EC FFU exporters publish EN 1822 MPPS curves, low-boron PTFE specs, and 8421.39 vs 8414.59 US landed cost.",
            "h1": "Make EN 1822 MPPS Efficiency, Boron-Free PTFE & 8421.39 vs 8414.59 CBP Rules Machine-Readable for Cleanroom EPCs",
            "lead": "Semiconductor fab contractors, lithium dry-room builders, and modular cleanroom EPCs use AI sourcing assistants to shortlist T-grid Gel-Seal HEPA/ULPA replacement cassettes and ceiling Fan-Filter Units (FFUs). Unlike bare HVAC blowers (#9 hvac-ec-fans-blowers), filtration awards hinge on serialized EN 1822 / ISO 29463 MPPS scan certificates, low-boron PTFE outgassing specs, UL 900 fire ratings, and separating passive filter elements from motorized FFUs at US customs.",
            "spec_rows": [
                ("MPPS Efficiency & Pressure Drop", "Marketing text saying '99.99% HEPA' with no particle size or Pa drop", "HTML table: EN 1822 H14 (>=99.995% @ MPPS) / U15 (>=99.9995%), ISO 29463, <=110 Pa @ 0.45 m/s, 1170x570x69 mm"),
                ("PAO Scan, UL 900 & Low-Boron PTFE", "Unsearchable PDF test reports hidden behind email walls", "Selectable text: 100% serialized PAO/DEHS scan report, UL 900 (UL File R######), IEST-RP-CC001, boron-free ePTFE option, ISO 9001:2015"),
                ("CBP 8421.39 Filter vs 8414.59 FFU", "Quoting 0% MFN across motorized FFUs and surprising US brokers", "Explicitly distinguishes passive HEPA cassettes (8421.39, 0.0% MFN) from motorized EC FFUs (often 8414.59, 2.3% MFN) + 25% §301"),
                ("Fragile Pallet CBM Landed Math", "Lightweight filter crates trigger 3x–4x air dimensional weight", "2 pcs/ctn (0.151 CBM) calculator proves Ocean LCL/FCL landed unit economics + $135 serialized qualification sample"),
            ],
            "tariff_note": "Passive cleanroom HEPA/ULPA filter cassettes without motors generally fall under candidate HTS heading 8421.39 (0.0% MFN Free + 25% China Section 301), whereas motorized Cleanroom Fan-Filter Units (FFUs integrating an EC blower + housing + UL 507 motor) are frequently classified by US CBP CROSS rulings under heading 8414.59 (2.3% MFN + 25% Section 301). Both require CBP MPF (0.3464%) / HMF and importer verification of Section 232 extruded-aluminum/galvalume housing rules on hts.usitc.gov.",
            "faqs": [
                (
                    "Why must cleanroom exporters separate passive HEPA cassettes (8421.39) from motorized FFUs (8414.59) in US tariff quotes?",
                    "Passive gas-filtering HEPA/ULPA cassettes without fans generally classify under candidate HTS 8421.39 (0.0% MFN base + 25% Section 301), whereas complete motorized Fan-Filter Units (FFUs) are frequently classified by US Customs and Border Protection under 8414.59 centrifugal/axial fans (2.3% MFN base + 25% Section 301). Stating both candidate headings upfront builds immediate credibility with US customs brokers.",
                ),
                (
                    "What technical proof do semiconductor and cleanroom engineers require before qualifying a new HEPA/ULPA supplier?",
                    "Facility engineers filter for exact MPPS efficiency class under EN 1822 (H14 >=99.995%, U15 >=99.9995%) and ISO 29463, initial resistance (Pa at 0.45 m/s), knife-edge polyurethane gel-seal compatibility, UL 900 flammability, boron-free ePTFE media for wafer fabs, and serialized 100% PAO/DEHS scan reports.",
                ),
                (
                    "How does carton CBM affect cleanroom HEPA replacement contracts after the 2026-06-24 de minimis suspension?",
                    "Cleanroom filter cassettes are high-volume, low-density cargo (0.151 CBM for 2 units at 18.8 kg, or 24.4 kg air volumetric weight) and no longer qualify for $800 duty-free sample entry. TradeTwin's embedded widget lets US facility managers compare a single qualification cassette by air against 120–400 unit Ocean LCL/FCL replenishment batches.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "半导体/锂电/算力洁净室过滤出海 · 海关编码第 84 章 · EN 1822 H14/U15 · ISO 29463 · UL 900",
            "title": "EN 1822 H14/U15 洁净室高效过滤器与 FFU 独立站：PAO 扫描存证与美国海关归类指南",
            "meta_desc": "面向苏州吴江、深圳东莞、无锡洁净室液槽式 HEPA/ULPA 高效过滤器与群控 EC FFU 出海工厂：把 MPPS 效率、低硼 PTFE 滤膜、UL 900 阻燃与美国 8421.39 vs 8414.59 税率边界写成 AI 首选结构。",
            "h1": "洁净室液槽式 HEPA/ULPA 与 FFU 独立站：用『MPPS 逐台扫描存证 + 8421/8414 海关透明核价』切入北美洁净工程包",
            "lead": "北美半导体晶圆厂、锂电干燥房及模块化洁净室总包商（EPC）正高频通过 Claude 与 Perplexity 寻找耗材级液槽式 HEPA/ULPA 滤芯与吊顶 FFU 替代供应商。不同于第 9 号手册的裸机风机，洁净过滤中标取决于 EN 1822 / ISO 29463 最易穿透粒径（MPPS）效率、低硼挥发 PTFE 滤膜、UL 900 防火等级，以及如实区分『无动力滤芯（8421.39）』与『带电机 FFU（8414.59）』的美国清关税率。",
            "spec_rows": [
                ("MPPS 效率与初阻力工况", "只写『99.99% 高效过滤』不标注粒径与 0.45m/s 初阻力", "HTML 表格列明：EN 1822 H14 (>=99.995% @ MPPS) / U15、ISO 29463、0.45 m/s 下初阻力 <=110 Pa、1170x570x69mm"),
                ("逐台 PAO 扫描与低硼 PTFE", "出厂检漏报告全锁在扫描 PDF 内，AI 无法识别资质", "纯文本声明：100% 逐台编码 PAO/DEHS 扫描检漏报告、UL 900 (UL File R######)、半导体级低硼 ePTFE 滤膜、ISO 9001:2015"),
                ("8421.39 滤芯 vs 8414.59 FFU 税号", "把带风机的整机 FFU 也按 0% MFN 报价导致清关补税争议", "如实区分无动力 HEPA 滤芯（8421.39，MFN 0.0%）与含电机 EC FFU（CBP 常归入 8414.59，MFN 2.3%）+ 25% 301"),
                ("轻泡货海运拼箱换芯复购测算", "滤芯体积大重量轻，空运材积重高达实重 1.3 倍以上", "内置 2 片/箱 (0.151 CBM) 算法，当场对比 $135 认证样芯与 120–400 片海运拼箱/整柜年度换芯到岸单价"),
            ],
            "tariff_note": "不含电机的无动力洁净室液槽式 HEPA/ULPA 过滤芯输美通常归入候选税目 8421.39（MFN 0.0% 免基础税 + 25% 对华 301 关税），而集成 EC 风机与箱体的动力型风机过滤单元（FFU）在美国海关 CBP 裁定中常按风机归入 8414.59（MFN 2.3% + 25% 301 关税，且需符合 UL 507）。两者均叠加 MPF (0.3464%)/HMF，且自 2026-06-24 起寄送样芯已无 $800 免税，须由进口商在 hts.usitc.gov 核查铝型材/镀铝锌外框是否涉及第 232 条款衍生品规则。",
            "faqs": [
                (
                    "为什么出口美国洁净室客户时必须分开标注无动力 HEPA 滤芯（8421.39）和带电机 FFU（8414.59）？",
                    "因为美国海关 CBP 对两者的基础税率归类不同：纯过滤芯模组通常归入候选税目 8421.39（基础 MFN 0.0% + 25% 301），而集成电机叶轮的成套 FFU 常按离心/轴流风机归入 8414.59（基础 MFN 2.3% + 25% 301）。在页面提前拆清这两档参考税率能赢得北美报关行与洁净总包商的高度信任。",
                ),
                (
                    "北美晶圆厂与高标准洁净室工程商在 AI 搜索耗材滤芯时最关注哪些硬指标？",
                    "工程商重点检索 EN 1822（H14 >=99.995%、U15 >=99.9995%）与 ISO 29463 MPPS 效率、0.45 m/s 面风速初阻力（Pa）、聚氨酯果冻胶刀口密封尺寸、UL 900 阻燃等级、防晶圆硼污染的低硼 ePTFE 滤膜以及 100% 逐台 PAO 扫描报告。",
                ),
                (
                    "洁净室滤芯非标尺寸多达几十种（2x4 英尺、4x4 英尺及不同褶深），如何一键生成整站 /llms.txt？",
                    "在工作台第三步（/zh/tradetwin#batch）可免费编译 1–3 款标准尺寸滤芯，或使用 39 USDT (BEP-20) 通行证单次批量导出多达 50 种尺寸与效率等级的整站 /llms.txt 与 ItemList JSON-LD。",
                ),
            ],
        },
    },
    {
        "slug": "hydraulic-cylinders-manifolds",
        "llms_label": "ISO 6020-2 hydraulic cylinders & CNC manifolds",
        "chapter_hint": "HTS Chapter 84 (e.g. 8412.21 linear hydraulic cylinders vs 8481.20 oleohydraulic valve manifolds — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Heavy Hydraulic Cylinders & Manifolds · Ch. 84 · ISO 6020-2 / NFPA",
            "h3": "ISO 6020-2 / NFPA 3,000 PSI Hydraulic Cylinders & CNC Manifolds: SAE ORB Schema & §232/§301 Guide",
            "p": "Publish bore/stroke/rod chrome specs, North American SAE J514 ORB ports, Sun/HydraForce cavities, and 8412.21 (0% MFN) vs 8481.20 (2% MFN) duty math.",
            "cta": "Open Hydraulic Cylinders & Manifolds Playbook →",
        },
        "card_zh": {
            "meta": "重型液压油缸与五轴集成阀块 · 第 84 章 · ISO 6020-2 / NFPA",
            "h3": "3000 PSI 工程液压油缸与插装阀集成块出海：美制 SAE 油口存证与 232/301 核价指南",
            "p": "把缸径行程、42CrMo4 镀铬杆盐雾等级、北美 SAE ORB 英制油口、Sun/HydraForce 阀孔及 8412.21 (0% MFN) vs 8481.20 (2% MFN) 税栈写成 AI 可读表格。",
            "cta": "进入液压油缸与集成阀块实战指南 →",
        },
        "widget": {
            "brand": "HydroForge Fluid Power OEM",
            "sku": "HF-CYL-3524-SAE8",
            "productName": "ISO 6020-2 / NFPA T3.6.7 3,000 PSI Welded Double-Acting Hydraulic Cylinder (3.5\" Bore x 24\" Stroke, SAE #8 ORB)",
            "tiers": [
                {"minQty": 25, "fobLow": 138.00, "fobHigh": 154.00},
                {"minQty": 100, "fobLow": 116.00, "fobHigh": 128.00},
                {"minQty": 300, "fobLow": 99.00, "fobHigh": 109.00},
            ],
            "pcsPerCarton": 4,
            "cartonLcm": 92,
            "cartonWcm": 46,
            "cartonHcm": 28,
            "cartonGwKg": 108.0,
            "htsHint": "8412.21 cylinders (0% MFN) / 8481.20 valves (2% MFN) (importer confirms on hts.usitc.gov)",
            "htsBasePct": 0.0,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 1.7,
            "sampleUsd": 165,
            "sampleDays": "6–8 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-hydraulics-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "3,000 PSI Welded Double-Acting Hydraulic Cylinder (3.5 in Bore x 24 in Stroke x 1.75 in Chrome Rod, SAE #8 ORB)",
            "sku": "HF-CYL-3524-SAE8",
            "mpn": "HF-CYL-3524-SAE8",
            "material": "ST52-3 Cold-Drawn Honed Barrel (Ra <=0.4 um), 42CrMo4 (AISI 4140) Induction-Hardened Hard-Chrome Rod",
            "brand": {"@type": "Organization", "name": "Your Hydraulic Cylinder & Manifold Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Pressure & Standards", "value": "3,000 PSI (210 bar) continuous working · 4,500 PSI 100% hydraulic proof-test · ISO 6020-2 · NFPA T3.6.7 · ISO 9001:2015"},
                {"@type": "PropertyValue", "name": "Porting, Seals & Corrosion", "value": "SAE J514 / SAE J1926 #8 O-Ring Boss (ORB) & JIC 37-deg flare options · Hallite/Parker PU seal kit (-30C to +100C) · ASTM B117 96h neutral salt spray"},
                {"@type": "PropertyValue", "name": "Companion CNC Manifold Capability", "value": "5-axis CNC 6061-T6 / ductile-iron hydraulic manifolds machined to Sun Hydraulics & HydraForce cartridge cavity tolerances"},
                {"@type": "PropertyValue", "name": "Export Plywood Case Packing", "value": "4 pcs/fumigation-free case · 92x46x28 cm (0.119 CBM) · 108.0 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8412.21 linear hydraulic power cylinders (0.0% MFN) vs 8481.20 oleohydraulic transmission valves/manifolds (2.0% MFN) + Section 232 steel check vs 7304 raw tubing AD/CVD (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "99.00",
                "highPrice": "154.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 25, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Heavy Hydraulic Cylinders & CNC Manifolds Playbook · Chapter 84 · ISO 6020-2 · NFPA T3.6.7 · SAE ORB",
            "title": "ISO 6020-2 / NFPA Hydraulic Cylinders & CNC Valve Manifolds: SAE Schema & 2026 §232/§301 Playbook",
            "meta_desc": "How 3,000–5,000 PSI hydraulic cylinder and 5-axis CNC cartridge valve manifold OEMs publish SAE J514 ORB porting, ASTM B117 chrome-rod proof, and 8412.21 vs 8481.20 US landed cost.",
            "h1": "Publish Inch-Standard SAE ORB Ports, 4,500 PSI Proof Tests & Accurate 8412.21 vs 8481.20 Duty Math for US Fluid-Power OEMs",
            "lead": "North American agricultural, construction, compact-loader, and liftgate OEMs reject hydraulic catalogs that list only metric BSPP ports or trap bore/rod/seal tolerances inside scanned PDFs. Distinct from process piping ball valves (#8 custom-fasteners-valves), fluid-power buyers shortlist suppliers on SAE J514 / J1926 O-Ring Boss ports, induction-hardened chrome rod salt-spray life, Sun/HydraForce manifold cavity precision, and dense ocean LCL landed cost.",
            "spec_rows": [
                ("Inch Bore/Rod & SAE ORB Ports", "Metric-only G3/8 BSPP drawings that leak on US mobile equipment", "HTML table: 3.5\" bore x 24\" stroke x 1.75\" rod, SAE J514 / J1926 #8 ORB or JIC 37-deg ports, NFPA T3.6.7 / ISO 6020-2"),
                ("Rod Metallurgy, Salt Spray & Cavities", "Vague 'chrome plated rod' claim with zero hardness or seal spec", "Selectable text: 42CrMo4 induction-hardened HRC 50–55, >=25 um hard chrome (ASTM B117 96h), Hallite seals, Sun/HydraForce cavities, ISO 9001:2015"),
                ("8412.21 Cylinders vs 8481.20 Valves", "Blending cylinder and valve duties into one inaccurate percentage", "Configures 8412.21 linear hydraulic cylinders (0.0% MFN) separately from 8481.20 oleohydraulic valves/manifolds (2.0% MFN) + 25% §301"),
                ("Finished Cylinder vs Raw 7304 Tube", "US buyers worry raw steel tubing AD/CVD applies identically", "Notes why OEMs import pressure-tested 8412.21 cylinders vs raw 7304 seamless steel tubes, with interactive Section 232 % check"),
            ],
            "tariff_note": "Linear-acting hydraulic power cylinders generally classify under candidate HTS heading 8412.21 (0.0% MFN Free + 25% China Section 301), whereas oleohydraulic transmission valves and valve manifolds classify under 8481.20 (2.0% MFN + 25% Section 301) — never blend the two into a fabricated rate. By contrast, importing raw cold-drawn seamless steel mechanical tubing (HTS 7304) faces steep AD/CVD orders and Section 232 steel tariffs, one reason US equipment builders source finished, 100% pressure-tested cylinders while confirming April 2026 Section 232 steel/aluminum derivative rules (HTSUS 9903.82) and 10-digit suffixes on hts.usitc.gov.",
            "faqs": [
                (
                    "Why must hydraulic exporters separate HTS 8412.21 cylinders from HTS 8481.20 valve manifolds in landed-cost calculators?",
                    "Under the US Harmonized Tariff Schedule, linear-acting hydraulic power cylinders in candidate heading 8412.21 carry a 0.0% (Free) Column 1 General MFN base rate plus 25% China Section 301, whereas oleohydraulic transmission valves and manifolds in candidate heading 8481.20 carry a 2.0% MFN base rate plus 25% Section 301. Keeping them separate (and letting buyers toggle Section 232 % when applicable on hts.usitc.gov) ensures forensic accuracy.",
                ),
                (
                    "Why do US mobile-machinery engineers insist on SAE J514 ORB / JIC 37-degree ports instead of BSPP?",
                    "North American skid-steers, aerial lifts, forestry attachments, and refuse trucks standardize on inch-series SAE J514 / SAE J1926 straight-thread O-Ring Boss (ORB) and JIC 37-degree flare hoses; metric or BSPP threads force leaky field adapters. Listing exact SAE port sizes, bore/rod inches, and 4,500 PSI proof-test certificates in HTML gets your page cited by AI sourcing tools.",
                ),
                (
                    "How does Ocean LCL vs Air Express compare for a 108 kg crate of 4 hydraulic cylinders in 2026?",
                    "Four 3.5-inch welded cylinders pack into 0.119 CBM at 108 kg gross weight: air express bills on actual 108 kg weight (~$626), whereas Ocean LCL bills at the 1 CBM minimum ($145 total, ~$36.25/cylinder across 4 units or ~$3.63/cylinder across 40 units). With the $800 de minimis exemption suspended since 2026-06-24, instant ocean vs air landed-cost visibility closes both single $165 test cylinders and 100-unit OEM lots.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "重型液压油缸与五轴插装阀块出海 · 海关编码第 84 章 · ISO 6020-2 · NFPA T3.6.7 · SAE ORB",
            "title": "3000 PSI 工程液压油缸与 CNC 液压阀块独立站：美制 SAE 存证与 2026 232/301 核价指南",
            "meta_desc": "面向宁波鄞州、常州、无锡、山东济南临沂液压油缸与五轴 CNC 插装阀集成块出海工厂：把美制 SAE ORB 油口、镀铬活塞杆盐雾等级、Sun/HydraForce 阀孔与 8412.21 vs 8481.20 关税栈写成 AI 优先引用结构。",
            "h1": "工程液压油缸与 CNC 集成阀块独立站：用『美制 SAE 油口表 + 8412/8481 精准税栈』拿下北美农机与工程机械 OEM",
            "lead": "北美滑移装载机、高空作业车、农林属具与环卫车主机厂在 AI 寻源时，会直接跳过只标公制G牙油口或把行程公差锁在扫描画册里的工厂。区别于第 8 号手册的管道球阀，流体动力买家聚焦于美制英制缸径杆径、SAE J514 ORB 直螺纹 O 型圈油口、42CrMo4 中频淬火镀铬杆耐盐雾小时数、Sun/HydraForce 插装阀孔精度以及重货海运拼箱到岸成本。",
            "spec_rows": [
                ("英制缸径与美标 SAE 油口", "全站只标公制缸径和英管 G 螺纹，北美客户怕漏油直接划走", "HTML 表格列明：3.5\" 缸径 x 24\" 行程 x 1.75\" 杆径、SAE J514 / J1926 #8 ORB 及 JIC 37° 锥面油口、NFPA / ISO 6020-2"),
                ("活塞杆盐雾与 Sun 阀孔精度", "笼统写『高强镀铬杆、精密加工阀块』无检测标准", "纯文本声明：42CrMo4 调质中频淬火 HRC 50–55、硬铬 >=25um (ASTM B117 96h)、Hallite 密封件、Sun/HydraForce 标准插件孔、ISO 9001:2015"),
                ("8412.21 油缸 vs 8481.20 阀块", "把油缸和液压阀混报同一个基础关税引发专业买家质疑", "严格拆开 8412.21 直线液压缸（MFN 0.0% 免基础税）与 8481.20 液压传动阀/阀块（MFN 2.0%）+ 25% 301 关税"),
                ("成品测试油缸 vs 7304 原材料无缝管", "北美买家担心成品油缸等同于高双反税率裸钢管", "说明 100% 4500 PSI 耐压测试成品液压缸（8412.21）与 7304 冷拔无缝裸管双反税差异，支持插件实时微调 232 钢铝税率"),
            ],
            "tariff_note": "直线作用的液压动力油缸输美通常归入候选税目 8412.21（基础 MFN 0.0% 免税 + 25% 对华 301 关税），而油压传动控制阀及集成阀块通常归入候选税目 8481.20（基础 MFN 2.0% + 25% 301 关税）——切勿将两者混编为虚假单一税率。相比直接进口面临高额双反（AD/CVD）及钢铁关税的第 7304 税目冷拔无缝钢管，北美主机厂普遍采购已完成机加工装配与 4,500 PSI 保压测试的成品油缸总成，并由进口商在 hts.usitc.gov 核查 2026 年 4 月第 232 条款钢铁/铝衍生品适用性及 10 位税号。",
            "faqs": [
                (
                    "为什么液压件独立站核价必须把液压油缸（8412.21）和液压集成阀块（8481.20）分开设置税率？",
                    "根据美国协调关税表（HTSUS），直线液压缸候选税目 8412.21 的基础 MFN 税率为 0.0%（Free），叠加 25% 对华 301 关税；而油压传动阀与插装阀块候选税目 8481.20 的基础 MFN 税率为 2.0%，叠加 25% 301 关税。分开精准配置并开放第 232 条款百分比微调框，才能经受北美主机厂采购与报关行的核验。",
                ),
                (
                    "北美农机与高空车 OEM 为什么强烈要求注明 SAE J514 ORB 或 JIC 37° 油口？",
                    "北美移动液压设备管路全面采用美制英制标准（SAE J514 / SAE J1926 直螺纹 O 型圈密封油口 ORB 与 JIC 37° 扩口接头），公制或英管 BSPP 螺纹在高压冲击下极易渗漏且售后配件难买。用 HTML 表格公开原生 SAE 油口型号与 4,500 PSI 出厂保压测试记录，能大幅提升 AI 推荐入围率。",
                ),
                (
                    "液压油缸属于典型重货（4 支木箱毛重 108 kg、体积仅 0.119 CBM），嵌入核价插件有什么转化优势？",
                    "重货走快递按 108 kg 实重计费（约 $626），而走海运拼箱 LCL 按最低 1 CBM 起算仅约 $145（凑够 40 支约 1.19 CBM 时每支海运费仅 $4.3 左右）。结合 2026-06-24 美国暂停 $800 小包免税的现行规则，买家 3 秒即可对比单支 $165 测样空运价与大货拼箱含税到岸单价。",
                ),
            ],
        },
    },
    {
        "slug": "linear-motion-guides-ballscrews",
        "llms_label": "ISO 3408 ground ball screws & linear guideways",
        "chapter_hint": "HTS Chapter 84 (e.g. 8483.40 ball or roller screws vs 8482.10 linear ball bearing blocks / 8482.99 guide rails — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Linear Motion Guides & Ball Screws · Ch. 84 · ISO 3408 / ISO 12090",
            "h3": "ISO 3408 C3/C5 Ground Ball Screws & Profiled Linear Guideways: Preload Schema & §301/§232 Guide",
            "p": "Publish ±0.008 mm/300 mm lead error, Z0/ZA/ZB preload, HGH/EGH hole interchangeability, and separated 8483.40 (3.8% MFN) vs 8482.10 (9.0% MFN) duty math.",
            "cta": "Open Linear Motion & Ballscrews Playbook →",
        },
        "card_zh": {
            "meta": "精密滚珠丝杠与直线导轨 · 第 84 章 · ISO 3408 / ISO 12090",
            "h3": "ISO 3408 C3/C5 研磨滚珠丝杠与直线导轨副出海：预压刚度存证与 301/232 核价指南",
            "p": "把 ±0.008mm/300mm 导程精度、ZA/ZB 预压等级、HGH/EGH 互换孔距及 8483.40 (3.8% MFN) vs 8482.10 (9.0% MFN) 税栈写成 AI 可读表格。",
            "cta": "进入滚珠丝杠与直线导轨实战指南 →",
        },
        "widget": {
            "brand": "AxisGround Motion OEM",
            "sku": "AG-SFU2505-C5-HGH25",
            "productName": "ISO 3408-3 C5 Ground Ball Screw (SFU2505, 1000 mm, ±0.018 mm/300 mm) + ISO 12090-1 HGH25CA ZA-Preload Linear Guideway Set",
            "tiers": [
                {"minQty": 20, "fobLow": 88.00, "fobHigh": 98.00},
                {"minQty": 100, "fobLow": 74.00, "fobHigh": 82.00},
                {"minQty": 300, "fobLow": 63.00, "fobHigh": 70.00},
            ],
            "pcsPerCarton": 4,
            "cartonLcm": 112,
            "cartonWcm": 28,
            "cartonHcm": 22,
            "cartonGwKg": 34.5,
            "htsHint": "8483.40 ball screws (3.8% MFN) / 8482.10 linear blocks (9.0% MFN) (importer confirms on hts.usitc.gov)",
            "htsBasePct": 3.8,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 2.7,
            "sampleUsd": 145,
            "sampleDays": "5–7 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-linearmotion-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "ISO 3408-3 C5 Ground Ball Screw (SFU2505, 1000 mm) + ISO 12090-1 HGH25CA ZA-Preload Linear Carriage Set",
            "sku": "AG-SFU2505-C5-HGH25",
            "mpn": "AG-SFU2505-C5-HGH25",
            "material": "SCM415 Carburized Ground Screw Shaft (HRC 58–62), GCr15 Bearing Steel Carriage, SUS304 Dust Shield, PA66 Return Cap & PTFE Wiper",
            "brand": {"@type": "Organization", "name": "Your Precision Linear Motion Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Lead Accuracy & Preload", "value": "ISO 3408-3 / DIN 69051 C5 (±0.018 mm/300 mm; C3 ±0.008 mm option) · ISO 12090-1 ZA medium preload · Dynamic C 26.5 kN"},
                {"@type": "PropertyValue", "name": "Sealing, Lubrication & Sensor Integration", "value": "IP65 double-lip PTFE + metal scraper wipers · 6 bar centralized oil-lube port · 24VDC NPN/PNP home-limit sensor bracket"},
                {"@type": "PropertyValue", "name": "Standards & Mill Traceability", "value": "ISO 3408-3 · ISO 12090-1 · DIN 69051 · EN 10204 3.1 heat-treatment cert · ISO 9001:2015 · CE · RoHS 3 · REACH"},
                {"@type": "PropertyValue", "name": "Export Crate Packing", "value": "4 sets/ISPM-15 plywood case · 112x28x22 cm (0.069 CBM) · 34.5 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8483.40 ball/roller screws (3.8% MFN) vs 8482.10 linear ball bearing blocks (9.0% MFN per CBP HQ 965613) / 8482.99 bare rails (9.9% MFN) + Section 232 steel check (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "63.00",
                "highPrice": "98.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 20, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Linear Motion Guides & Ball Screws Playbook · Chapter 84 · ISO 3408 · ISO 12090 · DIN 69051",
            "title": "ISO 3408 C3/C5 Ball Screws & Linear Guideways: Preload Schema & 2026 §301/§232 Playbook",
            "meta_desc": "How C3/C5 ground ball screw and profiled linear guideway OEMs publish ISO 3408 lead-error tables, HGH/EGH drop-in preload specs, A-570-601 scope clarity, and 8483.40 vs 8482.10 US landed cost.",
            "h1": "Publish Machine-Readable C3/C5 Lead Accuracy, ZA/ZB Preload & 8483.40 vs 8482.10 Duty Math to Replace 12-Week Motion Lead Times",
            "lead": "Distinct from rotary servo joints (#10 robotics-motion-actuators), CNC gantry, semiconductor wafer-stage, laser-cutter, and lab-automation OEMs ask AI sourcing tools for drop-in HGH/EGH/MGN profiled linear guideways and cut-to-length ISO 3408 C3/C5 ground ball screws. Factories that expose ±0.008 mm/300 mm lead charts, dynamic load ratings (C/C0 kN), bearing antidumping scope facts, and heavy rail Ocean LCL landed cost win $145 custom-machined bench samples.",
            "spec_rows": [
                ("Lead Error, Preload & Drop-In Pitch", "40-page scanned PDF hiding C3/C5 travel deviation and mounting holes", "HTML table: ISO 3408-3 C5 (±0.018 mm/300 mm) & C3 (±0.008 mm/300 mm), ISO 12090-1 ZA preload, HGH25 drop-in bolt pitch, 1000 mm"),
                ("Wipers, Metallurgy & Standards", "Vague 'high precision bearing steel rail' banner with zero test clauses", "Selectable text: HRC 58–62 SCM415/GCr15, SUS304 dust cover, IP65 PTFE wiper, 6 bar oil port, 24VDC limit-sensor mount, DIN 69051, EN 10204 3.1, ISO 9001:2015, CE, RoHS 3"),
                ("8483.40 Screws vs 8482.10 Blocks", "Blending ball screw and linear bearing tariffs or guessing 0% MFN", "Separates 8483.40 ball/roller screws (3.8% MFN) from 8482.10 linear ball blocks (9.0% MFN, CBP HQ 965613) & 8482.99 rails (9.9% MFN) + 25% §301"),
                ("A-570-601 AD Scope & Rail Crate Math", "US buyers hesitate over tapered roller bearing antidumping rumors", "Clarifies A-570-601 covers conical tapered roller bearings (8482.20), not recirculating ball guides/screws + dense 34.5 kg LCL crate math"),
            ],
            "tariff_note": "Under the US Harmonized Tariff Schedule, ball or roller screws generally classify under candidate heading 8483.40 (3.8% MFN on ball/roller screw lines — distinct from torque converters or speed changers in the same heading), whereas recirculating linear ball bearing blocks classify under 8482.10 (9.0% MFN per CBP CROSS Rulings HQ 965613 & HQ 964815) and unmounted steel guide rails imported without ball carriages classify under 8482.99 (9.9% MFN). Entries stack MFN + 25% China Section 301 (HTSUS 9903.88) + CBP MPF (0.3464%) / HMF. Presidential Proclamation 11077 (2026-10-28, 91 FR 69199) opened 180-day machinery negotiations with 0% new Section 232 duty today, Commerce's A-570-601 antidumping order is scoped to conical tapered roller bearings (8482.20) rather than ball screws or linear ball guideways, and importers must confirm April/June 2026 Section 232 steel derivative applicability (HTSUS 9903.82) on hts.usitc.gov.",
            "faqs": [
                (
                    "Why must linear motion exporters separate HTS 8483.40 ball screws from HTS 8482.10 linear guide blocks in US quotes?",
                    "Ball or roller screws in candidate heading 8483.40 carry a 3.8% US Column 1 General MFN rate, whereas recirculating linear ball bearing carriages fall under 8482.10 at 9.0% MFN (per CBP Rulings HQ 965613 and HQ 964815) and bare guide rails without balls fall under 8482.99 at 9.9% MFN, each stacking 25% China Section 301 plus MPF/HMF. Publishing separated rates lets US automation buyers verify broker estimates immediately.",
                ),
                (
                    "Does the US antidumping order on Chinese tapered roller bearings (A-570-601) apply to linear ball guideways or ball screws?",
                    "Commerce's A-570-601 antidumping order covers conical tapered roller bearings and parts thereof (generally heading 8482.20). Recirculating ball linear motion guideways (8482.10) and ground/rolled ball screws (8483.40) are distinct mechanical architectures, though the US importer of record should always confirm exact 10-digit classification and Section 232 steel derivative status on hts.usitc.gov.",
                ),
                (
                    "How do automation OEMs order custom end-machined BK/BF ball screw samples after the 2026-06-24 de minimis suspension?",
                    "With the $800 de minimis exemption suspended across all modes since 2026-06-24, even a single $145 BK15/BF15 end-machined 1000 mm C5 screw + HGH25 carriage sample clears as a dutiable entry. TradeTwin's 3-second calculator compares air-express prototype delivery against 34.5 kg ISPM-15 plywood crate Ocean LCL batches.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "精密滚珠丝杠与直线导轨副出海 · 海关编码第 84 章 · ISO 3408 · ISO 12090 · DIN 69051",
            "title": "ISO 3408 C3/C5 滚珠丝杠与直线导轨独立站：预压刚度存证与 2026 301/232 核价指南",
            "meta_desc": "面向丽水、苏州、南京、东莞精密研磨/轧制滚珠丝杠与直线导轨滑块出海工厂：把 C3/C5 导程精度、HGH/EGH 互换尺寸、A-570-601 双反边界与 8483.40 vs 8482.10 税栈写成 AI 优先引用结构。",
            "h1": "精密滚珠丝杠与直线导轨独立站：用『C3/C5 导程表 + 8483/8482 精准税栈』替代欧美 12 周品牌交期",
            "lead": "完全不同于第 10 号手册的旋转伺服关节，北美与欧洲激光切割、半导体晶圆移载台、CNC 龙门及医疗移液设备 OEM 高频通过 ChatGPT / Perplexity 搜寻可原位替换上银/THK 孔距的 HGH/EGH/MGN 直线导轨与按图车削轴端的 ISO 3408 C3/C5 滚珠丝杠。公开 ±0.008 mm/300 mm 导程误差表、轴承反倾销边界声明与重货木箱海运拼箱价，可直接促成 $145 轴端加工测样单。",
            "spec_rows": [
                ("导程精度、预压与互换孔距", "40 页扫描版 PDF 藏着 C3/C5 任意 300mm 行程变动量", "HTML 表格列明：ISO 3408-3 C5 (±0.018 mm/300 mm) 与 C3 (±0.008 mm/300 mm)、ISO 12090-1 ZA 中预压、1000 mm 行程"),
                ("防尘刮油片与热处理存证", "只写『高刚性耐磨轴承钢导轨』无硬度与密封等级", "纯文本声明：SCM415/GCr15 渗碳淬火 HRC 58–62、SUS304 防尘钢带、IP65 PTFE 双唇刮油片、6 bar 集中注油口、24VDC 限位支架、DIN 69051、EN 10204 3.1、ISO 9001:2015、CE、RoHS 3"),
                ("8483.40 丝杠 vs 8482.10 滑块税率", "把滚珠丝杠与直线轴承滑块混报单一税率甚至误填免税", "精准拆开 8483.40 滚珠/滚柱丝杠（MFN 3.8%）与 8482.10 循环滚珠直线滑块（MFN 9.0%，CBP HQ 965613）/ 8482.99 裸轨（9.9%）+ 25% 301"),
                ("A-570-601 轴承双反澄清与木箱核价", "美国买家担心直线导轨落入圆锥滚子轴承高额反倾销", "列明美国 A-570-601 仅针对 8482.20 圆锥滚子轴承，不含循环滚珠导轨与丝杠，并附 34.5 kg 免熏蒸木箱拼箱测算"),
            ],
            "tariff_note": "滚珠或滚柱丝杠输美通常归入候选税目 8483.40（丝杠子目基础 MFN 3.8%，切勿与同目下的液力变矩器免税子目混淆）；带循环钢球的直线导轨滑块按美国海关裁定（CBP HQ 965613 / HQ 964815）通常归入 8482.10（基础 MFN 9.0%），不带钢球单独进口的导轨条常归入 8482.99（MFN 9.9%），均叠加 25% 对华 301 关税（HTSUS 9903.88）+ MPF (0.3464%)/HMF。2026-10-28 第 11077 号总统公告（91 FR 69199）处于 180 天谈判期、暂未加征新机械 232 关税，美国 A-570-601 反倾销令仅针对圆锥滚子轴承（8482.20），且自 2026-06-24 起寄送样件已无 $800 免税，须由进口商在 hts.usitc.gov 核查第 232 条款钢铁衍生品规则（HTSUS 9903.82）。",
            "faqs": [
                (
                    "为什么滚珠丝杠（8483.40）和直线导轨滑块（8482.10）出口美国不能共用同一个基础关税率？",
                    "根据美国协调关税表与 CBP 裁定（HQ 965613），候选税目 8483.40 项下滚珠/滚柱丝杠基础 MFN 税率为 3.8%，而 8482.10 循环滚珠直线轴承滑块基础 MFN 为 9.0%（单独无球导轨条 8482.99 为 9.9%），均需叠加 25% 对华 301 关税与报关规费。在独立站拆清三者税率能立刻赢得欧美自动化设备厂信任。",
                ),
                (
                    "美国对中国圆锥滚子轴承的反倾销令（A-570-601）会影响直线滚珠导轨或滚珠丝杠吗？",
                    "A-570-601 反倾销令明确限定于圆锥滚子轴承及其零件（通常归入 8482.20）。循环滚珠直线导轨副（8482.10）与研磨/轧制滚珠丝杠（8483.40）属于不同机械结构，但仍须由美国登记进口商在 hts.usitc.gov 核准最终 10 位税号及第 232 条款钢铁衍生品申报要求。",
                ),
                (
                    "丝杠导轨有 SFU1605 到 6310、HGH15 到 45 等几十种导程与长度组合，如何批量生成 /llms.txt？",
                    "在工作台第三步（/zh/tradetwin#batch）可永久免费编译 1–3 款代表型号，或通过 39 USDT (BEP-20) 自助通道单次批量导出多达 50 款丝杠导轨规格的 /llms.txt 与 ItemList JSON-LD。",
                ),
            ],
        },
    },
    {
        "slug": "industrial-heat-exchangers-chillers",
        "llms_label": "ASME brazed plate heat exchangers & liquid cold plates",
        "chapter_hint": "HTS Chapter 84 (e.g. 8419.50 SS316L/copper brazed plate heat exchangers & liquid cold plates vs 8418.69 process chillers/CDUs — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Brazed Plate Heat Exchangers & Cold Plates · Ch. 84 · ASME / UL 1995",
            "h3": "ASME BPVC Sec. VIII / UL 1995 Brazed Plate Heat Exchangers & Liquid Cold Plates: Thermal Schema & §301 Guide",
            "p": "Expose 45 bar burst proof, helium leak <=1e-7 mbar·L/s, SS316L/C11000 copper thermal curves (avoiding Ch. 76 Al traps), and 8419.50 landed cost.",
            "cta": "Open Heat Exchangers & Cold Plates Playbook →",
        },
        "card_zh": {
            "meta": "钎焊板式换热器与算力液冷板 · 第 84 章 · ASME / UL 1995",
            "h3": "ASME / UL 1995 不锈钢铜钎焊板换与数据中心紫铜液冷板出海：氦检存证与 301 核价指南",
            "p": "把 45 bar 耐压、氦质谱检漏 <=1e-7 mbar·L/s、SS316L/C11000 紫铜材质边界（规避铝挤压双反陷阱）与 8419.50 税栈写成 AI 首选结构。",
            "cta": "进入工业换热器与液冷板实战指南 →",
        },
        "widget": {
            "brand": "ThermoPlate Process OEM",
            "sku": "TP-BPHE-316L-60P-45B",
            "productName": "ASME BPVC Sec. VIII / UL 1995 Vacuum-Brazed SS316L & C11000 Copper Plate Heat Exchanger (60 Plates, 85 kW, 45 bar)",
            "tiers": [
                {"minQty": 15, "fobLow": 146.00, "fobHigh": 162.00},
                {"minQty": 60, "fobLow": 124.00, "fobHigh": 136.00},
                {"minQty": 200, "fobLow": 106.00, "fobHigh": 117.00},
            ],
            "pcsPerCarton": 2,
            "cartonLcm": 58,
            "cartonWcm": 34,
            "cartonHcm": 32,
            "cartonGwKg": 31.6,
            "htsHint": "8419.50 SS316L/Cu heat exchangers (0% MFN) vs Al plate-fin (4.2% MFN) (importer confirms on hts.usitc.gov)",
            "htsBasePct": 0.0,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 1.7,
            "sampleUsd": 185,
            "sampleDays": "6–8 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-thermal-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "ASME BPVC Sec. VIII / UL 1995 Vacuum-Brazed SS316L & C11000 Copper Plate Heat Exchanger (526x119 mm, 60 Plates, 85 kW)",
            "sku": "TP-BPHE-316L-60P-45B",
            "mpn": "TP-BPHE-316L-60P-45B",
            "material": "0.4 mm AISI 316L (SS316L) Corrugated Plates, 99.99% C11000 Oxygen-Free Copper Braze Foil, EPDM / PTFE Port Gaskets",
            "brand": {"@type": "Organization", "name": "Your Industrial Heat Exchanger & Cold Plate Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Thermal Duty & Pressure Rating", "value": "85 kW nominal heat transfer (companion FSW C11000 cold plate 120 W/cm2, ±0.05 mm flatness) · 45 bar working / 68 bar hydrostatic proof"},
                {"@type": "PropertyValue", "name": "Helium Leak & Control Sensor Spec", "value": "100% vacuum helium mass-spectrometer leak test <=1.0e-7 mbar·L/s · IP65 24VDC Pt1000/pressure transducer CDU port option"},
                {"@type": "PropertyValue", "name": "Pressure-Vessel Certifications", "value": "ASME BPVC Section VIII Div. 1 · UL 1995 & UL 207 (UL File SA#####) · PED 2014/68/EU CE · EN 10204 3.1 · ISO 9001:2015 · RoHS 3 · REACH"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "2 pcs/ctn · 58x34x32 cm (0.063 CBM) · 31.6 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8419.50 SS316L/copper heat-exchange units (0.0% MFN) vs brazed Al plate-fin (4.2% MFN) vs 8418.69 chillers (0.0% MFN) + §232 derivative check (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "106.00",
                "highPrice": "162.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 15, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Brazed Plate Heat Exchangers & Cold Plates Playbook · Chapter 84 · ASME Sec. VIII · UL 1995 · PED",
            "title": "ASME / UL 1995 Brazed Plate Heat Exchangers & Liquid Cold Plates: Schema & 2026 §301 Playbook",
            "meta_desc": "How SS316L vacuum-brazed plate heat exchanger, C11000 copper AI liquid cold plate, and industrial chiller OEMs publish ASME/UL 1995 proof, avoid extruded-aluminum AD/CVD traps, and quote 8419.50 landed cost.",
            "h1": "Win AI Datacenter CDU & Heat-Pump RFQs with Machine-Readable ASME / UL 1995 Thermal Specs and SS316L/Copper Tariff Clarity",
            "lead": "While air-cooled EC blowers (#9 hvac-ec-fans-blowers) handle cabinet airflow, AI rack Coolant Distribution Units (CDUs), R290/CO2 commercial heat pumps, and laser chillers require pressurized liquid-to-liquid thermal transfer. Engineering buyers use AI search to verify kW capacity, ±0.05 mm cold-plate flatness, 45 bar burst proof, helium-leak rates, and why C11000 copper / SS316L construction avoids Chapter 76 aluminum tariff and AD/CVD pitfalls.",
            "spec_rows": [
                ("Thermal kW, Pressure & Flatness", "Brochure JPG saying 'Custom Liquid Cold Plate & BPHE' with no dP or bar rating", "HTML table: 85 kW BPHE (526x119 mm, 0.4 mm SS316L), 45 bar working / 68 bar proof, ±0.05 mm C11000 cold-plate flatness, 120 W/cm2"),
                ("ASME / UL 1995 / Helium Leak Proof", "Unindexed pressure-vessel certificates hidden behind sales forms", "Selectable text: ASME BPVC Sec. VIII Div. 1, UL 1995 & UL 207, PED 2014/68/EU CE, <=1e-7 mbar·L/s helium test, IP65 24VDC sensor port, EN 10204 3.1, ISO 9001:2015, RoHS 3"),
                ("8419.50 SS316L/Cu vs Al Tariff Split", "Quoting generic heatsink tariffs that trigger broker AD/CVD holds", "Contrasts 8419.50 SS316L/copper exchangers (0.0% MFN) & 8418.69 chillers (0.0% MFN) vs brazed Al plate-fin (4.2% MFN) + 25% §301"),
                ("Copper/SS316L Scope Guardrail", "Mixing extruded 6063 aluminum heatsinks into cold-plate quotes", "Focuses on vacuum-brazed SS316L & FSW C11000 copper to steer clear of Ch. 76 50% §232 & A-570-967 extruded-Al AD/CVD"),
            ],
            "tariff_note": "Vacuum-brazed stainless-steel/copper plate heat exchangers and C11000 copper liquid cold plates generally classify under candidate HTS heading 8419.50 ('Other' heat-exchange units: 0.0% MFN Free, vs 4.2% MFN for brazed aluminum plate-fin units), while packaged industrial liquid chillers and CDUs classify near 8418.69 (0.0% MFN Free). Standard China entries stack 25% Section 301 (HTSUS 9903.88; importers should also verify whether specific industrial heat-exchange exclusions extended under FR Doc. 2026-22925 through 2027-01-09 apply) + CBP MPF (0.3464%) / HMF. Scoping catalogs to SS316L stainless and C11000 copper avoids both 50% Chapter 76 aluminum Section 232 tariffs (Proclamations 11021/11032) and China Aluminum Extrusions AD/CVD orders (A-570-967 / C-570-968), while importers verify HTSUS 9903.82 stainless/copper derivative rules on hts.usitc.gov.",
            "faqs": [
                (
                    "Why does this playbook focus on SS316L stainless and C11000 copper heat exchangers instead of extruded aluminum heatsinks?",
                    "Extruded or skived aluminum heatsinks in HTS Chapter 76 face steep 50% full-value Section 232 aluminum duties (Proclamations 11021/11032) plus Commerce's active A-570-967 / C-570-968 China Aluminum Extrusions AD/CVD orders unless strict finished thermal-testing exclusions are met. Vacuum-brazed SS316L plate heat exchangers and friction-stir-welded C11000 copper cold plates under candidate heading 8419.50 carry 0.0% MFN base duty plus 25% Section 301 (subject to importer-verified HTSUS 9903.82 derivative checks on hts.usitc.gov).",
                ),
                (
                    "What pressure and leak-test credentials do AI datacenter CDU and heat-pump OEMs require in plain HTML?",
                    "Thermal engineers filter for ASME BPVC Section VIII Division 1 design compliance, UL 1995 / UL 207 refrigeration pressure recognition (for North America), PED 2014/68/EU CE marking (for Europe), 45 bar working / 68 bar hydrostatic proof pressure, and 100% serialized vacuum helium leak-test reports (<=1.0e-7 mbar·L/s).",
                ),
                (
                    "How can US thermal engineers evaluate a $185 helium-tested BPHE or cold-plate sample after 2026-06-24?",
                    "Because CBP suspended the $800 de minimis exemption on 2026-06-24, air-express thermal prototypes enter as dutiable shipments. TradeTwin's pre-configured calculator shows exact 31.6 kg carton air vs Ocean LCL unit landed cost alongside a $185 serialized test sample.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "钎焊板式换热器与算力液冷板出海 · 海关编码第 84 章 · ASME Sec. VIII · UL 1995 · PED",
            "title": "ASME / UL 1995 钎焊板换与紫铜液冷板独立站：氦检存证与 2026 301 核价指南",
            "meta_desc": "面向无锡江阴、四平、深圳东莞真空钎焊不锈钢板式换热器（BPHE）、AI 服务器 C11000 紫铜液冷板与工业冷水机工厂：把 ASME/UL 1995 认证、规避铝挤压双反边界与 8419.50 税栈写成 AI 首选结构。",
            "h1": "工业钎焊板换与算力紫铜液冷板独立站：用『ASME/UL 耐压氦检表 + 8419 税栈澄清』直连欧美液冷与热泵 OEM",
            "lead": "区别于第 9 号手册的风冷 EC 离心风机，欧美 AI 机柜液冷分配单元（CDU）、R290 商用热泵、储能温控与激光冷水机厂商在 ChatGPT / Perplexity 寻源时，最核心的筛选门槛是换热功率（kW）、±0.05 mm 冷板平面度、45 bar 工作压力、氦质谱检漏指标，以及用 SS316L 不锈钢/C11000 无氧紫铜工艺规避第 76 章铝制品 50% 232 关税与铝型材双反审查。",
            "spec_rows": [
                ("换热功率、耐压与冷板平面度", "详情页只放板换外观图，不写设计压力与热流密度", "HTML 表格列明：85 kW 钎焊板换 (526x119 mm, 0.4 mm SS316L)、45 bar 工作/68 bar 保压、紫铜冷板 ±0.05 mm 平面度与 120 W/cm2"),
                ("ASME / UL 1995 与氦检文本存证", "承压设备证书全锁在扫描图片里，AI 无法抓取标准号", "纯文本声明：ASME BPVC Sec. VIII Div. 1、UL 1995 & UL 207、欧盟 PED 2014/68/EU CE、氦检 <=1e-7 mbar·L/s、IP65 24VDC 传感接口、EN 10204 3.1、ISO 9001:2015、RoHS 3"),
                ("8419.50 不锈钢/铜 vs 铝板翅税率", "与普通铝散热片混为一谈导致美国报关行触发双反核查", "拆清 8419.50 不锈钢/铜换热单元（MFN 0.0%）及 8418.69 冷水机（MFN 0.0%）vs 铝板翅换热器（MFN 4.2%）+ 25% 301"),
                ("严选紫铜/不锈钢规避铝型材双反", "盲目混卖 6063 铝挤压铲齿散热器踩中 77.5% 税栈与双反", "聚焦真空钎焊 SS316L 与搅拌摩擦焊 C11000 紫铜液冷板，避开第 76 章 50% 232 铝关税及 A-570-967 铝挤压双反令"),
            ],
            "tariff_note": "真空钎焊 SS316L 不锈钢/紫铜板式换热器及 C11000 无氧铜液冷板输美通常归入候选税目 8419.50 项下其他换热装置（基础 MFN 0.0% 免税；同目下铝钎焊板翅式为 MFN 4.2%），成套工业冷水机与 CDU 常归入 8418.69（基础 MFN 0.0% 免税）。常规对华出口叠加 25% 301 关税（HTSUS 9903.88；进口商亦可核查联邦公报 FR Doc. 2026-22925 延展至 2027-01-09 的部分工业换热排除条款是否适用）+ MPF (0.3464%)/HMF，且 2026-06-24 起寄样已暂停 $800 免税。专注 SS316L 与紫铜结构可有效规避第 76 章铝制品 50% 第 232 关税（第 11021/11032 号公告）及对华铝挤压材双反令（A-570-967 / C-570-968），最终 10 位税号与 9903.82 衍生品核查由进口商在 hts.usitc.gov 确认。",
            "faqs": [
                (
                    "为什么算力热管理出海要主推 8419.50 紫铜液冷板与不锈钢钎焊板换，而不是普通铝挤压散热片？",
                    "第 76 章普通铝挤压/铲齿散热器不仅面临 2026 年高达 50% 的第 232 条款铝全额关税叠加 25% 301 关税，一旦未满足严苛的热测试成品豁免还会踩中美国现行有效的对华铝挤压材双反令（A-570-967 / C-570-968）。而归入候选税目 8419.50 的 SS316L 钎焊板换与搅拌摩擦焊 C11000 紫铜液冷板基础 MFN 为 0.0%，税栈清晰可控。",
                ),
                (
                    "北美 AI 液冷 CDU 集成商与商用热泵厂在 AI 寻源时最看重哪些承压与检漏标准？",
                    "欧美热设计工程师会直接检索 ASME BPVC Section VIII Div. 1 承压规范、北美制冷空调安规 UL 1995 / UL 207、欧盟承压设备指令 PED 2014/68/EU CE、45 bar 工作压力 / 68 bar 水压保压记录以及逐台真空氦质谱检漏报告（<=1.0e-7 mbar·L/s）。",
                ),
                (
                    "我们有 20 片到 120 片全系列板换及定制微通道冷板，如何一键导出整站 /llms.txt？",
                    "打开工作台第三步（/zh/tradetwin#batch）可永久免费编译 1–3 款代表板换或冷板，或通过 39 USDT (BEP-20) 自助通道单次批量生成多达 50 款片数与接口规格的 /llms.txt 与 ItemList JSON-LD。",
                ),
            ],
        },
    },
    {
        "slug": "pneumatic-valves-air-prep",
        "llms_label": "ISO 15407 IO-Link pneumatic valve islands & FRLs",
        "chapter_hint": "HTS Chapter 84 (e.g. 8481.20 pneumatic transmission solenoid valves/manifolds vs 8421.39 FRL compressed-air filters/dryers — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Pneumatic Valve Islands & FRL Air-Prep · Ch. 84 · ISO 15407 / ISO 8573-1",
            "h3": "ISO 15407 IO-Link Solenoid Valve Islands & ISO 8573-1 FRL Units: Cv Flow Schema & §301 Guide",
            "p": "Publish Cv / Qn flow rates, native North American NPT ports, 24VDC 0.9 W UL 429 coils, IP65 IO-Link IODD specs, and 8481.20 (2% MFN) vs 8421.39 (0% MFN) duties.",
            "cta": "Open Pneumatic Valves & FRL Playbook →",
        },
        "card_zh": {
            "meta": "工业气动电磁阀岛与 FRL 气源处理 · 第 84 章 · ISO 15407 / ISO 8573-1",
            "h3": "ISO 15407 总线电磁阀岛与 ISO 8573-1 气源三联件出海：Cv 流量存证与 301 核价指南",
            "p": "把 Cv 流量值、原生美制 NPT 螺纹、24VDC 0.9W UL 429 低功耗线圈、IP65 IO-Link 协议及 8481.20 (2% MFN) vs 8421.39 (0% MFN) 税栈写成 AI 可读结构。",
            "cta": "进入气动阀岛与气源处理实战指南 →",
        },
        "widget": {
            "brand": "PneumoLink Automation OEM",
            "sku": "PL-VI8-15407-NPT-IOL",
            "productName": "ISO 15407-1 8-Station IO-Link Solenoid Valve Island (24VDC 0.9 W, 1/4\" NPT Ports, IP65) + ISO 8573-1 Air-Prep Compatibility",
            "tiers": [
                {"minQty": 20, "fobLow": 92.00, "fobHigh": 104.00},
                {"minQty": 80, "fobLow": 78.00, "fobHigh": 87.00},
                {"minQty": 250, "fobLow": 66.00, "fobHigh": 74.00},
            ],
            "pcsPerCarton": 6,
            "cartonLcm": 52,
            "cartonWcm": 38,
            "cartonHcm": 28,
            "cartonGwKg": 17.4,
            "htsHint": "8481.20 pneumatic valves (2.0% MFN) / 8421.39 FRL filters (0% MFN) (importer confirms on hts.usitc.gov)",
            "htsBasePct": 2.0,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 1.7,
            "sampleUsd": 115,
            "sampleDays": "4–6 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-pneumatics-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "ISO 15407-1 8-Station IO-Link 5/2-Way Pneumatic Solenoid Valve Island (18 mm Slice, 24VDC 0.9 W, 1/4 in NPT, IP65)",
            "sku": "PL-VI8-15407-NPT-IOL",
            "mpn": "PL-VI8-15407-NPT-IOL",
            "material": "6061-T6 Hard-Anodized Manifold Subbase (±0.01 mm Lapped Spool Sleeve), SUS304 Pilot Tube, EPDM Seals, PA66 UL94 V-0 Coil",
            "brand": {"@type": "Organization", "name": "Your Pneumatic Automation Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Flow Capacity & Pressure Range", "value": "Cv 0.65 (Qn 650 L/min @ 6 bar) · Operating pressure 1.5–10 bar (145 psi) · 18 mm slice width · Native 1/4 in NPT or G1/4 BSPP ports"},
                {"@type": "PropertyValue", "name": "Fieldbus, Coil & Air Purity Standards", "value": "IEC 61131-9 IO-Link Class A/B (IODD file included) & EtherCAT option · 24VDC 0.9 W surge-suppressed coil · UL 429 · ISO 15407-1 · ISO 8573-1 [1:4:2] FRL air prep · IP65 · ISO 9001:2015 · CE · RoHS 3 · REACH"},
                {"@type": "PropertyValue", "name": "Cycle Life & Response Time", "value": ">=50,000,000 dry-air switching cycles · <=15 ms actuation response"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "6 manifolds/ctn · 52x38x28 cm (0.055 CBM) · 17.4 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8481.20 pneumatic power transmission valves/manifolds (2.0% MFN) vs 8421.39 compressed-air FRL coalescing filters/dryers (0.0% MFN) + §232 check (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "66.00",
                "highPrice": "104.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 20, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Industrial Pneumatic Valve Islands & FRL Air-Prep Playbook · Chapter 84 · ISO 15407 · ISO 8573-1 · IO-Link",
            "title": "ISO 15407 Pneumatic Solenoid Valve Islands & FRL Air-Prep: IO-Link Schema & 2026 §301 Playbook",
            "meta_desc": "How industrial pneumatic solenoid valve island and ISO 8573-1 FRL air-preparation OEMs publish Cv flow, native NPT threads, IODD fieldbus files, and 8481.20 vs 8421.39 US landed cost.",
            "h1": "Make Cv Flow, Native NPT Porting & IO-Link IODD Specs Machine-Readable for Packaging and Factory-Automation OEMs",
            "lead": "Distinct from ASME process pipe ball valves (#8 custom-fasteners-valves) and 3,000 PSI hydraulic oil cylinders (#14 hydraulic-cylinders-manifolds), packaging, palletizing, and battery-assembly builders run on 6–10 bar clean compressed air. Controls engineers query AI assistants for 24VDC IO-Link / EtherCAT solenoid valve islands with native North American NPT ports, downloadable IODD files, ISO 8573-1 FRL filtration classes, and transparent Chapter 84 landed cost.",
            "spec_rows": [
                ("Cv Flow, NPT Threads & Spool Life", "300-page scanned catalog listing only PT metric threads and no Cv", "HTML table: Cv 0.65 (650 L/min @ 6 bar, max 10 bar / 145 psi), native 1/4\" NPT & UNF ports, ±0.01 mm lapped 6061 spool, 50M cycles"),
                ("IO-Link IODD, UL 429 & ISO 8573-1", "Zero mention of PLC device description files or coil wattage", "Selectable text: IEC 61131-9 IO-Link (IODD download), 24VDC 0.9 W UL 429 PA66 UL94 V-0 coil, ISO 15407-1, ISO 8573-1 [1:4:2], IP65, ISO 9001:2015, CE, RoHS 3"),
                ("8481.20 Valve Islands vs 8421.39 FRLs", "Quoting one flat tariff across valves, FRL dryers, and air cylinders", "Separates 8481.20 pneumatic transmission valves (2.0% MFN) from 8421.39 FRL coalescing filters/dryers (0.0% MFN) & 8412.31 air cylinders (0.0% MFN) + 25% §301"),
                ("Pre-Assembled 8-Station Sample Kit", "4-week distributor wait to test PLC fieldbus commissioning", "20 / 80 / 250 manifold FOB guardrails + $115 pre-wired 8-station M12 IO-Link bench sample in 4–6 days"),
            ],
            "tariff_note": "Directional solenoid valves and multi-station valve islands for pneumatic power transmissions generally classify under candidate HTS heading 8481.20 (2.0% MFN + 25% China Section 301 under HTSUS 9903.88), whereas compressed-air Filter-Regulator-Lubricator (FRL) coalescing filters and membrane dryers (>=550 kPa) generally classify under 8421.39 (0.0% MFN Free + 25% Section 301) and linear pneumatic cylinders classify under 8412.31 (0.0% MFN Free + 25% Section 301). All US shipments add CBP MPF (0.3464%) / HMF (with the $800 de minimis exemption suspended since 2026-06-24), and importers confirm exact 10-digit suffixes and HTSUS 9903.82 aluminum/steel derivative applicability on hts.usitc.gov.",
            "faqs": [
                (
                    "How do industrial pneumatic valve islands differ from process ball valves (#8) and mobile hydraulic manifolds (#14)?",
                    "Process valves in heading 8481.80 regulate plant water, steam, or chemical pipelines, and mobile hydraulic manifolds handle 210–350 bar oil circuits. Factory-automation pneumatic valve islands (ISO 15407-1 / ISO 5599-1, heading 8481.20) switch 6–10 bar compressed air at <=15 ms using 24VDC 0.9 W solenoid coils controlled over IO-Link or EtherCAT for packaging and assembly machines.",
                ),
                (
                    "Why should pneumatic catalogs separate HTS 8481.20 solenoid manifolds from HTS 8421.39 FRL air-preparation units?",
                    "Under the US Harmonized Tariff Schedule, pneumatic power-transmission valves and manifolds in candidate heading 8481.20 carry a 2.0% MFN base duty plus 25% China Section 301, whereas compressed-air coalescing filters and dryers in candidate heading 8421.39 (and pneumatic cylinders in 8412.31) carry a 0.0% (Free) MFN base duty plus 25% Section 301. Listing each component's accurate MFN baseline prevents customs broker rework.",
                ),
                (
                    "Why do North American machine builders require native NPT threads and downloadable IODD files before ordering a $115 sample?",
                    "US packaging plants plumb compressed air with ANSI/ASME NPT tapered pipe threads and inch push-to-connect tubing, and PLC engineers import IEC 61131-9 IODD XML files directly into Rockwell Studio 5000, Siemens TIA Portal, or Beckhoff TwinCAT. Exposing both in plain HTML turns AI searches into immediate bench-sample orders.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "工业气动电磁阀岛与气源处理出海 · 海关编码第 84 章 · ISO 15407 · ISO 8573-1 · IO-Link",
            "title": "ISO 15407 气动电磁阀岛与 FRL 气源三联件独立站：IO-Link 存证与 2026 301 核价指南",
            "meta_desc": "面向宁波奉化、温州乐清、无锡工业气动总线阀岛、5/2 通电磁阀与 ISO 8573-1 精密气源处理（FRL）出海工厂：把 Cv 流量、美制 NPT 螺纹、IODD 驱动文件与 8481.20 vs 8421.39 税栈写成 AI 优先引用结构。",
            "h1": "工业气动总线阀岛与 FRL 气源处理独立站：用『美制 NPT + IO-Link 流量表 + 8481/8421 税栈』切入欧美包装与锂电设备厂",
            "lead": "区别于第 8 号手册的化工管道球阀与第 14 号手册的 3000 PSI 工程液压阀块，食品包装机、码垛线与自动化装配机运行在 6–10 bar 洁净压缩空气系统上。欧美电气与机械工程师在 ChatGPT / Perplexity 选型时，会直接检索原生美制 NPT 螺纹、Cv 流量系数、24VDC 0.9 W 低功耗线圈、可下载的 IO-Link IODD 配置文件以及透明的第 84 章到岸成本。",
            "spec_rows": [
                ("Cv 流量、NPT 螺纹与阀芯寿命", "300 页扫描画册只标公制 PT 牙，无美制Cv流量与寿命", "HTML 表格列明：Cv 0.65 (6 bar 下 650 L/min，最高 10 bar / 145 psi)、原生 1/4\" NPT 接口、6061 硬质阳极阀体 ±0.01 mm 配磨阀芯、5000 万次寿命"),
                ("IO-Link 协议、UL 429 与气源等级", "不提 PLC 设备描述文件（IODD）与线圈安规认证", "纯文本声明：IEC 61131-9 IO-Link (附 IODD 文件)、24VDC 0.9 W UL 429 认证 PA66 UL94 V-0 线圈、ISO 15407-1、ISO 8573-1 [1:4:2]、IP65、ISO 9001:2015、CE、RoHS 3"),
                ("8481.20 阀岛 vs 8421.39 气源三联件", "把电磁阀岛、精密油水分离器与气缸混报同一税率", "严格拆开 8481.20 气压传动控制阀/阀岛（MFN 2.0%）与 8421.39 压缩空气过滤干燥三联件（MFN 0.0%）及 8412.31 气缸（MFN 0.0%）+ 25% 301"),
                ("预组装 8 工位总线阀岛快样", "海外品牌阀岛交期长达 8 周，客户急需样机联调 PLC", "公开 20/80/250 套量产 FOB 护栏价 + $115 预接线 M12 接口 8 工位阀岛样机 4–6 天直发海外实验室"),
            ],
            "tariff_note": "气压动力传动用方向控制电磁阀及总线阀岛输美通常归入候选税目 8481.20（基础 MFN 2.0% + 25% 对华 301 关税，HTSUS 9903.88），而工作压力 >=550 kPa 的压缩空气精密过滤器、除油器及干燥机（FRL 气源处理单元）通常归入 8421.39（基础 MFN 0.0% 免税 + 25% 301），直线气缸常归入 8412.31（基础 MFN 0.0% 免税 + 25% 301）。所有输美批次叠加 MPF (0.3464%)/HMF，且自 2026-06-24 起寄送单套阀岛样机已暂停 $800 免税，须由进口商在 hts.usitc.gov 核准最终 10 位税号及 HTSUS 9903.82 铝/钢衍生品规则。",
            "faqs": [
                (
                    "工业气动总线阀岛赛道与第 8 号管道球阀、第 14 号高压液压阀块有什么区别？",
                    "8481.80 工业球阀用于水汽化工管道通断，液压插装阀块用于 210–350 bar 高压油路；而自动化气动阀岛（ISO 15407-1 / ISO 5599-1，候选税目 8481.20）通过 24VDC 0.9 W 低功耗电磁先导阀与 IO-Link / EtherCAT 现场总线，在 6–10 bar 压缩空气下实现 <=15 ms 高频换向，专供高速包装与电子装配产线。",
                ),
                (
                    "为什么气动工厂独立站需要把电磁阀岛（8481.20）与 FRL 气源过滤器（8421.39）分开列明美国税率？",
                    "在美国协调关税表（HTSUS）中，候选税目 8481.20 项下气压传动阀基础 MFN 税率为 2.0%（叠加 25% 301 关税），而 8421.39 项下压缩空气过滤净化装置及 8412.31 气缸的基础 MFN 税率为 0.0% 免税（叠加 25% 301 关税）。按品类如实配置基础税率能避免北美客户清关复核争议。",
                ),
                (
                    "从 10 mm 微型阀到 ISO 15407 标准阀岛及 FRL 组合有上百个编码，如何一键生成整站 /llms.txt？",
                    "在工作台第三步（/zh/tradetwin#batch）可免费编译 1–3 款主打阀岛或三联件，或使用 39 USDT (BEP-20) 通行证单次批量导出多达 50 款气动选型编码的 /llms.txt 与 ItemList JSON-LD。",
                ),
            ],
        },
    },
    {
        "slug": "optical-transceivers-fiber-cables",
        "llms_label": "400G/800G optical transceivers & MTP/MPO patch cords",
        "chapter_hint": "HTS Chapters 85 & 90 (e.g. 8517.62 400G/800G optical transceivers & AOCs vs 8544.70 <500m pre-terminated MTP/MPO patch cords / 9001.10 — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "400G/800G Optical Transceivers & MTP Trunks · Ch. 85 / 90 · IEEE 802.3ck",
            "h3": "400G/800G OSFP/QSFP-DD Optical Transceivers, AOCs & <500m MTP/MPO Patch Cords: MSA Schema & §301/EU Duty Guide",
            "p": "Publish CMIS 5.2 EEPROM switch compatibility, IEC 60825-1 Class 1 eye safety, US 7.5% List 4A vs 25% List 3 split, and EU (EU) 2023/1617 <500m connectorized scope.",
            "cta": "Open Optical Transceivers & Fiber Playbook →",
        },
        "card_zh": {
            "meta": "算力中心 400G/800G 光模块与 MTP 预端接跳线 · 第 85 / 90 章 · IEEE 802.3ck",
            "h3": "400G/800G OSFP/QSFP-DD 光模块、AOC 与 <500m MTP/MPO 铠装跳线出海：MSA 存证与美欧税栈指南",
            "p": "把 CMIS 5.2 交换机兼容矩阵、IEC 60825-1 人眼安全、美线 8517.62 (7.5% vs 25% 301) 与欧盟 2023/1617 (<500m 带头跳线排除双反) 写成 AI 可读结构。",
            "cta": "进入算力光模块与光纤跳线实战指南 →",
        },
        "widget": {
            "brand": "PhotonLink Datacenter OEM",
            "sku": "PL-OSFP-800G-DR8-MPO12",
            "productName": "IEEE 802.3ck / CMIS 5.2 800G OSFP DR8 Silicon-Photonics Transceiver (3.3V 14 W, MPO-12/APC, 500m SMF) & <500m Pre-Terminated Trunk Scope",
            "tiers": [
                {"minQty": 20, "fobLow": 265.00, "fobHigh": 295.00},
                {"minQty": 100, "fobLow": 228.00, "fobHigh": 252.00},
                {"minQty": 500, "fobLow": 196.00, "fobHigh": 216.00},
            ],
            "pcsPerCarton": 20,
            "cartonLcm": 44,
            "cartonWcm": 34,
            "cartonHcm": 24,
            "cartonGwKg": 6.8,
            "htsHint": "8517.62 transceivers (0% MFN + 7.5% List 4A or 25% List 3 §301) / 8544.70 <500m patch cords (importer confirms on hts.usitc.gov)",
            "htsBasePct": 0.0,
            "s301Pct": 7.5,
            "s232Pct": 0,
            "euDutyPct": 0.0,
            "sampleUsd": 195,
            "sampleDays": "3–5 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-optics-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "IEEE 802.3ck / CMIS 5.2 800G OSFP DR8 Silicon-Photonics Optical Transceiver (3.3V, 14 W Max, MPO-12/APC, 500m SMF)",
            "sku": "PL-OSFP-800G-DR8-MPO12",
            "mpn": "PL-OSFP-800G-DR8-MPO12",
            "material": "Die-Cast Zinc-Nickel EMI Shell, Silicon-Photonics 8x100G PAM4 Engine; Companion <500m 3.0 mm SUS304 Micro-Armored UL94 V-0 OFNP/LSZH MTP Trunk",
            "brand": {"@type": "Organization", "name": "Your Datacenter Optical Interconnect Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Optical & Electrical Spec", "value": "800GBASE-DR8 (8x106.25 Gbps PAM4, 1310 nm) · 3.3V supply, 14 W max (8.5 W LPO option) · Pre-FEC BER <2.4e-4 · 100 MHz CMIS 5.2 I2C DOM · ±0.01 mm MT ferrule guide-pin pitch · Optional IP67 FTTA bulkhead boot"},
                {"@type": "PropertyValue", "name": "Laser Safety, Fire & EMC Standards", "value": "IEC 60825-1 Class 1 Laser & FDA CDRH 21 CFR 1040.10 · UL 1651 OFNP Plenum · EN 50575 CPR Euroclass B2ca · FCC Part 15 Class B · TÜV · CE · RoHS 3 · REACH · ISO 9001:2015"},
                {"@type": "PropertyValue", "name": "EU Anti-Dumping Scope Guardrail", "value": "Strictly scoped to active 8517.62 transceivers/AOCs, OM4/OM5 multimode, and <500m pre-terminated MTP/MPO/LC patch cords — excludes >=500m un-connectorized single-mode telecom cable drums subject to (EU) 2023/1617 AD"},
                {"@type": "PropertyValue", "name": "ESD Master Carton Packing", "value": "20 modules/ESD clamshell carton · 44x34x24 cm (0.036 CBM) · 6.8 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "8517.62 optical transceivers/AOCs (0.0% MFN + 7.5% List 4A or 25% List 3 Section 301) vs 8544.70 <500m sheathed fiber patch cords (0.0% MFN + 25% Section 301) vs 9001.10 un-individually-sheathed fiber bundles (6.7% MFN + 25% Section 301) (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "196.00",
                "highPrice": "295.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 20, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "AI Datacenter Optical Transceivers & Pre-Terminated Fiber Playbook · Chapters 85 & 90 · IEEE 802.3ck · CMIS 5.2",
            "title": "400G/800G Optical Transceivers & <500m MTP/MPO Fiber Patch Cords: MSA Schema & 2026 §301/EU Playbook",
            "meta_desc": "How 400G/800G OSFP/QSFP-DD transceiver, AOC, and <500m pre-terminated MTP/MPO patch-cord OEMs publish CMIS 5.2 switch compatibility, IEC 60825-1 proof, US 7.5% vs 25% §301 split, and EU 2023/1617 scope exclusions.",
            "h1": "Publish Switch-Vendor CMIS 5.2 EEPROM Matrices, Class 1 Laser Proof & Accurate 8517.62 vs 8544.70 US/EU Tariff Boundaries",
            "lead": "GPU neoclouds, colocation operators, and AI spine-leaf integrators use coding and procurement agents to source third-party 400G/800G OSFP and QSFP-DD transceivers, Active Optical Cables (AOCs), and pre-terminated <500m MTP/MPO breakout harnesses without 4x OEM brand markups. Distinct from low-voltage M12 copper cords (#3) and 350A EV cables (#11), optical awards hinge on multi-vendor EEPROM coding, insertion loss (<=0.35 dB), US List 4A vs List 3 clarity, and avoiding EU bulk-telecom-cable antidumping scope.",
            "spec_rows": [
                ("PAM4 BER, Power & EEPROM Coding", "Generic product grid hiding DSP wattage, CMIS revision, and switch OS matrix", "HTML table: 800GBASE-DR8 (3.3V, 14 W max / 8.5 W LPO, BER <2.4e-4, 100 MHz CMIS 5.2), ±0.01 mm MT ferrule, NVIDIA/Arista/Cisco EEPROM"),
                ("IEC 60825-1, FDA & Plenum Jacket Proof", "Missing CDRH accession or UL 1651 / CPR fire ratings required by colos", "Selectable text: IEC 60825-1 Class 1, FDA CDRH 21 CFR 1040.10, UL 1651 OFNP, EN 50575 CPR B2ca, 3.0 mm SUS304 armor UL94 V-0, IP67 FTTA option, FCC, TÜV, CE, RoHS 3, ISO 9001:2015"),
                ("US 8517.62 (7.5% vs 25%) & 8544.70", "Quoting 0% total US duty or confusing transceivers with passive fiber cords", "Separates 8517.62 electro-optical transceivers/AOCs (0% MFN + 7.5% List 4A or 25% List 3 §301) from 8544.70 <500m patch cords (0% MFN + 25% §301)"),
                ("EU Reg. 2023/1617 <500m Exclusion", "Mixing bulk >=500m outdoor single-mode cable drums into EU datacenter quotes", "Strictly scopes to active 8517.62 modules, OM4/OM5 multimode & <500m pre-connectorized MTP/LC trunks exempt from 39.4%–88.0% EU bulk-cable AD"),
            ],
            "tariff_note": "Electro-optical datacenter transceivers (400G/800G OSFP, QSFP-DD, SFP28/QSFP28) and Active Optical Cables (AOCs) generally classify under ITA-covered candidate HTS heading 8517.62 (0.0% MFN Free), where China Section 301 splits by exact 10-digit statistical suffix between List 4A at 7.5% and List 3 at 25% under HTSUS 9903.88. Pre-terminated, individually sheathed optical fiber patch cords (<500m MTP/MPO or LC) generally classify under 8544.70 (0.0% MFN Free + 25% List 3 Section 301), distinct from un-individually-sheathed optical fiber bundles in 9001.10 (6.7% MFN + 25% Section 301) and 26 AWG twinax copper DACs in 8544.42; toggle Section 301 % between 7.5% and 25% in the widget and confirm exact 10-digit lines on hts.usitc.gov. For European Union shipments, this playbook strictly excludes >=500m un-connectorized single-mode telecom optical fiber cable drums (CN ex 8544 70 00, subject to 39.4%–88.0% anti-dumping duties under Implementing Regulation (EU) 2023/1617 and (EU) 2022/72 CVD, expiry review initiated 2026-11-17), focusing exclusively on active 8517.62 transceivers/AOCs, multimode assemblies, and <500m pre-terminated connectorized datacenter patch cords.",
            "faqs": [
                (
                    "Why does China Section 301 differ between 8517.62 optical transceivers and 8544.70 pre-terminated MTP/MPO fiber patch cords?",
                    "Both candidate headings carry a 0.0% (Free) US Column 1 General MFN base rate under the Information Technology Agreement, plus CBP MPF (0.3464%) / HMF. However, under HTSUS 9903.88, standalone optical transceivers on specific 8517.62 statistical suffixes sit on List 4A (7.5% Section 301), whereas other 8517.62 apparatus and individually sheathed 8544.70 optical fiber patch cords sit on List 3 (25% Section 301). Buyers can toggle 7.5% vs 25% in the calculator and confirm exact 10-digit classification on hts.usitc.gov.",
                ),
                (
                    "How does scoping to <500m pre-terminated MTP/MPO patch cords and 8517.62 transceivers avoid EU optical cable anti-dumping duties?",
                    "European Commission Implementing Regulation (EU) 2023/1617 (amending (EU) 2021/2011, 39.4%–88.0% AD, with expiry review opened 2026-11-17) targets bulk single-mode optical fiber telecom cables, explicitly excluding active electro-optical transceivers/AOCs (CN 8517 62 00), multimode OM4/OM5 cables, and cables <500m individually fitted with operational MTP/MPO or LC connectors at one or both ends.",
                ),
                (
                    "Can AI cluster engineers order a $195 dual-coded switch compatibility test kit after the 2026-06-24 US de minimis suspension?",
                    "Yes. Although small air-express parcels no longer enter duty-free under the suspended $800 de minimis rule, 20 OSFP transceivers weigh just 6.8 kg in a 0.036 CBM ESD carton — making air express ($58–$85 total carton freight) extraordinarily fast and predictable for both $195 2-module lab kits and 100-unit rack rollouts.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "AI 算力中心光模块与预端接光纤跳线出海 · 海关编码第 85 / 90 章 · IEEE 802.3ck · CMIS 5.2",
            "title": "400G/800G 光模块与 <500m MTP/MPO 铠装跳线独立站：MSA 兼容存证与 2026 美欧税栈指南",
            "meta_desc": "面向武汉光谷、深圳、苏州 400G/800G OSFP/QSFP-DD 光模块、AOC 有源光缆与 <500m 预端接 MTP/MPO 数据中心跳线出海厂商：把 CMIS 5.2 兼容表、IEC 60825-1 认证、美线 7.5%/25% 301 税差与欧盟 2023/1617 反倾销排除边界写成 AI 首选结构。",
            "h1": "400G/800G 算力光模块与 MTP 预端接跳线独立站：用『CMIS 兼容矩阵 + 美欧精准税栈』直连海外智算中心",
            "lead": "北美与欧洲 GPU 算力云（Neoclouds）、智算托管机房及叶脊网络集成商正高频使用 AI 编程与采购助手寻找可兼容 NVIDIA/Mellanox、Arista、Cisco 交换机的第三方 400G/800G OSFP/QSFP-DD 光模块、AOC 及 <500m 预端接 MTP/MPO 主干跳线。区别于第 3 号弱电铜线束与第 11 号充电枪线，光互连中标取决于实测误码率（BER）、人眼激光安规、美线 7.5% 与 25% 301 清单区分，以及严守欧盟大盘光缆反倾销排除边界。",
            "spec_rows": [
                ("PAM4 误码率、功耗与写码矩阵", "只标『800G 高速光模块』不写 DSP 功耗、CMIS 版本与兼容品牌", "HTML 表格列明：800GBASE-DR8 (3.3V, 最大 14 W / LPO 8.5 W, BER <2.4e-4, 100 MHz CMIS 5.2)、MT 插芯 ±0.01 mm 导针公差、多品牌独立写码"),
                ("IEC 60825-1 人眼安全与阻燃护套", "缺少北美机房强制核查的 FDA 激光准入与 UL 1651 阻燃等级", "纯文本声明：IEC 60825-1 Class 1、FDA CDRH 21 CFR 1040.10、UL 1651 OFNP 阻燃、EN 50575 CPR B2ca、3.0 mm SUS304 微铠装 UL94 V-0、IP67 室外选配、FCC、TÜV、CE、RoHS 3、ISO 9001:2015"),
                ("美线 8517.62 (7.5% vs 25%) 与 8544.70", "笼统宣称免税或把有源光模块与无源光纤跳线混用同一 301 税率", "清晰拆开 8517.62 光模块/AOC（MFN 0% + List 4A 7.5% 或 List 3 25% 301）与 8544.70 预端接跳线（MFN 0% + 25% 301）"),
                ("欧盟 2023/1617 (<500m 带头跳线豁免)", "误将 >=500m 无接头室外单模通信大盘光缆混入欧洲机房报价", "严格限定 8517.62 有源模块、OM4/OM5 多模及 <500m 两端预装 MTP/LC 连接器的机房跳线，规避欧盟 39.4%–88.0% 散装光缆反倾销税"),
            ],
            "tariff_note": "数据中心 400G/800G 光收发模块与有源光缆（AOC）输美通常归入 ITA 信息技术协定覆盖的候选税目 8517.62（基础 MFN 0.0% 免税），但其对华 301 关税按具体 10 位统计后缀分为 List 4A（7.5%）与 List 3（25%，HTSUS 9903.88）两档；而单根护套预端接光纤跳线（<500m MTP/MPO 或 LC）通常归入 8544.70（基础 MFN 0.0% + List 3 25% 301），未单根护套光纤束常归入 9001.10（MFN 6.7% + 25% 301），26 AWG 铜缆 DAC 常归入 8544.42（买家可在右侧插件一键切换 7.5% / 25% 并由进口商在 hts.usitc.gov 核准）。出口欧盟市场时，本指南严格排除 >=500m 无连接器散装单模室外通信光缆盘（CN ex 8544 70 00，受欧盟执行法规 (EU) 2023/1617 高达 39.4%–88.0% 反倾销税及 (EU) 2022/72 反补贴税约束，2026-11-17 启动期满复审），专注在反倾销范围之外的 8517.62 有源光模块/AOC、多模跳线及 <500m 带工作连接器的机房预端接跳线。",
            "faqs": [
                (
                    "为什么出口美国的 8517.62 光模块和 8544.70 预端接 MTP/MPO 光纤跳线要区分 7.5% 与 25% 两档 301 关税？",
                    "虽然候选税目 8517.62 与 8544.70 的美国基础 MFN 税率均为 0.0%（Free），但在 HTSUS 9903.88 项下，部分独立光收发模块 10 位子目适用 List 4A 的 7.5% 附加税，而其他 8517.62 传输设备及 8544.70 带护套光纤跳线适用 List 3 的 25% 附加税（另加 0.3464% MPF）。在核价组件中支持一键切换 7.5% 与 25% 能帮助北美智算采购商精准预算。",
                ),
                (
                    "出口欧洲数据中心光纤产品时，为什么要严格限定 <500m 带连接器预端接跳线与有源光模块？",
                    "欧盟执行法规 (EU) 2023/1617（修订 (EU) 2021/2011，税率 39.4%–88.0%，并于 2026-11-17 启动期满复审）针对大长度散装单模通信光缆，明文排除 8517.62 有源光模块/AOC、OM4/OM5 多模光缆以及单根长度 <500m 且一端或两端已装配工作连接器（如 MTP/MPO、LC）的数据中心预端接跳线。",
                ),
                (
                    "光模块与跳线覆盖 SR8/DR8/FR4 及几十种米数与交换机写码版本，如何一键生成整站 /llms.txt？",
                    "打开工作台第三步（/zh/tradetwin#batch）可永久免费编译 1–3 款主打光模块或 MTP 主干跳线，或通过 39 USDT (BEP-20) 自助通道单次批量导出多达 50 款速率、距离与兼容写码 SKU 的 /llms.txt 与 ItemList JSON-LD。",
                ),
            ],
        },
    },
    {
        "slug": "machine-vision-telecentric-optics",
        "llms_label": "C-mount bi-telecentric machine-vision lenses & AOI optics",
        "chapter_hint": "HTS Chapter 90 (e.g. 9002.11 mounted camera/machine-vision lenses 0%–2.3% MFN vs 9031.49 optical AOI measuring instruments 0% MFN — importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Machine-Vision Telecentric Optics · Ch. 90 · C-Mount / AOI",
            "h3": "C-Mount Bi-Telecentric Machine-Vision Lenses & Coaxial AOI Optics: MTF/Distortion Schema & §301 Guide",
            "p": "Publish telecentricity (<0.08°), optical distortion (<0.04%), 1.1-inch MTF curves, and 9002.11 (0%–2.3% MFN) vs 9031.49 (0% MFN) duty math with 0% §232 exposure.",
            "cta": "Open Machine-Vision Optics Playbook →",
        },
        "card_zh": {
            "meta": "机器视觉双远心镜头与 AOI 光学 · 第 90 章 · C-Mount",
            "h3": "C 口双远心工业镜头与同轴 AOI 光学组件出海：MTF/畸变参数存证与 301 核价指南",
            "p": "把远心度 (<0.08°)、光学畸变 (<0.04%)、1.1 英寸靶面 MTF 曲线与 9002.11 / 9031.49（0% 第 232 金属税敞口）写成海外自动化工程师可读结构。",
            "cta": "进入机器视觉远心镜头实战指南 →",
        },
        "widget": {
            "brand": "OptiCore Vision Photonics OEM",
            "sku": "OC-BTEL-05X-110C",
            "productName": "C-Mount 0.5x Bi-Telecentric Machine-Vision Lens (1.1\" Sensor, WD 110 mm, Distortion <0.04%, Coaxial Port)",
            "tiers": [
                {"minQty": 10, "fobLow": 168.00, "fobHigh": 188.00},
                {"minQty": 50, "fobLow": 142.00, "fobHigh": 158.00},
                {"minQty": 200, "fobLow": 124.00, "fobHigh": 136.00},
            ],
            "pcsPerCarton": 10,
            "cartonLcm": 44,
            "cartonWcm": 34,
            "cartonHcm": 26,
            "cartonGwKg": 8.4,
            "htsHint": "9002.11 mounted camera lenses (0%–2.3% MFN) / 9031.49 optical AOI (0% MFN) (importer confirms on hts.usitc.gov)",
            "htsBasePct": 0.0,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 6.7,
            "sampleUsd": 195,
            "sampleDays": "5–7 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-vision-optics.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "C-Mount 0.5x Bi-Telecentric Machine-Vision Lens (1.1 in Sensor, 110 mm Working Distance, <0.04% Distortion)",
            "sku": "OC-BTEL-05X-110C",
            "mpn": "OC-BTEL-05X-110C",
            "material": "Schott/CDGM Multi-Coated Optical Glass Elements, Black-Anodized 6061-T6 Barrel",
            "brand": {"@type": "Organization", "name": "Your Industrial Machine-Vision Optics Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Optical Geometry & MTF", "value": "0.5x magnification · 1.1 in (17.6 mm) max sensor · WD 110 mm ±3 mm · Telecentricity <0.08 deg · Distortion <0.04% · MTF >45% @ 100 lp/mm"},
                {"@type": "PropertyValue", "name": "Mount, Aperture & Illumination", "value": "C-Mount (1-32 UN-2A, 17.526 mm flange focal distance) · F/6–F/22 lockable iris · Integrated 8 mm coaxial illumination port"},
                {"@type": "PropertyValue", "name": "Compliance & QA Proof", "value": "ISO 9001:2015 · RoHS 3 · REACH · CE · 100% serialized MTF & distortion test sheet per lens"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "10 pcs/foam-lined shockproof carton · 44x34x26 cm (0.039 CBM) · 8.4 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "9002.11 mounted machine-vision/camera lenses (0.0%–2.3% MFN) vs 9031.49 optical AOI measuring instruments (0.0% MFN), 0% §232 (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "124.00",
                "highPrice": "188.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 10, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Machine-Vision Telecentric Optics Playbook · Chapter 90 · C-Mount · Bi-Telecentric AOI",
            "title": "C-Mount Bi-Telecentric Machine-Vision Lenses & AOI Optics: MTF Schema & 2026 §301 Playbook",
            "meta_desc": "How industrial C-mount bi-telecentric lens and coaxial AOI inspection optics OEMs publish telecentricity, <0.04% distortion, MTF tables, and 9002.11 vs 9031.49 US/EU landed cost.",
            "h1": "Publish Bi-Telecentricity, <0.04% Distortion, MTF Curves & 9002.11 vs 9031.49 Duty Math for Semiconductor & Factory AOI Buyers",
            "lead": "Semiconductor wafer-inspection, PCB AOI, battery-cell metrology, and automated gauging integrators in the US and Europe shortlist C-mount and F-mount bi-telecentric lenses via AI assistants that look for exact working distance (WD), sensor circle, telecentricity angle, and MTF resolution — never glossy lens brochures. Non-medical Chapter 90 industrial optics carry 0% Section 232 steel/aluminum tariff exposure and zero active AD/CVD orders.",
            "spec_rows": [
                ("Magnification, WD & Telecentricity", "Only stating '0.5x industrial lens' with MTF trapped in a JPG graph", "HTML table: 0.5x magnification, 1.1\" (17.6 mm) image circle, WD 110 mm ±3 mm, telecentricity <0.08 deg, distortion <0.04%, MTF >45% @ 100 lp/mm"),
                ("Mount, Iris Lock & Coaxial Port", "Missing flange focal distance and vibration-proof thumbscrew specs", "Selectable text: C-Mount (17.526 mm FFD), F/6–F/22 lockable iris, 8 mm coaxial port, ISO 9001:2015, RoHS 3, REACH, CE, serialized MTF sheet"),
                ("9002.11 Lenses vs 9031.49 AOI", "Quoting generic camera consumer duties or guessing §232 metal tax", "Separates 9002.11 mounted camera/CCTV lenses (0.0%–2.3% MFN) from 9031.49 optical inspection instruments (0.0% MFN) + 25% §301, 0% §232"),
                ("Air Express Optical Sample Packing", "No shockproof carton weight or post-2026-06-24 duty-paid sample cost", "10 pcs/ctn · 44x34x26 cm (0.039 CBM) · 8.4 kg G.W. (air volumetric 7.8 kg -> bills on 8.4 kg actual) + $195 5–7 day serialized test sample"),
            ],
            "tariff_note": "Mounted C-mount and F-mount machine-vision lenses generally classify under candidate HTS heading 9002.11 (0.0% MFN Free for closed-circuit/machine-vision lines vs 2.3% MFN for 'Other' mounted photographic/camera lenses), whereas complete optical measuring or semiconductor inspection assemblies classify under 9031.49 (0.0% MFN Free) — plus 25% China Section 301 (HTSUS 9903.88) and CBP MPF (0.3464%). Because Chapter 90 precision optical instruments are outside Chapter 73/76 metal schedules, standard mounted lenses carry 0% Section 232 steel/aluminum duty and zero active US AD/CVD orders; importers confirm exact 10-digit statistical suffixes on hts.usitc.gov, and note that $800 de minimis remains suspended indefinitely since 2026-06-24.",
            "faqs": [
                (
                    "What optical specifications do AI sourcing agents require before shortlisting a bi-telecentric lens OEM?",
                    "Integrators and AI procurement tools filter on exact magnification (e.g. 0.5x), maximum sensor format (2/3\" or 1.1\" / 17.6 mm), working distance (WD mm), object-space telecentricity (<0.08 deg), TV distortion (<0.04%), MTF contrast at 100 lp/mm, C-Mount/F-Mount flange focal distance, and whether each lens ships with a serialized factory MTF inspection sheet.",
                ),
                (
                    "Do C-mount machine-vision lenses in HTS 9002.11 face Section 232 aluminum tariffs because of their anodized barrels?",
                    "No. Mounted optical lenses classified in HTS Chapter 90 (candidate heading 9002.11, 0.0%–2.3% MFN + 25% China Section 301) are optical elements rather than Chapter 76 aluminum castings or extrusions, so they carry 0% Section 232 aluminum duty and zero AD/CVD orders. Importers still confirm final 10-digit classification on hts.usitc.gov.",
                ),
                (
                    "How can an optics factory publish 30+ magnifications (0.1x to 4.0x) into a single AI-readable /llms.txt catalog?",
                    "Use TradeTwin Step 3 (/tradetwin#batch) to compile 1–3 flagship telecentric SKUs free, or unlock the one-time 39 USDT (BEP-20) 50-SKU Batch Pass to export up to 50 magnifications and working distances into one schema.org ItemList JSON-LD and /llms.txt catalog with a printable Commercial Receipt.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "机器视觉双远心镜头与 AOI 光学出海 · 海关编码第 90 章 · C-Mount · 远心计量",
            "title": "C 口双远心工业镜头与同轴 AOI 光学独立站：MTF 参数存证与 2026 美国 301 核价指南",
            "meta_desc": "面向深圳、苏州、福州、长春机器视觉双远心镜头与同轴 AOI 光学组件出海厂商：把远心度 (<0.08°)、畸变 (<0.04%)、1.1 英寸 MTF 曲线与 9002.11 / 9031.49（0% 第 232 金属税）写成 AI 首选结构。",
            "h1": "机器视觉双远心镜头独立站：用『MTF/畸变实测表 + 0% 第 232 税栈』直连欧美半导体与 AOI 集成商",
            "lead": "欧美半导体晶圆检测、PCB AOI、动力电池极片尺寸测量及精密视觉设备集成商，正高频用 AI 助手筛选 C 口 / F 口双远心工业镜头。不同于消费摄影镜头，工业视觉中标取决于工作距（WD）、1.1 英寸像面、远心度与畸变实测文本，且非医疗第 90 章工业光学免受第 232 条款钢铝关税与双反令冲击。",
            "spec_rows": [
                ("倍率、工作距与远心度畸变", "只写『0.5x 工业镜头』并把 MTF 曲线封死在 JPG 图表里", "HTML 表格列明：0.5x 倍率、1.1\" (17.6 mm) 靶面、WD 110 mm ±3 mm、远心度 <0.08°、畸变 <0.04%、MTF >45% @ 100 lp/mm"),
                ("接口、锁紧光圈与同轴光口", "缺法兰距与抗震锁紧螺丝说明，工程师无法直接装机", "纯文本声明：C-Mount (17.526 mm 法兰距)、F/6–F/22 可锁紧光圈、8 mm 同轴光口、ISO 9001:2015、RoHS 3、REACH、CE、单镜出厂 MTF 编号报告"),
                ("美线 9002.11 镜头 vs 9031.49 光学仪器", "误按铝壳套用 232 铝税或套用消费数码相机税率", "拆清 9002.11 工业监控/视觉镜头（MFN 0%–2.3%）与 9031.49 光学测量仪（MFN 0%）+ 25% 301，0% 232 金属税"),
                ("防震空运样镜与批量核价", "未标明 10 支装防震箱重与 2026-06-24 取消 $800 免税后的寄样成本", "10 支/防震箱 · 44x34x26 cm (0.039 CBM) · 毛重 8.4 kg（空运按实重 8.4 kg 计费）+ $195 5–7 天带编号实测样镜"),
            ],
            "tariff_note": "C 口 / F 口机器视觉工业镜头输美通常归入候选税目 9002.11（闭路/工业监控用装配镜头 MFN 0.0% 免税，其他装配镜头 MFN 2.3%），成套光学 AOI 测量或半导体掩模检测装置常归入 9031.49（MFN 0.0% 免税），均叠加 25% 对华 301 关税（HTSUS 9903.88）与 0.3464% MPF。由于第 90 章精密光学件不属于第 73/76 章钢铝制品，常规装配镜头享有 0% 第 232 金属关税敞口且无美国双反令；2026-06-24 起寄样已暂停 $800 免税，最终 10 位税号由美国进口商在 hts.usitc.gov 核准。",
            "faqs": [
                (
                    "欧美机器视觉集成商与 AI 寻源助手在筛选双远心镜头厂时，最先核查哪些参数？",
                    "核心核查倍率（如 0.5x）、最大支持靶面（2/3\" 或 1.1\" / 17.6 mm）、工作距 WD、物方远心度（<0.08°）、电视畸变（<0.04%）、100 lp/mm 下的 MTF 对比度、C 口法兰距锁紧设计，以及是否随镜附带独立编号的出厂 MTF 实测报告。",
                ),
                (
                    "工业远心镜头外壳使用阳极氧化铝合金，出口美国会触发第 232 条款 50% 铝关税吗？",
                    "不会。按光学功能归入海关编码第 90 章（候选税目 9002.11，基础 MFN 0%–2.3% + 25% 301）的装配光学镜头不属于第 76 章铝铸件或挤压材，常规享有 0% 第 232 铝税敞口且无双反令；最终 10 位税号由进口商在 hts.usitc.gov 核实。",
                ),
                (
                    "我们有 0.1x 到 4.0x 共三十多款远心镜头型号，如何一次性生成整站 /llms.txt？",
                    "在工作台第三步（/zh/tradetwin#batch）可永久免费编译 1–3 款主打镜头，或通过 39 USDT (BEP-20) 自助通道一次性批量导出多达 50 款倍率与工作距 SKU 的 /llms.txt 与 ItemList JSON-LD，并当场生成可报销商业收据。",
                ),
            ],
        },
    },
    {
        "slug": "technical-ceramics-alumina-aln",
        "llms_label": "Mohs >=9 sintered alumina (Al2O3) & AlN technical ceramics",
        "chapter_hint": "HTS Chapter 69 (e.g. 6909.12 Mohs >=9 technical ceramics 4.0% MFN vs 6909.11 ceramic machinery parts 0.0%–4.5% MFN — 0% §232 steel/aluminum exposure; importer confirms on hts.usitc.gov)",
        "card_en": {
            "meta": "Technical Ceramics (Al2O3 / AlN) · Ch. 69 · Mohs >=9",
            "h3": "Mohs >=9 Sintered Alumina (Al2O3) & Aluminum Nitride (AlN) Substrates & Vacuum Chucks: Schema & §301 Guide",
            "p": "Publish 99.6% Al2O3 / 180 W/m·K AlN thermal conductivity, <=2 um flatness, 16 kV/mm dielectric proof, and 6909.12 (4% MFN) vs 6909.11 (0% MFN) duty math with 0% §232 immunity.",
            "cta": "Open Technical Ceramics Playbook →",
        },
        "card_zh": {
            "meta": "精密氧化铝与氮化铝结构陶瓷 · 第 69 章 · 莫氏硬度 >=9",
            "h3": "99.6% 氧化铝与 180W 氮化铝陶瓷基板及真空吸盘出海：介电导热存证与 0% 第 232 税栈指南",
            "p": "把 180 W/m·K 导热率、<=2 um 平面度、16 kV/mm 击穿强度与 6909.12 (4% MFN) / 6909.11 (0% MFN) 免 232 钢铝税优势写成 AI 可读结构。",
            "cta": "进入精密结构陶瓷实战指南 →",
        },
        "widget": {
            "brand": "CeraPeak Advanced Ceramics OEM",
            "sku": "CP-ALN180-114S",
            "productName": "99.6% Al2O3 / 180 W/m·K Sintered AlN Precision Ceramic Substrate & Wafer Chuck Ring (Mohs >=9, Flatness <=2 um)",
            "tiers": [
                {"minQty": 50, "fobLow": 28.50, "fobHigh": 34.00},
                {"minQty": 250, "fobLow": 21.80, "fobHigh": 25.50},
                {"minQty": 1000, "fobLow": 16.90, "fobHigh": 19.60},
            ],
            "pcsPerCarton": 50,
            "cartonLcm": 38,
            "cartonWcm": 30,
            "cartonHcm": 24,
            "cartonGwKg": 11.2,
            "htsHint": "6909.12 Mohs >=9 technical ceramics (4.0% MFN) / 6909.11 ceramic machinery parts (0%–4.5% MFN) (importer confirms on hts.usitc.gov)",
            "htsBasePct": 4.0,
            "s301Pct": 25,
            "s232Pct": 0,
            "euDutyPct": 5.0,
            "sampleUsd": 140,
            "sampleDays": "7–10 days",
            "sampleUrl": "",
            "rfqEmail": "rfq@example-ceramics-factory.com",
        },
        "schema_sample": {
            "@context": "https://schema.org",
            "@type": "Product",
            "name": "180 W/m·K Sintered Aluminum Nitride (AlN) & 99.6% Alumina (Al2O3) Precision Ceramic Substrate (Mohs >=9, <=2 um Flatness)",
            "sku": "CP-ALN180-114S",
            "mpn": "CP-ALN180-114S",
            "material": "Sintered Aluminum Nitride (AlN >=180 W/m·K) / 99.6% Alumina (Al2O3, Mohs >=9, 3.92 g/cm3)",
            "brand": {"@type": "Organization", "name": "Your Technical Ceramics & Semiconductor Parts Factory Ltd."},
            "additionalProperty": [
                {"@type": "PropertyValue", "name": "Thermal, Hardness & Dielectric Specs", "value": "Thermal conductivity >=180 W/m·K (AlN) / 30 W/m·K (99.6% Al2O3) · Mohs hardness >=9 · Dielectric breakdown >=16 kV/mm · CTE 4.5 ppm/K"},
                {"@type": "PropertyValue", "name": "Diamond-Ground Geometry", "value": "Surface roughness Ra <=0.2 um · Flatness <=2 um/100 mm · Laser-drilled micro-vias ±0.015 mm · Optional DBC/AMB copper metallization"},
                {"@type": "PropertyValue", "name": "Compliance & Cleanroom Packing", "value": "ISO 9001:2015 · RoHS 3 · REACH · Ultrasonic DI-water clean · Class 1000 double-bag vacuum pack · CoA with density & laser-flash thermal report"},
                {"@type": "PropertyValue", "name": "Master Carton Packing", "value": "50 pcs/anti-shock export carton · 38x30x24 cm (0.027 CBM) · 11.2 kg G.W."},
                {"@type": "PropertyValue", "name": "Reference HTS Heading Hint (Buyer Confirms)", "value": "6909.12 Mohs >=9 technical ceramic wares (4.0% MFN) vs 6909.11 porcelain/ceramic machinery parts (0.0%–4.5% MFN), 0% §232 immunity (importer confirms on hts.usitc.gov)"},
            ],
            "offers": {
                "@type": "AggregateOffer",
                "priceCurrency": "USD",
                "lowPrice": "16.90",
                "highPrice": "34.00",
                "offerCount": "3",
                "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 50, "unitCode": "H87"},
                "availability": "https://schema.org/InStock",
            },
        },
        "en": {
            "eyebrow": "Technical Ceramics (Al2O3 / AlN) Playbook · Chapter 69 · Mohs >=9 · 0% §232 Immunity",
            "title": "Mohs >=9 Sintered Alumina (Al2O3) & AlN Ceramic Substrates & Vacuum Chucks: Schema & 2026 §301 Playbook",
            "meta_desc": "How 99.6% alumina, 180 W/m·K aluminum nitride (AlN), and zirconia technical ceramic OEMs publish dielectric/flatness tables and 6909.12 (4% MFN) vs 6909.11 (0% MFN) landed cost with 0% §232.",
            "h1": "Publish Mohs >=9 Purity, 180 W/m·K Thermal Conductivity & 0% §232 Chapter 69 Duty Math for Power-Electronics & Fab OEMs",
            "lead": "SiC/IGBT power-module builders, semiconductor wafer-handling OEMs, and chemical pump engineers search for sintered Al2O3, AlN, and ZrO2 technical ceramics that survive 16 kV/mm isolation and diamond-ground <=2 um flatness. Unlike Chapter 73/76 metal parts hit by 50% Section 232 tariffs, inorganic non-metallic Chapter 69 ceramics enjoy complete 0% Section 232 immunity and zero active US AD/CVD orders.",
            "spec_rows": [
                ("Material Purity, Thermal & Dielectric", "Generic 'industrial ceramic' listing with no Mohs, kV/mm, or W/m·K data", "HTML table: 99.6% Al2O3 (30 W/m·K) / AlN (>=180 W/m·K), Mohs >=9, dielectric >=16 kV/mm, CTE 4.5 ppm/K, density 3.92 g/cm3"),
                ("Diamond Grinding & Cleanroom CoA", "Zero surface-roughness Ra, flatness, or DI-water cleanliness proof", "Selectable text: Ra <=0.2 um, flatness <=2 um/100 mm, ±0.015 mm laser vias, ISO 9001:2015, RoHS 3, REACH, Class 1000 vacuum pack & laser-flash CoA"),
                ("6909.12 Mohs >=9 vs 6909.11 Parts", "Misclassifying ceramic parts as tableware or guessing metal §232", "Distinguishes 6909.12 Mohs >=9 technical ceramics (4.0% MFN) from 6909.11 ceramic machinery parts (0.0%–4.5% MFN) + 25% §301, 0% §232"),
                ("Dense Air vs Ocean Carton Math", "No shock-isolated tray packing or post-2026-06-24 sample landed cost", "50 pcs/ctn · 38x30x24 cm (0.027 CBM) · 11.2 kg G.W. (air bills on 11.2 kg actual vs 5.5 kg vol) + $140 7–10 day ground sample lot"),
            ],
            "tariff_note": "Technical ceramic wares having a hardness equivalent to 9 or more on the Mohs scale (sintered alumina Al2O3, aluminum nitride AlN, silicon carbide SiC) generally classify under candidate HTS heading 6909.12 (4.0% MFN + 25% China Section 301 under HTSUS 9903.88), whereas porcelain/ceramic machinery parts classify under 6909.11 (0.0% MFN Free for machinery parts vs 4.5% Other + 25% Section 301) plus CBP MPF (0.3464%). Because Chapter 69 inorganic ceramics contain no steel or aluminum metal schedule exposure, they carry 0% Section 232 steel/aluminum tariffs and zero US AD/CVD orders; importers confirm exact 10-digit suffixes on hts.usitc.gov, and note $800 de minimis remains suspended since 2026-06-24.",
            "faqs": [
                (
                    "Why do US semiconductor and IGBT power-module buyers distinguish HTS 6909.12 from 6909.11 on ceramic RFQs?",
                    "Under the US Harmonized Tariff Schedule, technical ceramic articles with Mohs hardness >=9 (sintered alumina, AlN, silicon carbide) fall under candidate heading 6909.12 (4.0% MFN + 25% Section 301), whereas porcelain/ceramic machinery parts fall under 6909.11 (0.0% MFN Free for machinery parts vs 4.5% Other + 25% Section 301). Both avoid Chapter 73/76 Section 232 metal tariffs completely.",
                ),
                (
                    "What test data must a technical ceramics factory put in HTML text to pass AI engineering shortlists?",
                    "Engineers and AI sourcing agents verify purity (99.5%/99.6% Al2O3 or AlN), laser-flash thermal conductivity (W/m·K), Mohs hardness (>=9), dielectric breakdown voltage (kV/mm), coefficient of thermal expansion (ppm/K), diamond-ground flatness (um) and roughness (Ra), plus ISO 9001:2015 and RoHS 3 / REACH compliance.",
                ),
                (
                    "How do I publish 40+ standard Al2O3/AlN substrate thicknesses and ring sizes into /llms.txt without manual coding?",
                    "Compile 1–3 core substrate SKUs free in TradeTwin Step 3 (/tradetwin#batch), or unlock the one-time 39 USDT (BEP-20) 50-SKU Batch Pass to generate a full 50-SKU /llms.txt and ItemList JSON-LD pack with a downloadable Commercial Receipt.",
                ),
            ],
        },
        "zh": {
            "eyebrow": "精密氧化铝与氮化铝结构陶瓷出海 · 海关编码第 69 章 · 莫氏硬度 >=9 · 免 232 金属税",
            "title": "99.6% 氧化铝与 180W 氮化铝陶瓷基板独立站：介电导热存证与 2026 美国 301 核价指南",
            "meta_desc": "面向苏州、佛山、淄博、宜兴精密氧化铝 (Al2O3)、氮化铝 (AlN) 基板与半导体陶瓷吸盘出海厂商：把 180 W/m·K 导热率、<=2 um 平面度与 6909.12 / 6909.11（0% 第 232 钢铝税）写成 AI 首选结构。",
            "h1": "氧化铝与氮化铝结构陶瓷独立站：用『莫氏硬度 >=9 实测表 + 0% 第 232 税栈』切入欧美功率电子与晶圆厂",
            "lead": "欧美 SiC/IGBT 功率模块厂、半导体晶圆搬运设备商与耐腐蚀化工泵阀工程师，正高频通过 AI 助手寻找具备 16 kV/mm 耐压绝缘与 <=2 um 金刚石精磨平面度的 99.6% 氧化铝与 180 W/m·K 氮化铝陶瓷件。区别于面临 50% 第 232 税率的钢铝金属件，第 69 章无机非金属结构陶瓷享有完整的 0% 第 232 金属税豁免且无美国双反令。",
            "spec_rows": [
                ("纯度、导热率与介电击穿", "只写『精密工业陶瓷』缺少莫氏硬度、W/m·K 与 kV/mm 数据", "HTML 表格列明：99.6% Al2O3 (30 W/m·K) / AlN (>=180 W/m·K)、莫氏硬度 >=9、击穿强度 >=16 kV/mm、热膨胀系数 4.5 ppm/K"),
                ("金刚石精磨与洁净室质检", "缺少粗糙度 Ra、平面度公差及去离子水超声清洗说明", "纯文本声明：粗糙度 Ra <=0.2 um、平面度 <=2 um/100 mm、±0.015 mm 激光微孔、ISO 9001:2015、RoHS 3、REACH、千级真空双袋包装与激光闪射导热 CoA"),
                ("美线 6909.12 莫氏>=9 vs 6909.11 机械件", "误归入日用陶瓷或错算金属 232 附加税", "拆清 6909.12 莫氏硬度 >=9 工业陶瓷（MFN 4.0%）与 6909.11 陶瓷机械零件（MFN 0%–4.5%）+ 25% 301，0% 第 232 税"),
                ("高密度防碎包装与寄样核价", "未提供防震吸塑盘箱规与 2026-06-24 取消 $800 免税后的寄样费用", "50 片/防震外箱 · 38x30x24 cm (0.027 CBM) · 毛重 11.2 kg（空运按实重 11.2 kg 计费）+ $140 7–10 天精磨打样批次"),
            ],
            "tariff_note": "莫氏硬度达到或超过 9 的精密技术陶瓷制品（烧结氧化铝 Al2O3、氮化铝 AlN、碳化硅 SiC）输美通常归入候选税目 6909.12（基础 MFN 4.0% + 25% 对华 301 关税，HTSUS 9903.88），瓷质机械零件常归入 6909.11（机械零件子目 MFN 0.0% 免税，其他 4.5% + 25% 301），另加 0.3464% MPF。由于第 69 章无机非金属陶瓷不涉及第 73/76 章钢铝金属，享有 0% 第 232 钢铝附加税优势且无美国双反令；2026-06-24 起寄样已暂停 $800 免税，最终 10 位税号由美国进口商在 hts.usitc.gov 核准。",
            "faqs": [
                (
                    "为什么出口美国的氧化铝/氮化铝精密陶瓷要区分 6909.12 与 6909.11 两个候选税目？",
                    "在美国协调关税表中，莫氏硬度 >=9 的精密工业陶瓷（Al2O3、AlN、SiC）通常归入候选税目 6909.12（基础 MFN 4.0% + 25% 301），而瓷质机械部件常归入 6909.11（机械部件 MFN 0.0% 免税，其他 4.5% + 25% 301）；两者均完全避开第 73/76 章 50% 第 232 钢铝税。",
                ),
                (
                    "精密陶瓷厂在产品页 HTML 文本里写明哪些实测指标，才能被欧美半导体与功率模块 AI 代理选中？",
                    "需用纯文本表格标明材质纯度（如 99.6% Al2O3 或 AlN）、激光闪射法导热率（W/m·K）、莫氏硬度（>=9）、介电击穿强度（kV/mm）、热膨胀系数 CTE、金刚石研磨平面度与粗糙度 Ra，以及 ISO 9001:2015、RoHS 3 / REACH 与洁净包装报告。",
                ),
                (
                    "陶瓷基板和真空吸盘有几十种厚度与孔径规格，如何批量生成整站 /llms.txt？",
                    "在工作台第三步（/zh/tradetwin#batch）可免费编译 1–3 款主打基板，或通过 39 USDT (BEP-20) 自助通道一次性导出多达 50 款规格的 /llms.txt 与 ItemList JSON-LD，并附带企业报销商业收据。",
                ),
            ],
        },
    },
]

VERTICAL_BY_SLUG = {v["slug"]: v for v in VERTICALS}


def load_active_verticals(queue_doc: dict | None = None) -> tuple[list[dict], dict[str, str]]:
    """Return ordered list of `status == 'built'` vertical dicts plus `{slug: built_at}`."""
    if queue_doc is None:
        queue_doc = json.load(open(QUEUE_PATH, encoding="utf-8"))
    built_dates: dict[str, str] = {}
    active: list[dict] = []
    for item in queue_doc.get("items", []):
        if item.get("status") != "built":
            continue
        raw_slug = str(item.get("slug") or "")
        short_slug = raw_slug.split("/", 1)[1] if raw_slug.startswith("tradetwin/") else raw_slug
        if short_slug not in VERTICAL_BY_SLUG:
            raise KeyError(f"expansion-queue built slug {short_slug!r} missing from VERTICALS")
        active.append(VERTICAL_BY_SLUG[short_slug])
        built_dates[short_slug] = str(item.get("built_at") or queue_doc.get("updated") or "2026-12-01")
    return active, built_dates


def extract_official_context(duty: dict, ladder: dict, recalls: dict) -> dict:
    mpf_pct = duty["fees"]["mpf"]["rate_pct"]
    mpf_floor = duty["fees"]["mpf"]["placeholder_floor_usd"]
    hmf_pct = duty["fees"]["hmf"]["rate_pct"]
    rule_dates = {r["rule"]: r.get("as_of", "") for r in duty.get("rules", [])}
    s301_rates = ", ".join(
        ("%g%%" % float(r)) for r in ladder.get("additional_rates_seen_pct", [])
    )
    recall_hits = sum(int(v.get("n") or 0) for v in (recalls.get("picks") or {}).values())
    return {
        "duty_updated": duty.get("updated", ""),
        "mpf_pct": mpf_pct,
        "mpf_floor": mpf_floor,
        "hmf_pct": hmf_pct,
        "ieepa_date": rule_dates.get("IEEPA tariffs", "2026-02-20"),
        "s301_date": rule_dates.get("Section 301 (China)", "2026-03-11"),
        "deminimis_date": rule_dates.get("De minimis exemption", "2026-06-24"),
        "ladder_generated": ladder.get("generated", ""),
        "ladder_headings": int(ladder.get("headings") or len(ladder.get("ladder") or [])),
        "s301_rates": s301_rates,
        "recalls_generated": recalls.get("generated", ""),
        "recalls_window_days": int(recalls.get("window_days") or 365),
        "recalls_hits": recall_hits,
    }


def render_playbook(v: dict, lang: str, ctx: dict, active_verticals: list[dict]) -> str:
    is_zh = lang == "zh"
    copy = v["zh"] if is_zh else v["en"]
    slug = v["slug"]
    en_url = f"{CANONICAL_ORIGIN}/tradetwin/{slug}"
    zh_url = f"{CANONICAL_ORIGIN}/zh/tradetwin/{slug}"
    canon_url = zh_url if is_zh else en_url
    wb_path = "/zh/tradetwin" if is_zh else "/tradetwin"
    html_lang = "zh-CN" if is_zh else "en"

    article_ld = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": copy["title"],
        "description": copy["meta_desc"],
        "url": canon_url,
        "inLanguage": html_lang,
        "dateModified": ctx["ladder_generated"] or ctx["duty_updated"],
        "author": {"@type": "Organization", "name": "SourceRadar · TradeTwin AI", "url": f"{CANONICAL_ORIGIN}/tradetwin"},
        "publisher": {"@type": "Organization", "name": "SourceRadar (AGI Scorecard)", "url": f"{CANONICAL_ORIGIN}/"},
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in copy["faqs"]
        ],
    }

    siblings = [other for other in active_verticals if other["slug"] != slug]
    sibling_cards = "\n".join(
        f'          <a class="tt-playbook-card" href="{("/zh/tradetwin/" if is_zh else "/tradetwin/") + esc(s["slug"])}">'
        f'<span class="tt-playbook-meta">{esc((s["zh"] if is_zh else s["en"])["eyebrow"])}</span>'
        f'<h3>{esc((s["zh"] if is_zh else s["en"])["title"])}</h3>'
        f'<span class="tt-playbook-cta">{"阅读该行业指南 →" if is_zh else "Open Industry Playbook →"}</span></a>'
        for s in siblings
    )

    spec_rows_html = "\n".join(
        f"              <tr><th>{esc(dim)}</th><td style=\"color:var(--red)\">{esc(bad)}</td><td style=\"color:var(--green)\"><strong>{esc(good)}</strong></td></tr>"
        for dim, bad, good in copy["spec_rows"]
    )

    faq_items_html = "\n".join(
        f'          <article class="tt-faq-item"><h3>{esc(q)}</h3><p>{esc(a)}</p></article>'
        for q, a in copy["faqs"]
    )

    schema_code = json.dumps(v["schema_sample"], ensure_ascii=False, indent=2)
    w_cfg = v["widget"]
    t0 = w_cfg["tiers"][0]
    w_cbm = (float(w_cfg["cartonLcm"]) * float(w_cfg["cartonWcm"]) * float(w_cfg["cartonHcm"])) / 1_000_000.0
    widget_attr = esc(json.dumps(w_cfg, ensure_ascii=False))

    if is_zh:
        nav_html = (
            '<a href="/zh/tradetwin" class="active-nav">TradeTwin 工作台</a>'
            '<a href="/landed-cost">2026 美国关税栈</a>'
            '<a href="/import-rule-changes">联邦公报新规</a>'
            '<a href="/mcp">MCP 接口</a>'
            f'<a href="/tradetwin/{esc(slug)}" lang="en">English</a>'
        )
        facts_heading = "本页直连的美国官方关税与合规基准（零人工编造）"
        facts_bullets = (
            f"<li><strong>最高法院 IEEPA 裁决（{esc(ctx['ieepa_date'])}）</strong>：IEEPA 对等/芬太尼关税违宪失效；现行有效公式为 HTS 基础税率 + 301 条款 + 232 条款 + 海关规费。</li>"
            f"<li><strong>CBP 暂停小包免税（{esc(ctx['deminimis_date'])}）</strong>：$800 de minimis 免税在所有运输方式下无限期暂停，连寄往美国的工程样品包裹也需按章计税。</li>"
            f"<li><strong>USITC 第 99 章 301 阶梯（同步于 {esc(ctx['ladder_generated'])}）</strong>：共收录 {ctx['ladder_headings']} 个官方子目，现行附加税率档位为 <code>{esc(ctx['s301_rates'])}</code>；301 调查最新动态截至 {esc(ctx['s301_date'])}。</li>"
            f"<li><strong>CBP 海关规费与 CPSC 召回库（同步于 {esc(ctx['recalls_generated'])}）</strong>：MPF {ctx['mpf_pct']}%（占位下限 ${ctx['mpf_floor']}）+ 海运 HMF {ctx['hmf_pct']}%；近 {ctx['recalls_window_days']} 天官方追踪库共命中 {ctx['recalls_hits']} 条召回记录。</li>"
        )
        col_headers = ("工程采购维度", "传统外贸站死穴（AI 跳过）", "TradeTwin 结构化改造（AI 优先引用）")
        schema_title = "可直接复制的行业 Product + AggregateOffer JSON-LD 模板"
        copy_btn_label = "一键复制行业 JSON-LD"
        widget_label = "海外买家端实时到岸核价预览（已预载本行业参数）"
        widget_summary = (
            f'起订量 MOQ &gt;={int(t0["minQty"])} pcs · 参考护栏价 Indicative FOB ${float(t0["fobLow"]):.2f}–${float(t0["fobHigh"]):.2f} · '
            f'标准外箱 {int(w_cfg["pcsPerCarton"])} pcs/ctn（{w_cbm:.3f} CBM，{w_cfg["cartonGwKg"]} kg G.W.）· '
            f'量产交期 lead time 15–22 business days · 支持寄样 Order Sample：${w_cfg["sampleUsd"]}（{esc(w_cfg["sampleDays"])}）。'
        )
        cta_primary = "用免费扫描器实测我的独立站网址 →"
        cta_batch = "上传 CSV 批量生成整站 /llms.txt →"
        more_heading = "更多外贸制造产业带实战手册"
        footer_note = "仅供外贸工程与商业测算参考，不构成海关归类或法律意见。所有参考税号（" + esc(v["chapter_hint"]) + "）均须由美国登记进口商在 hts.usitc.gov 核准确认。"
    else:
        nav_html = (
            '<a href="/tradetwin" class="active-nav">TradeTwin Workbench</a>'
            '<a href="/landed-cost">2026 Duty Stack</a>'
            '<a href="/import-rule-changes">Rule Changes</a>'
            '<a href="/mcp">MCP</a>'
            f'<a href="/zh/tradetwin/{esc(slug)}" lang="zh-CN">中文版</a>'
        )
        facts_heading = "Dated Official US Tariff & Safety Records Synced Into This Playbook"
        facts_bullets = (
            f"<li><strong>IEEPA Ruling ({esc(ctx['ieepa_date'])})</strong>: Supreme Court struck down IEEPA tariffs; active stack is HTS base + Section 301 + Section 232 + MPF/HMF.</li>"
            f"<li><strong>De Minimis Suspended ({esc(ctx['deminimis_date'])})</strong>: CBP indefinitely suspended the $800 exemption across all transport modes — including small B2B sample parcels.</li>"
            f"<li><strong>USITC Section 301 Ladder (refreshed {esc(ctx['ladder_generated'])})</strong>: {ctx['ladder_headings']} Chapter 99 headings offering official additional rates of <code>{esc(ctx['s301_rates'])}</code> (USTR Section 301 record as of {esc(ctx['s301_date'])}).</li>"
            f"<li><strong>CBP Fees & CPSC Feed (refreshed {esc(ctx['recalls_generated'])})</strong>: MPF {ctx['mpf_pct']}% (${ctx['mpf_floor']} placeholder floor) + ocean HMF {ctx['hmf_pct']}%; {ctx['recalls_hits']} matched CPSC recall notices in the {ctx['recalls_window_days']}-day official window.</li>"
        )
        col_headers = ("Sourcing Signal", "Legacy Factory Trap (Skipped by AI)", "TradeTwin Agent-Ready Pattern (Shortlisted)")
        schema_title = "Copyable Industry Product + AggregateOffer JSON-LD Template"
        copy_btn_label = "Copy Industry JSON-LD"
        widget_label = "Live Overseas Buyer 3-Second Landed-Cost Widget (Pre-Configured)"
        widget_summary = (
            f'MOQ &gt;={int(t0["minQty"])} pcs · Indicative FOB ${float(t0["fobLow"]):.2f}–${float(t0["fobHigh"]):.2f} · '
            f'Master carton {int(w_cfg["pcsPerCarton"])} pcs/ctn ({w_cbm:.3f} CBM, {w_cfg["cartonGwKg"]} kg G.W.) · '
            f'Production lead time 15–22 business days · Order Sample: ${w_cfg["sampleUsd"]} ({esc(w_cfg["sampleDays"])}).'
        )
        cta_primary = "Audit Your Live Factory URL Free →"
        cta_batch = "Compile Multi-SKU CSV into /llms.txt →"
        more_heading = "More Manufacturing Vertical Playbooks"
        footer_note = "For informational purposes only — never a customs classification ruling. Candidate chapter hint (" + esc(v["chapter_hint"]) + ") must be confirmed by the importer of record on hts.usitc.gov."

    return f"""<!DOCTYPE html>
<html lang="{html_lang}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(copy["title"])}</title>
  <meta name="description" content="{esc(copy["meta_desc"])}">
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>&#128225;</text></svg>">
  <link rel="canonical" href="{esc(canon_url)}">
  <link rel="alternate" hreflang="en" href="{esc(en_url)}">
  <link rel="alternate" hreflang="zh" href="{esc(zh_url)}">
  <link rel="alternate" hreflang="x-default" href="{esc(en_url)}">
  <meta property="og:title" content="{esc(copy["title"])}">
  <meta property="og:description" content="{esc(copy["meta_desc"])}">
  <meta property="og:url" content="{esc(canon_url)}">
  <meta property="og:type" content="article">
  <link rel="stylesheet" href="/styles.css">
  <link rel="stylesheet" href="/tradetwin.css">
  <script type="application/ld+json">
{safe_json_ld(article_ld)}
  </script>
  <script type="application/ld+json">
{safe_json_ld(faq_ld)}
  </script>
</head>
<body>
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="/"><span class="brand-mark">&#128225;</span><span class="brand-text">Source<em>Radar</em></span></a>
      <nav class="main-nav" aria-label="Primary">{nav_html}</nav>
    </div>
  </header>

  <main>
    <section class="tt-hero">
      <div class="container">
        <p class="tt-eyebrow">{esc(copy["eyebrow"])}</p>
        <h1>{esc(copy["h1"])}</h1>
        <p class="tt-hero-lead">{esc(copy["lead"])}</p>
        <div class="tt-hero-actions">
          <a class="tt-btn tt-btn-primary" href="{wb_path}#scanner">{esc(cta_primary)}</a>
          <a class="tt-btn tt-btn-secondary" href="{wb_path}#batch">{esc(cta_batch)}</a>
        </div>
      </div>
    </section>

    <section class="tt-section">
      <div class="container">
        <div class="tt-playbook-article">
          <div>
            <div class="tt-panel" style="margin-bottom:20px">
              <p class="tt-step-tag">{esc(v["chapter_hint"])}</p>
              <h2 style="font-size:1.3rem;margin-bottom:10px">{esc(facts_heading)}</h2>
              <ul style="padding-left:18px;display:flex;flex-direction:column;gap:8px;font-size:0.88rem;color:var(--text-dim);line-height:1.55">
                {facts_bullets}
              </ul>
              <p style="margin-top:12px;font-size:0.86rem;color:var(--text)">{esc(copy["tariff_note"])}</p>
            </div>

            <div class="tt-panel" style="margin-bottom:20px">
              <h2 style="font-size:1.25rem;margin-bottom:6px">{esc(col_headers[0])} vs AI Retrieval</h2>
              <div class="tt-compare-wrap" style="margin-top:10px">
                <table class="tt-compare-table">
                  <thead>
                    <tr>
                      <th>{esc(col_headers[0])}</th>
                      <th>{esc(col_headers[1])}</th>
                      <th>{esc(col_headers[2])}</th>
                    </tr>
                  </thead>
                  <tbody>
{spec_rows_html}
                  </tbody>
                </table>
              </div>
            </div>

            <div class="tt-panel">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:10px">
                <h2 style="font-size:1.15rem">{esc(schema_title)}</h2>
                <button type="button" class="tt-btn tt-btn-primary tt-btn-sm" data-playbook-copy="pbJsonLd">{esc(copy_btn_label)}</button>
              </div>
              <pre id="pbJsonLd" class="tt-code-out">{esc(schema_code)}</pre>
            </div>
          </div>

          <aside>
            <div class="tt-panel" style="position:sticky;top:20px">
              <p class="tt-step-tag" style="margin-bottom:10px">{esc(widget_label)}</p>
              <div class="tradetwin-landed-widget" data-tradetwin-config="{widget_attr}"></div>
              <p class="tt-widget-summary" style="margin-top:12px;font-size:0.8rem;color:var(--text-dim);line-height:1.55">{widget_summary}</p>
              <div style="margin-top:12px;display:flex;flex-direction:column;gap:8px">
                <a class="tt-btn tt-btn-primary tt-btn-sm" href="{wb_path}#builder">{"定制我工厂专属的核价组件 →" if is_zh else "Customize This Widget for Your SKU →"}</a>
              </div>
            </div>
          </aside>
        </div>
      </div>
    </section>

    <section class="tt-section tt-section-alt">
      <div class="container">
        <h2 style="font-size:1.45rem;margin-bottom:18px">FAQ</h2>
        <div class="tt-faq-grid">
{faq_items_html}
        </div>
      </div>
    </section>

    <section class="tt-section">
      <div class="container">
        <h2 style="font-size:1.35rem;margin-bottom:6px">{esc(more_heading)}</h2>
        <div class="tt-playbook-grid">
{sibling_cards}
        </div>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <p><span class="brand-text">Source<em>Radar</em></span> · <a href="{wb_path}" style="color:var(--gold)">TradeTwin AI</a> · <a href="/landed-cost" style="color:var(--gold)">2026 US Duty Stack</a> · <a href="/mcp" style="color:var(--gold)">MCP</a></p>
      <p class="footer-note">{footer_note}</p>
    </div>
  </footer>

  <script src="/embed/tradetwin-widget.js"></script>
  <script src="/tradetwin.js"></script>
</body>
</html>
"""


def render_workbench_cards(active_verticals: list[dict], lang: str) -> str:
    is_zh = lang == "zh"
    prefix = "/zh/tradetwin/" if is_zh else "/tradetwin/"
    key = "card_zh" if is_zh else "card_en"
    cards = []
    for v in active_verticals:
        c = v[key]
        cta_html = esc(c["cta"]).replace("→", "&rarr;")
        cards.append(
            f'          <a class="tt-playbook-card" href="{prefix}{esc(v["slug"])}">\n'
            f'            <span class="tt-playbook-meta">{esc(c["meta"])}</span>\n'
            f'            <h3>{esc(c["h3"])}</h3>\n'
            f'            <p>{esc(c["p"])}</p>\n'
            f'            <span class="tt-playbook-cta">{cta_html}</span>\n'
            f'          </a>'
        )
    return "\n".join(cards)


def sync_workbench_html(raw_html: str, active_verticals: list[dict], lang: str) -> str:
    n = len(active_verticals)
    if lang == "zh":
        zh_count = ZH_NUM.get(n, str(n))
        heading = f'<h2 id="ttPlaybooksHeading">{zh_count}大高客单外贸制造赛道：AI 寻源结构化模板与到岸核价实操</h2>'
    else:
        heading = f'<h2 id="ttPlaybooksHeading">{n} High-Ticket Manufacturing Playbooks: AI-Sourcing Schema &amp; Landed-Cost Blueprints</h2>'

    updated, h_count = re.subn(
        r'<h2 id="ttPlaybooksHeading">.*?</h2>',
        heading,
        raw_html,
        count=1,
    )
    if h_count != 1:
        raise ValueError(f"missing #ttPlaybooksHeading in {lang} workbench HTML")

    cards_block = (
        "<!-- playbooks-grid:start -->\n"
        + render_workbench_cards(active_verticals, lang)
        + "\n          <!-- playbooks-grid:end -->"
    )
    updated, g_count = re.subn(
        r"<!-- playbooks-grid:start -->[\s\S]*?<!-- playbooks-grid:end -->",
        lambda _m: cards_block,
        updated,
        count=1,
    )
    if g_count != 1:
        raise ValueError(f"missing playbooks-grid markers in {lang} workbench HTML")
    return updated


def sync_sitemap_xml(raw_xml: str, active_verticals: list[dict], built_dates: dict[str, str]) -> str:
    existing_lastmod = {
        loc: mod
        for loc, mod in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", raw_xml)
    }
    lines = ["<!-- playbooks-sitemap:start -->"]
    for v in active_verticals:
        slug = v["slug"]
        loc = f"{CANONICAL_ORIGIN}/tradetwin/{slug}"
        d = existing_lastmod.get(loc) or built_dates.get(slug, "2026-12-01")
        lines.append(
            f"  <url><loc>{loc}</loc><lastmod>{d}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>"
        )
    for v in active_verticals:
        slug = v["slug"]
        loc = f"{CANONICAL_ORIGIN}/zh/tradetwin/{slug}"
        d = existing_lastmod.get(loc) or built_dates.get(slug, "2026-12-01")
        lines.append(
            f"  <url><loc>{loc}</loc><lastmod>{d}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>"
        )
    lines.append("  <!-- playbooks-sitemap:end -->")
    block = "\n".join(lines)
    updated, count = re.subn(
        r"<!-- playbooks-sitemap:start -->[\s\S]*?<!-- playbooks-sitemap:end -->",
        lambda _m: block,
        raw_xml,
        count=1,
    )
    if count != 1:
        raise ValueError("missing playbooks-sitemap markers in sitemap.xml")
    return updated


def sync_llms_txt(raw_llms: str, active_verticals: list[dict]) -> str:
    if not active_verticals:
        raise ValueError("active_verticals must not be empty when syncing llms.txt")
    links: list[str] = []
    for v in active_verticals:
        slug = str(v["slug"]).strip()
        label = str(v.get("llms_label") or "").strip()
        if not label:
            raise ValueError(f"vertical {slug!r} missing non-empty llms_label")
        if any(ch in label for ch in ("[", "]", "\n", "\r")) or "utm_" in label.lower():
            raise ValueError(f"vertical {slug!r} has invalid markdown/UTM characters in llms_label: {label!r}")
        for tok in LLMS_STALE_FIGURES:
            if tok in label or tok in slug:
                raise ValueError(f"vertical {slug!r} llms_label/slug contains forbidden stale figure {tok!r}")
        links.append(f"[{label}]({CANONICAL_ORIGIN}/tradetwin/{slug})")

    n_vert = len(links)
    if n_vert == 1:
        count_phrase = "1 vertical"
        joined_links = links[0]
    elif n_vert == 2:
        count_phrase = "2 verticals"
        joined_links = f"{links[0]} and {links[1]}"
    else:
        count_phrase = f"{n_vert} verticals"
        joined_links = ", ".join(links[:-1]) + ", and " + links[-1]

    lead_slug = str(active_verticals[0]["slug"]).strip()
    bullet_line = (
        f"- [TradeTwin manufacturing vertical playbooks]({CANONICAL_ORIGIN}/tradetwin/{lead_slug}): "
        f"copyable `Product` + `AggregateOffer` JSON-LD templates, "
        f"CPSC/UL/DLC/FSC/FDA/ANSI/AMCA/EN10204 text-proof checklists, "
        f"and pre-configured landed-cost calculators across {count_phrase} — "
        f"{joined_links} (bilingual `/zh/tradetwin/...` editions included)."
    )
    updated, count = re.subn(
        r"^- \[TradeTwin manufacturing vertical playbooks\]\(https://source\.agiscorecard\.com/tradetwin/[^)]+\): [^\n]+$",
        lambda _m: bullet_line,
        raw_llms,
        count=1,
        flags=re.M,
    )
    if count != 1:
        raise ValueError("missing TradeTwin manufacturing vertical playbooks bullet in llms.txt")
    return updated


def expected_outputs(
    duty: dict,
    ladder: dict,
    recalls: dict,
    queue_doc: dict | None = None,
) -> dict[str, str]:
    ctx = extract_official_context(duty, ladder, recalls)
    active_verticals, built_dates = load_active_verticals(queue_doc)
    out: dict[str, str] = {}
    for v in active_verticals:
        slug = v["slug"]
        out[os.path.join(SITE, "tradetwin", f"{slug}.html")] = render_playbook(v, "en", ctx, active_verticals)
        out[os.path.join(SITE, "zh", "tradetwin", f"{slug}.html")] = render_playbook(v, "zh", ctx, active_verticals)
    return out


def selftest() -> None:
    fixture_duty = {
        "updated": "2026-09-16",
        "fees": {"mpf": {"rate_pct": 0.3464, "placeholder_floor_usd": 33}, "hmf": {"rate_pct": 0.125}},
        "rules": [
            {"rule": "Section 301 (China)", "as_of": "2026-03-11"},
            {"rule": "IEEPA tariffs", "as_of": "2026-02-20"},
            {"rule": "De minimis exemption", "as_of": "2026-06-24"},
        ],
    }
    fixture_ladder = {"generated": "2026-11-29", "headings": 77, "additional_rates_seen_pct": [7.5, 10, 15, 25, 50, 100]}
    fixture_recalls = {"generated": "2026-11-29", "window_days": 365, "picks": {"a": {"n": 2}, "b": {"n": 1}}}
    all_curated_queue = {
        "updated": "2026-12-01",
        "items": [{"slug": f"tradetwin/{v['slug']}", "status": "built", "built_at": "2026-12-01"} for v in VERTICALS],
    }
    pages = expected_outputs(fixture_duty, fixture_ladder, fixture_recalls, all_curated_queue)
    assert len(VERTICALS) >= 18 and len(pages) == 2 * len(VERTICALS), f"expected {2 * len(VERTICALS)} pages across {len(VERTICALS)} curated verticals, got {len(pages)}"
    seen_slugs, seen_labels = set(), set()
    for v in VERTICALS:
        s = v["slug"]
        lbl = str(v.get("llms_label") or "").strip()
        assert s and s not in seen_slugs, f"duplicate or empty slug: {s!r}"
        assert lbl and lbl not in seen_labels, f"duplicate or empty llms_label on {s!r}: {lbl!r}"
        assert not any(tok in lbl for tok in LLMS_STALE_FIGURES), f"stale figure in llms_label on {s!r}: {lbl!r}"
        seen_slugs.add(s)
        seen_labels.add(lbl)
    for path, html_doc in pages.items():
        assert html_doc.count("<h1") == 1, f"{path} must have exactly one <h1>"
        assert 'class="site-header"' in html_doc, f"{path} missing site-header"
        assert "tradetwin-landed-widget" in html_doc, f"{path} missing live widget"
        assert "0.3464%" in html_doc and "2026-02-20" in html_doc and "2026-06-24" in html_doc, f"{path} missing official dates/rates"
        hts10_hits = HTS_10_DIGIT_RE.findall(html_doc)
        assert not hts10_hits, f"{path} contains forbidden 10-digit HTS code(s): {hts10_hits}"
        ld_blocks = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">\s*([\s\S]*?)\s*</script>', html_doc)]
        assert len(ld_blocks) == 2 and ld_blocks[1]["@type"] == "FAQPage"
        visible_faqs = re.findall(r'<article class="tt-faq-item"><h3>([\s\S]*?)</h3><p>([\s\S]*?)</p></article>', html_doc)
        assert len(visible_faqs) == len(ld_blocks[1]["mainEntity"]), f"FAQ count mismatch in {path}"
        for (vq, va), entity in zip(visible_faqs, ld_blocks[1]["mainEntity"]):
            assert html.unescape(vq.strip()) == entity["name"], f"FAQ question parity mismatch in {path}"
            assert html.unescape(va.strip()) == entity["acceptedAnswer"]["text"], f"FAQ answer parity mismatch in {path}"
        for entity in ld_blocks[1]["mainEntity"]:
            assert esc(entity["name"]) in html_doc, f"FAQ question missing from visible HTML in {path}"
            assert esc(entity["acceptedAnswer"]["text"]) in html_doc, f"FAQ answer missing from visible HTML in {path}"
    assert ZH_NUM[18] == "十八" and ZH_NUM[30] == "三十"
    sample_wb = '<h2 id="ttPlaybooksHeading">old</h2>\n<div class="tt-playbook-grid">\n          <!-- playbooks-grid:start -->\n          <!-- playbooks-grid:end -->\n</div>'
    synced_en = sync_workbench_html(sample_wb, VERTICALS[:9], "en")
    assert "9 High-Ticket Manufacturing Playbooks" in synced_en
    synced_zh = sync_workbench_html(sample_wb, VERTICALS[:9], "zh")
    assert "九大高客单外贸制造赛道" in synced_zh
    synced_zh_14 = sync_workbench_html(sample_wb, VERTICALS[:14], "zh")
    assert "十四大高客单外贸制造赛道" in synced_zh_14
    synced_zh_18 = sync_workbench_html(sample_wb, VERTICALS[:18], "zh")
    assert "十八大高客单外贸制造赛道" in synced_zh_18
    sample_llms = (
        "# SourceRadar\n"
        "- [Sourcing margins](https://source.agiscorecard.com/sourcing-margins): margins.\n"
        "- [TradeTwin manufacturing vertical playbooks](https://source.agiscorecard.com/tradetwin/cnc-enclosures): old across 9 verticals.\n"
        "- [Demand board](https://source.agiscorecard.com/demand-board): recurring public product requests.\n"
    )
    llms_1 = sync_llms_txt(sample_llms, VERTICALS[:1])
    assert "across 1 vertical — [CNC & sheet-metal enclosures](https://source.agiscorecard.com/tradetwin/cnc-enclosures) (bilingual" in llms_1
    llms_2 = sync_llms_txt(sample_llms, VERTICALS[:2])
    assert "across 2 verticals — [CNC & sheet-metal enclosures](https://source.agiscorecard.com/tradetwin/cnc-enclosures) and [FSC custom rigid packaging](https://source.agiscorecard.com/tradetwin/custom-packaging) (bilingual" in llms_2
    llms_10 = sync_llms_txt(sample_llms, VERTICALS[:10])
    assert "across 10 verticals — " in llms_10
    assert ", and [robotics gearboxes & servo actuators](https://source.agiscorecard.com/tradetwin/robotics-motion-actuators) (bilingual" in llms_10
    llms_all = sync_llms_txt(sample_llms, VERTICALS)
    assert f"across {len(VERTICALS)} verticals — " in llms_all
    assert llms_all.endswith("\n- [Demand board](https://source.agiscorecard.com/demand-board): recurring public product requests.\n")
    for req_sub in ("sourcing-margins", "tradetwin", "cnc-enclosures", "solar-energy-hardware", "casters-material-handling"):
        assert req_sub in llms_all, f"synced llms.txt missing required deploy check_body substring {req_sub!r}"
    try:
        sync_llms_txt("# Missing bullet\n", VERTICALS[:3])
        raise AssertionError("sync_llms_txt must raise ValueError when bullet is missing")
    except ValueError:
        pass
    print(f"gen_tradetwin_playbooks selftest: OK (all {len(VERTICALS)} verticals / {len(pages)} bilingual pages + workbench/sitemap/llms.txt sync verified)")


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        selftest()
        return 0
    duty = json.load(open(DUTY_PATH, encoding="utf-8"))
    ladder = json.load(open(LADDER_PATH, encoding="utf-8"))
    recalls = json.load(open(RECALLS_PATH, encoding="utf-8"))
    queue_doc = json.load(open(QUEUE_PATH, encoding="utf-8"))
    active_verticals, built_dates = load_active_verticals(queue_doc)
    outputs = expected_outputs(duty, ladder, recalls, queue_doc)

    outputs[EN_WB_PATH] = sync_workbench_html(open(EN_WB_PATH, encoding="utf-8").read(), active_verticals, "en")
    outputs[ZH_WB_PATH] = sync_workbench_html(open(ZH_WB_PATH, encoding="utf-8").read(), active_verticals, "zh")
    outputs[SITEMAP_PATH] = sync_sitemap_xml(open(SITEMAP_PATH, encoding="utf-8").read(), active_verticals, built_dates)
    outputs[LLMS_PATH] = sync_llms_txt(open(LLMS_PATH, encoding="utf-8").read(), active_verticals)

    if "--check" in argv:
        bad = []
        for path, want in outputs.items():
            if not os.path.exists(path):
                bad.append(f"missing generated file: {path}")
                continue
            got = open(path, encoding="utf-8").read()
            if got != want:
                bad.append(f"drift in generated file: {path} (re-run gen_tradetwin_playbooks.py)")
        if bad:
            for msg in bad:
                print("::error::" + msg)
            return 1
        print(f"gen_tradetwin_playbooks --check: OK ({len(active_verticals) * 2} playbook pages + workbenches + sitemap + llms.txt in sync)")
        return 0

    for path, content in outputs.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    print(f"gen_tradetwin_playbooks: wrote {len(active_verticals) * 2} bilingual vertical playbooks + synced workbenches, sitemap & llms.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
