/**
 * Free-only OpenRouter adapter shared by Supabase Edge Functions.
 * The router ID is fixed in code; callers cannot select a paid model.
 */
export async function askOpenRouter(
  system: string,
  user: string,
  options: { maxTokens?: number; temperature?: number; json?: boolean; signal?: AbortSignal } = {},
): Promise<string> {
  const apiKey = (Deno.env.get("OPENROUTER_API_KEY") ?? "").trim();
  if (!apiKey) throw new Error("OpenRouter is not configured");
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 18_000);
  const abortFromCaller = () => controller.abort();
  if (options.signal?.aborted) controller.abort();
  else options.signal?.addEventListener("abort", abortFromCaller, { once: true });
  try {
    const response = await fetch("https://openrouter.ai/api/v1/chat/completions", {
      method: "POST",
      signal: controller.signal,
      headers: {
        "Authorization": "Bearer " + apiKey,
        "Content-Type": "application/json",
        "HTTP-Referer": "https://littlecreativemindsfl.com",
        "X-Title": "Little Creative Minds",
      },
      body: JSON.stringify({
        model: "openrouter/free",
        temperature: options.temperature ?? 0.2,
        max_tokens: options.maxTokens ?? 1200,
        ...(options.json ? { response_format: { type: "json_object" } } : {}),
        messages: [
          { role: "system", content: system },
          { role: "user", content: user },
        ],
      }),
    });
    if (!response.ok) {
      // Never include upstream response bodies, which may contain provider details.
      throw new Error("OpenRouter free route returned HTTP " + response.status);
    }
    const data = await response.json();
    const content = data?.choices?.[0]?.message?.content;
    if (typeof content !== "string" || !content.trim()) {
      throw new Error("OpenRouter free route returned an empty response");
    }
    return content.trim();
  } finally {
    clearTimeout(timeout);
    options.signal?.removeEventListener("abort", abortFromCaller);
  }
}
