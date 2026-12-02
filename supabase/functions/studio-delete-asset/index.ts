// Supabase Edge Function name: studio-delete-asset (JWT verification is configured in supabase/config.toml).
const ALLOWED_ORIGINS = new Set([
  "https://littlecreativemindsfl.com",
  "https://www.littlecreativemindsfl.com",
]);
const MAX_BODY_BYTES = 1_000;
const TIMEOUT_MS = 12_000;
const headersBase = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
};

function respond(body: Record<string, unknown>, status: number, origin: string | null) {
  const headers = new Headers(headersBase);
  if (origin && ALLOWED_ORIGINS.has(origin)) {
    headers.set("Access-Control-Allow-Origin", origin);
    headers.set("Vary", "Origin");
    headers.set("Access-Control-Allow-Methods", "POST, OPTIONS");
    headers.set("Access-Control-Allow-Headers", "authorization, apikey, content-type, x-client-info");
    headers.set("Access-Control-Max-Age", "600");
  }
  return new Response(JSON.stringify(body), { status, headers });
}

async function fetchTimed(url: string, init: RequestInit = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

async function readLimitedBody(req: Request, maxBytes: number): Promise<string | null> {
  const declaredLength = Number(req.headers.get("content-length") ?? "0");
  if (Number.isFinite(declaredLength) && declaredLength > maxBytes) return null;
  if (!req.body) return "";
  const reader = req.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > maxBytes) {
        await reader.cancel();
        return null;
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  const body = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    body.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return new TextDecoder().decode(body);
}

async function authorizeStudioUser(baseUrl: string, anonKey: string, token: string) {
  const authResponse = await fetchTimed(baseUrl + "/auth/v1/user", {
    headers: { apikey: anonKey, Authorization: "Bearer " + token },
  });
  if (!authResponse.ok) return null;
  const user = await authResponse.json();
  if (!user?.id || !user?.email) return null;
  const query = new URLSearchParams({
    select: "role,is_active,email",
    user_id: "eq." + user.id,
    limit: "1",
  });
  const membershipResponse = await fetchTimed(baseUrl + "/rest/v1/studio_admins?" + query, {
    headers: { apikey: anonKey, Authorization: "Bearer " + token },
  });
  if (!membershipResponse.ok) return null;
  const rows = await membershipResponse.json();
  const membership = Array.isArray(rows) ? rows[0] : null;
  if (!membership || membership.is_active !== true ||
      !["master_admin", "editor"].includes(membership.role) ||
      String(membership.email).toLowerCase() !== String(user.email).toLowerCase()) return null;
  return user;
}

async function hasDraftReference(baseUrl: string, anonKey: string, token: string, table: string, path: string) {
  const query = new URLSearchParams({
    select: "id",
    change_payload: "cs." + JSON.stringify({ selected_photo: path }),
    limit: "1",
  });
  const response = await fetchTimed(baseUrl + "/rest/v1/" + table + "?" + query, {
    headers: { apikey: anonKey, Authorization: "Bearer " + token },
  });
  if (!response.ok) throw new Error("Unable to verify saved photo references");
  const rows = await response.json();
  return Array.isArray(rows) && rows.length > 0;
}

Deno.serve(async (req: Request) => {
  const origin = req.headers.get("origin");
  if (req.method === "OPTIONS") {
    if (!origin || !ALLOWED_ORIGINS.has(origin)) return respond({ error: "Origin not allowed" }, 403, null);
    return respond({ ok: true }, 200, origin);
  }
  if (origin && !ALLOWED_ORIGINS.has(origin)) return respond({ error: "Origin not allowed" }, 403, null);
  if (req.method !== "POST") return respond({ error: "Method not allowed" }, 405, origin);
  if (!req.headers.get("content-type")?.toLowerCase().includes("application/json")) {
    return respond({ error: "Content-Type must be application/json" }, 415, origin);
  }

  const token = (req.headers.get("authorization") ?? "").replace(/^Bearer\s+/i, "").trim();
  if (!token || token.length > 8_000) return respond({ error: "Please sign in to manage Studio files." }, 401, origin);

  let payload: Record<string, unknown>;
  try {
    const raw = await readLimitedBody(req, MAX_BODY_BYTES);
    if (raw === null) return respond({ error: "The file request is too large." }, 413, origin);
    payload = JSON.parse(raw);
  } catch {
    return respond({ error: "The file request could not be read." }, 400, origin);
  }

  const path = typeof payload.path === "string" ? payload.path.trim() : "";
  if (!/^shared\/[a-z0-9._-]+$/i.test(path) || path.includes("..")) {
    return respond({ error: "Only files inside the private Studio library can be removed." }, 400, origin);
  }

  const baseUrl = (Deno.env.get("SUPABASE_URL") ?? "").replace(/\/$/, "");
  const anonKey = Deno.env.get("SUPABASE_ANON_KEY") ?? "";
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";
  if (!baseUrl || !anonKey || !serviceRoleKey) {
    return respond({ error: "Secure file removal is not configured yet. The file was not removed." }, 503, origin);
  }

  try {
    const user = await authorizeStudioUser(baseUrl, anonKey, token);
    if (!user) return respond({ error: "Your account is not authorized for the Private Studio." }, 403, origin);

    const [draftReferenced, revisionReferenced] = await Promise.all([
      hasDraftReference(baseUrl, anonKey, token, "studio_content_versions", path),
      hasDraftReference(baseUrl, anonKey, token, "studio_draft_revisions", path),
    ]);
    if (draftReferenced || revisionReferenced) {
      return respond({ error: "This photo is still used in a saved draft or backup. Update those drafts first; the photo was not removed." }, 409, origin);
    }

    const encodedPath = path.split("/").map(encodeURIComponent).join("/");
    const removal = await fetchTimed(baseUrl + "/storage/v1/object/studio-assets/" + encodedPath, {
      method: "DELETE",
      headers: {
        apikey: serviceRoleKey,
        Authorization: "Bearer " + serviceRoleKey,
      },
    });
    if (!removal.ok) return respond({ error: "The private file could not be removed. Please try again later." }, 502, origin);
    return respond({ removed: true, published: false }, 200, origin);
  } catch {
    return respond({ error: "The Studio could not verify this file safely, so it was not removed." }, 503, origin);
  }
});
