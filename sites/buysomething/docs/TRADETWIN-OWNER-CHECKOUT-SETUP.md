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

## 在 Cloudflare Worker `buysomething` 填入 3 个必填变量即刻自动开售

路径：Cloudflare Dashboard → **Workers & Pages → `buysomething` → Settings → Variables and Secrets**

| 变量名 | 类型 | 值说明 |
| :--- | :--- | :--- |
| `TRADETWIN_WEBHOOK_SECRET` | **Secret** | Stripe 的 `whsec_...` 或 Creem 的 Webhook Secret（代码自动按请求头识别验签） |
| `TRADETWIN_TOKEN_SECRET` | **Secret** | 任意 `>=32` 字符随机串（如 `openssl rand -hex 32`），用于签发 `tt_<session>.<HMAC>` 批量解锁令牌 |
| `TRADETWIN_PAYMENT_LINK` | **Var** | 上方生成的支付链接（`https://buy.stripe.com/...` 或 Creem Checkout URL） |
| `TRADETWIN_PRICE_CENTS` | **Var** *(可选)* | 默认 `3900`（`$39.00`）；若调整定价需与支付后台保持完全一致 |

配置保存后：
1. 访问 `https://source.agiscorecard.com/api/tradetwin/status` 确认 `configured: true`；
2. `/tradetwin` 与 `/zh/tradetwin` 的批量编译器会自动亮起 `$39 Unlock 50-SKU Batch Pass` 在线购买按钮，同时每日 `fleet-autopilot` 营销队列会自动解除 `live_checkout_not_ready` 拦截标记！
