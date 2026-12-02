/* Little Creative Minds visual-content helper.
 * Improves image loading without changing image URLs or replacing content.
 * Existing links and the gallery lightbox remain in control of interactions.
 */
(function (window, document) {
  "use strict";
  if (window.LCMVisualContent) return;

  function prepareImage(img, index) {
    if (!img || img.tagName !== "IMG") return;
    var explicitlyEager = img.loading === "eager" ||
      img.hasAttribute("data-no-lazy") ||
      img.closest("picture") && img.closest("picture").hasAttribute("data-no-lazy");

    if (!explicitlyEager && index > 1 && !img.hasAttribute("loading")) {
      img.loading = "lazy";
    }
    if (!img.hasAttribute("decoding")) img.decoding = "async";
    if (!explicitlyEager && index > 1 && !img.hasAttribute("fetchpriority")) {
      img.setAttribute("fetchpriority", "low");
    }

    img.addEventListener("load", function () {
      img.setAttribute("data-lcm-image-state", "loaded");
    }, { once: true });
    img.addEventListener("error", function () {
      img.setAttribute("data-lcm-image-state", "error");
    }, { once: true });
    if (img.complete && img.naturalWidth > 0) {
      img.setAttribute("data-lcm-image-state", "loaded");
    }
  }

  function init() {
    var images = document.images;
    for (var i = 0; i < images.length; i += 1) {
      prepareImage(images[i], i);
    }
    document.documentElement.setAttribute("data-lcm-visual-content", "ready");
    document.dispatchEvent(new CustomEvent("lcm:visual-content-ready", {
      detail: { imageCount: images.length }
    }));
  }

  window.LCMVisualContent = { init: init };
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
})(window, document);
