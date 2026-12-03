import {
  FREE_FILE_LIMIT,
  PAID_FILE_LIMIT,
  DEMO_FIXTURES,
  parseRepoSlug,
  auditWorkspace,
} from './core.mjs';

const PASS_STORAGE_KEY = 'ss_pass_token_v1';
const GA_CHOICE_KEY = 'fleet_ga4_choice_v1';

const I18N = {
  en: {
    readyLive: (blk) => `Live 24/7 · BNB Smart Chain (BEP-20) verified${blk ? ` · finalized block #${blk}` : ''}`,
    readyOff: 'Live Web3 checkout temporarily unavailable (chain probe offline). Free 1-3 file local & GitHub audits remain active.',
    scanningRepo: 'Scanning public repository manifests (read-only)…',
    scanDone: (target, score, grade) => `Audited ${target}: ${score}/100 (Grade ${grade})`,
    noFindings: 'Zero static manifest or instruction-layer issues detected across checked files.',
    copied: 'Copied to clipboard.',
    fiatRecorded: 'Recorded anonymous card/invoice rail request (zero PII collected).',
    quoteCreated: (amt) => `Unique quote active: send exact ${amt} USDT (BEP-20) within 60 minutes, then paste txHash.`,
    verifyingTx: 'Verifying finalized BSC block & BEP-20 Transfer log…',
    passActive: (limit) => `50-File AI-BOM & CI Pass active (up to ${limit} files unlocked locally in browser).`,
    overFreeNotice: (extra) => `Free tier audited the first 3 files (${extra} additional file(s) queued — unlock the 29 USDT Pass below to compile all up to 50 files + CI gate).`,
  },
  zh: {
    readyLive: (blk) => `实时可售 · BNB Smart Chain (BEP-20) 链上终局校验在线${blk ? ` · 已确认区块 #${blk}` : ''}`,
    readyOff: '链上收款探针暂时离线（暂停生成新报价）；免费 1-3 文件本机扫描与公开仓库体检照常可用。',
    scanningRepo: '正在只读拉取 GitHub 公开清单与技能文件…',
    scanDone: (target, score, grade) => `已完成体检 ${target}：${score}/100（评级 ${grade}）`,
    noFindings: '在已检查的清单与指令文件中未检出静态高危项。',
    copied: '已复制到剪贴板。',
    fiatRecorded: '已匿名记录企业银行卡/对公账单通道需求（零个人信息采集）。',
    quoteCreated: (amt) => `专属微额报价已生成：请在 60 分钟内转入精确金额 ${amt} USDT (BEP-20)，随后粘贴 txHash 验款。`,
    verifyingTx: '正在核验 BSC 终局区块与 USDT Transfer 日志…',
    passActive: (limit) => `50 文件整仓 AI-BOM 与 CI 通行证已激活（纯浏览器内存已解锁最多 ${limit} 个文件批量审计）。`,
    overFreeNotice: (extra) => `免费档已审计前 3 个文件（另有 ${extra} 个文件待处理——解锁下方 29 USDT 通行证即可在本地一次编译最多 50 个文件及 CI 门禁脚本）。`,
  },
};

function isOptedOutOrQa() {
  const q = new URLSearchParams(location.search);
  if (
    ['ci', '__ci', 'qa', '__qa', '__probe'].some((k) => q.has(k)) ||
    q.get('utm_source') === 'verify' ||
    navigator.webdriver ||
    navigator.doNotTrack === '1' ||
    navigator.globalPrivacyControl === true
  ) {
    return true;
  }
  try {
    if (localStorage.getItem(GA_CHOICE_KEY) === 'denied') return true;
  } catch {}
  return false;
}

function trackAction(action) {
  if (location.pathname.startsWith('/delivery/') || isOptedOutOrQa()) return;
  const fullName = `skillshield_${action}`;
  try {
    window.dispatchEvent(new CustomEvent('fleet:business', { detail: { name: fullName } }));
  } catch {}
  try {
    const cleanQuery = new URLSearchParams(location.search);
    cleanQuery.delete('gh');
    const payload = JSON.stringify({
      n: fullName,
      l: 'skillshield',
      b: action,
      p: location.pathname,
      r: document.referrer || '',
      g: document.documentElement.lang?.startsWith('zh') ? 'zh' : 'en',
      u: cleanQuery.toString(),
    });
    if (navigator.sendBeacon) {
      navigator.sendBeacon('/api/e', new Blob([payload], { type: 'application/json' }));
    } else {
      fetch('/api/e', { method: 'POST', headers: { 'content-type': 'application/json' }, body: payload, keepalive: true }).catch(() => {});
    }
  } catch {}
}

function downloadTextFile(filename, content, mime = 'text/plain;charset=utf-8') {
  const blob = new Blob([content], { type: mime });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  setTimeout(() => {
    URL.revokeObjectURL(a.href);
    a.remove();
  }, 400);
}

function escapeHtml(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

async function initWorkbench() {
  const zh = document.documentElement.lang?.startsWith('zh');
  const t = zh ? I18N.zh : I18N.en;

  const initParams = new URLSearchParams(location.search);
  if (initParams.get('embed') === '1') {
    document.body.classList.add('ss-embed');
  }

  // Safely extract ?gh=owner/repo prefill and immediately strip from URL before analytics runs
  const prefillGh = initParams.get('gh');
  if (prefillGh !== null) {
    initParams.delete('gh');
    const qs = initParams.toString();
    const cleanUrl = location.pathname + (qs ? `?${qs}` : '') + location.hash;
    try { history.replaceState(null, '', cleanUrl); } catch {}
  }

  let passState = {
    unlocked: false,
    token: '',
    txHash: '',
    amountUsdt: '29.000000',
    paidAt: '',
    sessionPrefix: '',
  };
  let lastAudit = null;
  let lastIsDemo = true;
  let lastRepoSlug = '';
  let stagedLocalFiles = [];
  let activeQuote = null;

  const elStatus = document.getElementById('ssStatusMsg');
  const setStatus = (msg) => {
    if (elStatus) elStatus.textContent = msg;
  };

  // Tab switching
  const tabRepo = document.getElementById('ssTabRepo');
  const tabLocal = document.getElementById('ssTabLocal');
  const paneRepo = document.getElementById('ssPaneRepo');
  const paneLocal = document.getElementById('ssPaneLocal');

  function selectTab(which) {
    if (!tabRepo || !tabLocal || !paneRepo || !paneLocal) return;
    const isRepo = which === 'repo';
    tabRepo.setAttribute('aria-selected', String(isRepo));
    tabLocal.setAttribute('aria-selected', String(!isRepo));
    paneRepo.hidden = !isRepo;
    paneLocal.hidden = isRepo;
  }

  tabRepo?.addEventListener('click', () => selectTab('repo'));
  tabLocal?.addEventListener('click', () => selectTab('local'));

  const repoInput = document.getElementById('ssRepoInput');
  if (prefillGh && repoInput) {
    const parsed = parseRepoSlug(prefillGh);
    if (parsed.ok) {
      repoInput.value = parsed.slug;
      selectTab('repo');
    }
  }

  function renderAudit(audit, meta = {}) {
    lastAudit = audit;
    lastIsDemo = Boolean(meta.isDemo);
    lastRepoSlug = meta.repoSlug || '';

    const scoreBadge = document.getElementById('ssScoreBadge');
    const targetTitle = document.getElementById('ssResultTarget');
    const licenseLine = document.getElementById('ssLicenseSummary');
    const gateList = document.getElementById('ssGateList');
    const findingList = document.getElementById('ssFindingList');
    const mcpCode = document.getElementById('ssHardenedMcp');
    const claudeCode = document.getElementById('ssHardenedClaude');
    const bomCode = document.getElementById('ssBomPreview');
    const truncBanner = document.getElementById('ssTruncBanner');

    if (scoreBadge) {
      scoreBadge.dataset.grade = audit.grade;
      scoreBadge.textContent = `${audit.score}/100 · ${audit.grade}`;
    }
    if (targetTitle) {
      targetTitle.textContent = `${audit.targetLabel} (${audit.fileCount} ${zh ? '个文件' : 'file(s)'})`;
    }
    if (licenseLine) {
      licenseLine.textContent = `${zh ? '许可协议判定' : 'License'}: ${audit.license.spdx} — ${audit.license.summary}`;
    }
    if (truncBanner) {
      if (audit.truncatedCount > 0) {
        truncBanner.hidden = false;
        truncBanner.textContent = t.overFreeNotice(audit.truncatedCount);
      } else {
        truncBanner.hidden = true;
      }
    }

    if (gateList) {
      gateList.innerHTML = audit.gates
        .map(
          (g) =>
            `<li class="ss-gate-row"><span>${escapeHtml(zh ? g.labelZh : g.labelEn)}</span><strong>${g.score}/${g.max}</strong></li>`
        )
        .join('');
    }

    if (findingList) {
      if (!audit.findings.length) {
        findingList.innerHTML = `<li class="ss-finding" data-sev="ok">${escapeHtml(t.noFindings)}</li>`;
      } else {
        findingList.innerHTML = audit.findings
          .map(
            (f) =>
              `<li class="ss-finding" data-sev="${escapeHtml(f.severity)}">` +
              `<div class="ss-finding-meta"><span>${escapeHtml(f.severity)}</span><span>${escapeHtml(f.owasp)}</span><span>${escapeHtml(f.file)}</span></div>` +
              `<strong>${escapeHtml(f.title)}</strong>` +
              `<p style="margin:4px 0 0;color:var(--ss-ink-secondary)">${escapeHtml(f.fix)}</p>` +
              `</li>`
          )
          .join('');
      }
    }

    if (mcpCode) mcpCode.textContent = audit.remediation.hardenedMcpJson;
    if (claudeCode) claudeCode.textContent = audit.remediation.hardenedClaudeSettingsJson;
    if (bomCode) {
      bomCode.textContent = passState.unlocked
        ? audit.remediation.aiBomMarkdown + '\n\n---\n// scripts/skillshield-ci.mjs\n' + audit.remediation.ciGateScript
        : audit.remediation.aiBomMarkdown;
    }
  }

  // Preset repo quick-chips
  document.querySelectorAll('[data-ss-repo-chip]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const slug = btn.getAttribute('data-ss-repo-chip') || '';
      if (repoInput) repoInput.value = slug;
      selectTab('repo');
      runRepoScan(slug);
    });
  });

  // Synthetic local demo buttons
  document.querySelectorAll('[data-ss-demo]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const key = btn.getAttribute('data-ss-demo') || 'poisoned_mcp_skill';
      const fix = DEMO_FIXTURES[key] || DEMO_FIXTURES.poisoned_mcp_skill;
      const res = await auditWorkspace(fix.files, {
        allowBatch: false,
        spdxHint: fix.spdxHint,
        targetLabel: zh ? fix.labelZh : fix.labelEn,
      });
      renderAudit(res, { isDemo: true });
      setStatus(t.scanDone(res.targetLabel, res.score, res.grade));
      trackAction('scan_demo');
    });
  });

  async function runRepoScan(rawSlug) {
    const parsed = parseRepoSlug(rawSlug);
    if (!parsed.ok) {
      setStatus(parsed.message);
      return;
    }
    setStatus(t.scanningRepo);
    const btn = document.getElementById('ssRepoSubmit');
    if (btn) btn.disabled = true;
    try {
      const r = await fetch('/api/skillshield/gh-scan', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ repo: parsed.slug }),
      });
      const j = await r.json();
      if (!r.ok || !j.ok) {
        setStatus(j.error || 'Repository scan failed.');
        return;
      }
      renderAudit(j.audit, { isDemo: false, repoSlug: j.repo.slug });
      setStatus(t.scanDone(j.repo.slug, j.audit.score, j.audit.grade));
      trackAction('scan_repo_own');
    } catch {
      setStatus(zh ? '网络请求失败，请稍后重试。' : 'Network error while fetching GitHub manifests.');
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  document.getElementById('ssRepoForm')?.addEventListener('submit', (e) => {
    e.preventDefault();
    runRepoScan(repoInput?.value || '');
  });

  // Local file input & dropzone (100% browser memory)
  const fileInput = document.getElementById('ssFileInput');
  const dropzone = document.getElementById('ssDropzone');
  const pasteName = document.getElementById('ssPasteFilename');
  const pasteArea = document.getElementById('ssPasteContent');

  async function handleLocalFiles(fileList) {
    const arr = Array.from(fileList || []);
    if (!arr.length) return;
    const loaded = [];
    for (const f of arr.slice(0, PAID_FILE_LIMIT)) {
      const text = await f.text();
      loaded.push({ name: f.name, content: text });
    }
    stagedLocalFiles = loaded;
    const res = await auditWorkspace(loaded, {
      allowBatch: passState.unlocked,
      targetLabel: loaded.length === 1 ? loaded[0].name : `${loaded.length} local files`,
    });
    renderAudit(res, { isDemo: false });
    setStatus(t.scanDone(res.targetLabel, res.score, res.grade));
    if (loaded.length > 1) {
      trackAction(passState.unlocked ? 'batch_paid_own' : 'batch_free_own');
    } else {
      trackAction('scan_local_own');
    }
  }

  fileInput?.addEventListener('change', (e) => handleLocalFiles(e.target.files));
  if (dropzone) {
    dropzone.addEventListener('dragover', (e) => {
      e.preventDefault();
      dropzone.classList.add('ss-dragover');
    });
    dropzone.addEventListener('dragleave', () => dropzone.classList.remove('ss-dragover'));
    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      dropzone.classList.remove('ss-dragover');
      if (e.dataTransfer?.files?.length) handleLocalFiles(e.dataTransfer.files);
    });
  }

  document.getElementById('ssRunPasteBtn')?.addEventListener('click', async () => {
    const content = pasteArea?.value || '';
    if (!content.trim()) {
      setStatus(zh ? '请先粘贴配置或 SKILL.md 内容（纯本地运行，不会上传）。' : 'Paste mcp.json, config.toml, or SKILL.md content first (100% local).');
      return;
    }
    const fname = (pasteName?.value || '.mcp.json').trim();
    const res = await auditWorkspace([{ name: fname, content }], {
      allowBatch: passState.unlocked,
      targetLabel: fname,
    });
    renderAudit(res, { isDemo: false });
    setStatus(t.scanDone(res.targetLabel, res.score, res.grade));
    trackAction('scan_local_own');
  });

  // Export, Share Link & Badge Copy
  document.getElementById('ssExportHardenedBtn')?.addEventListener('click', () => {
    if (!lastAudit) return;
    const bundle = JSON.stringify(
      {
        generatedBy: 'SkillShield (https://agiscorecard.com/skillshield)',
        auditedAt: lastAudit.auditedAt,
        score: lastAudit.score,
        grade: lastAudit.grade,
        mcpJson: JSON.parse(lastAudit.remediation.hardenedMcpJson),
        claudeSettings: JSON.parse(lastAudit.remediation.hardenedClaudeSettingsJson),
      },
      null,
      2
    );
    downloadTextFile('skillshield-hardened-bundle.json', bundle, 'application/json');
    trackAction(lastIsDemo ? 'export_demo' : 'export_own');
  });

  document.getElementById('ssExportBomBtn')?.addEventListener('click', () => {
    if (!lastAudit) return;
    let out = lastAudit.remediation.aiBomMarkdown;
    if (passState.unlocked) {
      out +=
        `\n\n## 4. Drop-in CI Gate (scripts/skillshield-ci.mjs)\n\`\`\`js\n${lastAudit.remediation.ciGateScript}\n\`\`\`\n` +
        `\n## 5. GitHub Actions Workflow (.github/workflows/skillshield-audit.yml)\n\`\`\`yaml\n${lastAudit.remediation.ciWorkflowYaml}\n\`\`\`\n`;
    }
    downloadTextFile('AI-BOM-SkillShield-Report.md', out, 'text/markdown');
    trackAction(lastIsDemo ? 'export_demo' : 'export_own');
  });

  document.getElementById('ssCopyShareBtn')?.addEventListener('click', async () => {
    const slug = lastRepoSlug || (repoInput ? parseRepoSlug(repoInput.value).slug : '') || 'perplexityai/bumblebee';
    const shareUrl = `https://agiscorecard.com${zh ? '/zh/skillshield' : '/skillshield'}?gh=${encodeURIComponent(slug)}`;
    try {
      await navigator.clipboard.writeText(shareUrl);
      setStatus(`${t.copied} (${shareUrl})`);
      trackAction('share_copy');
    } catch {}
  });

  document.getElementById('ssCopyBadgeBtn')?.addEventListener('click', async () => {
    const slug = lastRepoSlug || (repoInput ? parseRepoSlug(repoInput.value).slug : '') || 'owner/repo';
    const score = lastAudit ? `${lastAudit.score}%2F100` : 'Checked';
    const md = `[![SkillShield Static Check](https://img.shields.io/badge/SkillShield-${score}-0f766e)](https://agiscorecard.com/skillshield?gh=${encodeURIComponent(slug)})`;
    try {
      await navigator.clipboard.writeText(md);
      setStatus(t.copied);
      trackAction('badge_copy');
    } catch {}
  });

  document.getElementById('ssCopyEmbedBtn')?.addEventListener('click', async () => {
    const code = document.getElementById('ssEmbedCode')?.textContent || '';
    try {
      await navigator.clipboard.writeText(code);
      setStatus(t.copied);
    } catch {}
  });

  // Checkout & Pass Token Management
  const readinessEl = document.getElementById('ssCheckoutReadiness');
  const openDrawerBtn = document.getElementById('ssOpenCheckoutBtn');
  const drawerEl = document.getElementById('ssCheckoutDrawer');
  const quoteBtn = document.getElementById('ssCreateQuoteBtn');
  const acceptCheck = document.getElementById('ssAcceptScope');
  const quoteBox = document.getElementById('ssQuoteDetails');
  const verifyBox = document.getElementById('ssVerifyBox');
  const voucherBox = document.getElementById('ssVoucherBox');

  function applyUnlockedPass(info) {
    passState = {
      unlocked: true,
      token: info.token,
      txHash: info.txHash || '',
      amountUsdt: info.amountUsdt || '29.000000',
      paidAt: info.paidAt || new Date().toISOString(),
      sessionPrefix: info.sessionPrefix || 'ssq_verified',
    };
    try {
      localStorage.setItem(PASS_STORAGE_KEY, info.token);
    } catch {}
    setStatus(t.passActive(PAID_FILE_LIMIT));
    const badgeEl = document.getElementById('ssPassStateBadge');
    if (badgeEl) {
      badgeEl.hidden = false;
      badgeEl.textContent = zh ? '已解锁 50 文件通行证' : '50-File Pass Active';
    }
    renderVoucher();
    if (stagedLocalFiles.length > FREE_FILE_LIMIT) {
      auditWorkspace(stagedLocalFiles, {
        allowBatch: true,
        targetLabel: `${stagedLocalFiles.length} local files`,
      }).then((res) => renderAudit(res, { isDemo: false }));
    } else if (lastAudit) {
      renderAudit(lastAudit, { isDemo: lastIsDemo, repoSlug: lastRepoSlug });
    }
  }

  function renderVoucher(sample = false) {
    if (!voucherBox) return;
    voucherBox.hidden = false;
    const companyInput = document.getElementById('ssVoucherCompany');
    const company = (companyInput?.value || '').trim() || (zh ? '（可选填入贵司抬头，仅保存在当前浏览器内存）' : '(Optional company title — kept 100% in browser memory)');
    const bodyEl = document.getElementById('ssVoucherContent');
    if (!bodyEl) return;
    bodyEl.innerHTML =
      `<strong>${zh ? '商业收据 / 技术服务凭证' : 'Commercial Receipt / Technical Service Voucher'}${sample ? (zh ? '（预览样例）' : ' (Sample Preview)') : ''}</strong>` +
      `<div style="margin-top:8px;display:grid;gap:4px">` +
      `<div><b>${zh ? '购买方抬头（纯本机内存）' : 'Buyer Entity (Browser Memory Only)'}:</b> ${escapeHtml(company)}</div>` +
      `<div><b>${zh ? '技术服务项目' : 'Service Item'}:</b> SkillShield 50-File AI-BOM &amp; CI Governance Pass (One-Time)</div>` +
      `<div><b>${zh ? '结算金额与网络' : 'Amount & Network'}:</b> ${escapeHtml(sample ? '29.000001' : passState.amountUsdt)} USDT · BNB Smart Chain (BEP-20)</div>` +
      `<div><b>${zh ? '链上交易哈希 (txHash)' : 'On-Chain txHash'}:</b> <code>${escapeHtml(sample ? '0x[populated_after_finalized_verification]' : passState.txHash)}</code></div>` +
      `<div><b>${zh ? '核验时间 (UTC)' : 'Verified UTC'}:</b> ${escapeHtml(sample ? 'YYYY-MM-DDTHH:MM:SSZ' : passState.paidAt)}</div>` +
      `<div style="color:var(--ss-ink-muted);font-size:0.78rem;margin-top:4px">${
        zh
          ? '说明：本凭证为链上技术服务付款商业收据（服务端零留存抬头与客户代码），非中国境内税务机关监制增值税专用发票。'
          : 'Note: Commercial proof of on-chain payment for technical software utility (zero server PII retention); not a government tax-deductible VAT fapiao.'
      }</div>` +
      `</div>`;
  }

  document.getElementById('ssPreviewVoucherBtn')?.addEventListener('click', () => renderVoucher(!passState.unlocked));
  document.getElementById('ssVoucherCompany')?.addEventListener('input', () => renderVoucher(!passState.unlocked));
  document.getElementById('ssPrintVoucherBtn')?.addEventListener('click', () => window.print());

  openDrawerBtn?.addEventListener('click', () => {
    if (drawerEl) drawerEl.hidden = false;
    drawerEl?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    trackAction('checkout_open');
  });

  document.getElementById('ssFiatDemandBtn')?.addEventListener('click', (e) => {
    const btn = e.currentTarget;
    btn.disabled = true;
    setStatus(t.fiatRecorded);
    trackAction('fiat_demand');
  });

  quoteBtn?.addEventListener('click', async () => {
    if (!acceptCheck?.checked) {
      setStatus(zh ? '请先勾选确认静态检查边界与一次性通行证条款。' : 'Please check the scope confirmation box before creating a quote.');
      return;
    }
    quoteBtn.disabled = true;
    try {
      const r = await fetch('/api/skillshield/quote', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ accept_scope: true }),
      });
      const j = await r.json();
      if (!r.ok || !j.ok) {
        setStatus(j.error || 'Quote unavailable.');
        quoteBtn.disabled = false;
        return;
      }
      activeQuote = j.quote;
      if (quoteBox) {
        quoteBox.hidden = false;
        quoteBox.innerHTML =
          `<div><b>${zh ? '精确转账金额' : 'Exact Transfer Amount'}:</b> <code>${escapeHtml(activeQuote.amount_usdt)} USDT</code></div>` +
          `<div><b>${zh ? '网络与合约' : 'Network & Token'}:</b> BNB Smart Chain (BEP-20, Chain ID 56) · USDT <code>${escapeHtml(activeQuote.contract)}</code></div>` +
          `<div><b>${zh ? '收款钱包地址' : 'Recipient Address'}:</b> <code>${escapeHtml(activeQuote.recipient)}</code></div>` +
          `<div><b>${zh ? '报价会话号' : 'Quote Session'}:</b> <code>${escapeHtml(activeQuote.session)}</code> (${zh ? '有效期至' : 'expires'} ${escapeHtml(activeQuote.expires_at)})</div>`;
      }
      if (verifyBox) verifyBox.hidden = false;
      setStatus(t.quoteCreated(activeQuote.amount_usdt));
      trackAction('checkout_quote');
    } catch {
      setStatus(zh ? '生成报价失败，请稍后重试。' : 'Failed to create quote.');
      quoteBtn.disabled = false;
    }
  });

  document.getElementById('ssVerifyTxBtn')?.addEventListener('click', async () => {
    const txInput = document.getElementById('ssTxHashInput');
    const sessionInput = document.getElementById('ssSessionInput');
    const session = (activeQuote?.session || sessionInput?.value || '').trim();
    const txHash = (txInput?.value || '').trim();
    if (!session || !txHash) {
      setStatus(zh ? '请输入报价会话号与 0x 开头的 66 位 BSC 交易哈希。' : 'Enter both the quote session ID and the 66-character 0x BSC txHash.');
      return;
    }
    setStatus(t.verifyingTx);
    try {
      const r = await fetch('/api/skillshield/verify', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ session, tx_hash: txHash }),
      });
      const j = await r.json();
      if (j.pending) {
        setStatus(j.message || 'Transaction pending finality…');
        return;
      }
      if (!r.ok || !j.verified) {
        setStatus(j.error || 'Verification failed.');
        return;
      }
      const tokenOut = document.getElementById('ssPassTokenDisplay');
      if (tokenOut) {
        tokenOut.hidden = false;
        tokenOut.textContent = `${zh ? '通行证密钥（请妥善备份）' : 'Your Pass Token (save backup)'}: ${j.pass_token}`;
      }
      applyUnlockedPass({
        token: j.pass_token,
        txHash: j.tx_hash,
        amountUsdt: j.amount_usdt,
        paidAt: j.paid_at,
        sessionPrefix: j.session.slice(0, 10) + '…',
      });
      trackAction('checkout_verified');
    } catch {
      setStatus(zh ? '链上验款请求异常，请稍后重试。' : 'Verification request failed; retry shortly.');
    }
  });

  document.getElementById('ssRestoreTokenBtn')?.addEventListener('click', async () => {
    const raw = (document.getElementById('ssRestoreTokenInput')?.value || '').trim();
    if (!raw) return;
    const r = await fetch('/api/skillshield/token-check', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ pass_token: raw }),
    }).catch(() => null);
    if (!r || !r.ok) {
      setStatus(zh ? '通行证密钥无效或未付款。' : 'Invalid or unpaid pass token.');
      return;
    }
    const j = await r.json();
    if (j.valid) {
      applyUnlockedPass({
        token: raw,
        txHash: j.tx_hash,
        amountUsdt: j.amount_usdt,
        paidAt: j.paid_at,
        sessionPrefix: j.session_prefix,
      });
    }
  });

  // Initial status check + saved pass check + default synthetic demo render
  const initialDemo = await auditWorkspace(DEMO_FIXTURES.poisoned_mcp_skill.files, {
    allowBatch: false,
    spdxHint: DEMO_FIXTURES.poisoned_mcp_skill.spdxHint,
    targetLabel: zh ? DEMO_FIXTURES.poisoned_mcp_skill.labelZh : DEMO_FIXTURES.poisoned_mcp_skill.labelEn,
  });
  renderAudit(initialDemo, { isDemo: true });

  try {
    const savedTok = localStorage.getItem(PASS_STORAGE_KEY);
    if (savedTok) {
      const tr = await fetch('/api/skillshield/token-check', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ pass_token: savedTok }),
      });
      if (tr.ok) {
        const tj = await tr.json();
        if (tj.valid) {
          applyUnlockedPass({
            token: savedTok,
            txHash: tj.tx_hash,
            amountUsdt: tj.amount_usdt,
            paidAt: tj.paid_at,
            sessionPrefix: tj.session_prefix,
          });
        }
      }
    }
  } catch {}

  try {
    const sr = await fetch('/api/skillshield/status');
    if (sr.ok) {
      const sj = await sr.json();
      if (readinessEl) {
        readinessEl.textContent = sj.selling ? t.readyLive(sj.web3?.finalized_block) : t.readyOff;
      }
      if (quoteBtn) quoteBtn.disabled = !sj.selling;
    }
  } catch {
    if (readinessEl) readinessEl.textContent = t.readyOff;
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initWorkbench);
} else {
  initWorkbench();
}
