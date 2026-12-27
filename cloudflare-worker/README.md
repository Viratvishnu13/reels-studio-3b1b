# Cloudflare Worker Setup (3 Minutes, Free)

This tiny Worker lets your GitHub Pages website become a **single button** with **zero tokens in the browser**.

## 1. Create a fine-grained GitHub Token
1. Open **GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. Set **Repository access** → *Only select repositories* → `Viratvishnu13/reels-studio-3b1b`.
3. Under **Permissions → Repository permissions**, set **Actions** to **Read and write**.
4. Click **Generate token** and copy it.

## 2. Create the Cloudflare Worker
1. Sign in at [dash.cloudflare.com](https://dash.cloudflare.com) (free account).
2. Go to **Workers & Pages → Create → Create Worker → Deploy**.
3. Click **Edit code**, replace everything with [`worker.js`](worker.js), and click **Deploy**.
4. Go to **Settings → Variables and Secrets → Add**:
   - **Type:** `Secret` · **Name:** `GITHUB_TOKEN` · **Value:** *(paste the token from step 1)*
   - *(Optional)* **Type:** `Secret` · **Name:** `APP_PASSCODE` · **Value:** *(any PIN if you want to restrict who can make videos)*
5. Copy your Worker URL (looks like `https://reels-studio-worker.<your-name>.workers.dev`).

## 3. Connect it to your website
Edit [`docs/config.js`](../docs/config.js) on GitHub and paste your Worker URL:

```js
window.REELS_WORKER_URL = "https://reels-studio-worker.<your-name>.workers.dev";
window.REELS_REQUIRE_PASSCODE = false; // set true if you added APP_PASSCODE
```

Commit the change — GitHub Pages updates in ~15 seconds and your site is now a true **one-button** video maker!

## Security & Rate Limits Included
- **Per-IP rate limits:** `5` video renders/hour and `30` status checks/min (returns `429` with `Retry-After`).
- **Global daily cap:** `30` renders/day across all visitors (`GLOBAL_DAILY_LIMIT` in `wrangler.toml`).
- **Strict CORS / Origin check:** Only accepts `POST` requests from `https://viratvishnu13.github.io`.
- **Timing-safe passcode:** Set `APP_PASSCODE` as a Cloudflare Secret if you want only people with the PIN to trigger renders.
- **Input validation & headers:** Enforces 16 KB body limit, strict voice/theme allowlists, control-char stripping, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `no-store` caching.
- **Token hygiene:** Give your fine-grained PAT a **90-day expiry**, scoped **only** to `reels-studio-3b1b`, with **Actions: Read & Write** only. Never commit it to GitHub.
