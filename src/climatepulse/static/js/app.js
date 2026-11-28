/* ClimatePulse: small progressive enhancement. The site works without JS (server-rendered forms and links). */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var safe = function (fn) { try { return fn(); } catch (e) { return null; } };
  // theme + lite (stored locally; lite also as a cookie so the server can skip the map)
  var theme = safe(function () { return localStorage.getItem("cp-theme"); }) || "auto";
  function applyTheme() { var r = document.documentElement; if (theme === "auto") r.removeAttribute("data-theme"); else r.setAttribute("data-theme", theme); }
  applyTheme();
  var tb = $("#themebtn");
  if (tb) tb.addEventListener("click", function () { theme = ({ auto: "dark", dark: "light", light: "auto" })[theme] || "auto"; safe(function () { localStorage.setItem("cp-theme", theme); }); applyTheme(); toast("Theme: " + theme); });
  var st = $("#set-theme"); if (st) { st.value = theme; st.addEventListener("change", function () { theme = st.value; safe(function () { localStorage.setItem("cp-theme", theme); }); applyTheme(); }); }
  var sl = $("#set-lite"); if (sl) { sl.checked = document.cookie.indexOf("cp_lite=1") >= 0; sl.addEventListener("change", function () { document.cookie = "cp_lite=" + (sl.checked ? "1" : "0") + ";path=/;max-age=31536000;samesite=lax"; toast("Lite mode " + (sl.checked ? "on" : "off")); }); }
  document.querySelectorAll("[data-lite-toggle]").forEach(function (a) { a.addEventListener("click", function () { document.cookie = "cp_lite=" + a.getAttribute("data-lite-toggle") + ";path=/;max-age=31536000;samesite=lax"; }); });
  if (navigator.connection && navigator.connection.saveData && document.cookie.indexOf("cp_lite") < 0) { document.cookie = "cp_lite=1;path=/;max-age=31536000;samesite=lax"; }
  function toast(msg) { var t = $("#toast"); if (!t) return; var d = document.createElement("div"); d.className = "toast"; d.textContent = msg; t.appendChild(d); setTimeout(function () { d.remove(); }, 3500); }
  // dialog
  var dlg = $("#dlg"), dlgx = $("#dlgx");
  if (dlgx) dlgx.addEventListener("click", function () { dlg.close(); });
  // county -> subcounty select
  var pj = safe(function () { return JSON.parse($("#places-json").textContent); }) || [];
  function wire(cSel, sSel, auto) {
    if (!cSel || !sSel) return;
    cSel.addEventListener("change", function () {
      var c = pj.find(function (x) { return x.id === cSel.value; }); sSel.innerHTML = "";
      var o = document.createElement("option"); o.value = ""; o.textContent = c && c.subs.length ? "Whole county" : "Subcounty detail not available"; sSel.appendChild(o);
      (c ? c.subs : []).forEach(function (s) { var p = document.createElement("option"); p.value = s.id; p.textContent = s.name; sSel.appendChild(p); });
      sSel.disabled = !(c && c.subs.length); if (auto) cSel.form.submit();
    });
    if (auto) sSel.addEventListener("change", function () { cSel.form.submit(); });
  }
  wire($("#cty"), $("#sub"), true); wire($("#f-county"), $("#f-sub"), false); wire($("#s-c"), $("#s-s"), false);
  // search combobox
  var q = $("#q"), sug = $("#sug"), idx = -1, items = [], timer;
  function closeSug() { if (sug) { sug.hidden = true; q.setAttribute("aria-expanded", "false"); idx = -1; } }
  function go(it) { location.href = "/map?county=" + encodeURIComponent(it.parent_id || it.id) + (it.parent_id ? "&sub=" + encodeURIComponent(it.id) : ""); }
  if (q && sug) {
    q.addEventListener("input", function () {
      clearTimeout(timer); var v = q.value.trim(); if (!v) { closeSug(); return; }
      timer = setTimeout(function () {
        fetch("/api/v1/places?q=" + encodeURIComponent(v)).then(function (r) { return r.json(); }).then(function (rows) {
          items = rows; sug.innerHTML = "";
          if (!rows.length) { var li = document.createElement("li"); li.textContent = "No match"; sug.appendChild(li); }
          rows.forEach(function (p, i) { var li = document.createElement("li"); li.setAttribute("role", "option"); li.id = "sug-" + i; li.textContent = p.name; var k = document.createElement("span"); k.className = "k"; k.textContent = p.kind === "county" ? "County" : "Subcounty"; li.appendChild(k); li.addEventListener("mousedown", function (e) { e.preventDefault(); go(p); }); sug.appendChild(li); });
          sug.hidden = false; q.setAttribute("aria-expanded", "true"); idx = -1;
        }).catch(closeSug);
      }, 150);
    });
    q.addEventListener("keydown", function (e) {
      var lis = sug.querySelectorAll("[role=option]");
      if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (!lis.length) return; idx = (idx + (e.key === "ArrowDown" ? 1 : -1) + lis.length) % lis.length; lis.forEach(function (l, i) { l.setAttribute("aria-selected", i === idx ? "true" : "false"); }); q.setAttribute("aria-activedescendant", lis[idx].id); }
      else if (e.key === "Enter" && idx >= 0) { e.preventDefault(); go(items[idx]); }
      else if (e.key === "Escape") closeSug();
    });
    q.addEventListener("blur", function () { setTimeout(closeSug, 120); });
  }
  // locate once: asks first, rounds to 1 decimal, nothing stored or sent
  var lb = $("#locate");
  if (lb && navigator.geolocation) {
    lb.hidden = false;
    lb.addEventListener("click", function () {
      if (!confirm("Use your location once to find the nearest county? It is rounded, used only in this browser, and not stored.")) return;
      navigator.geolocation.getCurrentPosition(function (pos) {
        var la = Math.round(pos.coords.latitude * 10) / 10, lo = Math.round(pos.coords.longitude * 10) / 10;
        fetch("/api/v1/places?q=").then(function (r) { return r.json(); }).then(function () { location.href = "/map?near=" + la + "," + lo; });
      }, function () { toast("Location not shared. Use search instead."); });
    });
  }
  // copy text
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-copy]"); if (!b) return;
    var t = b.getAttribute("data-copy");
    (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () { toast("Copied"); }, function () { var ta = document.createElement("textarea"); ta.value = t; document.body.appendChild(ta); ta.select(); safe(function () { document.execCommand("copy"); }); ta.remove(); toast("Copied"); });
  });
  // map: bring the selected place into view inside the sideways-scrolling map on small screens
  safe(function () { var mb = $(".mapbox"), sel = mb && mb.querySelector("a.mk.sel"); if (mb && sel && mb.scrollWidth > mb.clientWidth) { var r = sel.getBoundingClientRect(), m = mb.getBoundingClientRect(); mb.scrollLeft += (r.left + r.width / 2) - (m.left + m.width / 2); } });
  // counter
  var ot = $("#o-text"), oc = $("#o-count"); if (ot && oc) { var upd = function () { oc.textContent = ot.value.length; }; ot.addEventListener("input", upd); upd(); }
  // small screens: the place pickers fold behind one button on pages other than the map, so forms start higher up the screen
  var pt = $("#placetoggle"), top = $("#top");
  if (pt && top) {
    pt.hidden = false;
    var narrow = window.matchMedia("(max-width: 900px)");
    var collapse = function (on) { top.classList.toggle("pcollapsed", on); pt.setAttribute("aria-expanded", on ? "false" : "true"); };
    collapse(document.body.getAttribute("data-nav") !== "map");
    pt.addEventListener("click", function () { var open = pt.getAttribute("aria-expanded") === "true"; collapse(open); if (open === false) { var q0 = $("#q"); if (q0) q0.focus(); } });
    if (narrow.addEventListener) narrow.addEventListener("change", function () { collapse(document.body.getAttribute("data-nav") !== "map"); });
  }
  // tables: tell people when a table scrolls sideways; wide resident tables become one card per row on phones
  function tables() {
    var phone = window.matchMedia("(max-width: 900px)").matches;
    document.querySelectorAll(".tablewrap").forEach(function (w) {
      var t = w.querySelector("table"); if (!t) return;
      if (t.classList.contains("stack") && !t.classList.contains("stacked")) {
        var heads = Array.prototype.map.call(t.querySelectorAll("thead th"), function (h) { return h.textContent.trim(); });
        t.querySelectorAll("tbody tr").forEach(function (r) { Array.prototype.forEach.call(r.children, function (c, i) { if (!c.hasAttribute("colspan") && heads[i]) c.setAttribute("data-label", heads[i]); }); });
        t.classList.add("stacked");
      }
      w.classList.toggle("has-stack", phone && t.classList.contains("stacked"));
      var hint = w.previousElementSibling && w.previousElementSibling.classList.contains("scrollhint") ? w.previousElementSibling : null;
      var over = w.scrollWidth > w.clientWidth + 2;
      if (over && !hint) { hint = document.createElement("p"); hint.className = "scrollhint"; hint.textContent = "Scroll this table sideways to see every column."; w.parentNode.insertBefore(hint, w); }
      if (hint) hint.classList.toggle("on", over);
    });
  }
  tables(); window.addEventListener("resize", function () { clearTimeout(tables.t); tables.t = setTimeout(tables, 150); });
  // print: open every disclosure so nothing is hidden on paper
  var opened = [];
  window.addEventListener("beforeprint", function () { document.querySelectorAll("details:not([open])").forEach(function (d) { d.open = true; opened.push(d); }); });
  window.addEventListener("afterprint", function () { opened.forEach(function (d) { d.open = false; }); opened = []; });
  // offline state
  function setOffline() { var off = !navigator.onLine || document.documentElement.getAttribute("data-offline") === "1"; document.documentElement.setAttribute("data-offline", off ? "1" : "0"); }
  window.addEventListener("offline", setOffline); window.addEventListener("online", function () { document.documentElement.setAttribute("data-offline", "0"); });
  setOffline();
  // service worker
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(function () {});
})();
