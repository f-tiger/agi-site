// Matrix bridge cards (owner instruction, 2026-12-04). One factual next step from
// a high-intent tool page to a live sibling product. Rules:
//  * Only live products: SkillShield (agiscorecard.com/skillshield) and SourceRadar
//    (source.agiscorecard.com). Prices are copied from those pages; no ratings,
//    user counts, testimonials, compliance or legal outcomes are claimed.
//  * Links carry the registered campaign matrix-bridge-web3 and a fixed
//    data-matrix-bridge target; the shared GA4 runtime reports matrix_bridge_click
//    only after a trusted interaction. A click is intent, never revenue.
const h=x=>String(x).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const UTM='utm_source=agiscorecard&utm_medium=referral&utm_campaign=matrix-bridge-web3';
export const BRIDGE_URLS={
 skillshield:'https://agiscorecard.com/skillshield?'+UTM,
 sourceradar:'https://source.agiscorecard.com/landed-cost?'+UTM,
 sourceradarMcp:'https://source.agiscorecard.com/mcp?'+UTM
};
const SKILLSHIELD_TERMS='Single scans are free and local files stay in your browser. An optional 29.00 USDT one-time pass adds 50-file batch reports; nothing here is a security certification.';
const CARDS={
 evidence:{target:'skillshield',url:BRIDGE_URLS.skillshield,eyebrow:'Before an agent gets tools',title:'A task score does not show what the agent can execute.',body:'Evaluations measure outcomes on your tasks. The skill or MCP server you are about to grant is a separate risk: unpinned npx or curl install pipes, hidden Unicode instructions, keys committed to config, and licence terms that block commercial use. SkillShield checks a public GitHub skill/MCP repository, or a local mcp.json, config.toml or SKILL.md, for those patterns.',cta:'Scan a skill or MCP config',terms:SKILLSHIELD_TERMS},
 calls:{target:'skillshield',url:BRIDGE_URLS.skillshield,eyebrow:'If an agent prepared this call',title:'Check the tool that wrote the transaction, not only the transaction.',body:'Call Lens decodes the token call in front of you. When an AI agent or MCP server prepared it, review what that integration can reach first: install scripts fetched at run time, keys or RPC secrets stored in config files, and hidden prompt text. SkillShield flags those patterns in a public repository or a local config file.',cta:'Audit the agent skill or MCP server',terms:SKILLSHIELD_TERMS},
 compute:{target:'sourceradar',url:BRIDGE_URLS.sourceradar,eyebrow:'Buying the hardware instead of renting it',title:'Imported servers, optics and cables carry duties the rental quote never shows.',body:'Compute Lens compares rented jobs. If the alternative is importing GPU servers, transceivers or cabling from China into the US, SourceRadar’s landed-cost page lists the dated duty stack (HTS base rate, Section 301, Section 232 where applicable, MPF) with links to the official sources and a calculator.',cta:'Open the landed-cost calculator',terms:'Free and keyless. Dated public sources, not customs or legal advice; confirm your HTS classification with a licensed broker.'}
};
const SITEREADY_URL='https://siteready.agiscorecard.com/?utm_source=agiscorecard&utm_medium=internal_banner';
export function sitereadyBridge(){
 return `<section class="content-section bridge-card siteready-bridge" aria-labelledby="siteready-bridge-title"><div class="wrap"><p class="eyebrow">SiteReady AI · Accessibility &amp; AI Search Readiness</p><h2 id="siteready-bridge-title">Shipping a public web app or docs site? Audit DOM accessibility and AI search readiness in seconds.</h2><p>Run a free instant DOM inspection for WCAG / EAA accessibility blockers (missing <code>aria-label</code> attributes, unlabeled controls, heading hierarchy jumps) and AI search discoverability signals (<code>llms.txt</code>, structured metadata, crawler access).</p><p><a class="cta" href="${h(SITEREADY_URL)}" target="_blank" rel="noopener" data-siteready-cta="web3_footer">Run free SiteReady AI scan ↗</a></p><p class="quiet">Instant single-URL scan is free without an account. Optional one-time remediation packs ($19 Starter · $49 Pro · $149 Agency 25-site pack) generate developer fix checklists; automated checks do not constitute legal compliance certification.</p></div></section>`;
}
export function toolBridge(s){
 const c=CARDS[s.id];
 const existing=c?`<section class="content-section bridge-card" aria-labelledby="bridge-title"><div class="wrap"><p class="eyebrow">${h(c.eyebrow)}</p><h2 id="bridge-title">${h(c.title)}</h2><p>${h(c.body)}</p><p><a class="cta" href="${h(c.url)}" data-matrix-bridge="${c.target}">${h(c.cta)} →</a></p><p class="quiet">${h(c.terms)} A sibling AGI Scorecard product, listed here as a next step rather than an endorsement.</p></div></section>`:'';
 return existing+sitereadyBridge();
}
export function mcpBridge(){
 return `<h2 id="bridge-title">Before you add any MCP server to a client</h2><p>An MCP endpoint is code your assistant can call. For third-party servers and skills, check what they install and read first: <a href="${h(BRIDGE_URLS.skillshield)}" data-matrix-bridge="skillshield">SkillShield</a> scans a public GitHub MCP/skill repository or a local <code>mcp.json</code>, <code>config.toml</code> or <code>SKILL.md</code> for unpinned npx/curl pipes, hidden Unicode instructions, leaked keys and licence traps. ${h(SKILLSHIELD_TERMS)}</p><p>Need dated US import facts in the same client? The keyless <a href="${h(BRIDGE_URLS.sourceradarMcp)}" data-matrix-bridge="sourceradar">SourceRadar MCP</a> exposes the China→US duty stack, landed-cost and supplier-page audit tools. Both are sibling AGI Scorecard products, not endorsements of this server.</p>`;
}
