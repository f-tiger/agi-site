// Only public campaign identifiers issued by the fleet or known AI/search referrers. No free-text UTM input.
export const SOURCES = new Set('youtube tiktok reddit x twitter linkedin threads meta facebook instagram google_business_profile google_ads bing_ads sourceradar wordpress gutefrage pinterest quora telegram github newsletter email owned owned_social agiscorecard baipiaoji getecoback thedollscout agi bpj eco tds gridlings gamesledger goldrush widget game_embed badge embed package reader_share tool_embed creator-kit agi_for_agents mcp mcp-registry zh_social developer_community chatgpt.com chatgpt openai openai.com perplexity perplexity.ai claude claude.ai gemini gemini.google.com copilot copilot.microsoft.com doubao doubao.com kimi deepseek yuanbao meta.ai l.meta.ai'.split(' '));
export const MEDIUMS = new Set('social organic_video organic-video owned_video referral organic paid_search cpc owned email newsletter directory site embed iframe copy share deep_page intl_deep_page zh_deep_page future_bet_result agi_type_page post_vote invest_profile leaderboard_streak timeline_tool advertise_page progress_index agi_test_lock agent_hub header post_scorecard footer_cta ai-assistant ai_assistant tool_submit tool_submit_post prescan homepage_launchpad status_lookup manju_rankings home_scanner cn_home internal_banner homepage_discover manju_creator'.split(' '));
export const CAMPAIGNS = new Set('mentor-report-01 agents eco-cbam-handoff-2026-09-25 relay-friends-01 heatwave2026 calculator heatwave26 bpj-quota-clarity-01 agi_focus_20261001 moisture-decision eco-dach-thermostat-01 eco-dach-robot-01 eco-dach-catalog-01 eco-youtube-bio-01 heat0808 tds-image-01 ce_lite_launch trade agi_evidence_20261002 eco-bonus-01 mcp-server-listing free-tools listing ai-directories mcp-registry open-generative-ai bpj-ai-service-01 bpj-table-review-01 agi-timeline-01 agi-thesis-watch-01 tradetwin-audit-en tradetwin-audit-zh tradetwin-batch50-pass skillshield-audit-en skillshield-audit-zh skillshield-bom-pass matrix-bridge-web3 maker_funnel siteready_funnel'.split(' '));
export function campaignFields(query) {
 const q = typeof query === 'string' ? new URLSearchParams(query) : query;
 const out = {};
 for (const [key,field,allowed] of [['utm_source','campaign_source',SOURCES],['utm_medium','campaign_medium',MEDIUMS],['utm_campaign','campaign_name',CAMPAIGNS]]) {
  const values=q.getAll(key);
  if(values.length===1 && allowed.has(values[0]))out[field]=values[0];
 }
 return out;
}
export function validatedCampaign(value) {
 if(!value || typeof value!=='object' || Array.isArray(value))return {};
 const out={};
 for(const [key,allowed] of [['campaign_source',SOURCES],['campaign_medium',MEDIUMS],['campaign_name',CAMPAIGNS]])if(allowed.has(value[key]))out[key]=value[key];
 return out;
}
