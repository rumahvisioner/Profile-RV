/* Rumah Visioner — menu, slider, galleries, blog filter, forms (WhatsApp + Google Sheets log), copy buttons */
{
const CFG = window.RV_CFG || { lang: "en", wa: "", sheets: "" };
const ID = CFG.lang === "id";
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const wa = msg => "https://wa.me/" + CFG.wa + "?text=" + encodeURIComponent(msg);

/* toast */
const toast = document.createElement("div"); toast.className = "toast"; toast.setAttribute("role", "status"); document.body.appendChild(toast);
const say = m => { toast.textContent = m; toast.classList.add("on"); clearTimeout(say.t); say.t = setTimeout(() => toast.classList.remove("on"), 2600); };

/* mobile menu */
const mb = $("#menu-btn"), nv = $("#nav");
if (mb && nv) mb.addEventListener("click", () => mb.setAttribute("aria-expanded", nv.classList.toggle("open")));
/* grouped dropdowns in the main menu */
const dds = $$(".dd");
const ddClose = except => dds.forEach(d => { if (d !== except) { d.classList.remove("open"); $(".ddb", d).setAttribute("aria-expanded", "false"); } });
dds.forEach(d => { const bt = $(".ddb", d); bt.addEventListener("click", e => { e.stopPropagation(); ddClose(d); bt.setAttribute("aria-expanded", String(d.classList.toggle("open"))); }); });
document.addEventListener("click", e => { if (!e.target.closest(".dd")) ddClose(); });
document.addEventListener("keydown", e => { if (e.key === "Escape") ddClose(); });


/* language menu + remembered choice + suggestion bar */
const lb = $("#lang-btn"), ll = $("#lang-list");
if (lb && ll) {
  const close = () => { ll.hidden = true; lb.setAttribute("aria-expanded", "false"); };
  lb.addEventListener("click", e => { e.stopPropagation(); const open = ll.hidden; ll.hidden = !open; lb.setAttribute("aria-expanded", String(open)); if (open) $("a", ll).focus(); });
  document.addEventListener("click", e => { if (!ll.contains(e.target)) close(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !ll.hidden) { close(); lb.focus(); } });
}
const store = { get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} } };
$$("[data-lang]").forEach(a => a.addEventListener("click", () => store.set("rv-lang", a.dataset.lang)));
const hint = $("#lang-hint");
if (hint) {
  const pref = store.get("rv-lang"), browserId = (navigator.languages || [navigator.language || ""]).some(l => /^id|^ms/i.test(l));
  const want = pref || (browserId ? "id" : "en");
  if (want !== CFG.lang && !store.get("rv-hint-closed")) hint.hidden = false;
  $("#lang-hint-x").addEventListener("click", () => { hint.hidden = true; store.set("rv-hint-closed", "1"); });
}

/* hero slider */
const sl = $(".slider");
if (sl) {
  const track = $(".slides", sl), slides = $$(".slide", sl), dots = $(".dots", sl);
  let i = 0, timer;
  dots.innerHTML = slides.map((_, k) => `<button type="button" aria-label="Slide ${k + 1}"></button>`).join("");
  const mark = () => $$("button", dots).forEach((b, k) => b.setAttribute("aria-current", k === i));
  const go = k => { i = (k + slides.length) % slides.length; track.scrollTo({ left: i * track.clientWidth, behavior: "smooth" }); mark(); };
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const restart = () => { clearInterval(timer); if (!reduce) timer = setInterval(() => go(i + 1), 6000); };
  $(".prev", sl).addEventListener("click", () => { go(i - 1); restart(); });
  $(".next", sl).addEventListener("click", () => { go(i + 1); restart(); });
  dots.addEventListener("click", e => { const b = e.target.closest("button"); if (b) { go($$("button", dots).indexOf(b)); restart(); } });
  track.addEventListener("scroll", () => { const k = Math.round(track.scrollLeft / track.clientWidth); if (k !== i) { i = k; mark(); } }, { passive: true });
  sl.addEventListener("keydown", e => { if (e.key === "ArrowRight") go(i + 1); if (e.key === "ArrowLeft") go(i - 1); });
  sl.addEventListener("mouseenter", () => clearInterval(timer)); sl.addEventListener("mouseleave", restart);
  mark(); restart();
}

/* photo galleries */
$$("[data-gal]").forEach(g => {
  const box = $(".gal", g);
  $$("[data-dir]", g).forEach(b => b.addEventListener("click", () => box.scrollBy({ left: +b.dataset.dir * box.clientWidth * 0.8, behavior: "smooth" })));
});

/* YouTube: cover first, player on click (in a framed preview, open YouTube instead) */
$$("[data-yt]").forEach(v => {
  const a = $(".yt-cover", v); if (!a) return;
  a.addEventListener("click", e => {
    if (window.self !== window.top) return;
    e.preventDefault();
    v.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(v.dataset.yt)}?autoplay=1&rel=0" title="Video" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>`;
  });
});

/* blog filter + search (cards are already in the HTML) */
const list = $("#post-list");
if (list) {
  const chips = $("#chips"), search = $("#search"), count = $("#count"), empty = $(".empty", list);
  let cat = "all", q = "";
  const slug = s => s.toLowerCase();
  if (location.hash) { const h = location.hash.slice(1); if ($(`.chip[data-c="${CSS.escape(h)}"]`, chips)) cat = h; }
  const render = () => {
    let n = 0;
    $$(".post", list).forEach(p => { const ok = (cat === "all" || p.dataset.cat === cat) && p.dataset.text.includes(q); p.hidden = !ok; if (ok) n++; });
    empty.hidden = n > 0;
    count.textContent = n + " " + (n === 1 ? count.dataset.one : count.dataset.many);
    $$(".chip", chips).forEach(c => c.setAttribute("aria-pressed", c.dataset.c === cat));
  };
  chips.addEventListener("click", e => { const b = e.target.closest(".chip"); if (!b) return; cat = b.dataset.c; render(); });
  search.addEventListener("input", () => { q = slug(search.value.trim()); render(); });
  render();
}

/* copy buttons */
$$("[data-copy-btn]").forEach(b => b.addEventListener("click", async () => {
  try { await navigator.clipboard.writeText(b.dataset.copyBtn); say(ID ? "Disalin" : "Copied"); }
  catch (e) { say((ID ? "Gagal menyalin: " : "Copy failed: ") + b.dataset.copyBtn); }
}));

/* forms: log to Google Sheets (if configured), then open WhatsApp */
const T = ID ? {
  fill: "Mohon isi kolom yang wajib",
  kakak: d => `Halo Rumah Visioner, saya ingin menjadi Kakak Visioner.\n\nNama: ${d.name}\nWhatsApp: ${d.phone}\nKota: ${d.city || "-"}\nMinat: ${d.type}${d.child ? "\nIngin mendampingi: " + d.child : ""}\nRencana donasi per bulan: ${d.amount || "akan didiskusikan"}\n\nMohon info langkah selanjutnya. Terima kasih.`,
  contact: d => `Halo Rumah Visioner, saya ${d.name}.${d.phone ? "\nKontak: " + d.phone : ""}\nTopik: ${d.topic}\n\n${d.message}`
} : {
  fill: "Please fill in the required fields",
  kakak: d => `Hello Rumah Visioner, I would like to become a Kakak Visioner.\n\nName: ${d.name}\nWhatsApp: ${d.phone}\nCity: ${d.city || "-"}\nInterested in: ${d.type}${d.child ? "\nWould like to support: " + d.child : ""}\nMonthly contribution: ${d.amount || "to be discussed"}\n\nPlease share the next steps. Thank you.`,
  contact: d => `Hello Rumah Visioner, my name is ${d.name}.${d.phone ? "\nContact: " + d.phone : ""}\nTopic: ${d.topic}\n\n${d.message}`
};
const OPENED = Date.now();
// A value starting with = + - @ would be read as a formula by Google Sheets; a leading ' keeps it plain text.
// The phone number gets that ' from the Apps Script itself, so it is left as is here.
const plain = (k, v) => (k !== "phone" && /^[=+\-@\t\r]/.test(v) ? "'" + v : v);
const logToSheet = (form, data) => {
  if (!CFG.sheets) return;
  const clean = Object.fromEntries(Object.entries(data).map(([k, v]) => [k, plain(k, v)]));
  const body = new URLSearchParams({ form, lang: CFG.lang, page: location.pathname, ...clean });
  try { if (!(navigator.sendBeacon && navigator.sendBeacon(CFG.sheets, body))) fetch(CFG.sheets, { method: "POST", mode: "no-cors", body, keepalive: true }); }
  catch (e) { /* logging must never block the WhatsApp step */ }
};
$$("form[data-form]").forEach(form => form.addEventListener("submit", e => {
  e.preventDefault();
  const missing = $$("[required]", form).find(el => !el.value.trim());
  if (missing) { say(T.fill); missing.focus(); return; }
  const data = Object.fromEntries([...new FormData(form)].map(([k, v]) => [k, String(v).trim()]));
  // Spam filter: bots fill the hidden "website" field or submit within seconds of the page opening.
  // Such entries are not recorded in Google Sheets; people are never blocked from the WhatsApp step.
  const bot = !!data.website || Date.now() - OPENED < 3000;
  delete data.website;
  if (!bot) logToSheet(form.dataset.form, data);
  const link = wa(T[form.dataset.form](data));
  const done = $(".sent", form); if (done) { done.hidden = false; $("a", done).href = link; }
  location.href = link;
}));
}

// Suggested amount chips on the Kakak Visioner form
document.querySelectorAll(".chips").forEach(g => g.addEventListener("click", e => {
  const b = e.target.closest(".chip"); if (!b) return;
  const input = g.parentElement.querySelector("input[name=amount]");
  if (!input) return; // the blog's category chips share the .chips class; they are handled by the blog filter above
  g.querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", c === b ? "true" : "false"));
  input.value = b.dataset.amt;
  if (!b.dataset.amt) input.focus();
}));

// "Support A." buttons on the Kakak Visioner page pre-fill the form
document.querySelectorAll("[data-child]").forEach(a => a.addEventListener("click", () => {
  const f = document.getElementById("join"); if (!f) return;
  const id = document.documentElement.lang.startsWith("id");
  f.querySelector("input[name=child]").value = a.dataset.child;
  const r = f.querySelector("input[name=type]"); if (r) r.checked = true;
  const n = f.querySelector(".picked"); n.hidden = false;
  n.textContent = (id ? "Anda memilih mendampingi " : "You chose to support ") + a.dataset.child;
  if (a.dataset.amt) { const amt = f.querySelector("input[name=amount]"); amt.value = a.dataset.amt + (id ? "/bulan" : "/month");
    f.querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", c.dataset.amt === a.dataset.amt ? "true" : "false")); }
}));

// Mobile sticky "Become a Kakak Visioner" button: hide at top of page and while the form or payment box is visible
(() => {
  const st = document.querySelector(".kv-sticky"); if (!st) return;
  const targets = ["#waiting", "#join", "#donate"].map(s => document.querySelector(s)).filter(Boolean);
  const vis = new Set();
  const upd = () => st.classList.toggle("off", scrollY < 500 || vis.size > 0);
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(es => { es.forEach(x => x.isIntersecting ? vis.add(x.target) : vis.delete(x.target)); upd(); });
    targets.forEach(t => io.observe(t));
  }
  addEventListener("scroll", upd, { passive: true }); upd();
})();

// Mobile WhatsApp button: hide while scrolling down so it does not cover text, show again on scroll up
(() => {
  const wa = document.querySelector(".wa-float"); if (!wa) return;
  const mq = matchMedia("(max-width:760px)");
  let last = scrollY, ticking = false;
  const upd = () => {
    const y = scrollY;
    if (!mq.matches || y < 200 || y < last - 4) wa.classList.remove("off");
    else if (y > last + 4) wa.classList.add("off");
    last = y; ticking = false;
  };
  addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(upd); } }, { passive: true });
})();
