/* Little Creative Minds: Drawing Pad
   Runs entirely in the browser. No network requests, no cookies, no localStorage:
   a drawing exists only in this tab until the person saves a PNG to their own device.
   Strokes are kept as a list (not bitmaps), which makes undo/redo exact and cheap. */
(function () {
  'use strict';

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var canvas = $('#dp-canvas');
  if (!canvas || !canvas.getContext) return;
  var ctx = canvas.getContext('2d', { alpha: false });

  /* ---------- constants ---------- */
  var TAU = Math.PI * 2;
  var PAPER = '#FDFDFD';                      // brand white
  var DIM = { wide: { w: 2000, h: 1500 }, tall: { w: 1500, h: 2000 } };
  var SIZES = [10, 26, 56];                   // small / medium / big, in canvas pixels
  var ERASER_SCALE = 1.7;
  var RAINBOW = ['#F595AC', '#FF9870', '#FEC758', '#80C6BA', '#B391C7'].map(function (h) {
    return [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
  });
  var INK = '#3A2B48';
  var reduced = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  var IDEAS = [
    'a sea turtle swimming past a coral reef', 'a pelican wearing a tiny sun hat',
    'a sandcastle with a waving flag', 'a rocket blasting off into the night sky',
    'a dolphin leaping through a rainbow', 'a sleepy manatee eating lunch',
    'a race car zooming around the track', 'a palm tree at sunset',
    'an alligator in sunglasses', 'your favorite seashell collection',
    'a robot who loves to paint', 'a treehouse in a giant orange tree',
    'an octopus wearing eight different hats', 'a lighthouse by the ocean',
    'an ice cream cone with extra sprinkles', 'a crab having a beach party',
    'a flamingo balancing on one leg', 'a butterfly with patterned wings'
  ];

  /* ---------- elements ---------- */
  var studio = $('#dp-studio'), paper = $('#dp-paper'), hint = $('#dp-hint'), cursor = $('#dp-cursor');
  var undoB = $('#dp-undo'), redoB = $('#dp-redo'), clearB = $('#dp-clear'), saveB = $('#dp-save'), shareB = $('#dp-share');
  var live = $('#dp-live'), toastEl = $('#dp-toast');
  var ideaText = $('#dp-idea-text'), ideaB = $('#dp-idea-btn');

  /* ---------- state ---------- */
  var ops = [];            // committed operations: {t:'stroke',...} | {t:'clear', o:'wide'|'tall'}
  var redoStack = [];
  var baseOrient = (window.matchMedia && matchMedia('(max-width:700px) and (orientation:portrait)').matches) ? 'tall' : 'wide';
  var brush = 'brush', lastBrush = 'brush', color = '#F595AC', sizeIdx = 1;
  var cur = null, pid = null, pw = 1, savedCount = 0;
  var snap = { n: -1, o: '', c: null };   // cached bitmap after n ops, to keep undo fast on long drawings

  /* ---------- seeded random: strokes replay identically ---------- */
  function rng(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  /* ---------- orientation helpers ---------- */
  function orientNow() {
    for (var i = ops.length - 1; i >= 0; i--) if (ops[i].t === 'clear') return ops[i].o;
    return baseOrient;
  }
  function inkStart() {
    for (var i = ops.length - 1; i >= 0; i--) if (ops[i].t === 'clear') return i + 1;
    return 0;
  }
  function hasInk() { return ops.length > inkStart() || !!cur; }

  function applyOrient(o) {
    var d = DIM[o];
    if (canvas.width !== d.w || canvas.height !== d.h) { canvas.width = d.w; canvas.height = d.h; }
    paper.classList.toggle('is-tall', o === 'tall');
    var r = $('input[name="paper"][value="' + o + '"]');
    if (r) r.checked = true;
  }

  /* ---------- brush engine ---------- */
  function rainbowAt(t, period) {
    var u = (t / period) % RAINBOW.length, i = Math.floor(u), f = u - i;
    var a = RAINBOW[i], b = RAINBOW[(i + 1) % RAINBOW.length];
    return 'rgb(' + Math.round(a[0] + (b[0] - a[0]) * f) + ',' + Math.round(a[1] + (b[1] - a[1]) * f) + ',' + Math.round(a[2] + (b[2] - a[2]) * f) + ')';
  }

  function sample(x0, y0, cx, cy, x1, y1, step, fn) {
    var L = Math.hypot(cx - x0, cy - y0) + Math.hypot(x1 - cx, y1 - cy);
    var n = Math.max(1, Math.ceil(L / step));
    for (var i = 1; i <= n; i++) {
      var t = i / n, u = 1 - t;
      fn(u * u * x0 + 2 * u * t * cx + t * t * x1, u * u * y0 + 2 * u * t * cy + t * t * y1);
    }
  }

  function speckle(c, s, x, y, R, count, rr) {
    var rnd = s.r.rnd;
    c.beginPath();
    for (var i = 0; i < count; i++) {
      var a = rnd() * TAU, d = Math.sqrt(rnd()) * R, q = rr * (0.5 + rnd());
      var px = x + Math.cos(a) * d, py = y + Math.sin(a) * d;
      c.moveTo(px + q, py);
      c.arc(px, py, q, 0, TAU);
    }
    c.fill();
  }

  function stamp(c, s, x, y, w) {
    var rnd = s.r.rnd, R = s.size * w * 0.95 * (0.8 + rnd() * 0.5), rot = rnd() * TAU, heart = rnd() < 0.25, i;
    c.fillStyle = c.strokeStyle = s.color;
    c.lineJoin = 'round';
    c.beginPath();
    if (heart) {
      var k = R / 9;
      c.save(); c.translate(x, y); c.rotate((rot % 0.7) - 0.35); c.scale(k, k);
      c.moveTo(0, 7); c.bezierCurveTo(-11, -1, -8, -10, 0, -4); c.bezierCurveTo(8, -10, 11, -1, 0, 7);
      c.lineWidth = 2.4; c.fill(); c.stroke(); c.restore();
    } else {
      for (i = 0; i < 10; i++) {
        var ang = rot + i * Math.PI / 5, rad = i % 2 ? R * 0.46 : R;
        c[i ? 'lineTo' : 'moveTo'](x + Math.cos(ang) * rad, y + Math.sin(ang) * rad);
      }
      c.closePath(); c.lineWidth = R * 0.28; c.fill(); c.stroke();
    }
  }

  function begin(s) { s.r = { n: 0, len: 0, acc: 0, rnd: rng(s.seed) }; }

  function curve(c, s, x0, y0, cx, cy, x1, y1, w) {
    var r = s.r, size = s.size * w;
    if (s.tool === 'brush' || s.tool === 'eraser') {
      c.strokeStyle = s.tool === 'eraser' ? PAPER : s.color;
      c.lineWidth = size; c.lineCap = c.lineJoin = 'round';
      c.beginPath(); c.moveTo(x0, y0); c.quadraticCurveTo(cx, cy, x1, y1); c.stroke();
    } else if (s.tool === 'rainbow') {
      var period = Math.max(60, s.size * 3.5), d = Math.hypot(x1 - x0, y1 - y0), c0 = rainbowAt(r.len, period);
      if (d < 0.01) c.strokeStyle = c0;
      else { var g = c.createLinearGradient(x0, y0, x1, y1); g.addColorStop(0, c0); g.addColorStop(1, rainbowAt(r.len + d, period)); c.strokeStyle = g; }
      c.lineWidth = size; c.lineCap = c.lineJoin = 'round';
      c.beginPath(); c.moveTo(x0, y0); c.quadraticCurveTo(cx, cy, x1, y1); c.stroke();
      r.len += d;
    } else if (s.tool === 'crayon') {
      var R = size / 2, rr = Math.max(1.1, s.size * 0.065), st = Math.max(2, s.size * 0.1);
      var cnt = Math.min(40, Math.ceil(st * 2 * R * 1.5 / (Math.PI * rr * rr * 1.1)));
      c.fillStyle = s.color; c.globalAlpha = 0.88;
      c.beginPath();
      var rnd = r.rnd;
      sample(x0, y0, cx, cy, x1, y1, st, function (x, y) {
        for (var i = 0; i < cnt; i++) {
          var a = rnd() * TAU, dd = Math.sqrt(rnd()) * R, q = rr * (0.5 + rnd());
          var px = x + Math.cos(a) * dd, py = y + Math.sin(a) * dd;
          c.moveTo(px + q, py); c.arc(px, py, q, 0, TAU);
        }
      });
      c.fill(); c.globalAlpha = 1;
    } else if (s.tool === 'stars') {
      var spacing = s.size * 1.7 * w;
      sample(x0, y0, cx, cy, x1, y1, Math.max(3, spacing / 3), function (x, y) {
        r.acc += Math.hypot(x - r.sx, y - r.sy); r.sx = x; r.sy = y;
        if (r.acc >= spacing) { r.acc = 0; stamp(c, s, x, y, w); }
      });
    }
  }

  function dot(c, s, x, y, w) {
    var size = s.size * w;
    if (s.tool === 'stars') return;           // stamped when the stroke began
    if (s.tool === 'crayon') {
      var R = size / 2, rr = Math.max(1.1, s.size * 0.065);
      c.fillStyle = s.color; c.globalAlpha = 0.88;
      speckle(c, s, x, y, R, Math.min(140, Math.ceil(R * R * 1.5 / (rr * rr * 1.1))), rr);
      c.globalAlpha = 1; return;
    }
    c.fillStyle = s.tool === 'eraser' ? PAPER : (s.tool === 'rainbow' ? rainbowAt(0, 1) : s.color);
    c.beginPath(); c.arc(x, y, size / 2, 0, TAU); c.fill();
  }

  function feed(c, s, x, y, w) {
    var r = s.r;
    if (r.n === 0) {
      r.mx = r.lx = r.sx = x; r.my = r.ly = r.sy = y; r.lw = w; r.n = 1;
      if (s.tool === 'stars') stamp(c, s, x, y, w);
      return;
    }
    var mx = (r.lx + x) / 2, my = (r.ly + y) / 2;
    curve(c, s, r.mx, r.my, r.lx, r.ly, mx, my, (r.lw + w) / 2);
    r.mx = mx; r.my = my; r.lx = x; r.ly = y; r.lw = w; r.n++;
  }

  function finish(c, s) {
    var r = s.r;
    if (!r || r.n === 0) return;
    if (r.n === 1) dot(c, s, r.lx, r.ly, r.lw);
    else curve(c, s, r.mx, r.my, r.lx, r.ly, r.lx, r.ly, r.lw);
  }

  function replay(op) {
    if (op.t !== 'stroke') return;
    begin(op);
    var p = op.pts;
    for (var i = 0; i < p.length; i += 3) feed(ctx, op, p[i], p[i + 1], p[i + 2]);
    finish(ctx, op);
    op.r = null;
  }

  /* ---------- rendering the whole history ---------- */
  function takeSnap() {
    if (!snap.c) snap.c = document.createElement('canvas');
    if (snap.c.width !== canvas.width || snap.c.height !== canvas.height) { snap.c.width = canvas.width; snap.c.height = canvas.height; }
    var sc = snap.c.getContext('2d');
    sc.clearRect(0, 0, snap.c.width, snap.c.height);
    sc.drawImage(canvas, 0, 0);
    snap.n = ops.length; snap.o = orientNow();
  }

  function renderAll() {
    var o = orientNow();
    applyOrient(o);
    ctx.fillStyle = PAPER;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    var i = inkStart();
    if (snap.n > i && snap.n <= ops.length && snap.o === o && snap.c) { ctx.drawImage(snap.c, 0, 0); i = snap.n; }
    for (; i < ops.length; i++) replay(ops[i]);
  }

  /* ---------- pointer input ---------- */
  function pos(e) {
    var r = canvas.getBoundingClientRect();
    return [(e.clientX - r.left) * canvas.width / r.width, (e.clientY - r.top) * canvas.height / r.height];
  }
  function weight(e) {
    var target = (e.pointerType === 'pen' && e.pressure > 0) ? 0.45 + 0.85 * e.pressure : 1;
    pw += (target - pw) * 0.5;
    return pw;
  }
  function addPoint(x, y, w) {
    x = Math.round(x * 10) / 10; y = Math.round(y * 10) / 10; w = Math.round(w * 100) / 100;
    var p = cur.pts, n = p.length;
    if (n) { var dx = x - p[n - 3], dy = y - p[n - 2]; if (dx * dx + dy * dy < 1) return; }
    p.push(x, y, w);
    feed(ctx, cur, x, y, w);
  }
  function addFrom(e) {
    var list = (e.type === 'pointermove' && e.getCoalescedEvents && e.getCoalescedEvents()) || [];
    if (!list.length) list = [e];
    for (var i = 0; i < list.length; i++) { var p = pos(list[i]); addPoint(p[0], p[1], weight(list[i])); }
  }
  function curSize() { return SIZES[sizeIdx] * (brush === 'eraser' ? ERASER_SCALE : 1); }

  function startStroke(e) {
    cur = { t: 'stroke', tool: brush, color: color, size: curSize(), seed: (Math.random() * 4294967296) >>> 0, pts: [] };
    begin(cur);
    redoStack.length = 0;
    pw = (e.pointerType === 'pen' && e.pressure > 0) ? 0.45 + 0.85 * e.pressure : 1;
    addFrom(e);
    sync();
  }
  function endStroke() {
    if (!cur) return;
    finish(ctx, cur);
    cur.r = null;
    ops.push(cur);
    cur = null; pid = null;
    if (ops.length % 10 === 0) takeSnap();
    sync();
  }

  function showCursor(e) {
    if (e.pointerType === 'touch') { hideCursor(); return; }
    var r = paper.getBoundingClientRect(), d = Math.max(8, curSize() * (r.width / canvas.width));
    cursor.style.width = cursor.style.height = d + 'px';
    cursor.style.transform = 'translate(' + (e.clientX - r.left - d / 2) + 'px,' + (e.clientY - r.top - d / 2) + 'px)';
    cursor.hidden = false;
    paper.classList.add('has-cursor');
  }
  function hideCursor() { cursor.hidden = true; paper.classList.remove('has-cursor'); }

  canvas.addEventListener('pointerdown', function (e) {
    if (pid !== null) return;
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    e.preventDefault();
    pid = e.pointerId;
    try { canvas.setPointerCapture(pid); } catch (err) { /* older browsers */ }
    if (e.pointerType === 'touch') hideCursor();
    startStroke(e);
  });
  canvas.addEventListener('pointermove', function (e) {
    if (pid === null) { showCursor(e); return; }
    if (e.pointerId !== pid) return;
    e.preventDefault();
    showCursor(e);
    addFrom(e);
  });
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(function (ev) {
    canvas.addEventListener(ev, function (e) { if (e.pointerId === pid) endStroke(); });
  });
  canvas.addEventListener('pointerleave', function () { if (pid === null) hideCursor(); });
  canvas.addEventListener('contextmenu', function (e) { if (pid !== null) e.preventDefault(); });

  /* ---------- actions ---------- */
  function off(b) { return b.getAttribute('aria-disabled') === 'true'; }
  function setOff(b, v) { b.setAttribute('aria-disabled', v ? 'true' : 'false'); }
  function announce(t) { live.textContent = ''; setTimeout(function () { live.textContent = t; }, 30); }

  function sync() {
    var ink = hasInk();
    setOff(undoB, !ops.length || !!cur);
    setOff(redoB, !redoStack.length || !!cur);
    setOff(clearB, !ink || !!cur);
    setOff(saveB, !ink || !!cur);
    if (shareB) setOff(shareB, !ink || !!cur);
    hint.hidden = ink;
  }

  function undo() {
    if (cur || !ops.length) return;
    var op = ops.pop(); redoStack.push(op);
    if (snap.n > ops.length) snap.n = -1;
    renderAll(); sync();
    announce(op.t === 'clear' ? 'Brought your picture back.' : 'Undid the last stroke.');
  }
  function redo() {
    if (cur || !redoStack.length) return;
    var op = redoStack.pop(); ops.push(op);
    if (op.t === 'clear') { snap.n = -1; renderAll(); } else replay(op);
    sync();
    announce('Redid the stroke.');
  }
  function clearPage() {
    if (cur || !hasInk()) return;
    ops.push({ t: 'clear', o: orientNow() }); redoStack.length = 0; snap.n = -1;
    renderAll(); sync();
    toast('Fresh page! Changed your mind?', 'Undo', undo);
    announce('Page cleared. Undo will bring it back.');
  }
  function setPaper(o) {
    if (cur || o === orientNow()) return;
    var had = hasInk();
    if (!ops.length) baseOrient = o;
    else { ops.push({ t: 'clear', o: o }); snap.n = -1; }
    redoStack.length = 0;
    renderAll(); sync();
    if (had) toast('New paper! Your old picture is waiting in Undo.', 'Undo', undo);
  }

  function stamp2(n) { return (n < 10 ? '0' : '') + n; }
  function fileName() {
    var d = new Date();
    return 'my-drawing-' + d.getFullYear() + '-' + stamp2(d.getMonth() + 1) + '-' + stamp2(d.getDate()) + '-' + stamp2(d.getHours()) + stamp2(d.getMinutes()) + '.png';
  }
  function toBlob() {
    return new Promise(function (res) { canvas.toBlob(res, 'image/png'); });
  }

  function save() {
    if (off(saveB) || cur) return;
    toBlob().then(function (blob) {
      if (!blob) { toast('Hmm, that did not save. Please try again.'); return; }
      var url = URL.createObjectURL(blob), a = document.createElement('a');
      a.href = url; a.download = fileName(); a.rel = 'noopener';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 10000);
      savedCount = ops.length;
      toast('Saved to your device! Look in your Downloads or Files.');
      announce('Picture saved to your device.');
      confetti(saveB);
    });
  }

  var canShare = false;
  try {
    canShare = !!(navigator.share && navigator.canShare && navigator.canShare({ files: [new File([''], 'a.png', { type: 'image/png' })] }));
  } catch (e) { canShare = false; }
  if (shareB) shareB.hidden = !canShare;

  function share() {
    if (!shareB || off(shareB) || cur) return;
    toBlob().then(function (blob) {
      if (!blob) { toast('Hmm, that did not work. Please try again.'); return; }
      var file = new File([blob], fileName(), { type: 'image/png' });
      return navigator.share({ files: [file], title: 'My drawing' }).then(function () { savedCount = ops.length; });
    }).catch(function (err) {
      if (err && err.name !== 'AbortError') toast('Sharing did not work here. Try Save picture instead.');
    });
  }

  /* ---------- delight: toast, confetti, ideas ---------- */
  var toastTimer;
  function toast(msg, actionLabel, fn) {
    toastEl.textContent = '';
    var s = document.createElement('span'); s.textContent = msg; toastEl.appendChild(s);
    if (actionLabel) {
      var b = document.createElement('button'); b.type = 'button'; b.className = 'dp-toast-a'; b.textContent = actionLabel;
      b.addEventListener('click', function () { hideToast(); fn(); });
      toastEl.appendChild(b);
    }
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(hideToast, actionLabel ? 7000 : 4500);
  }
  function hideToast() { toastEl.classList.remove('show'); }

  function confetti(from) {
    if (reduced || !from.animate) return;
    var r = from.getBoundingClientRect(), cols = ['#F595AC', '#FF9870', '#FEC758', '#80C6BA', '#B391C7'];
    for (var i = 0; i < 26; i++) {
      var p = document.createElement('i');
      p.className = 'dp-conf';
      p.style.left = (r.left + r.width / 2) + 'px'; p.style.top = (r.top + r.height / 2) + 'px';
      p.style.background = cols[i % cols.length];
      if (i % 3 === 0) p.style.borderRadius = '50%';
      document.body.appendChild(p);
      var dx = (Math.random() - 0.5) * 340, up = -(60 + Math.random() * 130), fall = 90 + Math.random() * 120, rot = (Math.random() - 0.5) * 720;
      var a = p.animate([
        { transform: 'translate(0,0) rotate(0deg)', opacity: 1 },
        { transform: 'translate(' + dx * 0.6 + 'px,' + up + 'px) rotate(' + rot * 0.5 + 'deg)', opacity: 1, offset: 0.4 },
        { transform: 'translate(' + dx + 'px,' + fall + 'px) rotate(' + rot + 'deg)', opacity: 0 }
      ], { duration: 900 + Math.random() * 400, easing: 'cubic-bezier(.2,.7,.4,1)' });
      a.onfinish = (function (el) { return function () { el.remove(); }; })(p);
    }
  }

  var ideaIdx = Math.floor(Math.random() * IDEAS.length);
  function showIdea(next) {
    if (next) { var n; do { n = Math.floor(Math.random() * IDEAS.length); } while (n === ideaIdx && IDEAS.length > 1); ideaIdx = n; }
    ideaText.textContent = IDEAS[ideaIdx];
  }
  ideaB.addEventListener('click', function () { showIdea(true); });

  /* ---------- wiring ---------- */
  undoB.addEventListener('click', undo);
  redoB.addEventListener('click', redo);
  clearB.addEventListener('click', clearPage);
  saveB.addEventListener('click', save);
  if (shareB) shareB.addEventListener('click', share);

  $$('input[name="brush"]').forEach(function (r) {
    r.addEventListener('change', function () {
      brush = r.value; if (brush !== 'eraser') lastBrush = brush;
      studio.setAttribute('data-brush', brush);
    });
  });
  $$('input[name="size"]').forEach(function (r) {
    r.addEventListener('change', function () { sizeIdx = +r.value; });
  });
  $$('input[name="color"]').forEach(function (r) {
    r.addEventListener('change', function () {
      color = r.value;
      studio.style.setProperty('--dp-c', color);
      studio.style.setProperty('--dp-on', color === INK ? '#FDFDFD' : INK);
      if (brush === 'eraser') {                 // picking a color means "paint again"
        var b = $('input[name="brush"][value="' + lastBrush + '"]'); if (b) { b.checked = true; brush = lastBrush; studio.setAttribute('data-brush', brush); }
      }
    });
  });
  $$('input[name="paper"]').forEach(function (r) {
    r.addEventListener('change', function () { setPaper(r.value); });
  });

  document.addEventListener('keydown', function (e) {
    var mod = e.metaKey || e.ctrlKey, k = e.key;
    if (mod && !e.altKey) {
      if (k === 'z' || k === 'Z') { e.preventDefault(); e.shiftKey ? redo() : undo(); }
      else if (k === 'y' || k === 'Y') { e.preventDefault(); redo(); }
      else if (k === 's' || k === 'S') { e.preventDefault(); save(); }
    } else if (!mod && (k === '[' || k === ']')) {
      var n = Math.max(0, Math.min(2, sizeIdx + (k === ']' ? 1 : -1)));
      var r = $('input[name="size"][value="' + n + '"]'); if (r) { r.checked = true; sizeIdx = n; }
    }
  });

  window.addEventListener('beforeunload', function (e) {
    if (hasInk() && ops.length !== savedCount) { e.preventDefault(); e.returnValue = ''; }
  });

  /* ---------- go ---------- */
  studio.setAttribute('data-brush', brush);
  renderAll();
  showIdea(false);
  sync();
  document.documentElement.classList.add('dp-ready');
})();
