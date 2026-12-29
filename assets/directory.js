const PAGE_SIZE = 60;
const SAVED_KEY = "products-saved-v1";
const IDB_NAME = "products-db";
const IDB_STORE = "prefs";
const GLOW = ["#2F5D46","#B45309","#44403C","#0F766E","#7C2D12","#1D4ED8"];
const COLLECTIONS = [
  { title: "Kitchen Heirlooms", desc: "Cast iron, Japanese knives, espresso, and rice cookers.", apply: () => { activeCat = "Kitchen"; } },
  { title: "Brand directory", desc: "Browse the directory of makers and brands.", apply: () => { activeKind = "Brands"; document.getElementById("kindSelect").value = "Brands"; } },
  { title: "Workshop & Tools", desc: "Knipex, Wera, Milwaukee, Mitutoyo, and shop essentials.", apply: () => { activeCat = "Tools"; } },
  { title: "Direct from Brand", desc: "Skip marketplaces and buy straight from the maker.", apply: () => { activeRetailer = "Direct"; document.getElementById("retailerSelect").value = "Direct"; } },
  { title: "Home & Clean Air", desc: "Vacuums, purifiers, lighting, plumbing, and fasteners.", apply: () => { activeCat = "Home"; } },
  { title: "Travel Light", desc: "Durable spinners, backpacks, adapters, and organizers.", apply: () => { activeCat = "Travel"; } },
];

let allItems = [], diverseItems = [], categories = [], filtered = [], shown = PAGE_SIZE;
let viewTab = "catalog", activeCat = "", activeKind = "", activeRetailer = "", activeSub = "", activeSort = "diverse", activeQ = "";
let savedSet = new Set(), curIdx = 0, curTab = "overview", cmdSel = 0, cmdResults = [];
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");

try { const r = JSON.parse(localStorage.getItem(SAVED_KEY) || "[]"); if (Array.isArray(r)) savedSet = new Set(r); } catch (_) {}

function withVT(fn) {
  if (typeof document.startViewTransition === "function" && !reduceMotion.matches) {
    try { document.startViewTransition(fn); return; } catch (_) {}
  }
  fn();
}

function openIDB() {
  return new Promise((resolve, reject) => {
    if (!("indexedDB" in window)) return reject(new Error("no-idb"));
    const req = indexedDB.open(IDB_NAME, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(IDB_STORE)) db.createObjectStore(IDB_STORE);
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function syncSavedToIDB(arr) {
  try {
    const db = await openIDB();
    const tx = db.transaction(IDB_STORE, "readwrite");
    tx.objectStore(IDB_STORE).put(arr, "saved");
  } catch (_) {}
}

async function loadSavedFromIDB() {
  try {
    const db = await openIDB();
    return await new Promise((resolve) => {
      const tx = db.transaction(IDB_STORE, "readonly");
      const req = tx.objectStore(IDB_STORE).get("saved");
      req.onsuccess = () => resolve(Array.isArray(req.result) ? req.result : null);
      req.onerror = () => resolve(null);
    });
  } catch (_) {
    return null;
  }
}

const meta = document.querySelector('meta[name="color-scheme"]');
const mq = matchMedia("(prefers-color-scheme: dark)");
document.getElementById("themeBtn").addEventListener("click", () => {
  const dark = meta.content === "dark" || (meta.content === "light dark" && mq.matches);
  const target = dark ? "light" : "dark";
  meta.content = target;
  try { localStorage.setItem("color-scheme", target); } catch (_) {}
  toast(target === "dark" ? "Dark mode" : "Light mode");
});

const toastEl = document.getElementById("toast");
let toastT;
function toast(m, actionLabel, onAction) {
  toastEl.replaceChildren();
  toastEl.classList.toggle("actionable", Boolean(actionLabel && onAction));
  const span = document.createElement("span");
  span.textContent = m;
  toastEl.appendChild(span);
  if (actionLabel && onAction) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = actionLabel;
    btn.onclick = () => { toastEl.classList.remove("show"); onAction(); };
    toastEl.appendChild(btn);
  }
  toastEl.classList.add("show");
  clearTimeout(toastT);
  toastT = setTimeout(() => toastEl.classList.remove("show"), actionLabel ? 6000 : 1800);
}

const colorOf = (s) => GLOW[[...s].reduce((a, c) => a + c.charCodeAt(0), 0) % GLOW.length];
const savePersist = () => {
  const arr = [...savedSet];
  try { localStorage.setItem(SAVED_KEY, JSON.stringify(arr)); } catch (_) {}
  syncSavedToIDB(arr);
  document.getElementById("savedNav").textContent = `Saved (${savedSet.size})`;
};

function getMonogram(title) {
  const clean = (title || "?").replace(/^the\s+/i, "").trim();
  const parts = clean.split(/[\s\-_/]+/).filter(Boolean);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return (clean[0] || "?").toUpperCase();
}

function makeFav(it, size = 38) {
  const d = document.createElement("div");
  d.className = "fav";
  d.setAttribute("aria-hidden", "true");
  d.style.width = d.style.height = `${size}px`;
  d.style.fontSize = size >= 44 ? "16px" : size <= 32 ? "11.5px" : "13px";
  const clr = colorOf(it.h || it.c || it.t);
  d.style.color = clr;
  d.style.background = `color-mix(in srgb, ${clr} 14%, var(--bg))`;
  d.style.borderColor = `color-mix(in srgb, ${clr} 28%, var(--line))`;
  d.textContent = getMonogram(it.t);
  return d;
}

function roundRobin(items) {
  const b = new Map();
  items.forEach(x => { if (!b.has(x.c)) b.set(x.c, []); b.get(x.c).push(x); });
  const qs = [...b.values()], out = []; let i = 0;
  while (out.length < items.length) {
    let any = false;
    for (const q of qs) { if (i < q.length) { out.push(q[i]); any = true; } }
    if (!any) break; i++;
  }
  return out;
}

const department = document.getElementById("department");
const usage = document.getElementById("usage");
department.onchange = () => {
  activeCat = activeSub = "";
  renderCats(); populateSubs(); apply();
};
usage.onchange = () => {
  activeKind = document.getElementById("kindSelect").value = "";
  apply();
};

function syncURL() {
  const p = new URLSearchParams();
  if (department.value) p.set("department", department.value);
  if (usage.value) p.set("use", usage.value);
  if (activeQ) p.set("q", activeQ);
  if (activeCat) p.set("cat", activeCat);
  if (activeKind) p.set("type", activeKind);
  if (activeRetailer) p.set("retailer", activeRetailer);
  if (activeSub) p.set("sub", activeSub);
  if (activeSort !== "diverse") p.set("sort", activeSort);
  if (viewTab !== "catalog") p.set("view", viewTab);
  const qs = p.toString();
  history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
}

function readURL() {
  const p = new URLSearchParams(location.search);
  department.value = p.get("department") || "";
  usage.value = p.get("use") || "";
  if (p.get("q")) { activeQ = p.get("q"); document.getElementById("heroQ").value = activeQ; }
  if (p.get("cat")) activeCat = p.get("cat");
  if (p.get("type")) { activeKind = p.get("type"); document.getElementById("kindSelect").value = activeKind; }
  if (p.get("retailer")) activeRetailer = p.get("retailer");
  if (p.get("sub")) activeSub = p.get("sub");
  if (p.get("sort")) { activeSort = p.get("sort"); document.getElementById("sortSelect").value = activeSort; }
  if (p.get("view") === "saved" || p.get("view") === "collections") viewTab = p.get("view");
}

function renderCats() {
  const counts = new Map();
  const pool = allItems.filter(x => !department.value || x.department === department.value);
  pool.forEach(x => counts.set(x.c, (counts.get(x.c)||0)+1));
  const el = document.getElementById("catPills"); el.replaceChildren(); jump.replaceChildren();
  [["", pool.length], ...categories.filter(c => counts.has(c)).map(c => [c, counts.get(c)||0])].forEach(([cat, cnt]) => {
    const b = document.createElement("button"); b.type = "button";
    b.className = "cpill" + (cat === activeCat ? " active" : "");
    const n = document.createElement("span"); n.textContent = cat || "All categories";
    const c = document.createElement("span"); c.className = "cnt"; c.textContent = cnt;
    b.append(n, c);
    b.onclick = () => withVT(() => { activeCat = cat; activeSub = ""; renderCats(); populateSubs(); apply(); });
    const selected = b.classList.contains("active");
    b.setAttribute("aria-pressed", String(selected));
    jump.add(new Option(n.textContent + " (" + c.textContent + ")", n.textContent, false, selected));
    el.appendChild(b);
  });
}

function populateRetailers() {
  const counts = new Map();
  allItems.forEach(x => counts.set(x.r, (counts.get(x.r)||0)+1));
  const sel = document.getElementById("retailerSelect"); sel.replaceChildren();
  const o0 = document.createElement("option"); o0.value = ""; o0.textContent = "All retailers"; sel.appendChild(o0);
  [...counts.entries()].sort((a,b) => b[1]-a[1]).forEach(([r, cnt]) => {
    const o = document.createElement("option"); o.value = r; o.textContent = `${r} (${cnt})`; sel.appendChild(o);
  });
  sel.value = counts.has(activeRetailer) ? activeRetailer : "";
}

function populateSubs() {
  const wrap = document.getElementById("subWrap"), sel = document.getElementById("subSelect");
  if (!activeCat) { wrap.hidden = true; activeSub = ""; return; }
  const subs = [...new Set(allItems.filter(x => x.c === activeCat && x.s).map(x => x.s))].sort();
  if (subs.length <= 1) { wrap.hidden = true; activeSub = ""; return; }
  sel.replaceChildren();
  const o0 = document.createElement("option"); o0.value = ""; o0.textContent = `All (${subs.length})`; sel.appendChild(o0);
  subs.forEach(s => { const o = document.createElement("option"); o.value = s; o.textContent = s; sel.appendChild(o); });
  if (!subs.includes(activeSub)) activeSub = "";
  sel.value = activeSub; wrap.hidden = false;
}

function renderCollections() {
  const el = document.getElementById("colGrid"); el.replaceChildren();
  COLLECTIONS.forEach(col => {
    const b = document.createElement("button"); b.type = "button"; b.className = "col-card";
    const c = document.createElement("span"); c.className = "col-count"; c.textContent = "CURATED SHELF";
    const h = document.createElement("h3"); h.textContent = col.title;
    const p = document.createElement("p"); p.textContent = col.desc;
    b.append(c, h, p);
    b.onclick = () => withVT(() => {
      usage.value = department.value = "";
      activeQ = document.getElementById("heroQ").value = "";
      activeCat = ""; activeKind = ""; activeRetailer = ""; activeSub = "";
      document.getElementById("kindSelect").value = ""; document.getElementById("retailerSelect").value = "";
      col.apply();
      setTab("catalog", false); renderCats(); populateSubs(); apply();
    });
    el.appendChild(b);
  });
}

const jump = document.getElementById("jump");
const rail = document.querySelector(".pills");
jump.onchange = () => rail.children[jump.selectedIndex].click();

const pinKey = location.pathname + ":searches";
const pinButton = document.getElementById("pinSearch");
const shareButton = document.getElementById("shareView");
const shuffle = document.getElementById("shuffle");
let pins = [];
try {
  const stored = JSON.parse(localStorage.getItem(pinKey));
  if (Array.isArray(stored)) pins = stored.filter(x => typeof x === "string" && x.startsWith("?"));
} catch {}

function updateTools() {
  const query = location.search;
  const saved = viewTab === "saved";
  document.getElementById("heroQ").placeholder = saved ? "Search saved entries" : "Search by item, brand or origin";
  document.getElementById("featured").hidden = saved || Boolean(query);
  document.getElementById("scope").textContent = saved ? "Saved" : activeCat || department.value || usage.value || "Catalog";
  shareButton.hidden = saved;
  pinButton.hidden = saved || !query || pins.includes(query);
  shuffle.hidden = filtered.length < 2;
  const list = document.getElementById("pins");
  list.replaceChildren();
  for (const search of pins) {
    const chip = document.createElement("span");
    chip.className = "pin";
    const link = document.createElement("a");
    link.href = search;
    link.textContent = [...new URLSearchParams(search).values()].join(" · ");
    const remove = document.createElement("button");
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Forget search " + link.textContent);
    remove.onclick = () => storePins(pins.filter(x => x !== search));
    chip.append(link, remove);
    list.append(chip);
  }
}

function storePins(next) {
  try {
    localStorage.setItem(pinKey, JSON.stringify(next));
    pins = next;
    updateTools();
  } catch { toast("Browser storage unavailable"); }
}
pinButton.onclick = () => storePins([...pins, location.search]);
shareButton.onclick = async () => {
  try {
    await navigator.clipboard.writeText(location.href);
    toast("View link copied");
  } catch { toast("Copy the address from your browser"); }
};
shuffle.onclick = () => {
  for (let i = filtered.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [filtered[i], filtered[j]] = [filtered[j], filtered[i]];
  }
  render(true);
  toast("Shuffled this view once");
};

function apply() {
  const terms = activeQ.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const base = activeSort === "diverse" ? diverseItems : allItems;
  filtered = base.filter(x => {
    if (viewTab === "saved" && !savedSet.has(x.u)) return false;
    if (department.value && x.department !== department.value) return false;
    if (usage.value && x.use !== usage.value) return false;
    if (activeCat && x.c !== activeCat) return false;
    if (activeKind && x.k !== activeKind) return false;
    if (activeRetailer && x.r !== activeRetailer) return false;
    if (activeSub && x.s !== activeSub) return false;
    if (!terms.length) return true;
    const h = `${x.t} ${x.d} ${x.c} ${x.k} ${x.s} ${x.o} ${x.r} ${x.h}`.toLowerCase();
    return terms.every(t => h.includes(t));
  });
  if (activeSort === "az") filtered.sort((a, b) => a.t.localeCompare(b.t));
  else if (activeSort === "za") filtered.sort((a, b) => b.t.localeCompare(a.t));
  else if (activeSort === "cat") filtered.sort((a, b) => a.c.localeCompare(b.c) || a.t.localeCompare(b.t));
  document.getElementById("clearQ").hidden = !activeQ;
  syncURL(); render(true);
}

    // Compare entries by identity. Separate models can share a retailer URL.
    const choices = new Set();
    const compareButton = document.getElementById("compare");
    const comparison = document.getElementById("compareDialog");
    function updateComparison() {
      compareButton.hidden = !choices.size;
      compareButton.textContent = "Compare (" + choices.size + ")";
      if (!choices.size) { comparison.close(); return; }
      const table = comparison.querySelector("table");
      table.replaceChildren();
      for (const [label, key] of Object.entries({
        Item:"t", Category:"c", Section:"s", Description:"d",
        Origin:"o", Use:"use", Type:"k", Retailer:"r", Website:"h"
      })) {
        const row = table.insertRow();
        const th = document.createElement("th");
        th.scope = "row";
        th.textContent = label;
        row.append(th);
        for (const item of choices) {
          const cell = row.insertCell();
          if (key !== "h") { cell.textContent = item[key] || "—"; continue; }
          const link = document.createElement("a");
          link.href = item.u; link.target = "_blank"; link.rel = "noopener noreferrer";
          link.textContent = item.h;
          const remove = document.createElement("button");
          remove.textContent = "Remove";
          remove.onclick = () => { choices.delete(item); updateComparison(); render(); };
          cell.append(link, remove);
        }
      }
    }
    compareButton.onclick = () => comparison.showModal();
    function compareControl(item) {
      const b = document.createElement("button");
      b.className = "fab";
      const sync = () => {
        b.title = choices.has(item) ? "Remove from comparison" : "Add to comparison";
        b.setAttribute("aria-label", b.title + " " + item.t);
        b.setAttribute("aria-pressed", String(choices.has(item)));
        b.textContent = choices.has(item) ? "✓" : "⇄";
      };
      sync();
      b.onclick = e => {
        e.stopPropagation();
        if (choices.has(item)) choices.delete(item);
        else if (choices.size < 4) choices.add(item);
        else return toast("Compare up to four entries at a time");
        sync(); updateComparison();
      };
      return b;
    }

function render(reset = false) {
  updateTools();
  if (reset) shown = PAGE_SIZE;
  const slice = filtered.slice(0, shown);
  const grid = document.getElementById("grid"); grid.replaceChildren();
  if (!slice.length) {
    const div = document.createElement("div"); div.className = "empty";
    div.textContent = viewTab === "saved" && !savedSet.size
      ? "No saved items yet. Select ☆ to build your wishlist, or import a JSON backup."
      : "No matching items. Try a broader query or reset filters.";
    grid.appendChild(div);
  } else {
    const frag = document.createDocumentFragment();
    slice.forEach((it, idx) => {
      const card = document.createElement("article");
      const isS = savedSet.has(it.u);
      card.className = "card" + (isS ? " is-saved" : "");

      card.setAttribute("aria-label", `${it.t} — ${it.c}`);
      const head = document.createElement("div"); head.className = "card-head";
      head.appendChild(makeFav(it));
      const acts = document.createElement("div"); acts.className = "card-actions";
      const sb = document.createElement("button"); sb.type = "button";
      sb.className = "fab" + (isS ? " saved" : ""); sb.title = isS ? "Remove" : "Save"; sb.textContent = isS ? "★" : "☆";
      sb.onclick = e => {
        e.stopPropagation();
        if (savedSet.has(it.u)) { savedSet.delete(it.u); toast("Removed"); } else { savedSet.add(it.u); toast("Saved"); }
        savePersist();
        if (viewTab === "saved") apply();
        else {
          const n = savedSet.has(it.u);
          card.classList.toggle("is-saved", n);
          sb.title = n ? "Remove" : "Save";
          sb.setAttribute("aria-pressed", String(n));
          sb.className = "fab" + (n ? " saved" : "");
          sb.textContent = n ? "★" : "☆";
        }
      };
      const cb = document.createElement("button"); cb.type = "button"; cb.className = "fab"; cb.title = "Copy URL"; cb.textContent = "⧉";
      cb.onclick = async e => { e.stopPropagation(); try { await navigator.clipboard.writeText(it.u); toast("Copied link"); } catch (_) { toast(it.h); } };
      const vb = document.createElement("a"); vb.className = "fab"; vb.href = it.u; vb.target = "_blank"; vb.rel = "noopener noreferrer"; vb.title = "View item"; vb.innerHTML = '<svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 16 16 4M5 4h11v11"/></svg>';
      vb.onclick = e => e.stopPropagation();
      sb.setAttribute("aria-label", "Save " + it.t);
      sb.setAttribute("aria-pressed", String(isS));
      cb.setAttribute("aria-label", "Copy link for " + it.t);
      vb.setAttribute("aria-label", "Visit " + it.t);
      acts.append(sb, cb, vb); acts.append(compareControl(it)); head.appendChild(acts);

      const body = document.createElement("div"); body.className = "card-body";
      const h3 = document.createElement("h3");
      h3.className = "card-title";
      const titleButton = document.createElement("button");
      titleButton.className = "entry-title";
      titleButton.textContent = it.t;
      h3.append(titleButton);
      const p = document.createElement("p"); p.className = "card-desc"; p.textContent = it.d;
      body.append(h3, p);

      const metaEl = document.createElement("div"); metaEl.className = "card-meta";
      const cTag = document.createElement("span"); cTag.className = "pill-tag pill-accent"; cTag.textContent = it.s || it.c;
      metaEl.appendChild(cTag);
      if (it.k === "Brands") {
        const bt = document.createElement("span"); bt.className = "pill-tag pill-brass"; bt.textContent = "Brand"; metaEl.appendChild(bt);
      } else {
        const rt = document.createElement("span"); rt.className = "pill-tag"; rt.textContent = it.r; metaEl.appendChild(rt);
      }
      if (it.o) {
        const ot = document.createElement("span"); ot.className = "pill-tag"; ot.textContent = it.o; metaEl.appendChild(ot);
      }
      const dom = document.createElement("span"); dom.className = "domain"; dom.textContent = it.h;
      metaEl.appendChild(dom);

      card.append(head, body, metaEl);
      card.onclick = () => openDetail(idx);
      frag.appendChild(card);
    });
    grid.appendChild(frag);
  }
  document.getElementById("countTxt").textContent = `${filtered.length.toLocaleString()} ${filtered.length === 1 ? "item" : "items"}`;
  document.getElementById("moreBtn").hidden = shown >= filtered.length;
  const hasF = Boolean(department.value || usage.value || activeQ || activeCat || activeKind || activeRetailer || activeSub || activeSort !== "diverse");
  document.getElementById("resetBtn").hidden = !hasF;
  document.getElementById("savedActions").hidden = viewTab !== "saved";
  document.getElementById("exportSavedBtn").hidden = savedSet.size === 0;
  document.getElementById("exportJsonBtn").hidden = savedSet.size === 0;
}

function openDetail(idx) {
  if (!filtered.length) return;
  curIdx = (idx + filtered.length) % filtered.length;
  const it = filtered[curIdx];
  document.getElementById("dVisit").href = it.u;
  const ds = document.getElementById("dSave");
  ds.textContent = savedSet.has(it.u) ? "Saved ★" : "Save ☆";
  ds.onclick = () => {
    if (savedSet.has(it.u)) savedSet.delete(it.u); else savedSet.add(it.u);
    savePersist(); openDetail(curIdx); render(false);
  };
  document.getElementById("dShare").onclick = async () => {
    const payload = { title: it.t, text: `${it.t} — ${it.d}`, url: it.u };
    if (typeof navigator.share === "function") {
      try { await navigator.share(payload); return; } catch (err) { if (err && err.name === "AbortError") return; }
    }
    try { await navigator.clipboard.writeText(it.u); toast("Copied link"); } catch (_) { toast(it.h); }
  };
  renderTab(it);
  const dm = document.getElementById("detailModal");
  if (!dm.open) dm.showModal();
}

function renderTab(it) {
  const el = document.getElementById("tabContent"); el.replaceChildren();
  if (curTab === "overview") {
    const top = document.createElement("div"); top.style.cssText = "display:flex;align-items:center;gap:14px;margin-bottom:14px";
    top.appendChild(makeFav(it, 48));
    const tx = document.createElement("div");
    const h = document.createElement("h2"); h.id = "dTitle"; h.style.cssText = "margin:0;font-size:22px;letter-spacing:-.02em"; h.textContent = it.t;
    const dm = document.createElement("div"); dm.className = "domain"; dm.textContent = it.h;
    tx.append(h, dm); top.appendChild(tx);
    const p = document.createElement("p"); p.style.cssText = "color:var(--muted);font-size:15px;margin:0"; p.textContent = it.d;
    const kv = document.createElement("div"); kv.className = "kv";
    [["DEPARTMENT", it.department], ["USE", it.use], ["CATEGORY", it.c], ["SECTION", it.s || "—"], ["TYPE", it.k], ["RETAILER", it.r], ["LISTED ORIGIN", it.o || "—"], ["DOMAIN", it.h]].forEach(([k, v]) => {
      const c = document.createElement("div"); c.className = "kv-cell";
      const s = document.createElement("span"); s.textContent = k;
      const st = document.createElement("strong"); st.textContent = v;
      c.append(s, st); kv.appendChild(c);
    });
    el.append(top, p, kv);
    const guide = document.createElement("a");
    guide.href = "https://github.com/aamirmanisa/Products/blob/main/categories/" + it.c.toLowerCase().replaceAll(" ", "-") + ".md";
    guide.textContent = "Read the category guide";
    el.append(guide);
    if (it.review) {
      const summary = document.createElement("p");
      summary.textContent = it.score + "/100 · " + it.review.basis + " · " + it.review.date;
      el.append(summary);
    }
  } else {
    const raw = curTab === "md" ? `- [${it.t}](${it.u}) — ${it.d}` : JSON.stringify(it, null, 2);
    const pre = document.createElement("pre"); pre.className = "m-pre"; pre.textContent = raw;
    const cb = document.createElement("button"); cb.type = "button"; cb.className = "cta"; cb.textContent = `Copy ${curTab.toUpperCase()}`;
    cb.onclick = async () => { try { await navigator.clipboard.writeText(raw); toast(`Copied ${curTab.toUpperCase()}`); } catch (_) {} };
    el.append(pre, cb);
  }
}

function setTab(t, useTransition = true) {
  const run = () => {
    viewTab = t;
    document.querySelectorAll("[data-view-tab]").forEach(b => b.classList.toggle("active", b.dataset.viewTab === t));
    document.getElementById("collectionsSec").hidden = t !== "collections";
    document.getElementById("dirWrap").hidden = t === "collections";
    document.getElementById("heroSec").hidden = t === "collections";
    if (t !== "collections") apply(); else syncURL();
  };
  if (useTransition) withVT(run); else run();
}

function openCmd() {
  const m = document.getElementById("cmdModal");
  document.getElementById("cmdInput").value = "";
  document.getElementById("cmdAiOut").hidden = true;
  document.getElementById("cmdAiOut").textContent = "";
  renderCmd("");
  m.showModal();
  document.getElementById("cmdInput").focus();
}
function renderCmd(val) {
  const t = val.toLowerCase().trim();
  cmdResults = allItems.filter(x => !t || `${x.t} ${x.c} ${x.o} ${x.h} ${x.d}`.toLowerCase().includes(t)).slice(0, 24);
  cmdSel = 0; drawCmd();
}
function drawCmd() {
  const list = document.getElementById("cmdList"); list.replaceChildren();
  cmdResults.forEach((it, i) => {
    const b = document.createElement("button"); b.type = "button"; b.className = "cmd-item" + (i === cmdSel ? " sel" : "");
    b.appendChild(makeFav(it, 30));
    const tx = document.createElement("div"); tx.style.minWidth = "0";
    const nm = document.createElement("div"); nm.style.cssText = "font-weight:600;font-size:13.5px"; nm.textContent = it.t;
    const sb = document.createElement("div"); sb.style.cssText = "font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis"; sb.textContent = `${it.c} · ${it.r}${it.o ? " · "+it.o : ""}`;
    tx.append(nm, sb); b.appendChild(tx);
    b.onclick = () => { document.getElementById("cmdModal").close(); window.open(it.u, "_blank", "noopener,noreferrer"); };
    list.appendChild(b);
  });
}

// Built-in on-device Browser AI hook (Chrome Prompt API)
if ("LanguageModel" in window) {
  const aiBtn = document.getElementById("cmdAiBtn");
  const aiOut = document.getElementById("cmdAiOut");
  aiBtn.hidden = false;
  aiBtn.onclick = async () => {
    const q = document.getElementById("cmdInput").value.trim() || "What are the best durable starter items here?";
    const context = (cmdResults.length ? cmdResults : allItems.slice(0, 12))
      .slice(0, 10)
      .map(x => `- ${x.t} (${x.c}, ${x.r}${x.o ? ", " + x.o : ""}): ${x.d}`)
      .join("\n");
    aiOut.hidden = false;
    aiOut.textContent = "Thinking locally…";
    try {
      const session = await window.LanguageModel.create();
      const answer = await session.prompt(
        `You are a concise buy-it-for-life catalog assistant. Based only on these catalog items:\n${context}\n\nQuestion: ${q}\nReply in 2-3 short sentences.`
      );
      aiOut.textContent = answer;
      if (typeof session.destroy === "function") session.destroy();
    } catch (err) {
      aiOut.textContent = "On-device AI is unavailable right now.";
    }
  };
}

// WebMCP Adapter (read-only JSON-Schema tools)
const PRODUCTS_TOOLS = [
  {
    name: "search_products",
    description: "Search the Buy It For Life catalog by keyword, brand, category, or origin.",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string", description: "Search keywords" },
        limit: { type: "integer", description: "Max results (default 10)", minimum: 1, maximum: 50 },
      },
      required: ["query"],
    },
    execute: async ({ query = "", limit = 10 } = {}) => {
      const terms = String(query).toLowerCase().trim().split(/\s+/).filter(Boolean);
      const cap = Math.min(50, Math.max(1, Number(limit) || 10));
      return allItems.filter(x => {
        const h = `${x.t} ${x.d} ${x.c} ${x.k} ${x.s} ${x.o} ${x.r} ${x.h}`.toLowerCase();
        return terms.every(t => h.includes(t));
      }).slice(0, cap);
    },
  },
  {
    name: "filter_category",
    description: "List products in a specific catalog category.",
    inputSchema: {
      type: "object",
      properties: {
        category: { type: "string", description: "Category name (e.g. Kitchen, Tools, Home)" },
      },
      required: ["category"],
    },
    execute: async ({ category = "" } = {}) => {
      const c = String(category).toLowerCase().trim();
      return allItems.filter(x => x.c.toLowerCase() === c);
    },
  },
  {
    name: "get_saved_items",
    description: "Return all items currently saved/bookmarked by the user.",
    inputSchema: { type: "object", properties: {} },
    execute: async () => allItems.filter(x => savedSet.has(x.u)),
  },
  {
    name: "get_random_product",
    description: "Return a single random buy-it-for-life item from the catalog.",
    inputSchema: { type: "object", properties: {} },
    execute: async () => (allItems.length ? allItems[Math.floor(Math.random() * allItems.length)] : null),
  },
];
window.__PRODUCTS_TOOLS__ = PRODUCTS_TOOLS;
const modelCtx = document.modelContext || navigator.modelContext;
if (modelCtx && typeof modelCtx.registerTool === "function") {
  PRODUCTS_TOOLS.forEach(tool => {
    try { modelCtx.registerTool(tool); } catch (_) {}
  });
}

document.querySelectorAll("[data-view-tab]").forEach(b => b.onclick = () => setTab(b.dataset.viewTab));
document.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => {
  curTab = b.dataset.tab; document.querySelectorAll("[data-tab]").forEach(x => x.classList.toggle("active", x === b)); renderTab(filtered[curIdx]);
});
document.getElementById("heroForm").onsubmit = e => { e.preventDefault(); activeQ = document.getElementById("heroQ").value; apply(); };
document.getElementById("heroQ").oninput = e => { activeQ = e.target.value; apply(); };
document.getElementById("clearQ").onclick = () => withVT(() => { activeQ = ""; document.getElementById("heroQ").value = ""; apply(); });
document.getElementById("kindSelect").onchange = e => withVT(() => { usage.value = ""; activeKind = e.target.value; apply(); });
document.getElementById("retailerSelect").onchange = e => withVT(() => { activeRetailer = e.target.value; apply(); });
document.getElementById("subSelect").onchange = e => withVT(() => { activeSub = e.target.value; apply(); });
document.getElementById("sortSelect").onchange = e => withVT(() => { activeSort = e.target.value; apply(); });
document.getElementById("refineBtn").onclick = () => { const p = document.getElementById("refinePanel"); p.hidden = !p.hidden; document.getElementById("refineBtn").setAttribute("aria-expanded", String(!p.hidden)); };
document.getElementById("moreBtn").onclick = () => { shown += PAGE_SIZE; render(false); };
document.getElementById("resetBtn").onclick = () => withVT(() => {
  usage.value = department.value = "";
  activeQ = ""; activeCat = ""; activeKind = ""; activeRetailer = ""; activeSub = ""; activeSort = "diverse";
  document.getElementById("heroQ").value = ""; document.getElementById("kindSelect").value = "";
  document.getElementById("retailerSelect").value = ""; document.getElementById("sortSelect").value = "diverse";
  renderCats(); populateSubs(); apply();
  document.getElementById("catPills").scrollLeft = 0;
});
document.getElementById("exportSavedBtn").onclick = async () => {
  const md = allItems.filter(x => savedSet.has(x.u)).map(x => `- [${x.t}](${x.u}) — ${x.d}`).join("\n");
  try { await navigator.clipboard.writeText(md); toast(`Copied ${savedSet.size} items as Markdown`); } catch (_) {}
};
document.getElementById("exportJsonBtn").onclick = () => {
  const urls = [...savedSet];
  const payload = JSON.stringify({ version: 1, exportedAt: new Date().toISOString(), saved: urls }, null, 2);
  const blob = new Blob([payload], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url; a.download = "products-saved.json";
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  toast(`Exported ${urls.length} saved items`);
};
document.getElementById("importJsonBtn").onclick = () => document.getElementById("importJsonFile").click();
document.getElementById("importJsonFile").onchange = async e => {
  const file = e.target.files && e.target.files[0];
  e.target.value = "";
  if (!file) return;
  try {
    const parsed = JSON.parse(await file.text());
    const list = Array.isArray(parsed) ? parsed : Array.isArray(parsed && parsed.saved) ? parsed.saved : null;
    if (!list) throw new Error("Invalid format");
    const valid = list.filter(u => typeof u === "string" && u.startsWith("https://"));
    valid.forEach(u => savedSet.add(u));
    savePersist(); apply();
    toast(`Imported ${valid.length} items`);
  } catch (_) {
    toast("Invalid JSON bookmark file");
  }
};

const setDens = (mode) => withVT(() => {
  const g = document.getElementById("grid");
  g.classList.toggle("cols2", mode === "2"); g.classList.toggle("list-view", mode === "list");
  ["colCards","col2","col3","colList"].forEach(id => document.getElementById(id).classList.remove("active"));
  document.getElementById(mode === "2" ? "col2" : mode === "list" ? "colList" : "col3").classList.add("active");
  if (mode !== "list") document.getElementById("colCards").classList.add("active");
});
document.getElementById("grid").classList.add("list-view");
document.getElementById("col3").classList.remove("active");
document.getElementById("colList").classList.add("active");
document.getElementById("colCards").onclick = () => setDens("3");
document.getElementById("col2").onclick = () => setDens("2");
document.getElementById("col3").onclick = () => setDens("3");
document.getElementById("colList").onclick = () => setDens("list");
document.getElementById("prevBtn").onclick = () => openDetail(curIdx - 1);
document.getElementById("nextBtn").onclick = () => openDetail(curIdx + 1);
document.getElementById("dClose").onclick = () => document.getElementById("detailModal").close();
document.getElementById("detailModal").onclick = e => { if (e.target.id === "detailModal") e.target.close(); };
document.getElementById("surpriseBtn").onclick = () => openDetail(Math.floor(Math.random() * Math.max(1, filtered.length)));
document.getElementById("cmdBtn").onclick = openCmd;
document.getElementById("mobileCmd").onclick = openCmd;
document.getElementById("cmdModal").onclick = e => { if (e.target.id === "cmdModal") e.target.close(); };
document.getElementById("cmdInput").oninput = e => renderCmd(e.target.value);
document.getElementById("cmdInput").onkeydown = e => {
  if (e.key === "ArrowDown") { e.preventDefault(); cmdSel = Math.min(cmdSel + 1, cmdResults.length - 1); drawCmd(); }
  else if (e.key === "ArrowUp") { e.preventDefault(); cmdSel = Math.max(cmdSel - 1, 0); drawCmd(); }
  else if (e.key === "Enter" && cmdResults[cmdSel]) { e.preventDefault(); document.getElementById("cmdModal").close(); window.open(cmdResults[cmdSel].u, "_blank", "noopener,noreferrer"); }
};

const subM = document.getElementById("submitModal"), subErr = document.getElementById("subErr");
document.getElementById("submitNavBtn").onclick = () => { subErr.hidden = true; subM.showModal(); };
document.getElementById("subClose").onclick = () => subM.close();
subM.onclick = e => { if (e.target === subM) subM.close(); };
function validateSub(fd) {
  const url = (fd.get("url") || "").trim();
  if (!url.startsWith("https://")) return "URL must start with https://";
  const norm = url.replace(/\/+$/, "").replace(/^https:\/\/www\./, "https://").toLowerCase();
  const dup = allItems.find(x => x.u.replace(/\/+$/, "").replace(/^https:\/\/www\./, "https://").toLowerCase() === norm);
  if (dup) return `Already listed in ${dup.c}: ${dup.t}`;
  return "";
}
document.getElementById("subCopyMd").onclick = async () => {
  const fd = new FormData(document.getElementById("subForm"));
  const err = validateSub(fd);
  if (err) { subErr.textContent = err; subErr.hidden = false; return; }
  subErr.hidden = true;
  const md = `- [${fd.get("title")}](${fd.get("url")}) — ${fd.get("desc")}`;
  try { await navigator.clipboard.writeText(md); toast("Copied Markdown entry"); } catch (_) {}
};
document.getElementById("subForm").onsubmit = e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const err = validateSub(fd);
  if (err) { subErr.textContent = err; subErr.hidden = false; return; }
  const title = encodeURIComponent(`[Submit]: ${fd.get("title")}`);
  const body = encodeURIComponent(`- [${fd.get("title")}](${fd.get("url")}) — ${fd.get("desc")}\n\nCategory: ${fd.get("cat")}`);
  window.open(`https://github.com/aamirmanisa/Products/issues/new?template=product-submission.yml&labels=submission&title=${title}&body=${body}`, "_blank", "noopener,noreferrer");
  subM.close();
};

document.addEventListener("keydown", e => {
  const tag = document.activeElement && document.activeElement.tagName;
  const inInput = ["INPUT","TEXTAREA","SELECT"].includes(tag);
  const openDialog = document.querySelector("dialog[open]");
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openCmd(); return; }
  if (openDialog && openDialog.id === "detailModal" && !inInput) {
    if (e.key === "ArrowLeft") { e.preventDefault(); openDetail(curIdx - 1); return; }
    if (e.key === "ArrowRight") { e.preventDefault(); openDetail(curIdx + 1); return; }
  }
  if (inInput || openDialog) return;
  if (e.key === "/") {
    e.preventDefault(); document.getElementById("heroQ").focus();
  } else if (e.key === "?") {
    e.preventDefault();
    const pop = document.getElementById("shortcutsPop");
    if (typeof pop.togglePopover === "function") pop.togglePopover();
    else pop.hidden = !pop.hidden;
  } else if (e.key.toLowerCase() === "r" && !e.metaKey && !e.ctrlKey && !e.altKey) {
    e.preventDefault(); openDetail(Math.floor(Math.random() * Math.max(1, filtered.length)));
  }
});

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("sw.js").then(reg => {
      reg.addEventListener("updatefound", () => {
        const next = reg.installing;
        if (!next) return;
        next.addEventListener("statechange", () => {
          if (next.state === "installed" && navigator.serviceWorker.controller) {
            toast("Update available", "Reload", () => {
              next.postMessage({ type: "SKIP_WAITING" });
            });
          }
        });
      });
    }).catch(() => {});
    let refreshing = false;
    navigator.serviceWorker.addEventListener("controllerchange", () => {
      if (refreshing) return;
      refreshing = true;
      location.reload();
    });
  });
}

fetch("data.json").then(r => r.json()).then(async data => {
  categories = data.categories; allItems = data.items; diverseItems = roundRobin(allItems);
  const idbSaved = await loadSavedFromIDB();
  if (idbSaved && idbSaved.length > 0 && savedSet.size === 0) {
    idbSaved.forEach(u => { if (typeof u === "string") savedSet.add(u); });
  }
  for (const name of [...new Set(allItems.map(x => x.department))].sort()) {
    department.add(new Option(name, name));
  }
  if (allItems.some(x => x.use === "Unclassified")) usage.add(new Option("Unclassified"));
  const brands = allItems.filter(x => x.k === "Brands").length;
  document.getElementById("heroSub").textContent = `${allItems.length.toLocaleString()} entries, including ${brands} brands, across ${categories.length} categories.`;
  savePersist(); readURL(); renderCats(); populateRetailers(); populateSubs(); renderCollections();
  setTab(viewTab, false);
}).catch(() => { document.getElementById("heroSub").textContent = "Failed to load catalog data."; });
