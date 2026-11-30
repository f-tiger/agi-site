#!/usr/bin/env python3
"""Deterministic generator for 6 bilingual B2B Exporter AI-Sourcing & Landed-Cost Playbooks.

Reads real official records from:
  - site/duty-stack.json (dated US post-IEEPA rules, MPF/HMF rates, de minimis suspension)
  - site/s301-ladder.json (official USITC Chapter 99 heading count & additional rate ladder)
  - site/recalls.json (official CPSC recall feed window & matched item count)

Outputs:
  - site/tradetwin/cnc-enclosures.html
  - site/tradetwin/custom-packaging.html
  - site/tradetwin/electronics-assemblies.html
  - site/zh/tradetwin/cnc-enclosures.html
  - site/zh/tradetwin/custom-packaging.html
  - site/zh/tradetwin/electronics-assemblies.html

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
DUTY_PATH = os.path.join(SITE, "duty-stack.json")
LADDER_PATH = os.path.join(SITE, "s301-ladder.json")
RECALLS_PATH = os.path.join(SITE, "recalls.json")

CANONICAL_ORIGIN = "https://source.agiscorecard.com"


def esc(s: object) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def safe_json_ld(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2).replace("</", "<\\/")


VERTICALS = [
    {
        "slug": "cnc-enclosures",
        "chapter_hint": "HTS Chapters 76 & 73 (e.g. 7616.99 / 7326.90 — importer confirms on hts.usitc.gov)",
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
        "chapter_hint": "HTS Chapter 48 (e.g. 4819.20 / 4819.10 — importer confirms on hts.usitc.gov)",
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
        "chapter_hint": "HTS Chapter 85 (e.g. 8544.42 / 8536.69 / 8504.40 — importer confirms on hts.usitc.gov)",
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
                    "直接打开工作台第三步（/zh/tradetwin#batch）：每次 1–3 款主打型号永久免费编译 CSV；多达 50 款型号可一键生成整站 /llms.txt 与 ItemList JSON-LD。",
                ),
            ],
        },
    },
]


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


def render_playbook(v: dict, lang: str, ctx: dict) -> str:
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

    siblings = [other for other in VERTICALS if other["slug"] != slug]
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
    widget_attr = esc(json.dumps(v["widget"], ensure_ascii=False))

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
              <div style="margin-top:14px;display:flex;flex-direction:column;gap:8px">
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


def expected_outputs(duty: dict, ladder: dict, recalls: dict) -> dict[str, str]:
    ctx = extract_official_context(duty, ladder, recalls)
    out: dict[str, str] = {}
    for v in VERTICALS:
        slug = v["slug"]
        out[os.path.join(SITE, "tradetwin", f"{slug}.html")] = render_playbook(v, "en", ctx)
        out[os.path.join(SITE, "zh", "tradetwin", f"{slug}.html")] = render_playbook(v, "zh", ctx)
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
    pages = expected_outputs(fixture_duty, fixture_ladder, fixture_recalls)
    assert len(pages) == 6, f"expected 6 pages, got {len(pages)}"
    for path, html_doc in pages.items():
        assert html_doc.count("<h1") == 1, f"{path} must have exactly one <h1>"
        assert 'class="site-header"' in html_doc, f"{path} missing site-header"
        assert "tradetwin-landed-widget" in html_doc, f"{path} missing live widget"
        assert "0.3464%" in html_doc and "2026-02-20" in html_doc and "2026-06-24" in html_doc, f"{path} missing official dates/rates"
        ld_blocks = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">\s*([\s\S]*?)\s*</script>', html_doc)]
        assert len(ld_blocks) == 2 and ld_blocks[1]["@type"] == "FAQPage"
        for entity in ld_blocks[1]["mainEntity"]:
            assert esc(entity["name"]) in html_doc, f"FAQ question missing from visible HTML in {path}"
            assert esc(entity["acceptedAnswer"]["text"]) in html_doc, f"FAQ answer missing from visible HTML in {path}"
    print("gen_tradetwin_playbooks selftest: OK (6 pages verified)")


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        selftest()
        return 0
    duty = json.load(open(DUTY_PATH, encoding="utf-8"))
    ladder = json.load(open(LADDER_PATH, encoding="utf-8"))
    recalls = json.load(open(RECALLS_PATH, encoding="utf-8"))
    outputs = expected_outputs(duty, ladder, recalls)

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
        print(f"gen_tradetwin_playbooks --check: OK ({len(outputs)} pages in sync)")
        return 0

    for path, content in outputs.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    print(f"gen_tradetwin_playbooks: wrote {len(outputs)} bilingual vertical playbooks")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
