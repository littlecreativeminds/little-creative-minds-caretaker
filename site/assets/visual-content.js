(() => {
  "use strict";

  // Public publishable key only. The function returns published visual changes,
  // never Studio drafts, account details, or customer information.
  const SUPABASE_URL = "https://jnvojxtmjmiacifwznfo.supabase.co";
  const SUPABASE_PUBLIC_KEY = "sb_publishable_JhxSqI6O3AXga25-H0geog_fJ-4CqRA";
  const PAGE_ALLOWLIST = new Set([
    "/", "/about.html", "/classes.html", "/gallery.html", "/faq.html",
    "/what-to-expect.html", "/make-at-home.html", "/draw.html",
  ]);
  const SELECTABLE = "h1,h2,h3,h4,p,img,section,article,div:not(.xl):not(.xl *):not([data-lcm-decoration]):not([data-lcm-decoration] *),li,blockquote,main";
  const BLOCKED = /register|checkout|payment|cart|form|signature|schedule|class-data|customer|account|contact-form|policy|terms|privacy/i;

  function isProtected(el) {
    if (!el || el.closest("form,button,a,input,select,textarea,nav,footer,header,[data-protected],[data-lcm-decoration],.registration,.checkout,.payment")) return true;
    if (BLOCKED.test([el.id, el.className, el.getAttribute("aria-label") || ""].join(" "))) return true;
    if (["SECTION", "ARTICLE", "DIV"].includes(el.tagName) &&
        el.querySelector("form,input,select,textarea,button,[data-protected],.registration,.checkout,.payment,[id*='checkout' i],[id*='register' i]")) return true;
    return false;
  }

  function assignEditorKeys() {
    document.querySelectorAll(SELECTABLE).forEach((el, index) => {
      el.setAttribute("data-lcm-editor-key", String(index));
    });
  }

  function findTarget(selector) {
    if (typeof selector !== "string" || !/^\[data-lcm-editor-key="[0-9]{1,5}"\]$/.test(selector)) return null;
    const el = document.querySelector(selector);
    return el && !isProtected(el) ? el : null;
  }

  function publicImageUrl(path) {
    if (typeof path !== "string" || !/^published\/[A-Za-z0-9._/-]{1,240}$/.test(path) || path.includes("..")) return null;
    const encoded = path.split("/").map(encodeURIComponent).join("/");
    return SUPABASE_URL + "/storage/v1/object/public/studio-published-assets/" + encoded;
  }

  function applyChange(change) {
    if (!change || typeof change !== "object") return;
    const el = findTarget(change.selector);
    if (!el) return;

    if (change.kind === "text" && ["H1", "H2", "H3", "H4", "P", "BLOCKQUOTE"].includes(el.tagName) &&
        typeof change.value === "string" && change.value.length <= 1500) {
      el.textContent = change.value;
      return;
    }
    if (change.kind === "alt" && el.tagName === "IMG" && typeof change.value === "string" && change.value.length <= 250) {
      el.setAttribute("alt", change.value);
      return;
    }
    if (change.kind === "image" && el.tagName === "IMG") {
      const url = publicImageUrl(change.value && change.value.path);
      if (url) el.src = url;
      return;
    }
    if (change.kind === "style" && change.value && typeof change.value === "object" && !Array.isArray(change.value)) {
      const allowed = ["color", "backgroundColor", "fontSize", "textAlign"];
      for (const key of Object.keys(change.value)) {
        if (!allowed.includes(key)) continue;
        const value = change.value[key];
        if ((key === "color" || key === "backgroundColor") && (value === "" || /^#[0-9A-Fa-f]{6}$/.test(value))) el.style[key] = value;
        if (key === "fontSize" && ["", "0.9rem", "1rem", "1.15rem", "1.35rem", "1.7rem"].includes(value)) el.style[key] = value;
        if (key === "textAlign" && ["", "left", "center", "right"].includes(value)) el.style[key] = value;
      }
      return;
    }
    if (change.kind === "order" && change.value && Array.isArray(change.value.children) &&
        change.value.children.length <= 30) {
      const parent = findTarget(change.value.parent);
      if (!parent || !["DIV", "MAIN", "SECTION", "ARTICLE"].includes(parent.tagName)) return;

      // Reorder only the existing section/article slots. Preserve all other
      // siblings (including bands, forms, and business-flow containers) in place.
      const slots = [...parent.children].filter(child =>
        ["SECTION", "ARTICLE"].includes(child.tagName) && !isProtected(child)
      );
      const requested = change.value.children.map(findTarget);
      if (requested.length !== slots.length ||
          requested.some(child => !child || child.parentElement !== parent || !slots.includes(child)) ||
          new Set(requested).size !== slots.length) return;

      const markers = slots.map((slot, index) => {
        const marker = document.createComment("lcm-order-slot-" + index);
        slot.replaceWith(marker);
        return marker;
      });
      requested.forEach((child, index) => markers[index].replaceWith(child));
    }
  }

  async function loadPublishedVisuals() {
    const pagePath = window.location.pathname === "/index.html" ? "/" : window.location.pathname;
    if (!PAGE_ALLOWLIST.has(pagePath)) return;
    assignEditorKeys();
    try {
      const response = await fetch(SUPABASE_URL + "/rest/v1/rpc/get_public_site_visual_content", {
        method: "POST",
        headers: {
          apikey: SUPABASE_PUBLIC_KEY,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ p_page_path: pagePath }),
        credentials: "omit",
        cache: "no-store",
      });
      if (!response.ok) return;
      const changes = await response.json();
      if (!Array.isArray(changes) || changes.length > 100) return;
      changes.forEach(applyChange);
    } catch {
      // Fail closed: the everyday website remains intact if the public setting is unavailable.
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", loadPublishedVisuals, { once: true });
  } else {
    loadPublishedVisuals();
  }
})();
