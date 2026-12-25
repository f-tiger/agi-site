(function () {
  var root = document.documentElement;
  var lang = root.getAttribute("data-uc-lang") || "en";
  var loadedAt = Date.now();

  function isExcludedTelemetry() {
    try {
      if (navigator.webdriver || navigator.doNotTrack === "1" || window.doNotTrack === "1" || navigator.globalPrivacyControl === true) return true;
      if (/(?:^|[?&])(?:ci|ci_audit|__probe|__ci|qa|__qa)(?:=|$|&)/.test(location.search)) return true;
      if (typeof localStorage !== "undefined" && localStorage.getItem("fleet_ga4_choice_v1") === "denied") return true;
    } catch (e) {}
    return false;
  }

  var LEGACY_GA_MAP = {
    usecase_copy_prompt: "legacy:result_copy",
    usecase_copy_reddit_md: "legacy:result_copy",
    usecase_filter: "legacy:task_start",
    usecase_submit: "legacy:task_complete",
    sub_submit: "legacy:sub_submit",
    sub_ok: "legacy:sub_ok",
    sub_fail: "legacy:sub_fail",
    sponsor_checkout_click: "legacy:sponsor_click"
  };

  function track(name, loc, label) {
    if (isExcludedTelemetry()) return;
    try {
      var payload = JSON.stringify({ n: name, l: loc, b: label, p: location.pathname, u: location.search, g: lang });
      if (navigator.sendBeacon) navigator.sendBeacon("/api/e", new Blob([payload], { type: "application/json" }));
      else fetch("/api/e", { method: "POST", headers: { "content-type": "application/json" }, body: payload, keepalive: true }).catch(function () {});
    } catch (e) {}
    try {
      var gaName = LEGACY_GA_MAP[name];
      if (gaName) window.dispatchEvent(new CustomEvent("fleet:business", { detail: { name: gaName } }));
    } catch (e) {}
  }

  // Filter state
  var activeCat = "all";
  var activeAgent = "all";
  var activeQuery = "";
  var savedOnly = false;
  var savedKey = "agi_uc_saved_v1";
  var savedSet = new Set();
  try {
    var raw = JSON.parse(localStorage.getItem(savedKey) || "[]");
    if (Array.isArray(raw)) raw.forEach(function (id) { savedSet.add(String(id)); });
  } catch (e) {}

  var cards = Array.prototype.slice.call(document.querySelectorAll("[data-uc-card]"));
  var countEl = document.getElementById("ucCount");
  var emptyEl = document.getElementById("ucEmpty");
  var searchEl = document.getElementById("ucSearch");

  function syncSavedButtons() {
    cards.forEach(function (card) {
      var id = card.getAttribute("data-uc-id");
      var btn = card.querySelector("[data-uc-save]");
      if (!btn) return;
      var has = savedSet.has(id);
      btn.setAttribute("aria-pressed", has ? "true" : "false");
      btn.textContent = has
        ? (lang === "zh" ? "★ 已收藏" : (lang === "ja" ? "★ 保存済" : "★ Saved"))
        : (lang === "zh" ? "☆ 收藏" : (lang === "ja" ? "☆ 保存" : "☆ Save"));
    });
  }

  function applyFilters() {
    if (!cards.length) return;
    var q = activeQuery.trim().toLowerCase();
    var visible = 0;
    cards.forEach(function (card) {
      var cat = card.getAttribute("data-uc-cat") || "";
      var agents = (card.getAttribute("data-uc-agents") || "").split(",");
      var hay = ((card.textContent || "") + " " + cat + " " + agents.join(" ")).toLowerCase();
      var id = card.getAttribute("data-uc-id") || "";
      var ok = true;
      if (activeCat !== "all" && cat !== activeCat) ok = false;
      if (activeAgent !== "all" && agents.indexOf(activeAgent) === -1) ok = false;
      if (savedOnly && !savedSet.has(id)) ok = false;
      if (q && hay.indexOf(q) === -1) ok = false;
      card.hidden = !ok;
      if (ok) visible++;
    });
    if (countEl) {
      countEl.textContent = lang === "zh"
        ? "显示 " + visible + " / " + cards.length + " 条实证用例"
        : (lang === "ja" ? visible + " / " + cards.length + " 件を表示中" : "Showing " + visible + " of " + cards.length + " verified use cases");
    }
    if (emptyEl) emptyEl.hidden = visible > 0;
  }

  document.querySelectorAll("[data-filter-cat]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      activeCat = btn.getAttribute("data-filter-cat") || "all";
      savedOnly = false;
      document.querySelectorAll("[data-filter-cat]").forEach(function (b) { b.classList.toggle("is-active", b === btn); });
      var sb = document.getElementById("ucSavedFilter");
      if (sb) sb.classList.remove("is-active");
      applyFilters();
      track("usecase_filter", "cat", activeCat);
    });
  });

  document.querySelectorAll("[data-filter-agent]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var val = btn.getAttribute("data-filter-agent") || "all";
      activeAgent = activeAgent === val ? "all" : val;
      document.querySelectorAll("[data-filter-agent]").forEach(function (b) {
        b.classList.toggle("is-active", (b.getAttribute("data-filter-agent") || "all") === activeAgent);
      });
      applyFilters();
      track("usecase_filter", "agent", activeAgent);
    });
  });

  var savedFilterBtn = document.getElementById("ucSavedFilter");
  if (savedFilterBtn) {
    savedFilterBtn.addEventListener("click", function () {
      savedOnly = !savedOnly;
      savedFilterBtn.classList.toggle("is-active", savedOnly);
      applyFilters();
    });
  }

  if (searchEl) {
    searchEl.addEventListener("input", function () {
      activeQuery = searchEl.value || "";
      applyFilters();
    });
    document.addEventListener("keydown", function (e) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchEl.focus();
        searchEl.select();
      }
    });
  }

  // Copy Prompt, Copy Reddit MD & Save buttons
  document.addEventListener("click", function (e) {
    var copyBtn = e.target.closest("[data-uc-copy]");
    if (copyBtn) {
      var id = copyBtn.getAttribute("data-uc-copy") || "";
      var card = copyBtn.closest("[data-uc-card]");
      var pre = card ? card.querySelector(".uc-prompt-pre") : null;
      var text = pre ? pre.textContent : "";
      if (!text) return;
      var orig = copyBtn.textContent;
      function done() {
        copyBtn.classList.add("is-copied");
        copyBtn.textContent = lang === "zh" ? "✓ 已复制 Prompt" : (lang === "ja" ? "✓ コピー完了" : "✓ Prompt copied");
        setTimeout(function () { copyBtn.classList.remove("is-copied"); copyBtn.textContent = orig; }, 1800);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done).catch(function () {});
      }
      track("usecase_copy_prompt", "card", id);
      return;
    }

    var mdBtn = e.target.closest("[data-uc-copy-md]");
    if (mdBtn) {
      var mid = mdBtn.getAttribute("data-uc-copy-md") || "";
      var mcard = mdBtn.closest("[data-uc-card]");
      if (!mcard) return;
      var hEl = mcard.querySelector("h2, h3");
      var sumEl = mcard.querySelector(".uc-summary");
      var failEl = mcard.querySelector(".uc-failure");
      var preEl = mcard.querySelector(".uc-prompt-pre");
      var srcEl = mcard.querySelector(".uc-source-link");
      var mdLines = [
        "**" + ((hEl && hEl.textContent) || "").trim() + "**",
        "",
        "- **Workflow**: " + ((sumEl && sumEl.textContent) || "").trim(),
        "- **" + ((failEl && failEl.textContent) || "").trim().replace(/:/, "**:"),
        "- **Starter Prompt**:",
        "```text",
        ((preEl && preEl.textContent) || "").trim(),
        "```"
      ];
      if (srcEl && srcEl.href) {
        mdLines.push("- **Primary Source**: " + srcEl.href);
      }
      var mdText = mdLines.join("\n");
      var origMd = mdBtn.textContent;
      function doneMd() {
        mdBtn.classList.add("is-copied");
        mdBtn.textContent = lang === "zh" ? "✓ 已复制 Markdown" : (lang === "ja" ? "✓ MDコピー完了" : "✓ Reddit MD copied");
        setTimeout(function () { mdBtn.classList.remove("is-copied"); mdBtn.textContent = origMd; }, 1800);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(mdText).then(doneMd).catch(function () {});
      }
      track("usecase_copy_reddit_md", "card", mid);
      return;
    }

    var saveBtn = e.target.closest("[data-uc-save]");
    if (saveBtn) {
      var sid = saveBtn.getAttribute("data-uc-save") || "";
      if (savedSet.has(sid)) savedSet.delete(sid);
      else savedSet.add(sid);
      try { localStorage.setItem(savedKey, JSON.stringify(Array.from(savedSet))); } catch (err) {}
      syncSavedButtons();
      if (savedOnly) applyFilters();
      return;
    }
  });

  // Inline Weekly 5 Resend subscribe forms
  document.querySelectorAll("[data-uc-sub-form]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var input = form.querySelector('input[type="email"]');
      var btn = form.querySelector('button[type="submit"]');
      var status = form.parentElement ? form.parentElement.querySelector("[data-uc-sub-status]") : null;
      var email = (input && input.value || "").trim();
      if (!email) return;
      if (btn) btn.disabled = true;
      track("sub_submit", form.getAttribute("data-sub-loc") || "uc_hero", "weekly5");
      fetch("/api/sub", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          e: email,
          l: form.getAttribute("data-sub-loc") || "uc_hero",
          t: "weekly5_usecases",
          p: location.pathname,
          g: lang,
          u: location.search,
          r: document.referrer || ""
        })
      })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (res) {
          if (btn) btn.disabled = false;
          if (!res.ok || !res.j || !res.j.ok) {
            if (status) {
              status.classList.add("is-err");
              status.textContent = lang === "zh" ? "请输入有效邮箱后重试。" : (lang === "ja" ? "有効なメールアドレスを入力してください。" : "Please enter a valid email address and try again.");
            }
            track("sub_fail", "uc_hero", "invalid");
            return;
          }
          if (input) input.value = "";
          if (status) {
            status.classList.remove("is-err");
            status.textContent = res.j.welcome_sent
              ? (lang === "zh" ? "已发送欢迎信（含 5 条入门 Prompt + 确认链接），请查收邮箱。" : (lang === "ja" ? "5つのスタータープロンプト付き確認メールを送信しました。" : "Welcome email sent with 5 starter prompts — click the link inside to confirm."))
              : (lang === "zh" ? "已记录订阅邮箱；下一期「每周 5 条实证用例」将在确认后发送。" : (lang === "ja" ? "登録を受け付けました。" : "Saved — you are queued for the next Weekly 5 verified use-case digest."));
          }
          track("sub_ok", "uc_hero", "weekly5", "digest_signup");
        })
        .catch(function () {
          if (btn) btn.disabled = false;
          if (status) {
            status.classList.add("is-err");
            status.textContent = lang === "zh" ? "网络异常，请稍后再试。" : (lang === "ja" ? "通信エラーが発生しました。" : "Network error — please retry in a moment.");
          }
        });
    });
  });

  // Submit Use Case Modal
  var modalBg = document.getElementById("ucSubmitModal");
  var openBtns = document.querySelectorAll("[data-open-submit]");
  var closeBtn = document.getElementById("ucModalClose");
  var submitForm = document.getElementById("ucSubmitForm");
  var submitStatus = document.getElementById("ucSubmitStatus");

  openBtns.forEach(function (b) {
    b.addEventListener("click", function () {
      if (modalBg) modalBg.hidden = false;
    });
  });
  if (closeBtn && modalBg) {
    closeBtn.addEventListener("click", function () { modalBg.hidden = true; });
    modalBg.addEventListener("click", function (e) { if (e.target === modalBg) modalBg.hidden = true; });
  }
  if (submitForm) {
    submitForm.addEventListener("submit", function (e) {
      e.preventDefault();
      var fd = new FormData(submitForm);
      var payload = {
        title: String(fd.get("title") || "").trim(),
        agent: String(fd.get("agent") || "").trim(),
        category: String(fd.get("category") || "").trim(),
        source_url: String(fd.get("source_url") || "").trim(),
        prompt: String(fd.get("prompt") || "").trim(),
        failure_mode: String(fd.get("failure_mode") || "").trim(),
        website: String(fd.get("website") || "").trim(),
        dwell_ms: Date.now() - loadedAt,
        lang: lang
      };
      var btn = submitForm.querySelector('button[type="submit"]');
      if (btn) btn.disabled = true;
      fetch("/api/usecases/submit", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify(payload)
      })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (res) {
          if (btn) btn.disabled = false;
          if (!res.ok || !res.j || !res.j.ok) {
            if (submitStatus) {
              submitStatus.classList.add("is-err");
              submitStatus.textContent = (res.j && res.j.error) || "Submission could not be accepted. Check all required fields and https:// source URL.";
            }
            return;
          }
          submitForm.reset();
          if (submitStatus) {
            submitStatus.classList.remove("is-err");
            submitStatus.textContent = lang === "zh"
              ? "已进入人工与脚本审核队列（绝不自动发布垃圾内容）。感谢贡献！"
              : (lang === "ja" ? "検証キューへ登録されました。ご協力ありがとうございます！" : "Queued for source verification & review (zero auto-published spam). Thank you!");
          }
          track("usecase_submit", "modal", payload.category || "other");
        })
        .catch(function () {
          if (btn) btn.disabled = false;
          if (submitStatus) {
            submitStatus.classList.add("is-err");
            submitStatus.textContent = "Network error — please try again.";
          }
        });
    });
  }

  syncSavedButtons();
  applyFilters();
})();
