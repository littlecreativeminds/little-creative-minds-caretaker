const ALLOWED_ORIGINS = new Set([
  "https://littlecreativemindsfl.com",
  "https://www.littlecreativemindsfl.com",
]);
const ALLOWED_PAGES = new Set([
  "/", "/about.html", "/classes.html", "/gallery.html", "/faq.html",
  "/what-to-expect.html", "/make-at-home.html", "/draw.html",
]);
const MAX_BODY_BYTES = 4_000;
const MAX_CHANGES = 100;
const MAX_IMAGE_BYTES = 10 * 1024 * 1024;
const IMAGE_TYPES = new Set(["image/jpeg", "image/png", "image/webp", "image/gif"]);
function hasValidImageSignature(blob: Blob, contentType: string): Promise<boolean> {
  return blob.slice(0, 12).arrayBuffer().then(buffer => {
    const bytes = new Uint8Array(buffer);
    const starts = (...signature: number[]) =>
      signature.every((byte, index) => bytes[index] === byte);
    if (contentType === "image/jpeg") return starts(0xff, 0xd8, 0xff);
    if (contentType === "image/png") return starts(0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a);
    if (contentType === "image/gif") {
      return starts(0x47, 0x49, 0x46, 0x38) &&
        (bytes[4] === 0x37 || bytes[4] === 0x39) && bytes[5] === 0x61;
    }
    if (contentType === "image/webp") {
      return starts(0x52, 0x49, 0x46, 0x46) &&
        bytes[8] === 0x57 && bytes[9] === 0x45 &&
        bytes[10] === 0x42 && bytes[11] === 0x50;
    }
    return false;
  });
}

const HEADERS = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
};

function respond(body: Record<string, unknown>, status: number, origin: string | null) {
  const headers = new Headers(HEADERS);
  if (origin && ALLOWED_ORIGINS.has(origin)) {
    headers.set("Access-Control-Allow-Origin", origin);
    headers.set("Vary", "Origin");
    headers.set("Access-Control-Allow-Methods", "POST, OPTIONS");
    headers.set("Access-Control-Allow-Headers", "authorization, apikey, content-type, x-client-info");
    headers.set("Access-Control-Max-Age", "600");
  }
  return new Response(JSON.stringify(body), { status, headers });
}

async function readLimitedBody(req: Request): Promise<string | null> {
  const declared = Number(req.headers.get("content-length") ?? "0");
  if (Number.isFinite(declared) && declared > MAX_BODY_BYTES) return null;
  if (!req.body) return "";
  const reader = req.body.getReader();
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > MAX_BODY_BYTES) {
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

async function fetchTimed(url: string, init: RequestInit = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 15_000);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

async function authorize(baseUrl: string, anonKey: string, token: string) {
  const response = await fetchTimed(baseUrl + "/auth/v1/user", {
    headers: { apikey: anonKey, Authorization: "Bearer " + token },
  });
  if (!response.ok) return null;
  const user = await response.json();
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
  const member = Array.isArray(rows) ? rows[0] : null;
  if (!member || member.is_active !== true ||
      !["master_admin", "editor"].includes(member.role) ||
      String(member.email).toLowerCase() !== String(user.email).toLowerCase()) return null;
  return user;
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
  if (!token || token.length > 8_000) return respond({ error: "Please sign in to publish a Studio draft." }, 401, origin);

  let request: Record<string, unknown>;
  try {
    const raw = await readLimitedBody(req);
    if (raw === null) return respond({ error: "The publish request is too large." }, 413, origin);
    request = JSON.parse(raw);
  } catch {
    return respond({ error: "The publish request could not be read." }, 400, origin);
  }

  const versionId = typeof request.version_id === "string" ? request.version_id : "";
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(versionId)) {
    return respond({ error: "Choose a valid saved visual draft." }, 400, origin);
  }

  const baseUrl = (Deno.env.get("SUPABASE_URL") ?? "").replace(/\/$/, "");
  const anonKey = Deno.env.get("SUPABASE_ANON_KEY") ?? "";
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";
  if (!baseUrl || !anonKey || !serviceKey) {
    return respond({ error: "Secure publishing is not configured. Your draft remains private." }, 503, origin);
  }

  const tokenHeader = { apikey: anonKey, Authorization: "Bearer " + token };
  const serviceHeaders = { apikey: serviceKey, Authorization: "Bearer " + serviceKey };
  let originalPayload: Record<string, unknown> | null = null;
  let authenticatedUser: { id: string; email: string } | null = null;
  const uploadedPaths: string[] = [];

  try {
    const user = await authorize(baseUrl, anonKey, token);
    if (!user) return respond({ error: "Your account is not authorized for the Private Studio." }, 403, origin);
    authenticatedUser = user;

    const versionQuery = new URLSearchParams({
      select: "id,title,status,change_payload",
      id: "eq." + versionId,
      created_by: "eq." + user.id,
      status: "eq.draft",
      limit: "1",
    });
    const versionResponse = await fetchTimed(baseUrl + "/rest/v1/studio_content_versions?" + versionQuery, {
      headers: tokenHeader,
    });
    if (!versionResponse.ok) return respond({ error: "The saved draft could not be checked. Nothing was published." }, 409, origin);
    const versions = await versionResponse.json();
    const version = Array.isArray(versions) ? versions[0] : null;
    if (!version || version.change_payload?.kind !== "visual_editor_draft") {
      return respond({ error: "That saved visual draft is unavailable or already published." }, 404, origin);
    }

    const payload = version.change_payload as Record<string, unknown>;
    const pagePath = typeof payload.page_path === "string" ? payload.page_path : "";
    const changes = Array.isArray(payload.changes) ? payload.changes as Record<string, unknown>[] : [];
    if (!ALLOWED_PAGES.has(pagePath) || changes.length < 1 || changes.length > MAX_CHANGES) {
      return respond({ error: "This draft is outside the approved publishing limits." }, 400, origin);
    }

    originalPayload = structuredClone(payload);
    const pathMap = new Map<string, string>();
    for (const change of changes) {
      if (change.kind !== "image") continue;
      const imageValue = change.value as Record<string, unknown> | null;
      const sourcePath = typeof imageValue?.path === "string" ? imageValue.path : "";
      if (!/^shared\/[A-Za-z0-9._/-]{1,240}$/.test(sourcePath) || sourcePath.includes("..")) {
        throw new Error("A selected photo is not in the private Studio photo library.");
      }
      if (pathMap.has(sourcePath)) {
        change.value = { path: pathMap.get(sourcePath) };
        continue;
      }

      const encoded = sourcePath.split("/").map(encodeURIComponent).join("/");
      const download = await fetchTimed(baseUrl + "/storage/v1/object/studio-assets/" + encoded, {
        headers: serviceHeaders,
      });
      if (!download.ok) throw new Error("A selected private photo could not be read.");
      const blob = await download.blob();
      const contentType = (download.headers.get("content-type") ?? blob.type).split(";")[0].trim().toLowerCase();
      if (!IMAGE_TYPES.has(contentType) || blob.size < 12 || blob.size > MAX_IMAGE_BYTES ||
          !(await hasValidImageSignature(blob, contentType))) {
        throw new Error("A selected photo is not a supported image or exceeds the upload limit.");
      }

      const filename = sourcePath.split("/").pop()?.replace(/[^A-Za-z0-9._-]/g, "-") || "photo";
      const publicPath = "published/" + versionId + "/" + crypto.randomUUID() + "-" + filename.slice(-90);
      const upload = await fetchTimed(baseUrl + "/storage/v1/object/studio-published-assets/" +
        publicPath.split("/").map(encodeURIComponent).join("/"), {
        method: "POST",
        headers: { ...serviceHeaders, "Content-Type": contentType, "Cache-Control": "31536000", "x-upsert": "false" },
        body: blob,
      });
      if (!upload.ok) throw new Error("A selected photo could not be copied into the public website image library.");
      uploadedPaths.push(publicPath);
      pathMap.set(sourcePath, publicPath);
      change.value = { path: publicPath };
    }

    const updatedPayload = { ...payload, changes };
    const updateQuery = new URLSearchParams({ id: "eq." + versionId, created_by: "eq." + user.id, status: "eq.draft" });
    const update = await fetchTimed(baseUrl + "/rest/v1/studio_content_versions?" + updateQuery, {
      method: "PATCH",
      headers: { ...serviceHeaders, "Content-Type": "application/json", Prefer: "return=minimal" },
      body: JSON.stringify({ change_payload: updatedPayload }),
    });
    if (!update.ok) throw new Error("The draft could not be prepared for the publishing safety checks.");

    const publish = await fetchTimed(baseUrl + "/rest/v1/rpc/publish_studio_visual_draft", {
      method: "POST",
      headers: { ...tokenHeader, "Content-Type": "application/json" },
      body: JSON.stringify({ p_version_id: versionId }),
    });
    if (!publish.ok) {
      const restoreQuery = new URLSearchParams({ id: "eq." + versionId, created_by: "eq." + user.id, status: "eq.draft" });
      await fetchTimed(baseUrl + "/rest/v1/studio_content_versions?" + restoreQuery, {
        method: "PATCH",
        headers: { ...serviceHeaders, "Content-Type": "application/json", Prefer: "return=minimal" },
        body: JSON.stringify({ change_payload: originalPayload }),
      });
      for (const path of uploadedPaths) {
        await fetchTimed(baseUrl + "/storage/v1/object/studio-published-assets/" +
          path.split("/").map(encodeURIComponent).join("/"), { method: "DELETE", headers: serviceHeaders });
      }
      return respond({ error: "The server rejected this draft. It remains private and the live page was not changed." }, 409, origin);
    }

    const auditId = await publish.json();
    return respond({ ok: true, audit_id: auditId, page_path: pagePath }, 200, origin);
  } catch (error) {
    if (originalPayload && authenticatedUser) {
      const restoreQuery = new URLSearchParams({ id: "eq." + versionId, created_by: "eq." + authenticatedUser.id, status: "eq.draft" });
      await fetchTimed(baseUrl + "/rest/v1/studio_content_versions?" + restoreQuery, {
        method: "PATCH",
        headers: { ...serviceHeaders, "Content-Type": "application/json", Prefer: "return=minimal" },
        body: JSON.stringify({ change_payload: originalPayload }),
      }).catch(() => null);
    }
    for (const path of uploadedPaths) {
      await fetchTimed(baseUrl + "/storage/v1/object/studio-published-assets/" +
        path.split("/").map(encodeURIComponent).join("/"), { method: "DELETE", headers: serviceHeaders }).catch(() => null);
    }
    return respond({ error: error instanceof Error ? error.message : "Publishing failed safely. Your live page was not changed." }, 500, origin);
  }
});
