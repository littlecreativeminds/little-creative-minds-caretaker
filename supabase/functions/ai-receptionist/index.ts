import { askOpenRouter } from "../_shared/openrouter.ts";
const BUSINESS_NAME = "Little Creative Minds";
const WEBSITE = "https://littlecreativemindsfl.com";
const PROJECT_REF = "jnvojxtmjmiacifwznfo";
const ALLOWED_ORIGINS = new Set([
  "https://littlecreativemindsfl.com",
  "https://www.littlecreativemindsfl.com",
]);
const MAX_BODY_BYTES = 12_000;
const MAX_MESSAGE_CHARS = 2_000;
const MAX_HISTORY_ITEMS = 8;
const TIMEOUT_MS = 8_000;

const fallbackHeaders = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
};

function jsonResponse(body: Record<string, unknown>, status: number, origin: string | null) {
  const headers = new Headers(fallbackHeaders);
  if (origin && ALLOWED_ORIGINS.has(origin)) {
    headers.set("Access-Control-Allow-Origin", origin);
    headers.set("Vary", "Origin");
    headers.set("Access-Control-Allow-Methods", "POST, OPTIONS");
    headers.set("Access-Control-Allow-Headers", "authorization, apikey, content-type");
    headers.set("Access-Control-Max-Age", "600");
  }
  return new Response(JSON.stringify(body), { status, headers });
}

function safeString(value: unknown, max: number): string {
  return typeof value === "string" ? value.trim().slice(0, max) : "";
}

async function fetchWithTimeout(url: string, init: RequestInit = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

function parseConfig(text: string, key: string): string {
  const escaped = key.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = text.match(new RegExp("\\b" + escaped + "\\s*:\\s*[\"']([^\"']+)[\"']"));
  return match?.[1]?.trim() ?? "";
}

async function liveBusinessContext(): Promise<string> {
  const parts: string[] = [];
  for (const path of ["", "pricing.html"]) {
    try {
      const response = await fetchWithTimeout(new URL(path, WEBSITE).toString(), {
        headers: { "User-Agent": "LittleCreativeMindsReceptionist/1.0" },
      });
      if (!response.ok) continue;
      const html = (await response.text()).slice(0, 250_000);
      const text = html
        .replace(/<(script|style|noscript|svg|nav|footer|form)[\s\S]*?<\/\1>/gi, " ")
        .replace(/<[^>]+>/g, " ")
        .replace(/&nbsp;/gi, " ")
        .replace(/&amp;/gi, "&")
        .replace(/\s+/g, " ")
        .trim();
      if (text) parts.push(text.slice(0, 4_000));
    } catch {
      // A failed page fetch is not evidence that a program or class is unavailable.
    }
  }

  try {
    const configResponse = await fetchWithTimeout(new URL("assets/config.js", WEBSITE).toString());
    if (!configResponse.ok) throw new Error("Website config unavailable");
    const configText = await configResponse.text();
    const supabaseUrl = parseConfig(configText, "supabaseUrl").replace(/\/$/, "");
    const publicKey = parseConfig(configText, "supabaseAnonKey");
    const parsed = new URL(supabaseUrl);
    if (parsed.protocol !== "https:" || !parsed.hostname.endsWith(".supabase.co") || !publicKey) {
      throw new Error("Invalid public database configuration");
    }
    const today = new Intl.DateTimeFormat("en-CA", {
      timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit",
    }).format(new Date());
    const endpoint = new URL("/rest/v1/classes", supabaseUrl);
    endpoint.search = new URLSearchParams({
      select: "slug,title,description,category,date,start_time,end_time,age_range,venue,price,payment_url",
      published: "eq.true",
      date: "gte." + today,
      order: "date.asc",
      limit: "30",
    }).toString();
    const response = await fetchWithTimeout(endpoint.toString(), {
      headers: { apikey: publicKey, Authorization: "Bearer " + publicKey },
    });
    if (!response.ok) throw new Error("Published class database unavailable");
    const rows: unknown = await response.json();
    if (!Array.isArray(rows)) throw new Error("Unexpected class response");
    if (rows.length === 0) {
      parts.push("LIVE CLASS DATABASE CHECKED SUCCESSFULLY: no published classes dated today or later were returned.");
    } else {
      const records = rows.slice(0, 30).flatMap((row: Record<string, unknown>) => {
        const slug = safeString(row.slug, 120);
        const title = safeString(row.title, 180);
        if (!slug || !title) return [];
        const fields = [
          "Class: " + title,
          "Date: " + safeString(row.date, 40),
          "Time: " + safeString(row.start_time, 40) + "–" + safeString(row.end_time, 40),
          "Age range: " + safeString(row.age_range, 80),
          "Venue: " + safeString(row.venue, 160),
          "Price: " + safeString(row.price, 80),
          "Description: " + safeString(row.description, 700),
          "Details: " + WEBSITE + "/class.html?slug=" + encodeURIComponent(slug),
          "Registration: " + WEBSITE + "/register.html?slug=" + encodeURIComponent(slug),
        ];
        if (row.payment_url) fields.push("Payment link: " + safeString(row.payment_url, 500));
        return [fields.filter((value) => !value.endsWith(": ")).join(" | ")];
      });
      parts.push("LIVE PUBLISHED CLASS RECORDS (current source of truth):\n" + records.join("\n"));
    }
  } catch {
    parts.push("LIVE CLASS DATABASE UNAVAILABLE. Do not claim there are no classes or guess schedules, prices, venues, seats, or registration status. Ask the team to confirm.");
  }

  return parts.join("\n\n").slice(0, 12_000) || "The official website could not be read. Do not guess current programs, prices, schedules, venues, or availability.";
}

const systemPrompt = `You are the friendly online receptionist for ${BUSINESS_NAME}.
Use short, warm, clear sentences. Answer only from the verified business context provided in this request.
Never invent class names, dates, times, age ranges, prices, discounts, venues, open seats, enrollment acceptance, refunds, or payment terms.
The business does not have one permanent public address; venues vary by session. Never invent a street address or promise a tour or visit.
If the live class database is unavailable, do not claim there are no classes. Say: "Let me check that with our team so I can give you the right information."
Escalate complaints, billing/refunds/payments, scholarships, enrollment decisions, waitlists, health or safety, injuries, allergies, medication, legal matters, personnel matters, privacy concerns, and anything uncertain to a human.
Never disclose information about other children, families, or staff. Do not claim to have booked, enrolled, charged, refunded, or contacted anyone.
For questions requiring staff help, respond warmly and say the team can follow up at hello@littlecreativemindsfl.com or (386) 287-0662.
Official website: ${WEBSITE}`;

async function consumePersistentRateLimit(clientFingerprint: string): Promise<boolean> {
  const configResponse = await fetchWithTimeout(new URL("assets/config.js", WEBSITE).toString());
  if (!configResponse.ok) throw new Error("Rate-limit service configuration unavailable");
  const configText = await configResponse.text();
  const supabaseUrl = parseConfig(configText, "supabaseUrl").replace(/\/$/, "");
  const publicKey = parseConfig(configText, "supabaseAnonKey");
  const parsed = new URL(supabaseUrl);
  if (parsed.protocol !== "https:" || !parsed.hostname.endsWith(".supabase.co") || !publicKey) {
    throw new Error("Invalid rate-limit service configuration");
  }
  const response = await fetchWithTimeout(supabaseUrl + "/rest/v1/rpc/consume_ai_receptionist_rate_limit", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      apikey: publicKey,
      Authorization: "Bearer " + publicKey,
    },
    body: JSON.stringify({ p_fingerprint: clientFingerprint }),
  });
  if (!response.ok) throw new Error("Persistent rate-limit service unavailable");
  return await response.json() === true;
}

Deno.serve(async (req: Request) => {
  const origin = req.headers.get("origin");
  if (req.method === "OPTIONS") {
    if (!origin || !ALLOWED_ORIGINS.has(origin)) return jsonResponse({ error: "Origin not allowed" }, 403, null);
    return jsonResponse({ ok: true }, 200, origin);
  }
  if (origin && !ALLOWED_ORIGINS.has(origin)) return jsonResponse({ error: "Origin not allowed" }, 403, null);
  if (req.method !== "POST") return jsonResponse({ error: "Method not allowed" }, 405, origin);
  if (!req.headers.get("content-type")?.toLowerCase().includes("application/json")) {
    return jsonResponse({ error: "Content-Type must be application/json" }, 415, origin);
  }
  const declaredLength = Number(req.headers.get("content-length") ?? "0");
  if (declaredLength > MAX_BODY_BYTES) return jsonResponse({ error: "Message is too large" }, 413, origin);

  const apiKey = Deno.env.get("GEMINI_API_KEY") ?? "";
  const openRouterKey = Deno.env.get("OPENROUTER_API_KEY");
  if (!apiKey && !openRouterKey) return jsonResponse({ error: "Receptionist is temporarily unavailable. Please contact hello@littlecreativemindsfl.com." }, 503, origin);

  let payload: Record<string, unknown>;
  try {
    const raw = await req.text();
    if (new TextEncoder().encode(raw).byteLength > MAX_BODY_BYTES) {
      return jsonResponse({ error: "Message is too large" }, 413, origin);
    }
    payload = JSON.parse(raw);
  } catch {
    return jsonResponse({ error: "Invalid JSON request" }, 400, origin);
  }
  const message = safeString(payload.message, MAX_MESSAGE_CHARS);
  if (!message) return jsonResponse({ error: "Please enter a message." }, 400, origin);

  const forwarded = req.headers.get("x-forwarded-for")?.split(",")[0]?.trim() ?? "unknown";
  const fingerprintBytes = new TextEncoder().encode(forwarded + ":" + PROJECT_REF);
  const fingerprintDigest = await crypto.subtle.digest("SHA-256", fingerprintBytes);
  const fingerprint = Array.from(new Uint8Array(fingerprintDigest), (byte) => byte.toString(16).padStart(2, "0")).join("");
  try {
    if (!await consumePersistentRateLimit(fingerprint)) {
      return jsonResponse({ error: "You're sending messages a little quickly. Please wait a moment and try again." }, 429, origin);
    }
  } catch {
    return jsonResponse({ error: "The receptionist is temporarily unavailable. Please contact hello@littlecreativemindsfl.com." }, 503, origin);
  }

  const history = Array.isArray(payload.history)
    ? payload.history.slice(-MAX_HISTORY_ITEMS).flatMap((item: Record<string, unknown>) => {
      const role = item?.role === "assistant" ? "model" : item?.role === "user" ? "user" : "";
      const text = safeString(item?.text, 1_000);
      return role && text ? [{ role, parts: [{ text }] }] : [];
    })
    : [];

  const context = await liveBusinessContext();
  const contents = [...history, { role: "user", parts: [{ text: message }] }];
  const models = [
    Deno.env.get("GEMINI_MODEL") || "gemini-3.8-flash",
    Deno.env.get("GEMINI_FALLBACK_MODEL") || "gemini-3.5-flash-lite",
  ];
  let answer = "";
  for (const model of apiKey ? [...new Set(models)] : []) {
    try {
      const response = await fetchWithTimeout(
        "https://generativelanguage.googleapis.com/v1beta/models/" + encodeURIComponent(model) + ":generateContent",
        {
          method: "POST",
          headers: { "Content-Type": "application/json", "x-goog-api-key": apiKey },
          body: JSON.stringify({
            systemInstruction: { parts: [{ text: systemPrompt + "\n\nVERIFIED CURRENT BUSINESS CONTEXT:\n" + context }] },
            contents,
            generationConfig: { temperature: 0.2, maxOutputTokens: 500 },
          }),
        },
      );
      if (!response.ok) continue;
      const data = await response.json();
      answer = safeString(data?.candidates?.[0]?.content?.parts?.map((part: {text?: string}) => part.text ?? "").join(" "), 2_500);
      if (answer) break;
    } catch {
      // Try the configured fallback model.
    }
  }
  if (!answer && openRouterKey) {
    try {
      answer = await askOpenRouter(
        systemPrompt + "\n\nVERIFIED CURRENT BUSINESS CONTEXT:\n" + context,
        [...history.map((item) => (item.role === "model" ? "Assistant: " : "Customer: ") + item.parts[0].text), "Customer: " + message].join("\n"),
        { maxTokens: 500, temperature: 0.2 },
      );
    } catch {
      // Fail closed to the existing human-contact response below.
    }
  }
  if (!answer) {
    return jsonResponse({
      reply: "I'm sorry, I'm having trouble answering right now. Please contact our team at hello@littlecreativemindsfl.com or (386) 287-0662, and we'll be happy to help.",
      escalation: true,
    }, 200, origin);
  }
  return jsonResponse({ reply: answer, escalation: false }, 200, origin);
});
