# -*- coding: utf-8 -*-
"""Generate /advertise — self-serve Creem sponsorship & honest media kit for agiscorecard.com.

All figures are honest, dated, and verifiable. Every paid placement carries an explicit
Sponsor label and rel="sponsored". Sponsorship never influences evidence grades or verdicts.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from gen_lib import STYLE, FAVICON, SITE, OUT

UPD = "December 24, 2026"

BODY = """<p><strong>AGI Scorecard</strong> reaches AI builders, engineers, and technical operators actively looking for two things: <strong>verified real-world AI agent workflows &amp; failure modes</strong> (<a href="/">40+ trilingual use cases across EN / ZH / JA</a>) and <strong>auditable AGI-2027 evidence</strong> (<a href="/scorecard">/scorecard</a>). Readers arrive organically via Bing, DuckDuckGo, ChatGPT Search, Perplexity, and our keyless <a href="/agents/">MCP directory</a>.</p>

<div id="paidNotice" class="capsule" style="display:none;border-left-color:var(--accent2)">
  <span class="verdict v-ok">Payment received — thank you!</span> Email your 1-sentence sponsor blurb, destination URL, and preferred start Monday to <code>sponsor@mail.agiscorecard.com</code> (or reply directly to your Creem receipt) so we activate your labeled slot within 24 hours.
</div>

<h2>Current footprint (honest, dated snapshot)</h2>
<table><thead><tr><th>Asset</th><th>Live Status (as of Dec 24, 2026)</th></tr></thead><tbody>
<tr><td>Verified AI Agent Use-Case Directory</td><td class="nowrap">40 primary-source workflows · EN / ZH / JA · 24 topic hubs</td></tr>
<tr><td>Weekly 5 Verified Use-Cases Digest</td><td class="nowrap">Self-hosted Resend (<code>mail.agiscorecard.com</code>), double opt-in</td></tr>
<tr><td>AGI-2027 Scorecard &amp; Deep Research</td><td class="nowrap">140+ indexed pages · CC BY 4.0 <a href="/data.json">data.json</a> &amp; <a href="/use-cases.json">use-cases.json</a></td></tr>
<tr><td>AI Agent Discovery (MCP &amp; GEO)</td><td class="nowrap">Keyless Streamable HTTP <a href="/for-agents">/mcp</a> + <a href="/llms.txt">llms.txt</a> + <a href="/pricing.md">pricing.md</a></td></tr>
<tr><td>Editorial boundary</td><td>Every paid placement is labeled <strong>Sponsor</strong> with <code>rel="sponsored"</code>; never influences grades.</td></tr>
</tbody></table>

<h2>Self-serve introductory sponsorship (Creem Card / Apple Pay)</h2>
<p>Early sponsors get ground-floor introductory rates with instant self-serve checkout via Creem (Merchant of Record) — zero email back-and-forth. If your product is ineligible or conflicts with editorial independence, we issue a <strong>100% refund within 24 hours</strong>.</p>

<table><thead><tr><th>Tier</th><th>What you get</th><th>Rate</th><th>Checkout</th></tr></thead><tbody>
<tr>
  <td class="nowrap"><strong>Weekly Sponsor Slot</strong></td>
  <td>7-day labeled sponsor bar across the trilingual <a href="/">Verified AI Agent Use-Case Directory</a> + 1 top labeled mention in the Monday <em>Weekly 5</em> digest (<code>rel="sponsored"</code>).</td>
  <td class="nowrap"><strong>$49</strong></td>
  <td class="nowrap"><a href="/api/creem/checkout?sku=sponsor_week_49" rel="nofollow" data-sponsor-checkout="sponsor_week_49" style="display:inline-flex;align-items:center;min-height:40px;padding:6px 14px;border-radius:8px;background:var(--accent);color:#fff;font-weight:700;font-size:13px">Book $49 Week →</a></td>
</tr>
<tr>
  <td class="nowrap"><strong>Founding 30-Day Bundle</strong></td>
  <td>30-day labeled sitewide sponsor card on <a href="/">/</a>, <a href="/cn">/cn</a>, <a href="/ja/">/ja/</a> &amp; all 24 topic hubs + 4 <em>Weekly 5</em> digest mentions + permanent Founding Sponsor credit on <a href="/about">/about</a> (<code>rel="sponsored"</code>).</td>
  <td class="nowrap"><strong>$99</strong></td>
  <td class="nowrap"><a href="/api/creem/checkout?sku=sponsor_founding_99" rel="nofollow" data-sponsor-checkout="sponsor_founding_99" style="display:inline-flex;align-items:center;min-height:40px;padding:6px 14px;border-radius:8px;background:var(--accent2);color:#091310;font-weight:700;font-size:13px">Book $99 Bundle →</a></td>
</tr>
</tbody></table>

<h2>Who is a great fit?</h2>
<ul>
  <li>AI coding agents, MCP servers, eval &amp; observability platforms, developer infrastructure, and API routers.</li>
  <li>Compliance, security, and workflow automation tools built for engineers and indie founders.</li>
  <li>We decline gambling, deceptive claims, and pay-for-grade requests. We never sell paid <code>dofollow</code> backlinks.</li>
</ul>

<h2>Subscribe to inspect the Monday digest first</h2>
<p>Want to see the exact format before booking? Subscribe free to the Monday <strong>Weekly 5 Verified AI Agent Use Cases</strong> digest below (double opt-in, 1-click unsubscribe), or read the machine-readable specification at <a href="/pricing.md">/pricing.md</a>.</p>
<form id="adSubForm" style="display:flex;gap:8px;flex-wrap:wrap;margin:12px 0">
  <input type="email" id="adSubEmail" required autocomplete="email" placeholder="you@company.com" style="flex:1 1 220px;min-height:44px;padding:8px 12px;border-radius:8px;border:1px solid var(--border2);background:var(--bg2);color:var(--text);font-size:16px">
  <button type="submit" style="min-height:44px;padding:8px 18px;border:0;border-radius:8px;background:var(--accent2);color:#091310;font-weight:700;font-size:14px;cursor:pointer">Get Weekly 5 Digest →</button>
</form>
<p id="adSubMsg" class="src" role="status" aria-live="polite"></p>
<script>
(function(){
  try{if(new URLSearchParams(location.search).get('paid')==='1'){var n=document.getElementById('paidNotice');if(n)n.style.display='block';}}catch(e){}
  var f=document.getElementById('adSubForm'),inp=document.getElementById('adSubEmail'),msg=document.getElementById('adSubMsg');
  if(!f)return;
  f.addEventListener('submit',function(e){
    e.preventDefault();
    var em=(inp&&inp.value||'').trim();if(!em)return;
    fetch('/api/sub',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({e:em,l:'advertise_page',t:'weekly5_usecases',p:'/advertise',g:'en'})})
      .then(function(r){return r.json();})
      .then(function(j){if(msg)msg.textContent=j&&j.ok?'Welcome email queued — check your inbox to confirm.':'Please enter a valid email.';if(j&&j.ok&&inp)inp.value='';})
      .catch(function(){if(msg)msg.textContent='Network error — please try again.';});
  });
})();
</script>"""

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
{FAVICON}
<title>Sponsor AGI Scorecard — Self-Serve Sponsorship &amp; Media Kit</title>
<meta name="description" content="Sponsor the AGI Scorecard Verified AI Agent Use-Case Directory &amp; Weekly 5 digest. Transparent introductory rates ($49/wk, $99 Founding Bundle) with instant Creem checkout and rel=sponsored disclosure.">
<link rel="canonical" href="{SITE}/advertise">
<meta property="og:site_name" content="The AGI Scorecard">
<meta property="og:title" content="Sponsor AGI Scorecard — Self-Serve Media Kit">
<meta property="og:description" content="Reach builders and operators using Claude Code, Codex, MCP &amp; n8n. Instant Creem checkout ($49/wk or $99 30d bundle), labeled rel=sponsored.">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}/advertise">
<style>
{STYLE}
</style>
</head>
<body>
<header>
  <a href="/" class="logo"><span class="logo-dot"></span>AGI Scorecard</a>
  <a href="/" class="back-link">← AI Agent Use Cases</a>
</header>
<article>
  <div class="eyebrow">Self-Serve Sponsorship</div>
  <h1>Sponsor AGI Scorecard</h1>
  <div class="updated">Last updated: {UPD} · Honest media kit — zero inflated numbers</div>
{BODY}
</article>
<footer>AGI Scorecard · <a href="/" style="color:var(--muted);">Use Cases</a> · <a href="/scorecard" style="color:var(--muted);">AGI-2027 Scorecard</a> · <a href="/pricing.md" style="color:var(--muted);">pricing.md</a> · <a href="/about" style="color:var(--muted);">About</a> · <a href="/privacy" style="color:var(--muted);">Privacy</a></footer>
</body>
</html>"""

with open(os.path.join(OUT, "advertise.html"), "w", encoding="utf-8") as f:
    f.write(html)
print(f"wrote advertise.html ({len(html)} b)")
