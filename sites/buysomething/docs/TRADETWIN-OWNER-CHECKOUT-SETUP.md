# TradeTwin 50-SKU Batch Pass — 5 分钟开启自动收款清单 (Stripe 或 Creem 双兼容)

代码已完整上线并默认安全关闭（`fail-closed`）：在未设置下方 Cloudflare Secrets 前，`/api/tradetwin/status` 返回 `configured: false`，工作台如实展示「1–3 款免费即用 / 50 款批量包待开启在线收款」，绝不产生虚假扣费或错误承诺。

---

## 方案 A：使用 Creem.io (推荐无海外公司主体时最快破单 · 支持支付宝/国内卡结算)
1. 登录 Creem 后台 → **Products** → 新建一次性产品 `TradeTwin 50-SKU Factory Spec-Hub & Tariff Widget Batch Pass`，定价 **`$39.00 USD`**（对应 `3900` 分）。
2. **Success Redirect URL** 填入：
   `https://source.agiscorecard.com/delivery/tradetwin-pack`
   *(Creem 会自动附带 `?checkout_id=...`，页面会自动提取并立刻从地址栏抹除)*。
3. **Webhooks** → 新建端点 `https://source.agiscorecard.com/api/tradetwin/webhook`，勾选 `checkout.completed`，复制 Webhook Signing Secret。

## 方案 B：使用已有 Stripe 账号 (复用 BPJ 同账号，5 分钟完成)
1. Stripe Dashboard → **Products** → 新建一次性产品 `TradeTwin 50-SKU Batch Pass`（**`$39.00 USD`**）并生成 **Payment Link**。
2. Payment Link → **After payment → Redirect to your website**：
   `https://source.agiscorecard.com/delivery/tradetwin-pack?session_id={CHECKOUT_SESSION_ID}`
3. **Developers → Webhooks** → 新增端点 `https://source.agiscorecard.com/api/tradetwin/webhook`，只勾 `checkout.session.completed`，复制 `whsec_...`。

---

## 一行命令自动注入 Secrets + 线上验签自检（推荐 · 30 秒完成）

拿到上方 **Payment Link** 与 **Webhook Secret** 后，无需进后台逐项手填，直接在终端运行：

```bash
node sites/buysomething/tools/activate_tradetwin_checkout.mjs \
  --payment-link "https://你的Creem或Stripe支付链接" \
  --webhook-secret "你的Webhook签名密钥"
```

该脚本会自动完成 4 件事：
1. 校验 HTTPS 支付链接格式并自动生成 64 位高强度随机 `TRADETWIN_TOKEN_SECRET`（通过 `stdin` 安全管道传入 `wrangler secret put`，绝不暴露在命令行历史或进程列表）；
2. 将 `TRADETWIN_PAYMENT_LINK`、`TRADETWIN_WEBHOOK_SECRET`、`TRADETWIN_TOKEN_SECRET` 一键写入 Cloudflare Worker `buysomething`；
3. 轮询线上 `https://source.agiscorecard.com/api/tradetwin/status` 直至 `configured: true` 且 `mode: "live"`；
4. 向 `/api/tradetwin/webhook` 发送伪造签名探针，确认线上严格拦截未授权请求（返回 `HTTP 400`）。

*(也可先加 `--dry-run` 预览执行计划而不修改线上配置。)*

---

## 备选手动方式：在 Cloudflare Dashboard 填入 3 个必填变量

路径：Cloudflare Dashboard → **Workers & Pages → `buysomething` → Settings → Variables and Secrets**

| 变量名 | 类型 | 值说明 |
| :--- | :--- | :--- |
| `TRADETWIN_WEBHOOK_SECRET` | **Secret** | Stripe 的 `whsec_...` 或 Creem 的 Webhook Secret（代码自动按请求头识别验签） |
| `TRADETWIN_TOKEN_SECRET` | **Secret** | 任意 `>=32` 字符随机串（如 `openssl rand -hex 32`），用于签发 `tt_<session>.<HMAC>` 批量解锁令牌 |
| `TRADETWIN_PAYMENT_LINK` | **Var / Secret** | 上方生成的支付链接（`https://buy.stripe.com/...` 或 Creem Checkout URL） |
| `TRADETWIN_PRICE_CENTS` | **Var** *(可选)* | 默认 `3900`（`$39.00`）；若调整定价需与支付后台保持完全一致 |

配置保存后：
1. 访问 `https://source.agiscorecard.com/api/tradetwin/status` 确认 `configured: true`；
2. `/tradetwin` 与 `/zh/tradetwin` 的批量编译器会自动亮起 `$39 Unlock 50-SKU Batch Pass` 在线购买按钮，同时每日 `fleet-autopilot` 营销队列会自动解除 `live_checkout_not_ready` 拦截标记！
