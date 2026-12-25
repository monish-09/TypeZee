/* TypeZee appearance: Light / Dark / Custom mode + command palette.
   Loads after theme.js. Light and Dark are flat, single-colour looks.
   Custom is the old behaviour: the theme and vibe you pick on the Themes page. */
(function () {
  if (window.TZ || !window.TF) return;
  var doc = document.documentElement, TF = window.TF;
  var KEY = "tf-mode";

  /* ---------- mode ---------- */
  var PAL = {
    light: { bg: "#F6F7F9", surface: "#FFFFFF", ink: "#111827", muted: "#6B7280", line: "#E3E6EB", acc: "#2563EB", on: "#FFFFFF", bad: "#D6314B", glow: "rgba(37,99,235,.10)", dark: 0 },
    dark: { bg: "#0E1116", surface: "#171B22", ink: "#E8EAED", muted: "#8B93A1", line: "#2A303A", acc: "#6EA8FF", on: "#0E1116", bad: "#FF6B81", glow: "rgba(110,168,255,.14)", dark: 1 }
  };
  var VARS = ["--bg", "--surface", "--ink", "--muted", "--line", "--accent", "--accent-ink", "--bad", "--caret", "--g1", "--g2", "--on", "color-scheme"];
  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function mode() {
    var m = lsGet(KEY);
    if (m !== "light" && m !== "dark" && m !== "custom") {
      /* first visit after this update: people who already picked a theme or vibe keep it, everyone else starts in Light */
      var p = {}; try { p = JSON.parse(lsGet("tf-prefs") || "{}"); } catch (e) {}
      m = (p.theme || p.vibe || p.accent) ? "custom" : "light";
      lsSet(KEY, m);
    }
    return m;
  }
  var origApply = TF.apply, origSave = TF.save;
  function paint() {
    var m = mode(), st = doc.style;
    doc.setAttribute("data-mode", m);
    if (m === "custom") return;
    var c = PAL[m];
    st.setProperty("--bg", c.bg); st.setProperty("--surface", c.surface); st.setProperty("--ink", c.ink);
    st.setProperty("--muted", c.muted); st.setProperty("--line", c.line);
    st.setProperty("--accent", c.acc); st.setProperty("--accent-ink", c.on); st.setProperty("--caret", c.acc);
    st.setProperty("--g1", c.acc); st.setProperty("--g2", c.acc); st.setProperty("--on", c.on);
    st.setProperty("--bad", c.bad); st.setProperty("color-scheme", c.dark ? "dark" : "light");
  }
  function clearVars() { VARS.forEach(function (v) { doc.style.removeProperty(v); }); }
  function fire() { try { window.dispatchEvent(new Event("tf-settings")); } catch (e) {} }
  function setMode(m, quiet) {
    if (m !== "light" && m !== "dark" && m !== "custom") return;
    lsSet(KEY, m);
    clearVars(); origApply(TF.load()); paint();
    try { window.dispatchEvent(new Event("tf-mode")); } catch (e) {}
    if (!quiet) fire();
  }
  TF.apply = function (p) { origApply(p); paint(); };
  /* picking a theme, vibe or colour is a Custom thing: switch to Custom so the pick shows */
  TF.save = function (p) {
    var old = TF.load();
    origSave(p);
    if (p && mode() !== "custom" && (p.theme !== old.theme || p.vibe !== old.vibe || p.accent !== old.accent)) setMode("custom", true);
  };
  paint();

  var css = document.createElement("style");
  css.textContent =
    'html[data-mode="light"] body,html[data-mode="dark"] body{background:var(--bg)!important;color:var(--ink)}' +
    'html[data-mode="light"] .blob,html[data-mode="dark"] .blob{display:none!important}' +
    'html[data-mode="light"] body{--glow:' + PAL.light.glow + ';--vig:rgba(0,0,0,.04)}html[data-mode="dark"] body{--glow:' + PAL.dark.glow + ';--vig:rgba(0,0,0,.34)}' +
    '#tzPal{position:fixed;inset:0;z-index:90;display:none;align-items:flex-start;justify-content:center;padding:12vh 16px 16px;background:rgba(8,10,14,.45);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);font-family:"Roboto Mono",ui-monospace,monospace}' +
    '#tzPal.open{display:flex}' +
    '#tzPal .pb{width:min(620px,100%);max-height:min(560px,76vh);display:flex;flex-direction:column;background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:16px;box-shadow:0 24px 64px rgba(0,0,0,.4);overflow:hidden}' +
    '#tzPal .ph{display:flex;align-items:center;gap:10px;padding:0 16px;border-bottom:1px solid var(--line)}' +
    '#tzPal .ph b{font-weight:500;font-size:12px;color:var(--muted);white-space:nowrap}' +
    '#tzPal input{flex:1;min-width:0;height:54px;background:none;border:0;outline:0;color:var(--ink);font:400 16px "Roboto Mono",ui-monospace,monospace}' +
    '#tzPal input::placeholder{color:var(--muted)}' +
    '#tzPal ul{list-style:none;margin:0;padding:6px;overflow:auto;flex:1}' +
    '#tzPal li{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:10px;cursor:pointer;font-size:14px;color:var(--muted)}' +
    '#tzPal li .l{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}' +
    '#tzPal li .g{font-size:11px;opacity:.7}' +
    '#tzPal li .c{width:14px;text-align:center;color:var(--accent,var(--g1));visibility:hidden}' +
    '#tzPal li.on .c{visibility:visible}' +
    '#tzPal li.sel{background:color-mix(in srgb,var(--ink) 9%,transparent);color:var(--ink)}' +
    '#tzPal .none{padding:22px 14px;font-size:13px;color:var(--muted)}' +
    '#tzPal .pf{display:flex;gap:16px;padding:9px 16px;border-top:1px solid var(--line);font-size:11px;color:var(--muted)}' +
    '#tzPal .pf kbd{background:color-mix(in srgb,var(--ink) 14%,transparent);color:var(--ink);border-radius:4px;padding:1px 5px;font:inherit;margin-right:4px}' +
    '@media (max-width:560px){#tzPal{padding-top:8vh}#tzPal .pf{display:none}}';
  document.head.appendChild(css);

  /* ---------- command palette ---------- */
  var providers = [], stack = [], items = [], sel = 0, root, inp, list, crumb, lastFocus;

  function globalCmds() {
    var m = mode(), P = TF.load(), out = [];
    out.push({ t: "Mode", sub: function () {
      return ["light", "dark", "custom"].map(function (x) {
        return { t: x.charAt(0).toUpperCase() + x.slice(1), g: "Mode", on: mode() === x, run: function () { setMode(x); } };
      });
    } });
    out.push({ t: "Toggle light / dark", g: "Mode", k: "toggle theme sun moon", run: function () { setMode(mode() === "dark" ? "light" : "dark"); } });
    out.push({ t: "Theme", k: "colours colors", sub: function () {
      return TF.themes.map(function (th) {
        return { t: th[0], g: "Theme", on: mode() === "custom" && TF.load().theme === th[0], run: function () { var p = TF.load(); p.theme = th[0]; p.accent = null; TF.save(p); TF.apply(p); setMode("custom"); } };
      });
    } });
    out.push({ t: "Vibe", k: "gradient colour color", sub: function () {
      return Object.keys(TF.vibes).map(function (v) {
        return { t: v, g: "Vibe", on: mode() === "custom" && TF.load().vibe === v && !TF.load().accent, run: function () { var p = TF.load(); p.vibe = v; p.accent = null; TF.save(p); TF.apply(p); setMode("custom"); } };
      });
    } });
    out.push({ t: "Sound", k: "audio click", sub: function () {
      var s = {}; try { s = JSON.parse(lsGet("tf-sound") || "{}"); } catch (e) {}
      function put(o) { for (var k in o) s[k] = o[k]; lsSet("tf-sound", JSON.stringify(s)); fire(); }
      var r = [{ t: "On", g: "Sound", on: s.on !== false, run: function () { put({ on: true }); } }, { t: "Off", g: "Sound", on: s.on === false, run: function () { put({ on: false }); } }];
      ["Soft", "Tick", "Click", "Bubble", "Mechanical", "Typewriter"].forEach(function (n) { r.push({ t: n, g: "Sound", on: s.on !== false && (s.style || "Mechanical") === n, run: function () { put({ style: n, on: true }); } }); });
      return r;
    } });
    out.push({ t: "Caret", k: "cursor style", sub: function () {
      return ["line", "block", "underline"].map(function (c) { return { t: c, g: "Caret", on: TF.load().caret === c, run: function () { var p = TF.load(); p.caret = c; TF.save(p); fire(); } }; });
    } });
    out.push({ t: "View", k: "lines word", sub: function () {
      var w = lsGet("tz-view") === "word";
      return [{ t: "Lines", g: "View", on: !w, run: function () { lsSet("tz-view", "lines"); fire(); } }, { t: "One word at a time", g: "View", on: w, run: function () { lsSet("tz-view", "word"); fire(); } }];
    } });
    out.push({ t: "Stop on error", g: "Typing", k: "strict mistakes", on: !!P.stop, run: function () { var p = TF.load(); p.stop = !p.stop; TF.save(p); fire(); } });
    out.push({ t: "Next-key hint", g: "Typing", k: "keyboard help", on: !!P.vk, run: function () { var p = TF.load(); p.vk = !p.vk; TF.save(p); fire(); } });
    out.push({ t: "Text size", k: "font bigger smaller", sub: function () {
      return [16, 18, 20, 22, 24, 26, 28, 30].map(function (n) { return { t: n + " px", g: "Text size", on: TF.load().size === n, run: function () { var p = TF.load(); p.size = n; TF.save(p); fire(); } }; });
    } });
    out.push({ t: "Sound volume", k: "loud quiet mute", sub: function () {
      var s = {}; try { s = JSON.parse(lsGet("tf-sound") || "{}"); } catch (e) {}
      var cur = Math.round((typeof s.vol === "number" ? s.vol : 0.5) * 100);
      return [0, 25, 50, 75, 100].map(function (v) { return { t: v + "%", g: "Volume", on: cur === v, run: function () { var q = {}; try { q = JSON.parse(lsGet("tf-sound") || "{}"); } catch (e) {} q.vol = v / 100; lsSet("tf-sound", JSON.stringify(q)); fire(); } }; });
    } });
    var pages = (window.TZ_PAGES || []).concat([["About", "/about/"], ["Privacy", "/privacy/"], ["Terms", "/terms/"], ["Security", "/security/"]]);
    out.push({ t: "Go to", k: "page open navigate", sub: function () {
      return pages.map(function (pg) { return { t: pg[0], g: "Go to", run: function () { location.href = pg[1]; } }; });
    } });
    out.push({ t: "Follow us", k: "youtube instagram twitter x social", sub: function () {
      return [["YouTube", "https://www.youtube.com/channel/UC8JnOcxE3k01_RaaA83W-VQ"], ["Instagram", "https://www.instagram.com/typezeeworld"], ["X (Twitter)", "https://x.com/TypeZeeWorld"]].map(function (l) {
        return { t: l[0], g: "Follow", run: function () { window.open(l[1], "_blank", "noopener"); } };
      });
    } });
    if (document.querySelector("[data-feedback]")) out.push({ t: "Send feedback", g: "Help", k: "bug idea report", run: function () { document.querySelector("[data-feedback]").click(); } });
    out.push({ t: "Contact support", g: "Help", k: "email help", run: function () { location.href = "mailto:typezeeworld@gmail.com"; } });
    out.push({ t: "Copy site link", g: "Share", k: "share url", run: function () { try { navigator.clipboard.writeText(location.origin + "/"); } catch (e) {} } });
    out.push({ t: "Toggle full screen", g: "View", k: "fullscreen maximize", run: function () { if (document.fullscreenElement) document.exitFullscreen(); else if (doc.requestFullscreen) doc.requestFullscreen(); } });
    out.push({ t: "Keyboard shortcuts", k: "keys help", sub: function () {
      return [["Command palette", "esc / ctrl + shift + p"], ["Command palette (alt)", "ctrl + k"], ["New test", "ctrl + enter"], ["Restart test", "tab + enter"], ["Move in list", "up / down"], ["Go back one level", "backspace"]].map(function (x) { return { t: x[0], h: x[1], g: "Shortcuts", run: function () {} }; });
    } });
    return out;
  }
  function collect() {
    var all = [];
    providers.forEach(function (fn) { try { all = all.concat(fn() || []); } catch (e) {} });
    return all.concat(globalCmds());
  }
  function flat(cmds, out) {
    cmds.forEach(function (c) {
      if (c.sub) { flat(c.sub(), out); } else out.push(c);
    });
    return out;
  }
  function norm(s) { return String(s).toLowerCase(); }
  function render() {
    var q = norm(inp.value).trim(), base, rows;
    if (stack.length) base = stack[stack.length - 1].list();
    else base = collect();
    if (!q) rows = base;
    else {
      var pool = stack.length ? base : flat(base, []);
      var words = q.split(/\s+/);
      rows = pool.filter(function (c) {
        var hay = norm((c.g ? c.g + " " : "") + c.t + " " + (c.k || ""));
        return words.every(function (w) { return hay.indexOf(w) >= 0; });
      });
    }
    items = rows; sel = 0;
    list.innerHTML = "";
    if (!rows.length) { list.innerHTML = '<div class="none">No command matches that. Try “dark”, “30”, “theme” or “hindi”.</div>'; return; }
    rows.forEach(function (c, i) {
      var li = document.createElement("li");
      if (c.on) li.className = "on";
      var label = (q && !stack.length && c.g && c.g !== c.t) ? '<span class="g">' + esc(c.g) + ' · </span>' + esc(c.t) : esc(c.t);
      li.innerHTML = '<span class="c">&#10003;</span><span class="l">' + label + '</span>' + (c.h ? '<span class="g">' + esc(c.h) + '</span>' : "") + (c.sub ? '<span class="g">&#8250;</span>' : "");
      li.onmouseenter = function () { choose(i, true); };
      li.onclick = function () { run(c); };
      list.appendChild(li);
    });
    choose(0);
  }
  function choose(i, noScroll) {
    var lis = list.children; if (!lis.length || !lis[0].tagName) return;
    sel = Math.max(0, Math.min(items.length - 1, i));
    for (var k = 0; k < lis.length; k++) lis[k].classList.toggle("sel", k === sel);
    if (!noScroll && lis[sel] && lis[sel].scrollIntoView) lis[sel].scrollIntoView({ block: "nearest" });
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function run(c) {
    if (!c) return;
    if (c.sub) { stack.push({ name: c.t, list: c.sub }); inp.value = ""; head(); render(); return; }
    close();
    try { c.run(); } catch (e) {}
  }
  function head() {
    crumb.textContent = stack.length ? stack.map(function (s) { return s.name.toLowerCase(); }).join(" › ") : "command";
    inp.placeholder = stack.length ? "Search " + stack[stack.length - 1].name.toLowerCase() + "…" : "Type a command…";
  }
  function build() {
    if (root) return;
    root = document.createElement("div"); root.id = "tzPal"; root.setAttribute("role", "dialog"); root.setAttribute("aria-modal", "true"); root.setAttribute("aria-label", "Command palette");
    root.innerHTML = '<div class="pb"><div class="ph"><b id="tzPalC">command</b><input id="tzPalI" type="text" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Search commands"></div><ul id="tzPalL" role="listbox"></ul><div class="pf"><span><kbd>&uarr;</kbd><kbd>&darr;</kbd>move</span><span><kbd>enter</kbd>run</span><span><kbd>backspace</kbd>back</span><span><kbd>esc</kbd>close</span></div></div>';
    document.body.appendChild(root);
    inp = root.querySelector("#tzPalI"); list = root.querySelector("#tzPalL"); crumb = root.querySelector("#tzPalC");
    root.addEventListener("mousedown", function (e) { if (e.target === root) close(); });
    inp.addEventListener("input", render);
    inp.addEventListener("keydown", function (e) {
      e.stopPropagation();
      if (e.key === "Escape") { e.preventDefault(); close(); }
      else if (e.key === "ArrowDown") { e.preventDefault(); choose(sel + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); choose(sel - 1); }
      else if (e.key === "Enter") { e.preventDefault(); run(items[sel]); }
      else if (e.key === "Backspace" && !inp.value && stack.length) { e.preventDefault(); stack.pop(); head(); render(); }
      else if (e.key === "Tab") { e.preventDefault(); choose(sel + (e.shiftKey ? -1 : 1)); }
    });
  }
  function open() {
    build();
    if (root.classList.contains("open")) return;
    lastFocus = document.activeElement;
    stack = []; inp.value = ""; head(); render();
    root.classList.add("open");
    setTimeout(function () { inp.focus(); }, 0);
  }
  function close() {
    if (!root || !root.classList.contains("open")) return;
    root.classList.remove("open");
    if (window.TZ && TZ.onClose) { try { TZ.onClose(); return; } catch (e) {} }
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus({ preventScroll: true }); } catch (e) {} }
  }
  function isOpen() { return !!(root && root.classList.contains("open")); }

  document.addEventListener("keydown", function (e) {
    var k = e.key, ctrl = e.ctrlKey || e.metaKey;
    if (ctrl && e.shiftKey && (k === "P" || k === "p")) { e.preventDefault(); e.stopPropagation(); isOpen() ? close() : open(); return; }
    if (ctrl && !e.shiftKey && !e.altKey && (k === "k" || k === "K")) { e.preventDefault(); e.stopPropagation(); isOpen() ? close() : open(); return; }
    if (k !== "Escape" || isOpen() || window.TZ.ownEsc) return;
    var t = e.target;
    if (t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable)) return;
    var d = document.getElementById("tzDrawer"); if (d && d.classList.contains("open")) return;
    var dl = document.querySelectorAll("[role=dialog]");
    for (var i = 0; i < dl.length; i++) if (dl[i].id !== "tzPal" && dl[i].offsetParent !== null) return;
    var fb = document.getElementById("fbm"); if (fb && fb.offsetParent !== null) return;
    e.preventDefault(); open();
  }, true);

  window.TZ = {
    mode: mode, setMode: setMode, open: open, close: close, isOpen: isOpen, ownEsc: false,
    register: function (fn) { providers.push(fn); }
  };
  window.addEventListener("tf-mode", function () { var b = document.getElementById("tzMode"); if (b) sync(b); });
  function sync(b) {
    var dark = mode() === "dark";
    b.innerHTML = '<i class="fa-solid ' + (dark ? "fa-sun" : "fa-moon") + '"></i>';
    b.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
    b.title = dark ? "Light mode" : "Dark mode";
  }
  /* keep other tabs and pages restored from the back button in step */
  window.addEventListener("storage", function (e) {
    if (e.key === KEY || e.key === "tf-prefs") { clearVars(); origApply(TF.load()); paint(); try { window.dispatchEvent(new Event("tf-mode")); } catch (x) {} }
  });
  window.addEventListener("pageshow", function (e) { if (e.persisted) { clearVars(); origApply(TF.load()); paint(); foot(); } });
  /* pages without the typing footer get the same "light mode / ocean vibe" label in their footer */
  function footText() { var m = mode(), p = TF.load(); return m === "custom" ? (p.accent ? "custom" : p.vibe) + " vibe" : m + " mode"; }
  function cycle() {
    if (mode() !== "custom") { setMode("custom"); return; }
    var ks = Object.keys(TF.vibes), p = TF.load();
    p.vibe = ks[(ks.indexOf(p.vibe) + 1) % ks.length]; p.accent = null; TF.save(p); TF.apply(p); foot();
  }
  function foot() {
    var v = document.getElementById("vibe");
    if (v) {
      if (typeof window.vlabel === "function") return; /* the typing page runs its own */
      v.onclick = cycle;
      v.innerHTML = '<i class="fa-solid fa-palette"></i> ' + footText();
      return;
    }
    var f = document.querySelector("footer"); if (!f) return;
    var b = document.getElementById("tzFoot");
    if (!b) {
      b = document.createElement("button"); b.type = "button"; b.id = "tzFoot"; b.title = "Change look";
      b.style.cssText = "margin-left:auto;background:none;border:0;padding:0 0 0 16px;font:inherit;color:inherit;cursor:pointer";
      b.onclick = cycle;
      f.appendChild(b);
    }
    b.textContent = footText();
  }
  window.addEventListener("tf-mode", foot); window.addEventListener("tf-settings", foot);
  document.addEventListener("DOMContentLoaded", foot);
  document.addEventListener("DOMContentLoaded", function () {
    var b = document.getElementById("tzMode");
    if (b) { sync(b); b.onclick = function () { setMode(mode() === "dark" ? "light" : "dark"); }; }
    var s = document.getElementById("tzSearch");
    if (s) s.onclick = function () { open(); };
  });
})();