/* Little Creative Minds seasonal theme helper.
 * Adds a predictable seasonal state and CSS tokens without changing page content.
 * Safe to load on every public page; no network requests or storage access.
 */
(function (window, document) {
  "use strict";
  if (window.LCMSeasonalTheme) return;

  var themes = {
    winter: { accent: "#8DBDE8", accentSoft: "#EAF4FC", label: "Winter" },
    spring: { accent: "#78BFA3", accentSoft: "#EAF7F0", label: "Spring" },
    summer: { accent: "#F3B64B", accentSoft: "#FFF6DF", label: "Summer" },
    autumn: { accent: "#D88955", accentSoft: "#FBEFE6", label: "Autumn" }
  };

  function seasonFor(date) {
    var month = (date || new Date()).getMonth() + 1;
    if (month === 12 || month <= 2) return "winter";
    if (month <= 5) return "spring";
    if (month <= 8) return "summer";
    return "autumn";
  }

  function apply(name) {
    var key = themes[name] ? name : seasonFor();
    var theme = themes[key];
    var root = document.documentElement;
    root.setAttribute("data-lcm-season", key);
    root.style.setProperty("--lcm-season-accent", theme.accent);
    root.style.setProperty("--lcm-season-accent-soft", theme.accentSoft);
    root.style.setProperty("--lcm-season-label", '"' + theme.label + '"');
    document.dispatchEvent(new CustomEvent("lcm:season-change", {
      detail: { season: key, theme: theme }
    }));
    return key;
  }

  window.LCMSeasonalTheme = {
    themes: themes,
    getSeason: seasonFor,
    apply: apply
  };

  apply();
})(window, document);
