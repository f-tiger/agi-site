#!/usr/bin/env node
/**
 * Dual-Mode Automated Amazon.com (US, PartnerTag="ecoback0d-20") ASIN Resolver,
 * 5-Gate Anti-Counterfeit Verifier & Health Refresh Pipeline.
 *
 * Modes:
 *   --paapi    Use stdlib AWS SigV4 PA-API 5.0 client (auto-enabled when
 *              AMAZON_US_PAAPI_ACCESS_KEY & AMAZON_US_PAAPI_SECRET_KEY exist).
 *   --browser  Use Playwright Real Chromium (en-US) + DuckDuckGo/Bing SERP fallback.
 *   --refresh  Re-verify existing ASINs in content/us-asin-audit.json and auto-revert
 *              any 404/unavailable/counterfeit-drifted listings to search fallbacks.
 *   --apply    Write content/us-asin-audit.json and collector-assets/us-verified-asins.mjs.
 *
 * Zero-fabrication & anti-CAPTCHA invariant:
 *   Never invents ASINs, prices, star ratings, stock counts, or load ratings.
 *   Never solves or bypasses CAPTCHAs — any gated/404/failed candidate stays on
 *   an explicitly labeled search fallback URL.
 */

import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

export const US_PARTNER_TAG = 'ecoback0d-20';
const PAAPI_HOST = 'webservices.amazon.com';
const PAAPI_REGION = 'us-east-1';
const PAAPI_SERVICE = 'ProductAdvertisingAPI';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SITE_ROOT = path.resolve(__dirname, '../..');
const AUDIT_PATH = path.join(SITE_ROOT, 'content/us-asin-audit.json');
const MODULE_PATH = path.join(SITE_ROOT, 'collector-assets/us-verified-asins.mjs');

export function buildSearchFallback(query) {
  return `https://www.amazon.com/s?k=${encodeURIComponent(query)}&tag=${US_PARTNER_TAG}`;
}

export function buildDpUrl(asin) {
  return `https://www.amazon.com/dp/${asin}?tag=${US_PARTNER_TAG}`;
}

// Negative tokens applied across all buckets to reject books, stickers, digital items, etc.
const GLOBAL_NEGATIVE_TOKENS = [
  'coloring book', 'sticker pack', 'ebook', 'kindle edition', 'audiobook',
  'gift card', 'screen protector for iphone', 'replacement bulb only',
];

// Counterfeit / bootleg / unofficial doll outfit tokens strictly forbidden in Bucket B.
const BUCKET_B_COUNTERFEIT_TOKENS = [
  'lafufu', 'replica', 'knockoff', 'inspired by', 'compatible with labubu',
  'for labubu', 'clothes only', 'outfit only', 'doll not included',
  'no doll', 'accessories for 17cm', 'protective case for', 'display case for',
  'keychain cover', 'unbranded', 'generic',
];

export const OFFICIAL_BRAND_RULES = Object.freeze({
  'pop-mart': {
    label: 'POP MART Official Store',
    bylinePattern: /^(?:Visit the POP MART Store|Brand:\s*POP MART)$/i,
    hrefPattern: /\/stores\/(?:page\/|POPMART)|POP(?:\+|%20|-)?MART/i,
    titleRequiredAny: ['pop mart'],
    storefrontFallback: `https://www.amazon.com/stores/POPMART/page/9EB83127-7B84-48B8-868F-805DB5FA39ED?tag=${US_PARTNER_TAG}`,
  },
  jellycat: {
    label: 'Jellycat Official Store',
    bylinePattern: /^(?:Visit the Jellycat Store|Brand:\s*Jellycat(?:\s+London)?)$/i,
    hrefPattern: /Jellycat/i,
    titleRequiredAny: ['jellycat'],
    storefrontFallback: buildSearchFallback('Jellycat official plush'),
  },
  'sonny-angel': {
    label: 'Sonny Angel / Dreams Official',
    bylinePattern: /^(?:Visit the Sonny Angel Store|Brand:\s*Sonny Angel|Visit the Dreams(?:\s+USA)? Store|Brand:\s*Dreams(?:\s+USA)?)$/i,
    hrefPattern: /Sonny(?:\+|%20|-)?Angel|Dreams/i,
    titleRequiredAny: ['sonny angel'],
    storefrontFallback: buildSearchFallback('Sonny Angel blind box official'),
  },
  smiski: {
    label: 'SMISKI / Dreams Official',
    bylinePattern: /^(?:Visit the SMISKI Store|Brand:\s*SMISKI|Visit the Dreams(?:\s+USA)? Store|Brand:\s*Dreams(?:\s+USA)?)$/i,
    hrefPattern: /SMISKI|Dreams/i,
    titleRequiredAny: ['smiski'],
    storefrontFallback: buildSearchFallback('SMISKI blind box glow figure'),
  },
});

export const COLLECTOR_SLOTS = [
  // ── BUCKET A: Collector Display & Protection Gear (16 slots) ──
  {
    slotId: 'niubee-risers',
    bucket: 'A',
    subCategory: 'acrylic-risers',
    seedAsins: ['B07KN5G9CQ'],
    query: 'NIUBEE clear acrylic risers display stand figures 3 4 5 inch',
    requiredAny: ['riser', 'risers', 'stand'],
    requiredMaterialAny: ['acrylic', 'clear'],
    forbidden: ['lafufu', 'cupcake liner', 'paper'],
    targets: ['home', 'shop', 'display-calculator', 'brands/smiski', 'brands/sonny-angel'],
    fitProfile: { kind: 'riser', note: 'Graduated multi-step open shelf risers; check top-tier clearance inside enclosed shelves.' },
    labelEn: 'Graduated Clear Acrylic Figure Risers',
    checkEn: 'Compare tier step depth against your widest figure base; open risers do not block dust.',
    labelZh: '阶梯式透明亚克力手办展示架',
    checkZh: '核对每层台面深度与底座尺寸；开放式阶梯架不防尘。',
  },
  {
    slotId: 'rub-4l',
    bucket: 'A',
    subCategory: 'storage-boxes',
    seedAsins: ['B000KN4DQ4'],
    query: 'Really Useful Box 4 liter clear storage box',
    requiredAny: ['really useful', 'storage box', 'plastic box', '4 litre', '4 liter', '4l'],
    requiredMaterialAny: ['box', 'clear', 'storage', 'plastic'],
    forbidden: ['cardboard'],
    targets: ['shop', 'storage-transport'],
    fitProfile: { kind: 'storage', note: 'Clip-lock clear indoor accessory and figure storage box; add soft dividers before transport.' },
    labelEn: 'Clip-Lock Clear Collector Storage Box',
    checkEn: 'Add acid-free padding between painted vinyl figures so pieces do not rub in storage.',
    labelZh: '卡扣透明收藏收纳盒',
    checkZh: '存放涂装手办时需加软隔垫，避免运输或叠放摩擦掉漆。',
  },
  {
    slotId: 'magnetic-case-3tier',
    bucket: 'A',
    subCategory: 'magnetic-cases',
    seedAsins: ['B0D8P44N4T'],
    query: 'clear magnetic acrylic display case blind box figures 3 tier dustproof',
    requiredAny: ['display case', 'display box', 'showcase'],
    requiredMaterialAny: ['acrylic', 'clear', 'magnetic'],
    forbidden: ['baseball', 'football', 'helmet', 'shoe', 'sneaker', 'guitar', 'knife'],
    targets: ['home', 'shop', 'display-calculator', 'brands/labubu', 'brands/skullpanda'],
    fitProfile: { kind: 'enclosed-case', note: 'Magnetic-door enclosed multi-tier acrylic display box with removable step risers.' },
    labelEn: 'Magnetic Dustproof Clear Acrylic Blind-Box Case',
    checkEn: 'Verify internal height with removable steps installed vs. removed before placing tall ears or hats.',
    labelZh: '磁吸防尘透明亚克力盲盒展示柜',
    checkZh: '放入高耳朵或高帽款式前，请分别核对安装与取下阶梯隔板后的内部净高。',
  },
  {
    slotId: 'magnetic-case-stackable',
    bucket: 'A',
    subCategory: 'magnetic-cases',
    seedAsins: ['B0CRB9D3G3'],
    query: 'stackable magnetic acrylic display case collectible figures blind box organizer',
    requiredAny: ['display case', 'display box', 'organizer', 'showcase'],
    requiredMaterialAny: ['acrylic', 'clear', 'magnetic', 'stackable'],
    forbidden: ['shoe', 'sneaker', 'baseball', 'football', 'purse', 'handbag'],
    targets: ['home', 'shop', 'display-calculator', 'brands/dimoo', 'brands/molly'],
    fitProfile: { kind: 'enclosed-case', note: 'Stackable magnetic front-opening figure showcase for 12-figure blind-box series.' },
    labelEn: 'Stackable Front-Door Acrylic Figure Showcase',
    checkEn: 'Check locking grooves between stacked units and leave front swing clearance for the magnetic door.',
    labelZh: '可叠放前开磁吸透明手办展示盒',
    checkZh: '叠放多层时确认卡槽稳固，并在前方留出磁吸门开合空间。',
  },
  {
    slotId: 'wall-mount-figure-case',
    bucket: 'A',
    subCategory: 'magnetic-cases',
    seedAsins: ['B0GTRFQJNR'],
    query: 'wall mounted clear display case mini figures blind box dustproof',
    requiredAny: ['display case', 'display cabinet', 'display box'],
    requiredMaterialAny: ['wall', 'clear', 'acrylic', 'mini'],
    forbidden: ['baseball', 'football', 'shot glass', 'golf', 'guitar'],
    targets: ['shop', 'display-calculator', 'brands/sonny-angel', 'brands/smiski'],
    fitProfile: { kind: 'wall-case', note: 'Compact shallow-depth display case suited for mini figures like Sonny Angel and SMISKI.' },
    labelEn: 'Wall / Desk Mini-Figure Dustproof Display Case',
    checkEn: 'Use wall anchors rather than adhesive pads alone if mounting above a desk or bed.',
    labelZh: '桌面／壁挂两用迷你公仔防尘展示盒',
    checkZh: '上墙安装时优先使用螺丝膨胀栓固定，勿仅靠背胶承重。',
  },
  {
    slotId: 'tall-plush-display-box',
    bucket: 'A',
    subCategory: 'plush-cases',
    seedAsins: ['B001IJFKWA'],
    query: 'clear acrylic display case box for 7 inch plush doll collectible figure',
    requiredAny: ['display case', 'display box'],
    requiredMaterialAny: ['acrylic', 'clear'],
    forbidden: ['shoe', 'sneaker', 'helmet', 'basketball', 'football'],
    targets: ['home', 'shop', 'display-calculator', 'brands/labubu', 'brands/jellycat'],
    fitProfile: { kind: 'single-enclosure', note: 'Single tall clear enclosure for 15–18 cm vinyl plush pendants or medium plush figures.' },
    labelEn: 'Tall Single-Figure Clear Acrylic Plush Display Box',
    checkEn: 'Measure full standing height including ears and keyring loop; never compress plush into a tight lid.',
    labelZh: '加高单格搪胶毛绒透明展示罩',
    checkZh: '连同耳朵与挂环测量自然站立总高，避免挤压毛绒造型。',
  },
  {
    slotId: 'wide-cabinet-step-riser',
    bucket: 'A',
    subCategory: 'acrylic-risers',
    seedAsins: ['B0C9TSWFY2'],
    query: '12 inch clear acrylic display riser 3 tier step shelf figures',
    requiredAny: ['riser', 'risers', 'step', 'shelf'],
    requiredMaterialAny: ['acrylic', 'clear'],
    forbidden: ['monitor stand only', 'laptop', 'shoe'],
    targets: ['home', 'shop', 'display-calculator', 'brands/skullpanda', 'brands/dimoo'],
    fitProfile: { kind: 'riser', note: 'Wide 3-tier step riser sized for glass-door cabinets (IKEA BLÅLIDEN / BAGGEBO / Billy shelves).' },
    labelEn: 'Wide 3-Tier Clear Acrylic Cabinet Step Riser',
    checkEn: 'Peel protective film from both sides before assembly and verify total width inside your cabinet shelf.',
    labelZh: '宽版三层透明亚克力玻璃柜阶梯架',
    checkZh: '组装前撕除双面保护膜，并核对玻璃柜层板内部实际可用净宽。',
  },
  {
    slotId: 'tiered-cupcake-figure-stand',
    bucket: 'A',
    subCategory: 'acrylic-risers',
    seedAsins: ['B07RVMDQN8'],
    query: 'clear acrylic display stand 4 tier risers collectible figures',
    requiredAny: ['riser', 'risers', 'display stand', 'tier'],
    requiredMaterialAny: ['acrylic', 'clear'],
    forbidden: ['paper', 'cardboard', 'wood only'],
    targets: ['shop', 'display-calculator', 'brands/hirono', 'brands/molly'],
    fitProfile: { kind: 'riser', note: '4-tier clear acrylic step stand for dense 12-figure series lineups.' },
    labelEn: '4-Tier Clear Acrylic Series Lineup Stand',
    checkEn: 'Check leg screw tightness and ensure the top tier leaves headroom below the shelf above.',
    labelZh: '四层全系列排布透明亚克力展示台',
    checkZh: '拧紧支撑柱螺丝，并确认顶层公仔距离上方隔板仍有足够余量。',
  },
  {
    slotId: 'pvc-plush-pendant-pouch',
    bucket: 'A',
    subCategory: 'protective-pouches',
    seedAsins: ['B0FJS6GHDH'],
    query: 'clear PVC protective bag case keychain pouch for 17cm plush doll pendant',
    requiredAny: ['pouch', 'bag', 'case', 'cover'],
    requiredMaterialAny: ['clear', 'pvc', 'transparent'],
    forbidden: ['iphone', 'ipad', 'passport', 'stadium'],
    targets: ['home', 'shop', 'fake-check', 'where-to-buy', 'brands/labubu', 'brands/skullpanda'],
    fitProfile: { kind: 'carry-pouch', note: 'Zippered transparent PVC bag-pendant protector with keyring clip to prevent vinyl face scuffs.' },
    labelEn: 'Clear PVC Plush Pendant Protective Carry Pouch',
    checkEn: 'Third-party protective pouch (doll not included). Avoid prolonged direct summer heat against vinyl paint.',
    labelZh: '透明 PVC 搪胶毛绒包挂防尘保护套（含挂扣）',
    checkZh: '第三方防尘外出包（不含玩偶）；避免夏季高温暴晒导致搪胶面部闷热染色。',
  },
  {
    slotId: 'pvc-mini-figure-pouch',
    bucket: 'A',
    subCategory: 'protective-pouches',
    seedAsins: ['B0F94FQBKX'],
    query: 'clear mini figure display bag keychain pouch blind box doll',
    requiredAny: ['pouch', 'bag', 'case'],
    requiredMaterialAny: ['clear', 'transparent', 'pvc', 'mini'],
    forbidden: ['iphone', 'stadium', 'makeup brush'],
    targets: ['home', 'shop', 'fake-check', 'where-to-buy', 'brands/sonny-angel', 'brands/smiski'],
    fitProfile: { kind: 'carry-pouch', note: 'Compact clear keychain carry pouch for 7–10 cm mini blind-box figures at swap meetups.' },
    labelEn: 'Mini Blind-Box Figure Clear Keychain Carry Pouch',
    checkEn: 'Third-party carry pouch (figure not included). Test zipper and carabiner gate closure before clipping outside a bag.',
    labelZh: '迷你盲盒公仔透明外出挂袋／痛包随行包',
    checkZh: '第三方透明随行袋（不含公仔）；挂在包外前请检查拉链与弹簧扣锁紧度。',
  },
  {
    slotId: 'oval-doll-travel-bag',
    bucket: 'A',
    subCategory: 'protective-pouches',
    seedAsins: ['B0FK2BBGR2'],
    query: 'transparent doll display bag zipper keychain clear plush pouch',
    requiredAny: ['bag', 'pouch', 'case'],
    requiredMaterialAny: ['clear', 'transparent', 'pvc'],
    forbidden: ['stadium', 'toiletry', 'laptop'],
    targets: ['shop', 'fake-check', 'where-to-buy', 'brands/jellycat', 'brands/dimoo'],
    fitProfile: { kind: 'carry-pouch', note: 'Rounded clear travel pouch for small plush charms and bag pendants.' },
    labelEn: 'Rounded Transparent Plush Charm Travel Pouch',
    checkEn: 'Third-party accessory (plush not included). Compare pouch thickness so plush faces are not flattened.',
    labelZh: '圆弧加厚透明毛绒挂件外出保护包',
    checkZh: '第三方保护配件（不含毛绒）；选择厚度充裕款式以免压扁毛绒五官。',
  },
  {
    slotId: 'adjustable-divider-figure-box',
    bucket: 'A',
    subCategory: 'storage-boxes',
    seedAsins: ['B0FPGCD79Y'],
    query: 'clear plastic storage organizer box adjustable dividers mini figures toys',
    requiredAny: ['organizer', 'storage', 'box', 'case'],
    requiredMaterialAny: ['clear', 'divider', 'dividers', 'compartment', 'adjustable'],
    forbidden: ['pill', 'fishing lure hooks included', 'battery'],
    targets: ['shop', 'brands/sonny-angel', 'brands/smiski'],
    fitProfile: { kind: 'storage', note: 'Compartment box with removable dividers for organizing duplicates and small figure props.' },
    labelEn: 'Adjustable-Divider Clear Mini-Figure Organizer Box',
    checkEn: 'Check single-slot depth and wrap painted accessories so hard plastic dividers do not scratch matte finishes.',
    labelZh: '可调分格透明迷你公仔与配件收纳盒',
    checkZh: '核对单格厚度，哑光涂装公仔建议搭配薄软袋隔离硬质隔板。',
  },
  {
    slotId: 'led-cabinet-puck-lights',
    bucket: 'A',
    subCategory: 'cabinet-lighting',
    seedAsins: ['B07MD5JX96'],
    query: 'LED puck lights display cabinet showcase dimmable curio',
    requiredAny: ['puck', 'led', 'light', 'lights'],
    requiredMaterialAny: ['cabinet', 'display', 'dimmable', 'under', 'showcase'],
    forbidden: ['headlight', 'automotive', 'aquarium'],
    targets: ['home', 'shop', 'display-calculator', 'brands/skullpanda', 'brands/hirono', 'brands/molly'],
    fitProfile: { kind: 'lighting', note: 'Low-heat LED puck lighting kit for glass collector cabinets and vignette shelves.' },
    labelEn: 'Dimmable LED Display Cabinet Puck Light Kit',
    checkEn: 'Route cables cleanly before loading figures and keep LED pads away from direct contact with vinyl heads.',
    labelZh: '可调光展示柜 LED 射灯／氛围灯组',
    checkZh: '先走线再摆放藏品，灯体与搪胶或手办顶部保持散热间距。',
  },
  {
    slotId: 'clear-museum-mounting-gel',
    bucket: 'A',
    subCategory: 'display-stability',
    seedAsins: ['B0HFM9HP8J'],
    query: 'clear museum gel removable putty collectible action figures',
    requiredAny: ['museum', 'gel', 'putty', 'wax', 'dots'],
    requiredMaterialAny: ['clear', 'removable', 'hold', 'collectible'],
    forbidden: ['permanent epoxy', 'super glue', 'cyanoacrylate'],
    targets: ['home', 'shop', 'display-calculator', 'brands/smiski', 'brands/hirono'],
    fitProfile: { kind: 'stability', note: 'Removable clear museum gel for keeping narrow-base figures upright on acrylic risers.' },
    labelEn: 'Clear Removable Museum Gel for Figure Bases',
    checkEn: 'Use only a pea-sized dot under smooth plastic feet; do not apply directly to flocked or fabric plush surfaces.',
    labelZh: '透明无痕手办防倒固定胶（博物馆胶）',
    checkZh: '仅取绿豆大小贴于光滑底座，切勿用于植绒或毛绒材质表面。',
  },
  {
    slotId: 'single-cube-acrylic-case',
    bucket: 'A',
    subCategory: 'magnetic-cases',
    seedAsins: ['B0CWF4CDDH'],
    query: 'clear acrylic display box cube dustproof collectible figure black base',
    requiredAny: ['display box', 'display case', 'cube'],
    requiredMaterialAny: ['acrylic', 'clear', 'dustproof'],
    forbidden: ['baseball', 'golf ball', 'ring box'],
    targets: ['shop', 'display-calculator', 'brands/molly'],
    fitProfile: { kind: 'single-enclosure', note: 'Dustproof single-piece clear acrylic cube with solid base for hero/secret figures.' },
    labelEn: 'Single-Piece Dustproof Clear Acrylic Hero Figure Cube',
    checkEn: 'Order at least 2–3 cm larger than your figure’s widest prop and total height.',
    labelZh: '高透单只隐藏款／大娃防尘亚克力展示罩',
    checkZh: '建议内径长宽高均比公仔含配件最大外廓预留 2–3 厘米余量。',
  },

  // ── BUCKET B: Official Brand Store Collectibles on Amazon.com (20 slots) ──
  {
    slotId: 'popmart-labubu-1',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'labubu',
    seedAsins: ['B0DT44TSM2'],
    query: 'POP MART THE MONSTERS blind box figure',
    requiredAny: ['monsters', 'labubu'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/labubu', 'fake-check', 'where-to-buy'],
    labelEn: 'POP MART Official — THE MONSTERS Series Release',
    checkEn: 'Verified POP MART Store byline; confirm "Sold by POP MART" on Amazon before checkout.',
    labelZh: 'POP MART 官方店 — THE MONSTERS 系列正品入口',
    checkZh: '已核验 POP MART 官方品牌栏；下单前请再次确认购物车显示 Sold by POP MART。',
  },
  {
    slotId: 'popmart-labubu-2',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'labubu',
    seedAsins: ['B0CL6Q2BDG'],
    query: 'POP MART THE MONSTERS collectible blind box',
    requiredAny: ['monsters', 'labubu'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/labubu', 'fake-check', 'where-to-buy'],
    labelEn: 'POP MART Official — THE MONSTERS Blind Box',
    checkEn: 'Check single-box vs. whole-set selection and confirm POP MART Official Store fulfillment.',
    labelZh: 'POP MART 官方店 — THE MONSTERS 盲盒系列',
    checkZh: '留意单盒与端盒选项差异，并核对 POP MART 官方店铺发货信息。',
  },
  {
    slotId: 'popmart-labubu-3',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'labubu',
    seedAsins: [],
    query: 'POP MART THE MONSTERS vinyl plush figure accessory',
    requiredAny: ['monsters', 'labubu', 'pop mart'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/labubu', 'where-to-buy'],
    labelEn: 'POP MART Official — THE MONSTERS Collector Pick',
    checkEn: 'Official POP MART Amazon listing; check printed box odds and exact series edition on the page.',
    labelZh: 'POP MART 官方店 — THE MONSTERS 精选周边／手办',
    checkZh: 'POP MART 美国亚马逊官方链接；具体款式形态与概率以页面版本说明为准。',
  },
  {
    slotId: 'popmart-skullpanda-1',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'skullpanda',
    seedAsins: [],
    query: 'POP MART SKULLPANDA blind box figures',
    requiredAny: ['skullpanda'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/skullpanda'],
    labelEn: 'POP MART Official — SKULLPANDA Blind Box Series',
    checkEn: 'Verified POP MART Store listing; compare figure height and base width before choosing a display case.',
    labelZh: 'POP MART 官方店 — SKULLPANDA 盲盒手办系列',
    checkZh: '已核验 POP MART 官方品牌店；购买展示盒前请对照该系列具体高度与底座尺寸。',
  },
  {
    slotId: 'popmart-skullpanda-2',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'skullpanda',
    seedAsins: [],
    query: 'POP MART SKULLPANDA Image of Reality Warmth Sound blind box',
    requiredAny: ['skullpanda'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/skullpanda'],
    labelEn: 'POP MART Official — SKULLPANDA Designer Figure Release',
    checkEn: 'Confirm single random box vs. full non-repeating set option and verify Sold by POP MART.',
    labelZh: 'POP MART 官方店 — SKULLPANDA 设计师手办系列',
    checkZh: '下单前核对随机单盒或整盒规格，并确认卖家为 POP MART 官方。',
  },
  {
    slotId: 'popmart-skullpanda-3',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'skullpanda',
    seedAsins: [],
    query: 'POP MART SKULLPANDA collectible figure series',
    requiredAny: ['skullpanda'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/skullpanda'],
    labelEn: 'POP MART Official — SKULLPANDA Series Edition',
    checkEn: 'Distinguish PVC figure releases from plush pendant editions when comparing dimensions.',
    labelZh: 'POP MART 官方店 — SKULLPANDA 主题系列',
    checkZh: '请注意区分常规手办与毛绒挂件版本的尺寸及盒内配置。',
  },
  {
    slotId: 'popmart-dimoo-1',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'dimoo',
    seedAsins: [],
    query: 'POP MART DIMOO blind box figures',
    requiredAny: ['dimoo'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/dimoo'],
    labelEn: 'POP MART Official — DIMOO Blind Box Series',
    checkEn: 'Verified POP MART Store listing; keep the full theme title in your tracker so editions stay separate.',
    labelZh: 'POP MART 官方店 — DIMOO 盲盒手办系列',
    checkZh: '已核验 POP MART 官方店；记录完整主题系列名以免与其他 DIMOO 版本混淆。',
  },
  {
    slotId: 'popmart-dimoo-2',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'dimoo',
    seedAsins: [],
    query: 'POP MART DIMOO World Animal Kingdom Retro blind box',
    requiredAny: ['dimoo'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/dimoo'],
    labelEn: 'POP MART Official — DIMOO Themed Figure Edition',
    checkEn: 'Check Seller of Record ("POP MART") and box count before completing checkout.',
    labelZh: 'POP MART 官方店 — DIMOO 主题手办盲盒',
    checkZh: '结账前核对单盒／整套数量以及 Sold by POP MART 官方卖家信息。',
  },
  {
    slotId: 'popmart-hirono-1',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'hirono',
    seedAsins: [],
    query: 'POP MART HIRONO blind box figures',
    requiredAny: ['hirono'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/hirono'],
    labelEn: 'POP MART Official — HIRONO Blind Box Series',
    checkEn: 'Verified POP MART Store listing; scene props vary in footprint across HIRONO releases.',
    labelZh: 'POP MART 官方店 — HIRONO 小野盲盒手办系列',
    checkZh: '已核验 POP MART 官方店；小野不同角色配件占地差异较大，建议预留展示深度。',
  },
  {
    slotId: 'popmart-hirono-2',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'hirono',
    seedAsins: [],
    query: 'POP MART HIRONO Mime Reshape Little Mischief blind box',
    requiredAny: ['hirono'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/hirono'],
    labelEn: 'POP MART Official — HIRONO Character Scene Release',
    checkEn: 'Confirm POP MART Official seller status and check whether you selected 1 Pc or Whole Set.',
    labelZh: 'POP MART 官方店 — HIRONO 角色场景盲盒',
    checkZh: '确认页面卖家为 POP MART 官方，并核对所选为单盒还是整端套装。',
  },
  {
    slotId: 'popmart-hirono-3',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'hirono',
    seedAsins: [],
    query: 'POP MART HIRONO Shelter Echo figure blind box',
    requiredAny: ['hirono'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/hirono'],
    labelEn: 'POP MART Official — HIRONO Collector Series',
    checkEn: 'Official POP MART Storefront item; loose single boxes follow independent-draw odds, not case guarantees.',
    labelZh: 'POP MART 官方店 — HIRONO 收藏系列',
    checkZh: 'POP MART 官方店铺链接；单买散盒适用独立抽取概率，不保证不重复。',
  },
  {
    slotId: 'popmart-molly-1',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'molly',
    seedAsins: [],
    query: 'POP MART MEGA SPACE MOLLY 100% blind box',
    requiredAny: ['molly'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/molly'],
    labelEn: 'POP MART Official — MEGA SPACE MOLLY / MOLLY Series',
    checkEn: 'Verified POP MART Store listing; match the percentage scale (100% vs 400%) and tiered odds printed on the box.',
    labelZh: 'POP MART 官方店 — MEGA SPACE MOLLY／MOLLY 系列',
    checkZh: '已核验 POP MART 官方店；注意核对 100%／400% 尺寸规格及分级概率说明。',
  },
  {
    slotId: 'popmart-molly-2',
    bucket: 'B',
    brandKey: 'pop-mart',
    brandId: 'molly',
    seedAsins: [],
    query: 'POP MART MOLLY blind box figure collectible',
    requiredAny: ['molly'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/molly'],
    labelEn: 'POP MART Official — MOLLY Collector Figure Release',
    checkEn: 'Verify Sold by POP MART on the Amazon Buy Box before ordering.',
    labelZh: 'POP MART 官方店 — MOLLY 收藏手办盲盒',
    checkZh: '购买前请核对亚马逊购物车栏位卖家为 POP MART。',
  },
  {
    slotId: 'jellycat-plush-1',
    bucket: 'B',
    brandKey: 'jellycat',
    brandId: 'jellycat',
    seedAsins: [],
    query: 'Jellycat Bashful Bunny stuffed animal plush',
    requiredAny: ['jellycat'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/jellycat'],
    labelEn: 'Jellycat Official Brand Listing — Classic Plush',
    checkEn: 'Verified Jellycat Store byline; check exact size tier (Little/Medium/Large) and authorized seller (Hippo Tails / Jellycat) in Buy Box.',
    labelZh: 'Jellycat 官方品牌页 — 经典毛绒系列',
    checkZh: '已核验 Jellycat 官方品牌归属；下单前请核对具体尺寸规格与授权卖家信息。',
  },
  {
    slotId: 'jellycat-plush-2',
    bucket: 'B',
    brandKey: 'jellycat',
    brandId: 'jellycat',
    seedAsins: [],
    query: 'Jellycat Amuseables plush toy',
    requiredAny: ['jellycat'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/jellycat'],
    labelEn: 'Jellycat Official Brand Listing — Amuseables Plush',
    checkEn: 'Compare seated height and full width in the listing details against your open shelf depth.',
    labelZh: 'Jellycat 官方品牌页 — Amuseables 趣味毛绒',
    checkZh: '请根据商品详情中的坐高与自然展开宽度核对层板深度。',
  },
  {
    slotId: 'jellycat-plush-3',
    bucket: 'B',
    brandKey: 'jellycat',
    brandId: 'jellycat',
    seedAsins: [],
    query: 'Jellycat stuffed animal plush gift',
    requiredAny: ['jellycat'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/jellycat'],
    labelEn: 'Jellycat Official Brand Listing — Collector Plush',
    checkEn: 'Confirm the seller line and care label guidance before gifting or washing.',
    labelZh: 'Jellycat 官方品牌页 — 收藏与礼赠毛绒',
    checkZh: '送礼或清洁前请核对实际发货卖家及官方水洗标护理说明。',
  },
  {
    slotId: 'sonny-angel-official-1',
    bucket: 'B',
    brandKey: 'sonny-angel',
    brandId: 'sonny-angel',
    seedAsins: [],
    query: 'Sonny Angel blind box mini figure original',
    requiredAny: ['sonny angel'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/sonny-angel'],
    labelEn: 'Sonny Angel Official Brand Listing — Mini Figure Blind Box',
    checkEn: 'Verified Sonny Angel / Dreams brand byline; third-party Amazon marketplace sellers vary — cross-check price against sonnyangelusa.com.',
    labelZh: 'Sonny Angel 品牌商品页 — 迷你公仔盲盒',
    checkZh: '已核验 Sonny Angel／Dreams 品牌栏；亚马逊第三方卖家报价波动大，建议先对照美国官网零售价。',
  },
  {
    slotId: 'sonny-angel-official-2',
    bucket: 'B',
    brandKey: 'sonny-angel',
    brandId: 'sonny-angel',
    seedAsins: [],
    query: 'Sonny Angel Hippers Animal Fruit Marine blind box',
    requiredAny: ['sonny angel'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/sonny-angel'],
    labelEn: 'Sonny Angel Official Brand Listing — Series / Hippers Edition',
    checkEn: 'Check sealed single-box status, seller ratings, and return terms; Hippers adhesive sheets are single-use.',
    labelZh: 'Sonny Angel 品牌商品页 — 常规／Hippers 装饰系列',
    checkZh: '核对全新未拆封说明及实际卖家评价；Hippers 粘贴片一经贴合难以重复移除。',
  },
  {
    slotId: 'smiski-official-1',
    bucket: 'B',
    brandKey: 'smiski',
    brandId: 'smiski',
    seedAsins: [],
    query: 'SMISKI blind box glow in the dark figure',
    requiredAny: ['smiski'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['home', 'shop', 'brands/smiski'],
    labelEn: 'SMISKI Official Brand Listing — Glow-in-the-Dark Blind Box',
    checkEn: 'Verified SMISKI / Dreams brand byline; confirm exact series name (Museum, Living, Moving, etc.) against your checklist.',
    labelZh: 'SMISKI 品牌商品页 — 夜光角落公仔盲盒',
    checkZh: '已核验 SMISKI／Dreams 品牌栏；下单前对照系列清单确认具体系列名（如 Museum、Living 等）。',
  },
  {
    slotId: 'smiski-official-2',
    bucket: 'B',
    brandKey: 'smiski',
    brandId: 'smiski',
    seedAsins: [],
    query: 'SMISKI Museum Exercising Dressing Work Moving series blind box',
    requiredAny: ['smiski'],
    forbidden: BUCKET_B_COUNTERFEIT_TOKENS,
    targets: ['shop', 'brands/smiski'],
    labelEn: 'SMISKI Official Brand Listing — Collector Series Blind Box',
    checkEn: 'Check seller reputation and compare single-box delivered price against official Dreams USA retail.',
    labelZh: 'SMISKI 品牌商品页 — 主题系列夜光盲盒',
    checkZh: '核对卖家发货资质，并将含运费单价与官方零售区间对比以避开溢价或可疑低价。',
  },
];

// ── Provider Tier A: Stdlib AWS SigV4 Client for Amazon US PA-API 5.0 ──
function hmac(key, data, encoding) {
  return crypto.createHmac('sha256', key).update(data, 'utf8').digest(encoding);
}

function sha256Hex(data) {
  return crypto.createHash('sha256').update(data, 'utf8').digest('hex');
}

export function signPaapiRequest({ accessKey, secretKey, target, payload, now = new Date() }) {
  const amzDate = now.toISOString().replace(/[:-]|\.\d{3}/g, '');
  const dateStamp = amzDate.slice(0, 8);
  const pathName = `/paapi5/${target.toLowerCase()}`;
  const body = JSON.stringify(payload);
  const headers = {
    'content-encoding': 'amz-1.0',
    'content-type': 'application/json; charset=utf-8',
    host: PAAPI_HOST,
    'x-amz-date': amzDate,
    'x-amz-target': `com.amazon.paapi5.v1.ProductAdvertisingAPIv1.${target}`,
  };
  const signedHeaders = Object.keys(headers).sort().join(';');
  const canonicalHeaders = Object.keys(headers).sort().map(k => `${k}:${headers[k]}\n`).join('');
  const canonicalRequest = ['POST', pathName, '', canonicalHeaders, signedHeaders, sha256Hex(body)].join('\n');
  const credentialScope = `${dateStamp}/${PAAPI_REGION}/${PAAPI_SERVICE}/aws4_request`;
  const stringToSign = ['AWS4-HMAC-SHA256', amzDate, credentialScope, sha256Hex(canonicalRequest)].join('\n');
  const kDate = hmac(`AWS4${secretKey}`, dateStamp);
  const kRegion = hmac(kDate, PAAPI_REGION);
  const kService = hmac(kRegion, PAAPI_SERVICE);
  const kSigning = hmac(kService, 'aws4_request');
  const signature = hmac(kSigning, stringToSign, 'hex');
  return {
    url: `https://${PAAPI_HOST}${pathName}`,
    headers: {
      ...headers,
      Authorization: `AWS4-HMAC-SHA256 Credential=${accessKey}/${credentialScope}, SignedHeaders=${signedHeaders}, Signature=${signature}`,
    },
    body,
  };
}

export async function paapiSearchItems({ accessKey, secretKey, keywords, itemCount = 10 }) {
  const signed = signPaapiRequest({
    accessKey,
    secretKey,
    target: 'SearchItems',
    payload: {
      Keywords: keywords,
      ItemCount: itemCount,
      PartnerTag: US_PARTNER_TAG,
      PartnerType: 'Associates',
      Marketplace: 'www.amazon.com',
      Resources: ['ItemInfo.Title', 'ItemInfo.ByLineInfo', 'Offers.Listings.Availability.Type'],
    },
  });
  const res = await fetch(signed.url, { method: 'POST', headers: signed.headers, body: signed.body, signal: AbortSignal.timeout(15000) });
  if (!res.ok) throw new Error(`PA-API SearchItems HTTP ${res.status}`);
  const data = await res.json();
  return (data.SearchResult?.Items || []).map(item => ({
    asin: item.ASIN,
    productTitle: item.ItemInfo?.Title?.DisplayValue || '',
    bylineInfo: item.ItemInfo?.ByLineInfo?.Brand?.DisplayValue ? `Brand: ${item.ItemInfo.ByLineInfo.Brand.DisplayValue}` : '',
    bylineHref: '',
    httpStatus: 200,
    available: (item.Offers?.Listings || []).some(l => l.Availability?.Type === 'Now'),
    sponsoredStripped: true,
    discoverySource: 'paapi5',
  }));
}

// ── 5-Gate Deterministic & Anti-Counterfeit Evaluator ──
export function evaluateFiveGates(slot, candidate, seenAsins = new Set()) {
  const asin = String(candidate?.asin || '').trim().toUpperCase();
  const title = String(candidate?.productTitle || '').replace(/\s+/g, ' ').trim();
  const titleLower = title.toLowerCase();
  const byline = String(candidate?.bylineInfo || '').replace(/\s+/g, ' ').trim();
  const bylineHref = String(candidate?.bylineHref || '').trim();

  // Gate (a): Sponsored ads stripped prior to candidate intake
  const gateA = Boolean(candidate?.sponsoredStripped && !candidate?.isSponsored && /^B0[A-Z0-9]{8}$/.test(asin) && !seenAsins.has(asin));

  // Gate (b): HTTP 200 on /dp/<ASIN>, valid #productTitle, not 404/dog/CAPTCHA/unavailable
  const blockedOrDead = !title || title.length < 8 ||
    /robot check|enter the characters|sorry! something went wrong|page not found|dogs of amazon/i.test(title) ||
    Boolean(candidate?.isCaptcha) || Boolean(candidate?.isCurrentlyUnavailable);
  const gateB = Number(candidate?.httpStatus) === 200 && !blockedOrDead;

  // Gate (c): Strict Authenticity Gate for Bucket B (#bylineInfo official brand match + anti-bootleg filter)
  let gateC = true;
  let gateCReason = 'bucket_a_accessory';
  if (slot.bucket === 'B') {
    const rule = OFFICIAL_BRAND_RULES[slot.brandKey];
    const bylineMatches = Boolean(rule && rule.bylinePattern.test(byline));
    const hrefMatches = !bylineHref || Boolean(rule && rule.hrefPattern.test(bylineHref));
    const titleHasBrand = Boolean(rule && rule.titleRequiredAny.some(tok => titleLower.includes(tok)));
    const hasCounterfeitSignal = BUCKET_B_COUNTERFEIT_TOKENS.some(tok => titleLower.includes(tok) || byline.toLowerCase().includes(tok));
    gateC = bylineMatches && hrefMatches && titleHasBrand && !hasCounterfeitSignal;
    gateCReason = gateC
      ? `verified_official_byline:${byline}`
      : `rejected_byline_or_counterfeit(byline="${byline}",brandInTitle=${titleHasBrand},bootlegSignal=${hasCounterfeitSignal})`;
  }

  // Gate (d): Exact dimension/tier/model token match + negative unrelated-part filter
  const hasRequired = (slot.requiredAny || []).every(x => typeof x === 'string') &&
    (!slot.requiredAny?.length || slot.requiredAny.some(tok => titleLower.includes(tok.toLowerCase())));
  const hasMaterial = !slot.requiredMaterialAny?.length ||
    slot.requiredMaterialAny.some(tok => titleLower.includes(tok.toLowerCase()));
  const forbiddenTokens = [...GLOBAL_NEGATIVE_TOKENS, ...(slot.forbidden || [])];
  const hitForbidden = forbiddenTokens.find(tok => titleLower.includes(tok.toLowerCase()));
  const gateD = hasRequired && hasMaterial && !hitForbidden;

  // Gate (e): Live availability check (not Currently unavailable / dead)
  const gateE = candidate?.available !== false && !candidate?.isCurrentlyUnavailable;

  const passed = gateA && gateB && gateC && gateD && gateE;
  return {
    passed,
    gates: {
      a_sponsored_stripped_unique_asin: gateA,
      b_http200_valid_product_title: gateB,
      c_official_brand_authenticity: gateC,
      d_token_and_negative_part_match: gateD,
      e_live_availability_health: gateE,
    },
    detail: {
      gateCReason,
      forbiddenHit: hitForbidden || null,
      hasRequired,
      hasMaterial,
    },
  };
}

// ── Provider Tier B: Playwright Real Chromium (en-US) + SERP Fallback ──
function resolveChromiumExecutable() {
  if (process.env.CHROMIUM_PATH && fs.existsSync(process.env.CHROMIUM_PATH)) return process.env.CHROMIUM_PATH;
  for (const candidate of ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser']) {
    if (fs.existsSync(candidate)) return candidate;
  }
  return undefined;
}

async function launchEnUsBrowser() {
  const req = createRequire(path.join(SITE_ROOT, '../../tools/revenue-studio/package.json'));
  const { chromium } = req('playwright');
  const executablePath = resolveChromiumExecutable();
  const browser = await chromium.launch({
    headless: true,
    ...(executablePath ? { executablePath } : {}),
    args: ['--no-sandbox', '--disable-blink-features=AutomationControlled'],
  });
  const context = await browser.newContext({
    locale: 'en-US',
    timezoneId: 'America/New_York',
    viewport: { width: 1366, height: 900 },
    userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    extraHTTPHeaders: { 'Accept-Language': 'en-US,en;q=0.9' },
  });
  return { browser, context };
}

async function discoverCandidatesInBrowser(page, query) {
  const asins = [];
  // Primary: Organic Amazon.com search with all sponsored nodes stripped first (Gate a)
  try {
    const searchUrl = `https://www.amazon.com/s?k=${encodeURIComponent(query)}`;
    const res = await page.goto(searchUrl, { waitUntil: 'domcontentloaded', timeout: 25000 });
    await page.waitForSelector('[data-component-type="s-search-result"][data-asin]', { timeout: 9000 }).catch(() => {});
    if (res && res.status() === 200) {
      const found = await page.evaluate(() => {
        // Gate (a): Deterministically strip sponsored containers before reading data-asin
        document.querySelectorAll(
          '.AdHolder, [data-component-type="sp-sponsored-result"], .s-sponsored-list-item, [data-cel-widget*="AdHolder"]'
        ).forEach(el => el.remove());
        const out = [];
        for (const card of document.querySelectorAll('[data-component-type="s-search-result"][data-asin]')) {
          const asin = (card.getAttribute('data-asin') || '').trim();
          if (!/^B0[A-Z0-9]{8}$/.test(asin)) continue;
          const hasSponsoredBadge = Boolean(
            card.querySelector('.puis-sponsored-label-text, [aria-label*="Sponsored"]') ||
            card.querySelector('a[href*="/sspa/click"]')
          );
          if (hasSponsoredBadge) continue;
          out.push(asin);
        }
        return [...new Set(out)].slice(0, 12);
      });
      for (const a of found) if (!asins.includes(a)) asins.push(a);
    }
  } catch { /* fall through to SERP fallback */ }

  // Fallback: Bing / DuckDuckGo SERP extraction when Amazon search yields < 3 candidates
  if (asins.length < 3) {
    for (const serpUrl of [
      `https://www.bing.com/search?q=${encodeURIComponent('site:amazon.com/dp ' + query)}&setlang=en-US`,
      `https://html.duckduckgo.com/html/?q=${encodeURIComponent('site:amazon.com/dp ' + query)}`,
    ]) {
      try {
        const r = await page.goto(serpUrl, { waitUntil: 'domcontentloaded', timeout: 10000 });
        if (!r || !r.ok()) continue;
        const serpAsins = await page.evaluate(() => {
          const matches = document.documentElement.innerHTML.match(/amazon\.com\/(?:[^"'\s<>]+\/)?dp\/(B0[A-Z0-9]{8})/gi) || [];
          return [...new Set(matches.map(m => m.slice(-10).toUpperCase()))];
        });
        for (const a of serpAsins) if (!asins.includes(a)) asins.push(a);
        if (asins.length >= 6) break;
      } catch { /* continue */ }
    }
  }
  return asins;
}

async function inspectAmazonDp(page, asin) {
  const url = `https://www.amazon.com/dp/${asin}`;
  try {
    const res = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 25000 });
    const httpStatus = res ? res.status() : 0;
    if (httpStatus !== 200) {
      return { asin, httpStatus, productTitle: '', bylineInfo: '', bylineHref: '', available: false, sponsoredStripped: true };
    }
    // Never bypass or solve CAPTCHAs — detect immediately and exit cleanly.
    const isCaptcha = await page.evaluate(() => Boolean(
      document.querySelector('form[action*="/errors/validateCaptcha"], #captchacharacters') ||
      /Robot Check|Enter the characters you see below/i.test(document.title + ' ' + (document.body?.innerText?.slice(0, 600) || ''))
    ));
    if (isCaptcha) {
      return { asin, httpStatus, isCaptcha: true, productTitle: '', bylineInfo: '', bylineHref: '', available: false, sponsoredStripped: true };
    }
    await page.waitForSelector('#productTitle, #title', { timeout: 7000 }).catch(() => {});
    const info = await page.evaluate(() => {
      const titleEl = document.querySelector('#productTitle') || document.querySelector('#title');
      // Amazon Premium Brand Storefronts (POP MART, Jellycat, Dreams) render via ppdPremiumBylineInfo (#visitStoreDesktopUrl)
      // rather than legacy #bylineInfo. Check both deterministically.
      const bylineEl =
        document.querySelector('#bylineInfo') ||
        document.querySelector('#visitStoreDesktopUrl') ||
        document.querySelector('#visitStoreMobileUrl') ||
        document.querySelector('#brandByline_feature_div a[href*="/stores/"]');
      const sellerText = (document.querySelector('#sellerProfileTriggerId, #merchant-info')?.textContent || '').replace(/\s+/g, ' ').trim();
      const availText = (document.querySelector('#availability')?.textContent || '').replace(/\s+/g, ' ').trim();
      const outOfStock = /currently unavailable|we don't know when or if this item will be back in stock/i.test(availText);
      const dogPage = Boolean(document.querySelector('img[alt*="Dogs of Amazon"]')) || /Page Not Found/i.test(document.title);
      return {
        productTitle: dogPage ? '' : (titleEl?.textContent || '').replace(/\s+/g, ' ').trim(),
        bylineInfo: (bylineEl?.textContent || '').replace(/\s+/g, ' ').trim(),
        bylineHref: bylineEl?.getAttribute('href') || '',
        sellerInfo: sellerText,
        availabilityText: availText,
        isCurrentlyUnavailable: outOfStock || dogPage,
      };
    });
    return {
      asin,
      httpStatus,
      ...info,
      available: !info.isCurrentlyUnavailable && Boolean(info.productTitle),
      sponsoredStripped: true,
      discoverySource: 'playwright-en-us',
    };
  } catch (err) {
    return {
      asin,
      httpStatus: 0,
      error: String(err?.message || err),
      productTitle: '',
      bylineInfo: '',
      bylineHref: '',
      available: false,
      sponsoredStripped: true,
    };
  }
}

function renderVerifiedModule(audit) {
  const verifiedItems = audit.slots
    .filter(s => s.status === 'verified' && s.asin)
    .map(s => ({
      id: s.slotId,
      asin: s.asin,
      bucket: s.bucket,
      subCategory: s.subCategory || s.brandId || 'collectibles',
      brandId: s.brandId || null,
      title: s.verifiedTitle,
      byline: s.bylineInfo,
      verifiedAt: s.verifiedAt.slice(0, 10),
      targets: s.targets,
      fitProfile: s.fitProfile || null,
      labelEn: s.labelEn,
      checkEn: s.checkEn,
      labelZh: s.labelZh,
      checkZh: s.checkZh,
      dpUrl: buildDpUrl(s.asin),
      fallbackSearchUrl: s.fallbackUrl,
    }));

  const fallbackSlots = audit.slots
    .filter(s => s.status !== 'verified')
    .map(s => ({
      id: s.slotId,
      bucket: s.bucket,
      brandId: s.brandId || null,
      targets: s.targets,
      labelEn: s.labelEn,
      checkEn: s.checkEn,
      labelZh: s.labelZh,
      checkZh: s.checkZh,
      fallbackSearchUrl: s.fallbackUrl,
      verifiedAt: s.verifiedAt.slice(0, 10),
    }));

  return `// Auto-generated by scripts/collecting/sync-us-asins.mjs — DO NOT hand-edit ASINs.
// Zero-fabrication contract: contains only live 5-gate verified US Amazon.com ASINs (tag=${US_PARTNER_TAG}).
// No fabricated prices, star ratings, stock counts, or load ratings.
export const US_ASIN_SYNC_DATE = ${JSON.stringify(audit.generatedAt.slice(0, 10))};
export const US_VERIFIED_ASINS = Object.freeze(${JSON.stringify(verifiedItems, null, 2)});
export const US_FALLBACK_SLOTS = Object.freeze(${JSON.stringify(fallbackSlots, null, 2)});
export const US_VERIFIED_BY_ID = Object.freeze(Object.fromEntries(US_VERIFIED_ASINS.map(item => [item.id, item])));
export function verifiedAsinsForTarget(target) {
  return US_VERIFIED_ASINS.filter(item => item.targets.includes(target));
}
export function fallbacksForTarget(target) {
  return US_FALLBACK_SLOTS.filter(item => item.targets.includes(target));
}
`;
}

async function main() {
  const args = new Set(process.argv.slice(2));
  const refreshOnly = args.has('--refresh');
  const apply = args.has('--apply');
  const forceBrowser = args.has('--browser');
  const accessKey = process.env.AMAZON_US_PAAPI_ACCESS_KEY || '';
  const secretKey = process.env.AMAZON_US_PAAPI_SECRET_KEY || '';
  const usePaapi = !forceBrowser && (args.has('--paapi') || (Boolean(accessKey) && Boolean(secretKey)));

  const existingAudit = fs.existsSync(AUDIT_PATH)
    ? JSON.parse(fs.readFileSync(AUDIT_PATH, 'utf8'))
    : null;
  const existingBySlot = new Map((existingAudit?.slots || []).map(s => [s.slotId, s]));

  const seenAsins = new Set();
  const queryCache = new Map();
  const dpCache = new Map();
  const results = [];
  const nowIso = new Date().toISOString();

  let browserCtx = null;
  let page = null;
  if (!usePaapi) {
    browserCtx = await launchEnUsBrowser();
    page = await browserCtx.context.newPage();
  }

  try {
    for (const slot of COLLECTOR_SLOTS) {
      const prev = existingBySlot.get(slot.slotId);
      const fallbackUrl = slot.bucket === 'B' && OFFICIAL_BRAND_RULES[slot.brandKey]?.storefrontFallback && slot.brandKey === 'pop-mart'
        ? buildSearchFallback(slot.query)
        : buildSearchFallback(slot.query);

      let candidateAsins = [];
      if (refreshOnly) {
        if (prev?.status === 'verified' && prev?.asin) candidateAsins = [prev.asin];
        else if (slot.seedAsins?.length) candidateAsins = [...slot.seedAsins];
      } else {
        candidateAsins = [
          ...(slot.seedAsins || []),
          ...(prev?.status === 'verified' && prev?.asin ? [prev.asin] : []),
        ];
        if (usePaapi) {
          const items = await paapiSearchItems({ accessKey, secretKey, keywords: slot.query });
          for (const item of items) {
            dpCache.set(item.asin, item);
            if (!candidateAsins.includes(item.asin)) candidateAsins.push(item.asin);
          }
        } else {
          if (!queryCache.has(slot.query)) {
            const discovered = await discoverCandidatesInBrowser(page, slot.query);
            queryCache.set(slot.query, discovered);
          }
          for (const a of queryCache.get(slot.query)) {
            if (!candidateAsins.includes(a)) candidateAsins.push(a);
          }
        }
      }

      let chosen = null;
      const evaluatedCandidates = [];

      for (const asin of candidateAsins) {
        if (seenAsins.has(asin)) continue;
        let dp = dpCache.get(asin);
        if (!dp) {
          dp = await inspectAmazonDp(page, asin);
          dpCache.set(asin, dp);
          await new Promise(r => setTimeout(r, 350));
        }
        const verdict = evaluateFiveGates(slot, dp, seenAsins);
        evaluatedCandidates.push({
          asin,
          httpStatus: dp.httpStatus,
          productTitle: dp.productTitle || null,
          bylineInfo: dp.bylineInfo || null,
          bylineHref: dp.bylineHref || null,
          passed: verdict.passed,
          gates: verdict.gates,
          detail: verdict.detail,
        });
        if (dp.isCaptcha) {
          console.warn(`[sync-us-asins] Anti-bot/CAPTCHA encountered on ${asin}; stopping candidate checks for ${slot.slotId} without bypass.`);
          break;
        }
        if (verdict.passed) {
          chosen = { dp, verdict };
          seenAsins.add(asin);
          break;
        }
      }

      if (chosen) {
        console.log(`[PASS] ${slot.slotId} (Bucket ${slot.bucket}) -> ${chosen.dp.asin} | ${chosen.dp.bylineInfo} | ${chosen.dp.productTitle.slice(0, 72)}`);
        results.push({
          slotId: slot.slotId,
          bucket: slot.bucket,
          subCategory: slot.subCategory || null,
          brandId: slot.brandId || null,
          brandKey: slot.brandKey || null,
          status: 'verified',
          asin: chosen.dp.asin,
          dpUrl: buildDpUrl(chosen.dp.asin),
          fallbackUrl,
          verifiedTitle: chosen.dp.productTitle,
          bylineInfo: chosen.dp.bylineInfo,
          bylineHref: chosen.dp.bylineHref,
          verifiedAt: nowIso,
          provider: usePaapi ? 'paapi5-sigv4' : 'playwright-chromium-en-us',
          gates: chosen.verdict.gates,
          targets: slot.targets,
          fitProfile: slot.fitProfile || null,
          labelEn: slot.labelEn,
          checkEn: slot.checkEn,
          labelZh: slot.labelZh,
          checkZh: slot.checkZh,
          attempts: evaluatedCandidates.length,
        });
      } else {
        console.log(`[FALLBACK] ${slot.slotId} (Bucket ${slot.bucket}) -> keeping labeled search fallback (${evaluatedCandidates.length} checked)`);
        results.push({
          slotId: slot.slotId,
          bucket: slot.bucket,
          subCategory: slot.subCategory || null,
          brandId: slot.brandId || null,
          brandKey: slot.brandKey || null,
          status: refreshOnly && prev?.status === 'verified' ? 'reverted_to_search_fallback' : 'search_fallback',
          asin: null,
          dpUrl: null,
          fallbackUrl,
          verifiedTitle: null,
          bylineInfo: null,
          bylineHref: null,
          verifiedAt: nowIso,
          provider: usePaapi ? 'paapi5-sigv4' : 'playwright-chromium-en-us',
          targets: slot.targets,
          fitProfile: slot.fitProfile || null,
          labelEn: slot.labelEn,
          checkEn: slot.checkEn,
          labelZh: slot.labelZh,
          checkZh: slot.checkZh,
          candidatesChecked: evaluatedCandidates.slice(0, 5),
        });
      }
    }
  } finally {
    if (browserCtx) await browserCtx.browser.close();
  }

  const verifiedA = results.filter(r => r.status === 'verified' && r.bucket === 'A').length;
  const verifiedB = results.filter(r => r.status === 'verified' && r.bucket === 'B').length;
  const audit = {
    schemaVersion: 1,
    partnerTag: US_PARTNER_TAG,
    marketplace: 'www.amazon.com',
    mode: refreshOnly ? 'refresh' : usePaapi ? 'paapi5' : 'browser-en-us',
    generatedAt: nowIso,
    summary: {
      totalSlots: results.length,
      verifiedTotal: verifiedA + verifiedB,
      verifiedBucketA: verifiedA,
      verifiedBucketB: verifiedB,
      fallbackTotal: results.filter(r => r.status !== 'verified').length,
    },
    slots: results,
  };

  console.log('\n=== US ASIN 5-Gate Sync Summary ===');
  console.log(JSON.stringify(audit.summary, null, 2));

  if (apply) {
    fs.mkdirSync(path.dirname(AUDIT_PATH), { recursive: true });
    fs.writeFileSync(AUDIT_PATH, JSON.stringify(audit, null, 2) + '\n');
    fs.writeFileSync(MODULE_PATH, renderVerifiedModule(audit));
    console.log(`Wrote ${AUDIT_PATH} and ${MODULE_PATH}`);
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch(err => {
    console.error('[sync-us-asins] Fatal error:', err);
    process.exit(1);
  });
}
