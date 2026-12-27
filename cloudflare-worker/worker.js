/**
 * Hardened Cloudflare Worker backend for 3B1B Reels Maker.
 *
 * Security & best practices included:
 *   - Strict Origin allowlist check on POST (CSRF / cross-site abuse protection)
 *   - Per-IP rate limiting (default: 5 renders/hour, 30 status checks/min) via Cache API
 *   - Global daily render cap (default: 30/day) to protect GitHub Actions minutes
 *   - Timing-safe APP_PASSCODE check (optional secret)
 *   - Strict Content-Type, body size (<= 16 KB), length, and allowlist validation
 *   - Security headers (nosniff, X-Frame-Options, Referrer-Policy, no-store)
 *   - Sanitized error responses (never leaks tokens or raw upstream errors)
 *
 * Required Cloudflare Secret:
 *   - GITHUB_TOKEN : Fine-grained PAT ("Actions: Read & Write" on one repo only)
 *
 * Optional Secrets:
 *   - APP_PASSCODE : Shared PIN required to trigger renders
 */

const ALLOWED_VOICES = new Set([
  "English - Male",
  "English - Female",
  "Tamil - Male",
  "Tamil - Female",
]);

const ALLOWED_THEMES = new Set([
  "3B1B Blue",
  "Sunset Gold",
  "Neon Teal",
  "Chalk Classic",
]);

const MAX_BODY_BYTES = 16 * 1024; // 16 KB
const MAX_TITLE_CHARS = 120;
const MIN_SCRIPT_CHARS = 10;
const MAX_SCRIPT_CHARS = 2500;

function getAllowedOrigin(env) {
  return (env.ALLOWED_ORIGIN || "https://viratvishnu13.github.io").replace(/\/+$/, "");
}

function baseHeaders(env) {
  return {
    "Access-Control-Allow-Origin": getAllowedOrigin(env),
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "600",
    "Vary": "Origin",
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
  };
}

function json(body, status, env, extraHeaders = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...baseHeaders(env), ...extraHeaders },
  });
}

function sanitizeText(value) {
  // Strip ASCII control characters except newline/tab
  return String(value ?? "")
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "")
    .trim();
}

async function timingSafeEqual(a, b) {
  const enc = new TextEncoder();
  const [hashA, hashB] = await Promise.all([
    crypto.subtle.digest("SHA-256", enc.encode(String(a))),
    crypto.subtle.digest("SHA-256", enc.encode(String(b))),
  ]);
  const bytesA = new Uint8Array(hashA);
  const bytesB = new Uint8Array(hashB);
  let diff = 0;
  for (let i = 0; i < bytesA.length; i++) {
    diff |= bytesA[i] ^ bytesB[i];
  }
  return diff === 0;
}

/**
 * Simple edge rate limiter backed by Cloudflare Cache API (persists across isolates per PoP).
 */
async function checkRateLimit(key, maxRequests, windowSeconds) {
  const cache = caches.default;
  const cacheUrl = new URL(`https://rate-limit.internal/${encodeURIComponent(key)}`);
  const nowSec = Math.floor(Date.now() / 1000);

  let count = 0;
  let resetAt = nowSec + windowSeconds;

  const existing = await cache.match(cacheUrl);
  if (existing) {
    try {
      const data = await existing.json();
      if (data && typeof data.resetAt === "number" && data.resetAt > nowSec) {
        count = Number(data.count) || 0;
        resetAt = data.resetAt;
      }
    } catch {
      // Ignore corrupt cache entry and reset window
    }
  }

  if (count >= maxRequests) {
    return {
      allowed: false,
      remaining: 0,
      retryAfter: Math.max(1, resetAt - nowSec),
    };
  }

  count += 1;
  const ttl = Math.max(1, resetAt - nowSec);
  await cache.put(
    cacheUrl,
    new Response(JSON.stringify({ count, resetAt }), {
      headers: {
        "Content-Type": "application/json",
        "Cache-Control": `public, max-age=${ttl}`,
      },
    })
  );

  return {
    allowed: true,
    remaining: Math.max(0, maxRequests - count),
    retryAfter: 0,
  };
}

export default {
  async fetch(request, env) {
    const allowedOrigin = getAllowedOrigin(env);
    const origin = (request.headers.get("Origin") || "").replace(/\/+$/, "");

    // Preflight CORS
    if (request.method === "OPTIONS") {
      if (origin && origin !== allowedOrigin) {
        return new Response(null, { status: 403 });
      }
      return new Response(null, { status: 204, headers: baseHeaders(env) });
    }

    if (!env.GITHUB_TOKEN) {
      return json({ ok: false, error: "Server is not configured yet." }, 500, env);
    }

    const owner = env.GITHUB_OWNER || "Viratvishnu13";
    const repo = env.GITHUB_REPO || "reels-studio-3b1b";
    const workflow = env.WORKFLOW_FILE || "render-reel.yml";
    const ip = request.headers.get("CF-Connecting-IP") || "unknown";
    const url = new URL(request.url);

    // Health check
    if (request.method === "GET" && url.pathname === "/") {
      return json({ ok: true, service: "3B1B Reels Maker Worker" }, 200, env);
    }

    // GET /status -> return latest workflow runs (rate-limited, no secrets exposed)
    if (request.method === "GET" && url.pathname.endsWith("/status")) {
      const statusMax = Number(env.RATE_LIMIT_STATUS_PER_MIN) || 30;
      const rl = await checkRateLimit(`status:${ip}`, statusMax, 60);
      if (!rl.allowed) {
        return json(
          { ok: false, error: "Too many status checks. Try again shortly." },
          429,
          env,
          { "Retry-After": String(rl.retryAfter) }
        );
      }

      const ghResp = await fetch(
        `https://api.github.com/repos/${owner}/${repo}/actions/workflows/${workflow}/runs?per_page=5`,
        {
          headers: {
            Authorization: `Bearer ${env.GITHUB_TOKEN}`,
            Accept: "application/vnd.github+json",
            "User-Agent": "reels-studio-worker",
          },
        }
      );
      if (!ghResp.ok) {
        console.error("GitHub status fetch failed:", ghResp.status);
        return json({ ok: false, error: "Could not load recent renders." }, 502, env);
      }
      const data = await ghResp.json();
      const runs = (data.workflow_runs || []).map((r) => ({
        run_number: r.run_number,
        status: r.status,
        conclusion: r.conclusion,
        created_at: r.created_at,
        html_url: r.html_url,
      }));
      return json({ ok: true, runs }, 200, env);
    }

    // POST / or POST /api/make-reel -> trigger workflow_dispatch
    if (request.method === "POST") {
      // Block cross-origin POSTs from unauthorized sites
      if (origin && origin !== allowedOrigin) {
        return json({ ok: false, error: "Origin not allowed." }, 403, env);
      }

      const contentType = request.headers.get("Content-Type") || "";
      if (!contentType.toLowerCase().includes("application/json")) {
        return json({ ok: false, error: "Expected application/json." }, 415, env);
      }

      const declaredLength = Number(request.headers.get("Content-Length") || "0");
      if (declaredLength > MAX_BODY_BYTES) {
        return json({ ok: false, error: "Request body too large." }, 413, env);
      }

      const rawText = await request.text();
      if (rawText.length > MAX_BODY_BYTES) {
        return json({ ok: false, error: "Request body too large." }, 413, env);
      }

      let body;
      try {
        body = JSON.parse(rawText);
      } catch {
        return json({ ok: false, error: "Invalid JSON body." }, 400, env);
      }

      // Optional timing-safe passcode check
      if (env.APP_PASSCODE) {
        const valid = await timingSafeEqual(body.passcode || "", env.APP_PASSCODE);
        if (!valid) {
          return json({ ok: false, error: "Wrong passcode." }, 403, env);
        }
      }

      // Validate fields strictly
      const title = sanitizeText(body.title);
      const script = sanitizeText(body.script);
      const voice = String(body.voice || "");
      const theme = String(body.theme || "");

      if (!title || title.length > MAX_TITLE_CHARS) {
        return json(
          { ok: false, error: `Title is required (max ${MAX_TITLE_CHARS} characters).` },
          400,
          env
        );
      }
      if (script.length < MIN_SCRIPT_CHARS || script.length > MAX_SCRIPT_CHARS) {
        return json(
          {
            ok: false,
            error: `Script must be between ${MIN_SCRIPT_CHARS} and ${MAX_SCRIPT_CHARS} characters.`,
          },
          400,
          env
        );
      }
      if (!ALLOWED_VOICES.has(voice)) {
        return json({ ok: false, error: "Invalid voice selection." }, 400, env);
      }
      if (!ALLOWED_THEMES.has(theme)) {
        return json({ ok: false, error: "Invalid theme selection." }, 400, env);
      }

      // Per-IP hourly rate limit
      const perHourMax = Number(env.RATE_LIMIT_MAX_PER_HOUR) || 5;
      const ipLimit = await checkRateLimit(`render:${ip}`, perHourMax, 3600);
      if (!ipLimit.allowed) {
        const mins = Math.ceil(ipLimit.retryAfter / 60);
        return json(
          { ok: false, error: `Rate limit reached (${perHourMax}/hour). Try again in ~${mins} min.` },
          429,
          env,
          { "Retry-After": String(ipLimit.retryAfter) }
        );
      }

      // Global daily cap to protect Actions runner usage
      const dailyMax = Number(env.GLOBAL_DAILY_LIMIT) || 30;
      const todayKey = new Date().toISOString().slice(0, 10);
      const globalLimit = await checkRateLimit(`global:${todayKey}`, dailyMax, 86400);
      if (!globalLimit.allowed) {
        return json(
          { ok: false, error: "Daily video limit reached. Please try again tomorrow." },
          429,
          env,
          { "Retry-After": String(globalLimit.retryAfter) }
        );
      }

      const ghResp = await fetch(
        `https://api.github.com/repos/${owner}/${repo}/actions/workflows/${workflow}/dispatches`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${env.GITHUB_TOKEN}`,
            Accept: "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "reels-studio-worker",
          },
          body: JSON.stringify({
            ref: "main",
            inputs: { title, script, voice, theme },
          }),
        }
      );

      if (ghResp.status !== 204) {
        console.error("GitHub dispatch failed:", ghResp.status);
        return json({ ok: false, error: "Could not start the video right now. Please try again." }, 502, env);
      }

      return json(
        {
          ok: true,
          message: "Video started! It usually takes ~3 minutes.",
          remaining_this_hour: ipLimit.remaining,
        },
        200,
        env
      );
    }

    return json({ ok: false, error: "Method not allowed." }, 405, env);
  },
};
