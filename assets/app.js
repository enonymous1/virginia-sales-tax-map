"use strict";

/* Virginia Sales Tax Map
   Data: data/rates.json (generated from data/rates.csv) joined by
   slug to data/map_paths.json (SVG paths precomputed from the
   Census boundary GeoJSON, which stays the canonical download);
   dollar history from data/fiscal_history.json and per-locality
   distributions from data/locality_distributions.json (both
   generated from their CSVs), with matching static fallback text
   in index.html. Generated JSON is columnar ({columns, rows};
   tools/web_format.py) -- tables are indexed by slug and only the
   selected locality's row is materialized. Detail-card counters
   come from the compact data/detail_summary.json; the full layer
   datasets load lazily when a dialog opens (prefetched on button
   hover/focus), so first load/scroll/selection stay cheap. No
   analytics, no external requests beyond those files. */

const THEME_KEY = "virginia-sales-tax-map-theme";
const REGION_LABELS = {
  general: "General rate (no regional/additional tax)",
  "northern-virginia": "Northern Virginia",
  "central-virginia": "Central Virginia",
  "hampton-roads": "Hampton Roads",
  "historic-triangle": "Historic Triangle",
  "additional-local": "Additional local tax localities",
};
const RATE_CLASSES = { "5.3": "rate-53", "6.0": "rate-60", "6.3": "rate-63", "7.0": "rate-70" };
function rateClass(rate) {
  return RATE_CLASSES[rate.toFixed(1)] || "rate-unknown";
}
function exactDollarsHtml(value) {
  const exact = formatDollarsExact(value);
  return `<span class="exact-dollars" tabindex="0" title="${exact}" ` +
    `aria-label="Exact amount ${exact}" data-exact="${exact}" ` +
    `data-short="${formatDollarsShort(value)}">${formatDollarsShort(value)}</span>`;
}
// Exact amounts were hover-only (title=). They are focusable now and
// a tap/click toggles abbreviated <-> exact for touch readers.
document.addEventListener("click", (event) => {
  const el = event.target.closest?.(".exact-dollars");
  if (!el) return;
  el.textContent = el.textContent === el.dataset.exact
    ? el.dataset.short : el.dataset.exact;
});
/* Horizontal scrollers are keyboard tab stops only when they
   actually overflow; otherwise they are dead stops (and the rates
   table scroller was not focusable at all when it did overflow). */
function syncScrollRegions(root = document) {
  root.querySelectorAll(".table-scroll, .flow-scroll").forEach((el) => {
    if (!el.clientWidth) return; // hidden: keep authored tabindex
    const overflow = el.scrollWidth > el.clientWidth + 1 ||
      el.scrollHeight > el.clientHeight + 1;
    if (overflow) {
      el.tabIndex = 0;
      if (!el.getAttribute("role")) el.setAttribute("role", "region");
      if (!el.getAttribute("aria-label")) {
        el.setAttribute("aria-label", "Scrollable table");
      }
    } else {
      el.removeAttribute("tabindex");
    }
  });
}
let scrollRegionTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(scrollRegionTimer);
  scrollRegionTimer = setTimeout(() => syncScrollRegions(), 150);
});
// Respect prefers-reduced-motion for programmatic scrolling.
const scrollBehavior = () =>
  window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
/* External links open in a new tab (so the map stays put); say so
   for screen-reader users. Applied to static links on init and to
   each modal's links when it opens (modal bodies are re-rendered). */
function annotateExternalLinks(root = document) {
  root.querySelectorAll('a[target="_blank"]').forEach((link) => {
    if (link.dataset.newTabNoted) return;
    link.dataset.newTabNoted = "true";
    const note = document.createElement("span");
    note.className = "sr-only";
    note.textContent = " (opens in new tab)";
    link.appendChild(note);
  });
}

const COMPONENTS = [
  ["state_rate", "State tax", "seg-state"],
  ["local_rate", "Local tax", "seg-local"],
  ["regional_rate", "Regional transportation tax", "seg-regional"],
  ["additional_local_rate", "Additional local tax", "seg-additional"],
];

/* ---------- Theme picker: Light / Dark / Auto, Auto default ---------- */
(function initTheme() {
  const button = document.getElementById("theme-button");
  const menu = document.getElementById("theme-menu");
  const current = document.getElementById("theme-current");
  const options = [...menu.querySelectorAll("[data-theme-mode]")];

  function storedMode() {
    try {
      const mode = localStorage.getItem(THEME_KEY);
      return ["light", "dark", "auto"].includes(mode) ? mode : "auto";
    } catch (e) {
      return "auto";
    }
  }
  function apply(mode) {
    // Stored value is the mode, not the resolved theme. Auto removes the
    // attribute so prefers-color-scheme (and live OS changes) govern.
    if (mode === "auto") {
      document.documentElement.removeAttribute("data-theme");
    } else {
      document.documentElement.dataset.theme = mode;
    }
    const label = mode[0].toUpperCase() + mode.slice(1);
    current.textContent = label;
    button.setAttribute("aria-label", `Theme: ${label}`);
    button.title = `Theme: ${label}`;
    document.querySelectorAll("[data-theme-icon]").forEach((icon) => {
      icon.hidden = icon.dataset.themeIcon !== mode;
    });
    options.forEach((option) => {
      const checked = option.dataset.themeMode === mode;
      option.setAttribute("aria-checked", String(checked));
      option.tabIndex = checked ? 0 : -1; // roving tabindex
    });
  }
  apply(storedMode());

  function openMenu(focusChecked) {
    menu.hidden = false;
    button.setAttribute("aria-expanded", "true");
    if (focusChecked) {
      (options.find((o) => o.getAttribute("aria-checked") === "true") ||
        options[0]).focus();
    }
  }
  function closeMenu() {
    menu.hidden = true;
    button.setAttribute("aria-expanded", "false");
  }
  button.addEventListener("click", (event) => {
    if (menu.hidden) {
      // Keyboard activation (Enter/Space, detail 0) moves focus into
      // the menu like a native menu; a mouse click leaves focus put.
      openMenu(event.detail === 0);
    } else {
      closeMenu();
    }
  });
  options.forEach((option) =>
    option.addEventListener("click", () => {
      const mode = option.dataset.themeMode;
      try {
        localStorage.setItem(THEME_KEY, mode);
      } catch (e) { /* storage unavailable: apply for this visit only */ }
      apply(mode);
      closeMenu();
      button.focus();
    })
  );
  document.addEventListener("click", (event) => {
    if (!menu.hidden && !event.target.closest(".theme-picker")) {
      closeMenu();
    }
  });
  document.addEventListener("keydown", (event) => {
    // Only hijack Escape when focus is in the picker; a reader who
    // tabbed away keeps their place (focusout closes the menu).
    if (event.key === "Escape" && !menu.hidden &&
        button.closest(".theme-picker").contains(document.activeElement)) {
      closeMenu();
      button.focus();
    }
  });
  button.closest(".theme-picker").addEventListener("focusout", (event) => {
    if (!event.currentTarget.contains(event.relatedTarget)) closeMenu();
  });
  // Arrow-key navigation within the menu (jpl-dev pattern): Down/Up move
  // between options, Home/End jump to first/last.
  menu.addEventListener("keydown", (event) => {
    const index = options.indexOf(document.activeElement);
    let next = null;
    if (event.key === "ArrowDown") next = options[(index + 1) % options.length];
    else if (event.key === "ArrowUp") next = options[(index - 1 + options.length) % options.length];
    else if (event.key === "Home") next = options[0];
    else if (event.key === "End") next = options[options.length - 1];
    if (event.key === "Tab") { closeMenu(); return; }
    if (next) {
      event.preventDefault();
      options.forEach((o) => { o.tabIndex = o === next ? 0 : -1; });
      next.focus();
    }
  });
  button.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      // Opens the menu if closed; if already open (e.g. after Enter
      // or a mouse click), moves focus in instead of doing nothing.
      openMenu(true);
      if (event.key === "ArrowUp") {
        const checked = options.findIndex(
          (o) => o.getAttribute("aria-checked") === "true");
        options[(checked - 1 + options.length) % options.length].focus();
      }
    }
  });
})();

/* ---------- Map ---------- */
const svg = document.getElementById("map");
const tooltip = document.getElementById("tooltip");
const status = document.getElementById("map-status");
const SVG_NS = "http://www.w3.org/2000/svg";
const VIEW_W = 960;
const VIEW_H = 510;

let localities = [];
let bySlug = new Map();
let pathsBySlug = new Map();
let localityLayer = null; // <g> holding every locality path
let labelLayer = null; // <g> holding region labels, always above paths
let selectedSlug = null;
let compareSlug = null; // second locality in the compare panel
let comparePanelOpen = false;
// Columnar layer tables ({columns, rows, index: slug -> row number})
// once loaded; entry helpers materialize one locality's row on use.
let summaryTable = null; // compact detail counters (detail_summary.json)
let distributionsTable = null;
let schoolsTable = null;
let payrollWages = null; // BLS OEWS statewide wage tiers for payroll panel
let localGovTable = null;
let transportationTable = null;
let transportationExpendedTable = null;
let transportationExpendedData = null; // snapshot metadata
let taxableSalesTable = null;
let generalFundData = null; // statewide, not per-locality
let schoolCapitalTable = null;
let schoolCapitalStatewide = null; // APA/VDOE/additional-tax totals
let regionalAuthoritiesData = null; // HRTAC/NVTA/CVTA/Historic Triangle
let referendaTable = null; // Nov 2026 tracker rows by slug
let referendaData = null;
let mealsLodgingTable = null; // meals+lodging stacking rows by slug
let mapLayer = "rates"; // "rates" (current) | "referenda" (tracker)
let activeRegion = "all";
// Assigned by initCombobox once data loads; selectLocality calls it so
// choosing from the map/index/deep link also closes the dropdown.
let closeLocalityList = () => {};
// Assigned by initCombobox; keeps the clear (×) button's visibility in
// sync whenever selection/text changes outside the combobox.
let syncComboboxClear = () => {};
// Same pair for the compare combobox, assigned by initCompare.
let closeCompareList = () => {};
let syncCompareClear = () => {};

/* ---------- Lazy layer datasets ----------
   The full school/local-government/transportation/distributions
   JSONs (~1 MB decoded together) are only needed inside dialogs,
   so they are fetched on first dialog open -- or prefetched when
   the dialog button is hovered/focused -- instead of on every
   page load. Detail-card counters come from detail_summary.json.
   A failed load clears its promise so the dialog's retry button
   (and the next open) can try again. */
/* ---------- Columnar tables (tools/web_format.py) ----------
   Generated JSON ships {columns, rows} tables (plus an optional
   string dictionary per column) instead of repeating key names
   per row. Tables stay columnar in memory, indexed by slug;
   materializeRow builds the row object for one locality only --
   the dialogs/compare never need all 133 rows as objects. */
function isTable(value) {
  return value && Array.isArray(value.columns) && Array.isArray(value.rows);
}
function decodeCell(value) {
  if (isTable(value)) return value.rows.map((_, i) => materializeRow(value, i));
  if (Array.isArray(value)) return value.map(decodeCell);
  return value;
}
function materializeRow(table, index) {
  const row = {};
  table.columns.forEach((column, i) => {
    let value = table.rows[index][i];
    const dictionary = table.dict && table.dict[i];
    if (dictionary && value !== null) value = dictionary[value];
    value = decodeCell(value);
    const parts = column.split(".");
    let target = row;
    for (const part of parts.slice(0, -1)) target = target[part] ||= {};
    target[parts[parts.length - 1]] = value;
  });
  return row;
}
function indexTable(table) {
  const slugColumn = table.columns.indexOf("slug");
  table.index = new Map(
    table.rows.map((row, i) => [row[slugColumn], i]));
  return table;
}
function tableEntry(table, loc) {
  if (!table) return null;
  const index = table.index.get(loc.slug);
  return index === undefined ? null : materializeRow(table, index);
}
function materializeAll(table) {
  return table.rows.map((_, i) => materializeRow(table, i));
}

const LAYERS = {
  distributions: {
    url: "data/locality_distributions.json",
    apply(payload) { distributionsTable = indexTable(payload.localities); },
  },
  schools: {
    url: "data/school_context.json",
    apply(payload) {
      schoolsTable = indexTable(payload.localities);
      payrollWages = payload.payroll_wages || null;
    },
  },
  localGov: {
    url: "data/local_government.json",
    apply(payload) { localGovTable = indexTable(payload.localities); },
  },
  transportation: {
    url: "data/transportation_projects.json",
    apply(payload) { transportationTable = indexTable(payload.localities); },
  },
  transportationExpended: {
    url: "data/transportation_expended.json",
    apply(payload) {
      transportationExpendedTable = indexTable(payload.localities);
      transportationExpendedData = payload;
    },
  },
  taxableSales: {
    url: "data/taxable_sales.json",
    apply(payload) { taxableSalesTable = indexTable(payload.localities); },
  },
  schoolCapital: {
    url: "data/school_capital.json",
    apply(payload) {
      schoolCapitalTable = indexTable(payload.localities);
      schoolCapitalStatewide = payload.statewide || null;
    },
  },
  regionalAuthorities: {
    url: "data/regional_authorities.json",
    tables: ["authorities"],
    apply(payload) {
      regionalAuthoritiesData = {
        ...payload,
        authorities: materializeAll(payload.authorities),
      };
    },
  },
  referenda: {
    url: "data/referenda_2026.json",
    apply(payload) {
      referendaTable = indexTable(payload.localities);
      referendaData = payload;
    },
  },
  mealsLodging: {
    url: "data/meals_lodging.json",
    apply(payload) { mealsLodgingTable = indexTable(payload.localities); },
  },
  generalFund: {
    url: "data/general_fund.json",
    // Statewide tables, not slug-keyed localities.
    tables: ["functions", "service_areas", "context"],
    apply(payload) {
      generalFundData = {
        ...payload,
        functions: materializeAll(payload.functions),
        service_areas: materializeAll(payload.service_areas),
        context: materializeAll(payload.context),
      };
    },
  },
};
const layerPromises = {};
function loadLayer(name) {
  if (!layerPromises[name]) {
    const layer = LAYERS[name];
    layerPromises[name] = fetch(layer.url)
      .then((response) => {
        if (!response.ok) throw new Error(`${layer.url} ${response.status}`);
        return response.json();
      })
      .then((payload) => {
        const tables = layer.tables || ["localities"];
        if (!tables.every((name) => isTable(payload[name]))) {
          throw new Error(`${layer.url}: missing ${tables.join("/")} table`);
        }
        layer.apply(payload);
      })
      .catch((error) => {
        delete layerPromises[name];
        throw error;
      });
  }
  return layerPromises[name];
}
function loadDistributions() { return loadLayer("distributions"); }
function loadSchools() { return loadLayer("schools"); }
function loadLocalGov() { return loadLayer("localGov"); }
function loadTransportation() { return loadLayer("transportation"); }
function loadTransportationExpended() {
  return loadLayer("transportationExpended");
}
function loadTaxableSales() { return loadLayer("taxableSales"); }
function loadGeneralFund() { return loadLayer("generalFund"); }
function loadSchoolCapital() { return loadLayer("schoolCapital"); }
function loadRegionalAuthorities() {
  return loadLayer("regionalAuthorities");
}
function loadReferenda() { return loadLayer("referenda"); }
function loadMealsLodging() { return loadLayer("mealsLodging"); }
function prefetchLayers(names) {
  for (const name of names) loadLayer(name).catch(() => {});
}
function summaryEntry(loc) {
  return tableEntry(summaryTable, loc);
}

let bboxBySlug = new Map(); // slug -> [minX, minY, maxX, maxY] viewBox units
let regionBounds = {}; // region -> union bbox of member localities
let mapRovingSlug = null; // the one map path in the tab order
function setMapRoving(slug) {
  mapRovingSlug = slug;
  for (const [pathSlug, path] of pathsBySlug) {
    path.setAttribute("tabindex", pathSlug === slug ? "0" : "-1");
  }
}
function sortedLocalities() {
  return [...localities].sort((a, b) =>
    a.locality.localeCompare(b.locality));
}
let fullView = null; // {x, y, w, h} in projected units
let view = null;

function unionBounds(bboxes) {
  return [
    Math.min(...bboxes.map((b) => b[0])),
    Math.min(...bboxes.map((b) => b[1])),
    Math.max(...bboxes.map((b) => b[2])),
    Math.max(...bboxes.map((b) => b[3])),
  ];
}

function clampView() {
  if (!fullView || !view) return;
  view.w = Math.min(fullView.w, Math.max(fullView.w / 40, view.w));
  view.h = view.w * (VIEW_H / VIEW_W);
  if (view.w >= fullView.w - 0.01) {
    view.x = fullView.x;
    view.y = fullView.y;
    return;
  }
  // Keep at least 60% of the viewport over the state: panning can
  // never strand the reader on a blank card.
  view.x = Math.min(fullView.x + fullView.w - view.w * 0.6,
    Math.max(fullView.x - view.w * 0.4, view.x));
  view.y = Math.min(fullView.y + fullView.h - view.h * 0.6,
    Math.max(fullView.y - view.h * 0.4, view.y));
}
function applyView() {
  clampView();
  svg.setAttribute("viewBox", `${view.x} ${view.y} ${view.w} ${view.h}`);
  const zoomIn = document.getElementById("zoom-in");
  const zoomOut = document.getElementById("zoom-out");
  const zoomReset = document.getElementById("zoom-reset");
  if (zoomIn && fullView) {
    zoomIn.disabled = view.w <= fullView.w / 40 + 0.01;
    const atFull = view.w >= fullView.w - 0.01 &&
      Math.abs(view.x - fullView.x) < 0.01;
    zoomOut.disabled = atFull;
    zoomReset.disabled = atFull;
  }
}
function panToLocality(slug) {
  const bbox = bboxBySlug.get(slug);
  if (!bbox || !view) return;
  const cx = (bbox[0] + bbox[2]) / 2;
  const cy = (bbox[1] + bbox[3]) / 2;
  if (cx >= view.x && cx <= view.x + view.w &&
      cy >= view.y && cy <= view.y + view.h) return;
  view = { ...view, x: cx - view.w / 2, y: cy - view.h / 2 };
  applyView();
}

function zoomToBounds(bounds, padFraction = 0.08) {
  const [minX, minY, maxX, maxY] = bounds;
  const bw = maxX - minX;
  const bh = maxY - minY;
  const scale = Math.min(VIEW_W / bw, VIEW_H / bh) * (1 - padFraction);
  const w = VIEW_W / scale;
  const h = VIEW_H / scale;
  view = {
    x: (minX + maxX) / 2 - w / 2,
    y: (minY + maxY) / 2 - h / 2,
    w, h,
  };
  applyView();
}

function zoomBy(factor, centerX = null, centerY = null) {
  const cx = centerX === null ? view.x + view.w / 2 : centerX;
  const cy = centerY === null ? view.y + view.h / 2 : centerY;
  const minW = fullView.w / 40;
  const w = Math.min(fullView.w, Math.max(minW, view.w * factor));
  const h = w * (VIEW_H / VIEW_W);
  view = {
    x: cx - ((cx - view.x) / view.w) * w,
    y: cy - ((cy - view.y) / view.h) * h,
    w, h,
  };
  applyView();
}

function formatRate(rate) {
  return `${rate.toFixed(1)}%`;
}

function renderLegend() {
  const counts = {};
  for (const loc of localities) {
    const key = loc.combined_rate.toFixed(1);
    counts[key] = (counts[key] || 0) + 1;
  }
  const rates = [...new Set([...Object.keys(RATE_CLASSES),
    ...Object.keys(counts)])].sort((a, b) => Number(a) - Number(b));
  document.getElementById("legend").innerHTML = rates
    .map(
      (rate) =>
        `<span class="legend-item"><span class="swatch swatch-${RATE_CLASSES[rate] ? rate.replace(".", "") : "unknown"}" aria-hidden="true"></span>` +
        `${rate}% (${counts[rate] || 0})</span>`
    )
    .join("");
}

function renderMap(pathsPayload) {
  // Path strings and bounding boxes are precomputed at build time
  // (tools/map_paths.py) in this 960x510 viewBox space.
  const slugCol = pathsPayload.columns.indexOf("slug");
  const dCol = pathsPayload.columns.indexOf("d");
  const bboxCol = pathsPayload.columns.indexOf("bbox");
  // Dedicated layers, in paint order: locality fills/highlights first,
  // region labels last so label text is never covered by a polygon.
  // Selection raises a path only within localityLayer (see
  // selectLocality), so it can never cross above the labels.
  localityLayer = document.createElementNS(SVG_NS, "g");
  localityLayer.classList.add("locality-layer");
  labelLayer = document.createElementNS(SVG_NS, "g");
  labelLayer.classList.add("region-label-layer");
  labelLayer.setAttribute("aria-hidden", "true");
  const fragment = document.createDocumentFragment();
  for (const row of pathsPayload.rows) {
    const loc = bySlug.get(row[slugCol]);
    if (!loc) continue;
    bboxBySlug.set(loc.slug, row[bboxCol]);
    const path = document.createElementNS(SVG_NS, "path");
    path.setAttribute("d", row[dCol]);
    path.setAttribute("fill", `var(--${rateClass(loc.combined_rate)})`);
    path.setAttribute("fill-rule", "evenodd");
    path.classList.add("locality");
    path.dataset.slug = loc.slug;
    path.dataset.region = loc.region;
    // Roving tabindex: one tab stop for the whole map, arrows move
    // between localities (see keydown below). 133 tab stops would
    // bury everything below the map for keyboard users.
    path.setAttribute("tabindex", "-1");
    path.setAttribute("role", "button");
    path.setAttribute("aria-pressed", "false");
    path.setAttribute(
      "aria-label",
      `${loc.locality}: ${formatRate(loc.combined_rate)} combined sales tax`
    );
    const title = document.createElementNS(SVG_NS, "title");
    title.textContent = `${loc.locality} — ${formatRate(loc.combined_rate)}`;
    path.appendChild(title);
    path.addEventListener("click", () => selectLocality(loc.slug));
    path.addEventListener("focus", () => setMapRoving(loc.slug));
    path.addEventListener("keydown", (event) => {
      const ordered = sortedLocalities();
      const at = ordered.findIndex((l) => l.slug === loc.slug);
      let next = null;
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectLocality(loc.slug, { focusDetail: true });
        return;
      } else if (event.key === "ArrowRight" || event.key === "ArrowDown") {
        next = ordered[(at + 1) % ordered.length];
      } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
        next = ordered[(at - 1 + ordered.length) % ordered.length];
      } else if (event.key === "PageDown") {
        next = ordered[Math.min(at + 10, ordered.length - 1)];
      } else if (event.key === "PageUp") {
        next = ordered[Math.max(at - 10, 0)];
      } else if (event.key === "Home") {
        next = ordered[0];
      } else if (event.key === "End") {
        next = ordered[ordered.length - 1];
      }
      if (next) {
        event.preventDefault();
        setMapRoving(next.slug);
        panToLocality(next.slug);
        pathsBySlug.get(next.slug)?.focus();
      }
    });
    path.addEventListener("mousemove", (event) => showTooltip(event, loc));
    path.addEventListener("mouseleave", () => { tooltip.hidden = true; });
    pathsBySlug.set(loc.slug, path);
    fragment.appendChild(path);
  }
  localityLayer.appendChild(fragment);
  svg.appendChild(localityLayer);

  // Region bounds (for chip zoom) and labels at each region's
  // union-bbox center.
  regionBounds = {};
  for (const loc of localities) {
    const bbox = bboxBySlug.get(loc.slug);
    if (!bbox) continue;
    regionBounds[loc.region] = regionBounds[loc.region]
      ? unionBounds([regionBounds[loc.region], bbox])
      : bbox;
  }
  const labelRegions = ["northern-virginia", "central-virginia", "hampton-roads", "historic-triangle"];
  for (const region of labelRegions) {
    const b = regionBounds[region];
    if (!b) continue;
    const text = document.createElementNS(SVG_NS, "text");
    text.setAttribute("x", ((b[0] + b[2]) / 2).toFixed(1));
    text.setAttribute("y", ((b[1] + b[3]) / 2).toFixed(1));
    text.setAttribute("text-anchor", "middle");
    text.classList.add("region-label");
    text.textContent = REGION_LABELS[region];
    labelLayer.appendChild(text);
  }
  // Labels paint above every locality fill, highlight, and dimming.
  // (.region-label sets pointer-events: none, so they never block a
  // click; the HTML tooltip is a sibling overlay with z-index, so it
  // stays above the labels.)
  svg.appendChild(labelLayer);
  const firstLocality = sortedLocalities()[0];
  if (firstLocality) setMapRoving(firstLocality.slug);

  fullView = { x: 0, y: 0, w: VIEW_W, h: VIEW_H };
  view = { ...fullView };
  applyView();
  status.remove();
}

function showTooltip(event, loc) {
  const wrap = document.getElementById("map-wrap").getBoundingClientRect();
  tooltip.textContent = mapLayer === "referenda"
    ? `${loc.locality} — ${referendumLabel(loc)}`
    : `${loc.locality} — ${formatRate(loc.combined_rate)}`;
  tooltip.style.left = `${event.clientX - wrap.left}px`;
  tooltip.style.top = `${event.clientY - wrap.top}px`;
  tooltip.hidden = false;
}

function additionalLabel(loc) {
  if (loc.region === "historic-triangle") return "Historic Triangle tax";
  if (loc.region === "additional-local") return "Additional local tax (schools)";
  return "Additional local tax";
}


/* ---------- What the selected locality received (Table 4.3) ---------- */
function formatDollars(value) {
  return `$${Math.round(value).toLocaleString("en-US")}`;
}

function formatDollarsExact(value) {
  return `$${value.toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function formatDollarsShort(value) {
  const sign = value < 0 ? "-" : "";
  const abs = Math.abs(value);
  if (abs >= 999_950_000) return `${sign}$${(abs / 1e9).toFixed(2)}B`;
  if (abs >= 999_500) return `${sign}$${(abs / 1e6).toFixed(1)}M`;
  if (abs >= 1e3) return `${sign}$${Math.round(abs / 1e3)}k`;
  return formatDollars(value);
}

function receivedCell(value) {
  return `<td>${exactDollarsHtml(value)}</td>`;
}


function trendText(firstYear, first, lastYear, last) {
  const pct = first ? ((last - first) / first) * 100 : 0;
  const sign = pct > 0 ? "+" : "";
  return `${sign}${pct.toFixed(1)}% from FY${firstYear} to FY${lastYear}`;
}

function sparkPoints(values, width, height, padX, padTop, padBottom, max) {
  const innerW = width - padX * 2;
  const innerH = height - padTop - padBottom;
  return values.map((value, i) => [
    padX + (values.length === 1 ? innerW / 2 : (i / (values.length - 1)) * innerW),
    padTop + innerH - (max ? (value / max) * innerH : 0),
  ]);
}

function pointsAttr(points) {
  return points.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
}

/* Small total-received sparkline in the detail strip, from the
   compact summary's yearly totals (no full dataset needed). */
function renderReceivedSpark(loc, fiscalYear, yearlyTotals) {
  const figure = document.getElementById("received-spark");
  if (!Array.isArray(yearlyTotals) || yearlyTotals.length < 2) {
    figure.hidden = true;
    figure.innerHTML = "";
    return;
  }
  const firstYear = fiscalYear - yearlyTotals.length + 1;
  const first = yearlyTotals[0];
  const last = yearlyTotals[yearlyTotals.length - 1];
  const width = 220;
  const height = 44;
  const max = Math.max(...yearlyTotals) * 1.08;
  const points = sparkPoints(yearlyTotals, width, height, 4, 4, 4, max);
  const area =
    `M${points[0][0].toFixed(1)},${height - 2} ` +
    points.map(([x, y]) => `L${x.toFixed(1)},${y.toFixed(1)}`).join(" ") +
    ` L${points[points.length - 1][0].toFixed(1)},${height - 2} Z`;
  const trend = trendText(firstYear, first, fiscalYear, last);
  figure.innerHTML =
    `<svg viewBox="0 0 ${width} ${height}" role="img" ` +
    `aria-label="Total received trend for ${escapeHtml(loc.locality)}: ` +
    `${formatDollarsShort(first)} in FY${firstYear} to ` +
    `${formatDollarsShort(last)} in FY${fiscalYear}, ${trend}.">` +
    `<path class="spark-area" d="${area}"></path>` +
    `<polyline class="spark-total" fill="none" stroke-width="2.5" ` +
    `stroke-linejoin="round" stroke-linecap="round" ` +
    `points="${pointsAttr(points)}"></polyline>` +
    points
      .map(
        ([x, y]) =>
          `<circle class="spark-dot-total" cx="${x.toFixed(1)}" ` +
          `cy="${y.toFixed(1)}" r="2.6"></circle>`
      )
      .join("") +
    `</svg>` +
    `<figcaption>Total received FY${firstYear} ${formatDollarsShort(first)}` +
    ` → FY${fiscalYear} ${formatDollarsShort(last)} (${trend.split(" from ")[0]})` +
    `</figcaption>`;
  figure.hidden = false;
}

/* Full history chart in the modal: total (area) plus the education
   and local streams, zero baseline so the trend is not exaggerated.
   The table below it is the text equivalent. */
function renderHistoryChart(loc, years) {
  const figure = document.getElementById("history-chart");
  if (!years || years.length < 2) {
    figure.hidden = true;
    figure.innerHTML = "";
    return;
  }
  const series = [
    ["total", "Total", years.map((y) => y.education_return + y.local_option)],
    ["education", "Education", years.map((y) => y.education_return)],
    ["local", "Local", years.map((y) => y.local_option)],
  ];
  const width = 640;
  const height = 240;
  const padLeft = 24;
  const padRight = 118;
  const padTop = 18;
  const padBottom = 30;
  const max = Math.max(...series[0][2]) * 1.12;
  const plotW = width - padLeft - padRight;
  const plotH = height - padTop - padBottom;
  const xy = (values) =>
    values.map((value, i) => [
      padLeft + (i / (values.length - 1)) * plotW,
      padTop + plotH - (value / max) * plotH,
    ]);
  const totals = series[0][2];
  const minTotal = Math.min(...totals);
  const maxTotal = Math.max(...totals);
  const minYear = years[totals.indexOf(minTotal)].fiscal_year;
  const maxYear = years[totals.indexOf(maxTotal)].fiscal_year;
  const firstYear = years[0].fiscal_year;
  const lastYear = years[years.length - 1].fiscal_year;
  const trend = trendText(firstYear, totals[0], lastYear, totals[totals.length - 1]);
  const baselineY = padTop + plotH;
  let svg =
    `<svg viewBox="0 0 ${width} ${height}" role="img" ` +
    `aria-label="Chart of dollars received by ${escapeHtml(loc.locality)}, ` +
    `FY${firstYear} to FY${lastYear}. Total ${formatDollarsShort(totals[0])} ` +
    `to ${formatDollarsShort(totals[totals.length - 1])}, ${trend}; ` +
    `lowest total ${formatDollarsShort(minTotal)} in FY${minYear}, ` +
    `highest ${formatDollarsShort(maxTotal)} in FY${maxYear}. ` +
    `Education return and local option lines are in the table below.">`;
  svg +=
    `<line class="spark-grid" x1="${padLeft}" y1="${baselineY}" ` +
    `x2="${padLeft + plotW}" y2="${baselineY}"></line>`;
  const totalPoints = xy(totals);
  svg +=
    `<path class="spark-area" d="M${totalPoints[0][0].toFixed(1)},${baselineY} ` +
    totalPoints.map(([x, y]) => `L${x.toFixed(1)},${y.toFixed(1)}`).join(" ") +
    ` L${totalPoints[totalPoints.length - 1][0].toFixed(1)},${baselineY} Z"></path>`;
  // Endpoint labels can collide when streams end close together
  // (education/local often do); spread them to >=16px apart.
  const labelY = {};
  series
    .map(([key, , values]) => [key, xy(values)[values.length - 1][1]])
    .sort((a, b) => a[1] - b[1])
    .forEach(([key, y], i, sorted) => {
      labelY[key] =
        i === 0 ? y : Math.max(y, labelY[sorted[i - 1][0]] + 16);
    });
  for (const [key, label, values] of series) {
    const points = xy(values);
    svg +=
      `<polyline class="spark-${key}" fill="none" ` +
      `stroke-width="${key === "total" ? 3 : 2}" stroke-linejoin="round" ` +
      `stroke-linecap="round" points="${pointsAttr(points)}"></polyline>`;
    svg += points
      .map(
        ([x, y]) =>
          `<circle class="spark-dot-${key}" cx="${x.toFixed(1)}" ` +
          `cy="${y.toFixed(1)}" r="${key === "total" ? 3.4 : 2.8}"></circle>`
      )
      .join("");
    const [endX, endY] = points[points.length - 1];
    svg +=
      `<text class="spark-label spark-label-strong" x="${(endX + 8).toFixed(1)}" ` +
      `y="${(labelY[key] + 4).toFixed(1)}">${label} ` +
      `${formatDollarsShort(values[values.length - 1])}</text>`;
    const [startX, startY] = points[0];
    if (key === "total") {
      svg +=
        `<text class="spark-label" x="${startX.toFixed(1)}" ` +
        `y="${(startY - 8).toFixed(1)}">${formatDollarsShort(values[0])}</text>`;
    }
  }
  years.forEach((year, i) => {
    const x = padLeft + (i / (years.length - 1)) * plotW;
    svg +=
      `<text class="spark-label" text-anchor="middle" x="${x.toFixed(1)}" ` +
      `y="${height - 8}">FY${String(year.fiscal_year).slice(2)}</text>`;
  });
  svg += "</svg>";
  figure.innerHTML =
    `<ul class="history-legend">` +
    `<li>Total</li><li class="legend-education">Education return</li>` +
    `<li class="legend-local">Local option</li></ul>` +
    svg +
    `<figcaption>Total ranged from ${formatDollarsShort(minTotal)} ` +
    `(FY${minYear}) to ${formatDollarsShort(maxTotal)} (FY${maxYear}) — ` +
    `${trend}. Zero baseline; exact amounts in the table below.</figcaption>`;
  figure.hidden = false;
}

function renderReceived(loc) {
  // Counters from the compact summary; the FY history table renders
  // in renderHistoryModal when the dialog opens (full dataset).
  const section = document.getElementById("detail-received");
  const summary = summaryEntry(loc);
  if (!summary || !summary.received) {
    section.hidden = true;
    return;
  }
  const [fiscalYear, educationReturn, localOption, , , yearlyTotals] =
    summary.received;
  document.getElementById("received-title").textContent =
    `What ${loc.locality} received`;
  // Headline aggregates abbreviated like every other layer
  // ($61.4M, not $61,373,370 beside $777.2M); exact in title/label.
  const setReceived = (id, value) => {
    const el = document.getElementById(id);
    el.textContent = formatDollarsShort(value);
    el.title = formatDollarsExact(value);
    el.setAttribute("aria-label", `Exact amount ${formatDollarsExact(value)}`);
    el.tabIndex = 0;
    el.classList.add("exact-dollars");
    el.dataset.exact = formatDollarsExact(value);
    el.dataset.short = formatDollarsShort(value);
  };
  setReceived("received-total", educationReturn + localOption);
  document.getElementById("received-total-label").textContent =
    `in FY${fiscalYear}`;
  setReceived("received-education", educationReturn);
  setReceived("received-local", localOption);
  renderReceivedSpark(loc, fiscalYear, yearlyTotals);
  section.hidden = false;
}

function renderHistoryModal(loc) {
  document.getElementById("history-modal-title").textContent =
    `${loc.locality} — history & how this works`;
  const entry = tableEntry(distributionsTable, loc);
  if (!entry || !Array.isArray(entry.years) || entry.years.length === 0) {
    document.getElementById("received-history").innerHTML = "";
    renderHistoryChart(loc, []);
    return;
  }
  const years = [...entry.years].sort((a, b) => a.fiscal_year - b.fiscal_year);
  renderHistoryChart(loc, years);
  document.getElementById("received-history").innerHTML = years
    .map(
      (year) =>
        `<tr><th scope="row">FY${year.fiscal_year}</th>` +
        receivedCell(year.education_return) +
        receivedCell(year.local_option) +
        receivedCell(year.education_return + year.local_option) +
        `</tr>`
    )
    .join("");
  const sum = (field) => years.reduce((total, year) => total + year[field], 0);
  document.getElementById("received-five-year-label").textContent =
    `${years.length}-year total`;
  const setShort = (id, value) => {
    const cell = document.getElementById(id);
    const exact = formatDollarsExact(value);
    cell.textContent = formatDollarsShort(value);
    cell.innerHTML = exactDollarsHtml(value);
  };
  setShort("received-five-year-education", sum("education_return"));
  setShort("received-five-year-local", sum("local_option"));
  setShort(
    "received-five-year-total",
    sum("education_return") + sum("local_option")
  );
}


/* ---------- School-division context (VDOE FY2025 + NCES CCD) ----------
   Counters in the detail card; the full picture (spending mix,
   illustrative allocation, staff, meal eligibility) in a modal so
   the card stays compact. The education return is pooled in the
   division budget: the allocation table spreads it in the division's
   actual spending proportions and is labeled illustrative. */
const SPEND_LABELS = [
  ["spend_instruction", "Instruction"],
  ["spend_operations_maintenance", "Operations & maintenance"],
  ["spend_pupil_transportation", "Pupil transportation"],
  ["spend_food_services", "School food services"],
  ["spend_administration", "Administration"],
  ["spend_attendance_health", "Attendance & health"],
  ["spend_facilities", "Facilities (capital)"],
  ["spend_debt_service", "Debt service & transfers"],
  ["spend_prekindergarten", "Pre-kindergarten"],
  ["spend_other_programs", "Other programs"],
  ["spend_summer_school", "Summer school"],
  ["spend_adult_education", "Adult education"],
  ["spend_contingency", "Contingency reserve"],
];
const SPEND_COLORS = [
  "#4e79a7", "#59a14f", "#f28e2b", "#e15759", "#b07aa1", "#76b7b2",
  "#edc948", "#9c755f", "#ff9da7", "#bab0ac", "#86bcb6", "#d37295",
  "#8cd17d",
];

function formatCount(value) {
  return Math.round(value).toLocaleString("en-US");
}

function formatFte(value) {
  return value.toLocaleString("en-US", { maximumFractionDigits: 0 });
}

function schoolEntry(loc) {
  return tableEntry(schoolsTable, loc);
}

function renderSchools(loc) {
  const counters = document.getElementById("school-counters");
  const button = document.getElementById("school-button");
  const summary = summaryEntry(loc);
  if (!summary || !summary.schools) {
    counters.hidden = true;
    button.hidden = true;
    return;
  }
  const [schools, adm, teachersFte] = summary.schools;
  const parts = [`${formatCount(schools)} schools`];
  if (adm) parts.push(`${formatCount(adm)} students`);
  if (teachersFte) parts.push(`${formatFte(teachersFte)} teachers`);
  counters.textContent = parts.join(" · ");
  counters.hidden = false;
  button.hidden = false;
}

function latestEducationReturn(loc) {
  const entry = tableEntry(distributionsTable, loc);
  if (!entry || !entry.years.length) return null;
  const years = [...entry.years].sort((a, b) => a.fiscal_year - b.fiscal_year);
  return years[years.length - 1];
}


/* ---------- School capital + debt (APA vs VDOE) ----------
   Two views of school capital money, shown side by side and never
   summed: APA locality books (education capital + education debt
   service, 123 of 133 localities reported) and VDOE division books
   (facilities + division-paid debt, 130 of 131 divisions; 46 report
   zero debt because the locality pays it directly). The headline
   per-pupil figure is APA capital+debt over division ADM, own
   division only. Capital is lumpy -- one year is a snapshot. The
   eight additional-1%-tax localities also get a profile: cumulative
   collections through FY2025, referendum/expiry, projects; exact
   FY2025 collections are not open data except Pittsylvania. */
function schoolCapitalEntry(loc) {
  return tableEntry(schoolCapitalTable, loc);
}

function formatDateLong(iso) {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day)).toLocaleDateString(
    "en-US", { year: "numeric", month: "long", day: "numeric",
      timeZone: "UTC" });
}

function renderSchoolCapitalSection(loc) {
  const cap = schoolCapitalEntry(loc);
  const sw = schoolCapitalStatewide;
  if (!cap || !sw) return "";
  let html = `<h3>School capital &amp; debt (FY${cap.fiscal_year})</h3>`;
  if (cap.apa_status === "reported") {
    html += `<p><strong>${formatDollarsShort(cap.apa_total)}</strong> ` +
      `on the locality's books` +
      (cap.apa_per_pupil !== null
        ? ` — <strong>${formatDollars(cap.apa_per_pupil)} per pupil</strong>`
        : "") +
      `: ${exactDollarsHtml(cap.apa_education_capital)} education ` +
      `capital + ${exactDollarsHtml(cap.apa_education_debt_service)} ` +
      `education debt service (Auditor of Public Accounts).</p>`;
    if (cap.apa_per_pupil === null) {
      html += `<p class="school-note">No per-pupil figure: ` +
        `${escapeHtml(cap.division_name)} is a shared division, so its ` +
        `students cover both localities.</p>`;
    }
  } else {
    html += `<p>${loc.locality} had not reported FY${cap.fiscal_year} ` +
      `figures to the Auditor of Public Accounts, so locality-books ` +
      `capital and debt are unavailable — missing, never as zero.</p>`;
  }
  if (cap.vdoe_facilities !== null) {
    html += `<p>On the division's books (VDOE), ` +
      `${escapeHtml(cap.division_name)} spent ` +
      `${exactDollarsHtml(cap.vdoe_facilities)} on facilities and ` +
      `${exactDollarsHtml(cap.vdoe_debt_service)} on debt service` +
      (cap.vdoe_debt_service === 0
        ? ` — zero usually means the locality pays school debt ` +
          `directly (${sw.vdoe_zero_debt_divisions} of ` +
          `${sw.vdoe_reported_divisions} divisions report zero)`
        : "") + `.</p>`;
  } else {
    html += `<p>The division did not submit FY${cap.fiscal_year} ` +
      `finance tables to VDOE; facilities/debt are unavailable.</p>`;
  }
  html += `<p class="school-note"><strong>Two views, never added ` +
    `together:</strong> locality-books (APA) and division-books ` +
    `(VDOE) figures overlap — a locality-funded project can appear ` +
    `in both, and debt sits on whichever books pay it. Statewide: ` +
    `${sw.apa_reported_localities} reporting localities, ` +
    `${formatDollarsShort(sw.apa_education_capital)} capital + ` +
    `${formatDollarsShort(sw.apa_education_debt_service)} debt ` +
    `service (${sw.apa_not_reported_localities} not reported); ` +
    `${sw.vdoe_reported_divisions} reporting divisions, ` +
    `${formatDollarsShort(sw.vdoe_facilities)} facilities + ` +
    `${formatDollarsShort(sw.vdoe_debt_service)} division-paid ` +
    `debt. Capital is lumpy: one year is a snapshot of a building ` +
    `cycle, not steady effort.</p>`;
  if (cap.cumulative_through_fy2025 !== null) {
    html += `<h3>Additional 1% school tax profile</h3>` +
      `<p>${loc.locality} levies the additional <strong>1.0% tax ` +
      `restricted to school construction/renovation capital</strong> ` +
      `(incl. bond costs; not on groceries/hygiene). Approved ` +
      `${formatDateLong(cap.referendum_date)}, effective ` +
      `${formatDateLong(cap.additional_effective)}, expires ` +
      `${formatDateLong(cap.referendum_expiry)} ` +
      `(${escapeHtml(cap.expiry_basis)}).</p>` +
      `<p>Collected <strong>` +
      `${exactDollarsHtml(cap.cumulative_through_fy2025)}</strong> ` +
      `cumulatively FY${cap.first_collection_fy}–FY${cap.fiscal_year} ` +
      `— one of ${sw.additional_localities} levying localities ` +
      `(${formatDollarsShort(sw.additional_cumulative_through_fy2025)} ` +
      `together through FY${cap.fiscal_year}).</p>` +
      (cap.fy2025_collections !== null
        ? `<p>Exact FY${cap.fiscal_year} collections: <strong>` +
          `${formatDollarsExact(cap.fy2025_collections)}</strong> ` +
          `(${escapeHtml(cap.fy2025_collections_source)}).</p>`
        : `<p class="school-note">Exact FY${cap.fiscal_year} ` +
          `collections here are not published as open data (the ` +
          `cumulative state figures came from a records request), ` +
          `so no single-year figure is estimated.</p>`) +
      `<p><strong>Projects:</strong> ${escapeHtml(cap.projects)}</p>` +
      (cap.notes
        ? `<p class="school-note">${escapeHtml(cap.notes)}</p>` : "") +
      `<p class="school-note">Cumulative: Virginia Tax records via ` +
      `the Virginia Mercury; <a href="${escapeHtml(cap.referendum_source_url)}" target="_blank" rel="noopener noreferrer">referendum/ordinance record</a>; ` +
      `<a href="data/school_capital.csv">school_capital.csv</a>.</p>`;
  }
  return html;
}

function renderSchoolModal(loc, entry) {
  const d = entry.division;
  document.getElementById("school-modal-title").textContent =
    `${loc.locality} — schools & spending`;
  const body = document.getElementById("school-modal-body");
  const education = latestEducationReturn(loc);
  const share = d.sales_tax_per_pupil && d.total_operations_per_pupil
    ? (100 * d.sales_tax_per_pupil / d.total_operations_per_pupil).toFixed(1)
    : null;

  const counter = (label, value) =>
    value === null || value === undefined
      ? ""
      : `<div><dt>${label}</dt><dd>${value}</dd></div>`;
  const totalStaff = d.total_instructional_positions && d.support_positions
    ? d.total_instructional_positions + d.support_positions
    : null;
  let html = `<p class="school-division-name">${escapeHtml(d.division_name)}` +
    (entry.relationship === "own" ? "" : " (shared division)") +
    ` · FY${d.fiscal_year}</p>`;
  if (entry.note) html += `<p class="school-note">${escapeHtml(entry.note)}</p>`;
  html += `<dl class="school-counters-grid">` +
    counter("Schools", formatCount(d.schools)) +
    counter("Students (average daily membership)", d.adm ? formatCount(d.adm) : null) +
    counter("Teachers (FTE)", d.teachers_fte ? formatFte(d.teachers_fte) : null) +
    counter("Total staff positions", totalStaff ? formatFte(totalStaff) : null) +
    counter("Avg teacher salary",
      d.avg_teacher_salary ? formatDollars(d.avg_teacher_salary) : null) +
    counter("Free/reduced-price meals",
      d.free_reduced_pct !== null
        ? `${d.free_reduced_pct.toFixed(1)}% eligible` : null) +
    `</dl>`;

  html += `<h3>Sales tax in the school budget</h3><p>` +
    `The division received <strong>${formatDollars(d.sales_tax_receipts)}</strong> ` +
    `from state sales tax in FY${d.fiscal_year} — the 1% education return ` +
    `plus a further ⅛% for Standards of Quality — which is ` +
    `<strong>${formatDollars(d.sales_tax_per_pupil)} per pupil</strong>` +
    (share ? `, about <strong>${share}%</strong> of its ` +
      `${formatDollars(d.total_operations_per_pupil)} per-pupil operating ` +
      `spending` : "") +
    `. The rest per pupil: local ${formatDollars(d.local_per_pupil)}, ` +
    `state ${formatDollars(d.state_per_pupil)}, ` +
    `federal ${formatDollars(d.federal_per_pupil)}.</p>`;

  if (d.total_disbursements) {
    const rows = SPEND_LABELS
      .map(([field, label], i) => ({
        label, color: SPEND_COLORS[i], amount: d[field] || 0,
      }))
      .filter((row) => row.amount > 0)
      .sort((a, b) => b.amount - a.amount);
    html += `<h3>Where the division's money went</h3>` +
      `<div class="stack school-stack" aria-hidden="true">` +
      rows.map((row) =>
        `<span style="width:${(100 * row.amount / d.total_disbursements).toFixed(2)}%;background:${row.color}"></span>`
      ).join("") + `</div>` +
      `<div class="table-scroll" tabindex="0" role="region" aria-label="Division spending by function"><table class="breakdown school-spend">` +
      `<thead><tr><th scope="col">Function</th><th scope="col">Spent</th>` +
      `<th scope="col">Share</th>` +
      (education
        ? `<th scope="col">Illustrative share of the ` +
          `${formatDollarsShort(education.education_return)} education return</th>`
        : "") +
      `</tr></thead><tbody>` +
      rows.map((row) => {
        const pct = 100 * row.amount / d.total_disbursements;
        return `<tr><td><span class="swatch" style="background:${row.color}"></span>${row.label}</td>` +
          `<td>${exactDollarsHtml(row.amount)}</td>` +
          `<td>${pct.toFixed(1)}%</td>` +
          (education
            ? `<td>${formatDollarsShort(education.education_return * pct / 100)}</td>`
            : "") +
          `</tr>`;
      }).join("") +
      `</tbody><tfoot><tr><th scope="row">Total disbursements</th>` +
      `<td>${formatDollarsShort(d.total_disbursements)}</td><td>100%</td>` +
      (education
        ? `<td>${formatDollarsShort(education.education_return)}</td>` : "") +
      `</tr></tfoot></table></div>` +
      `<p class="school-note"><strong>Illustrative, not earmarked:</strong> ` +
      `the education return is pooled in the division budget, so no ` +
      `specific sales-tax dollar can be traced to a specific teacher, ` +
      `bus, or meal. The last column simply spreads ` +
      `${loc.locality}'s FY${education ? education.fiscal_year : d.fiscal_year} ` +
      `education return in the same proportions the division actually spent.</p>`;
  } else if (d.notes) {
    html += `<p class="school-note">${escapeHtml(d.notes)}</p>`;
  }

  /* Payroll estimate: positions x average pay, two labeled tiers.
     Instructional roles use the division's own average salaries
     (VDOE Table 19, salary_field per role); transportation and
     operations trades use BLS OEWS Virginia statewide mean wages
     (May 2025) from data/school_context.json — statewide proxies,
     not division pay. Base pay before benefits; remainder is shown,
     not allocated. */
  if (payrollWages && d.total_disbursements && d.teachers_fte) {
    const rows = payrollWages.roles
      .map((role) => {
        const positions = d[role.field];
        const pay = role.tier === "division"
          ? d[role.salary_field] : role.statewide_mean;
        if (!positions || !pay) return null;
        return { ...role, positions, pay, payroll: positions * pay };
      })
      .filter(Boolean);
    const priced = rows.reduce((sum, row) => sum + row.payroll, 0);
    const remainder = d.total_disbursements - priced;
    const pct = (value) => (100 * value / d.total_disbursements).toFixed(1);
    const otherSupport = Math.max(0, (d.support_positions || 0) -
      (d.transportation_trades_positions || 0) -
      (d.operations_trades_positions || 0));
    const otherInstructional = Math.max(0,
      (d.total_instructional_positions || 0) -
      rows.filter((row) => row.tier === "division")
        .reduce((sum, row) => sum + row.positions, 0));
    const unpriced = otherSupport + otherInstructional;
    const teachingShare = d.spend_instruction && rows.length
      ? (100 * rows[0].payroll / d.spend_instruction).toFixed(0) : null;
    html += `<h3>Estimated payroll by role (base pay, before benefits)</h3>` +
      `<p>Positions × average pay. <strong>Instructional roles</strong> ` +
      `use this division's own average salaries (VDOE Table 19) — ` +
      `teaching positions include counselors and librarians, who ` +
      `have no separate Table 19 salary. <strong>Transportation and ` +
      `operations trades</strong> use Virginia statewide mean wages ` +
      `from BLS OEWS ${payrollWages.bls_oews_vintage} — a statewide ` +
      `proxy, not this division's pay scale.</p>` +
      `<div class="table-scroll" tabindex="0" role="region" aria-label="Estimated payroll by role"><table class="breakdown school-payroll">` +
      `<thead><tr><th scope="col">Role</th><th scope="col">Positions (FTE)</th>` +
      `<th scope="col">Avg pay (source)</th><th scope="col">Est. payroll</th>` +
      `<th scope="col">Share of spending</th></tr></thead><tbody>` +
      rows.map((row) =>
        `<tr><td>${escapeHtml(row.label)}</td><td>${formatFte(row.positions)}</td>` +
        `<td title="${escapeHtml(row.note)}">${formatDollars(row.pay)} ` +
        `<span class="payroll-tier">(${row.tier === "division" ? "division" : "statewide"})</span></td>` +
        `<td>${exactDollarsHtml(row.payroll)}</td>` +
        `<td>${pct(row.payroll)}%</td></tr>`).join("") +
      (unpriced >= 1
        ? `<tr><td>Other positions (clerical, food service, health, ` +
          `other instructional…)</td><td>${formatFte(unpriced)}</td>` +
          `<td>not priced</td><td>—</td><td>—</td></tr>` : "") +
      `</tbody><tfoot>` +
      `<tr><th scope="row">Priced roles subtotal</th><td></td><td></td>` +
      `<td>${formatDollarsShort(priced)}</td><td>${pct(priced)}%</td></tr>` +
      `<tr><th scope="row">Everything else</th><td></td><td></td>` +
      `<td>${formatDollarsShort(remainder)}</td><td>${pct(remainder)}%</td></tr>` +
      `<tr><th scope="row">Total disbursements</th><td></td><td></td>` +
      `<td>${formatDollarsShort(d.total_disbursements)}</td><td>100%</td></tr>` +
      `</tfoot></table></div>` +
      `<p class="school-note"><strong>How to read this:</strong> base pay ` +
      `only — benefits (retirement, health insurance, payroll taxes) ` +
      `sit in “Everything else” along with unpriced roles, supplies, ` +
      `fuel, food, capital, and debt` +
      (teachingShare
        ? `; teaching-position base pay alone is about ` +
          `${teachingShare}% of instruction spending, the rest being ` +
          `benefits, other staff, and materials` : "") +
      `. Positions are FTE, not headcount — part-time staff count ` +
      `fractionally, and vacancies or mid-year hires make any ` +
      `positions × average-pay product an estimate, not a payroll ` +
      `ledger. Context: pupil transportation spending is ` +
      `${formatDollars(d.spend_pupil_transportation / d.transportation_trades_positions)} ` +
      `per transportation-trades position and operations &amp; ` +
      `maintenance ${formatDollars(d.spend_operations_maintenance / d.operations_trades_positions)} ` +
      `per operations position — those include buses, fuel, ` +
      `utilities, and contracts, not just pay.</p>`;
  } else if (d.notes) {
    html += `<p class="school-note">Payroll estimate unavailable: ` +
      `the division did not submit FY${d.fiscal_year} staffing tables.</p>`;
  }

  html += renderSchoolCapitalSection(loc);

  html += `<p class="school-note">Sources: Virginia Department of ` +
    `Education, <a href="https://www.doe.virginia.gov/data-policy-funding/data-reports/statistics-reports/superintendent-s-annual-report" target="_blank" rel="noopener noreferrer">Superintendent's Annual Report FY${d.fiscal_year}</a> ` +
    `(Tables 1, 12, 13, 15, 17b, 18, 19); school count from NCES ` +
    `Common Core of Data 2024–25; meal eligibility from VDOE School ` +
    `Nutrition (October 31, 2024); statewide wage proxies from ` +
    `<a href="https://www.bls.gov/oes/2025/may/oessrcst.htm" target="_blank" rel="noopener noreferrer">BLS OEWS May 2025, Virginia</a>. Datasets: ` +
    `<a href="data/school_divisions.csv">school_divisions.csv</a> · ` +
    `<a href="data/locality_schools.csv">locality_schools.csv</a> · ` +
    `<a href="data/school_capital.csv">school_capital.csv</a> ` +
    `(capital/debt: APA Comparative Report FY${d.fiscal_year} amended + VDOE ` +
    `facilities/debt).</p>`;
  body.innerHTML = html;
}

/* ---------- Local-government context (APA FY2025 amended) ----------
   Compact line in the detail card; revenue by source, spending mix,
   and an illustrative allocation of the local-option 1% in a modal,
   mirroring the school layer. The local option is pooled in the
   locality's general fund: the allocation spreads it in the
   locality's actual spending proportions and is labeled
   illustrative. The education function overlaps the school layer
   (same division operating dollars) and is not the state 1%
   education return; the modal says so. Localities that had not
   submitted FY2025 data to the APA show as unavailable. */
const LOCAL_GOV_SPEND_LABELS = [
  ["spend_education", "Education"],
  ["spend_public_safety", "Public safety"],
  ["spend_health_human_services", "Health & human services"],
  ["spend_capital_projects", "Capital projects"],
  ["spend_debt_service", "Debt service"],
  ["spend_public_works", "Public works"],
  ["spend_general_admin", "General government administration"],
  ["spend_parks_recreation_culture", "Parks, recreation & culture"],
  ["spend_community_development", "Community development"],
  ["spend_judicial", "Judicial administration"],
  ["spend_nondepartmental", "Non-departmental"],
];

function localGovEntry(loc) {
  return tableEntry(localGovTable, loc);
}

function renderLocalGov(loc) {
  const counters = document.getElementById("local-gov-counters");
  const button = document.getElementById("local-gov-button");
  const summary = summaryEntry(loc);
  if (!summary || !summary.local_gov) {
    counters.hidden = true;
    button.hidden = true;
    return;
  }
  const [fiscalYear, status, spendTotal, population] = summary.local_gov;
  if (status !== "reported") {
    counters.textContent =
      `FY${fiscalYear}: not reported to the state auditor yet`;
  } else {
    counters.textContent =
      `FY${fiscalYear}: ` +
      `${formatDollarsShort(spendTotal)} spent · ` +
      `${formatDollars(spendTotal / population)} per resident`;
  }
  counters.hidden = false;
  button.hidden = false;
}

function localOptionForYear(loc, fiscalYear) {
  const entry = tableEntry(distributionsTable, loc);
  if (!entry || !entry.years.length) return null;
  const years = [...entry.years].sort((a, b) => a.fiscal_year - b.fiscal_year);
  return years.find((year) => year.fiscal_year === fiscalYear) ||
    years[years.length - 1];
}

function renderLocalGovModal(loc, entry) {
  document.getElementById("local-gov-modal-title").textContent =
    `${loc.locality} — local government`;
  const body = document.getElementById("local-gov-modal-body");
  const sourceNote =
    `<p class="school-note">Source: Virginia Auditor of Public ` +
    `Accounts, <a href="https://www.apa.virginia.gov/local-government/reports/comparative-reports/24854" target="_blank" rel="noopener noreferrer">Comparative ` +
    `Report of Local Government Revenues and Expenditures, FY${entry.fiscal_year} ` +
    `amended report</a> (October 5, 2026; Exhibits A, B, B-2, C, D, ` +
    `E). Dataset: <a href="data/local_government.csv">local_government.csv</a>.</p>`;
  if (entry.status !== "reported") {
    body.innerHTML =
      `<p class="school-division-name">FY${entry.fiscal_year} — unavailable</p>` +
      `<p>${escapeHtml(loc.locality)} had not submitted its FY${entry.fiscal_year} ` +
      `transmittal data and audited financial report to the Auditor of ` +
      `Public Accounts as of the amended Comparative Report ` +
      `(October 5, 2026), so this layer has no revenue or spending ` +
      `figures for it. They are shown as unavailable rather than ` +
      `estimated; the Auditor of Public Accounts plans a further amended report once the ` +
      `delayed localities report.</p>` + sourceNote;
    return;
  }
  const d = entry;
  const localOption = localOptionForYear(loc, d.fiscal_year);
  const counter = (label, value) =>
    `<div><dt>${label}</dt><dd>${value}</dd></div>`;
  let html = `<p class="school-division-name">General government · ` +
    `FY${d.fiscal_year}</p>` +
    `<dl class="school-counters-grid">` +
    counter("Population", formatCount(d.population)) +
    counter("Revenue", formatDollarsShort(d.revenue_total)) +
    counter("Revenue per resident",
      formatDollars(d.revenue_total / d.population)) +
    counter("Spending (operations + capital + debt)",
      formatDollarsShort(d.spend_total)) +
    counter("Spending per resident",
      formatDollars(d.spend_total / d.population)) +
    counter("Local sales & use taxes reported",
      formatDollarsShort(d.local_sales_use_taxes)) +
    `</dl>`;

  const revenueRows = [
    ["Local sources", d.revenue_local],
    ["From the Commonwealth", d.revenue_commonwealth],
    ["Federal pass-through", d.revenue_federal_passthrough],
    ["Direct federal aid", d.revenue_direct_federal],
  ].filter(([, amount]) => amount > 0);
  html += `<h3>Where the money came from</h3>` +
    `<div class="table-scroll" tabindex="0" role="region" aria-label="General government revenue by source"><table class="breakdown school-spend">` +
    `<thead><tr><th scope="col">Source</th><th scope="col">Revenue</th>` +
    `<th scope="col">Share</th></tr></thead><tbody>` +
    revenueRows.map(([label, amount]) =>
      `<tr><td>${label}</td>` +
      `<td>${exactDollarsHtml(amount)}</td>` +
      `<td>${(100 * amount / d.revenue_total).toFixed(1)}%</td></tr>`
    ).join("") +
    `</tbody><tfoot><tr><th scope="row">Total revenue</th>` +
    `<td>${formatDollarsShort(d.revenue_total)}</td><td>100%</td></tr>` +
    `</tfoot></table></div>` +
    `<p class="school-note">Local sources include ` +
    `${formatDollarsShort(d.local_property_taxes)} in general property ` +
    `taxes, ${formatDollarsShort(d.local_other_taxes)} in other local ` +
    `taxes, and ${formatDollarsShort(d.local_charges_for_services)} in ` +
    `charges for services. The ` +
    `${formatDollarsShort(d.local_sales_use_taxes)} of local sales & ` +
    `use taxes the locality reported to the APA can include ` +
    `regional-tax returns and additional levies, so it is not the ` +
    `same as the 1% local option` +
    (localOption
      ? ` (${formatDollarsShort(localOption.local_option)} in ` +
        `FY${localOption.fiscal_year})` : "") +
    `.</p>`;

  const rows = LOCAL_GOV_SPEND_LABELS
    .map(([field, label], i) => ({
      label, color: SPEND_COLORS[i], amount: d[field] || 0,
    }))
    .filter((row) => row.amount > 0)
    .sort((a, b) => b.amount - a.amount);
  html += `<h3>Where the locality's money went</h3>` +
    `<div class="stack school-stack" aria-hidden="true">` +
    rows.map((row) =>
      `<span style="width:${(100 * row.amount / d.spend_total).toFixed(2)}%;background:${row.color}"></span>`
    ).join("") + `</div>` +
    `<div class="table-scroll" tabindex="0" role="region" aria-label="Local government spending by function"><table class="breakdown school-spend">` +
    `<thead><tr><th scope="col">Function</th><th scope="col">Spent</th>` +
    `<th scope="col">Share</th>` +
    (localOption
      ? `<th scope="col">Illustrative share of the ` +
        `${formatDollarsShort(localOption.local_option)} local option</th>`
      : "") +
    `</tr></thead><tbody>` +
    rows.map((row) => {
      const pct = 100 * row.amount / d.spend_total;
      return `<tr><td><span class="swatch" style="background:${row.color}"></span>${row.label}</td>` +
        `<td>${exactDollarsHtml(row.amount)}</td>` +
        `<td>${pct.toFixed(1)}%</td>` +
        (localOption
          ? `<td>${formatDollarsShort(localOption.local_option * pct / 100)}</td>`
          : "") +
        `</tr>`;
    }).join("") +
    `</tbody><tfoot><tr><th scope="row">Total spending</th>` +
    `<td>${formatDollarsShort(d.spend_total)}</td><td>100%</td>` +
    (localOption
      ? `<td>${formatDollarsShort(localOption.local_option)}</td>` : "") +
    `</tr></tfoot></table></div>` +
    `<p class="school-note">Operations by function (Exhibit C) plus ` +
    `capital projects (Exhibit D) and debt service (Exhibit E), ` +
    `which are also funded by grants and debt proceeds; enterprise ` +
    `activities such as utilities (Exhibit F) are excluded.</p>` +
    `<p class="school-note"><strong>Illustrative, not earmarked:</strong> ` +
    `the local option is pooled in the locality's general fund with ` +
    `property-tax and other local revenue, so no specific sales-tax ` +
    `dollar can be traced to a specific service. The last column ` +
    `simply spreads ${escapeHtml(loc.locality)}'s ` +
    `FY${localOption ? localOption.fiscal_year : d.fiscal_year} local ` +
    `option in the same proportions the locality actually spent.</p>` +
    `<p class="school-note"><strong>Education overlaps the school ` +
    `layer:</strong> the ${formatDollarsShort(d.spend_education)} ` +
    `education line is the school division's operating spending ` +
    `reported through the locality — the same dollars the ` +
    `“Schools &amp; spending” dialog breaks down by division ` +
    `function, largely funded by transfers to the division. Do not ` +
    `add the two layers together, and neither figure is the state ` +
    `1% education return.` +
    (d.capital_education > 0 || d.debt_education > 0
      ? ` Capital projects include ` +
        `${formatDollarsShort(d.capital_education)} for education and ` +
        `debt service includes ${formatDollarsShort(d.debt_education)} ` +
        `for education.` : "") +
    `</p>`;
  if (d.notes) html += `<p class="school-note">${escapeHtml(d.notes)}</p>`;
  html += sourceNote;
  body.innerHTML = html;
}

/* ---------- Transportation projects (VDOT SYIP FY2027-FY2032) ----------
   Compact line in the detail card; counters and the eight largest
   projects in a modal, mirroring the school/local-government
   layers. The SYIP is a plan: programmed allocations, not
   actuals, funded from pooled Commonwealth Transportation Fund,
   federal, regional, and local sources -- no project is paid by
   this locality's sales tax, and the modal says so. Assignment
   is by the published jurisdiction (towns count toward their
   containing locality); district-wide, multi-jurisdictional, and
   statewide projects belong to no single locality and are not in
   these totals. Project descriptions are external data, so they
   are escaped before going into innerHTML. */
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (ch) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

function transportationEntry(loc) {
  return tableEntry(transportationTable, loc);
}

function renderTransportation(loc) {
  const counters = document.getElementById("transportation-counters");
  const button = document.getElementById("transportation-button");
  const summary = summaryEntry(loc);
  if (!summary || !summary.transportation) {
    counters.hidden = true;
    button.hidden = true;
    return;
  }
  const [projectCount, syipAllocations, firstYear, lastYear] =
    summary.transportation;
  const plan = `FY${String(firstYear).slice(2)}–${String(lastYear).slice(2)}`;
  counters.textContent = projectCount === 0
    ? `Transportation plan ${plan}: no projects assigned in the dataset`
    : `Transportation plan ${plan}: ${formatCount(projectCount)} ` +
      `projects · ${formatDollarsShort(syipAllocations)} programmed`;
  counters.hidden = false;
  button.hidden = false;
}


/* Regional-authority section inside the Transportation dialog
   (31 member localities; Historic Triangle localities also get
   the tourism card). SYIP do-not-add: authority money is one
   pooled source inside the SYIP allocations above, never added
   to them. Per-locality distributions only where sourced
   (NVTA); CVTA/Historic Triangle splits stay unpublished. */
function renderRegionalAuthoritySection(loc) {
  if (!regionalAuthoritiesData) return "";
  const ids =
    (regionalAuthoritiesData.slug_authorities || {})[loc.slug] || [];
  if (!ids.length) return "";
  const byId = new Map(regionalAuthoritiesData.authorities.map(
    (a) => [a.authority_id, a]));
  let html = "";
  for (const id of ids) {
    const a = byId.get(id);
    if (!a) continue;
    const member = (a.members || []).find((m) => m.slug === loc.slug);
    const salesSlice = a.fy2025_sales_tax_authority ||
      a.fy2025_sales_tax_virginia_tax;
    const salesPct = 100 * salesSlice / a.fy2025_total_revenue;
    const otherPct = 100 - salesPct;
    html += `<h3>${escapeHtml(a.short_name)} — regional authority ` +
      `(FY${regionalAuthoritiesData.fiscal_year})</h3>` +
      `<p class="school-note">${escapeHtml(a.name)}: ` +
      `${formatRate(a.rate_percent)} tax, ${escapeHtml(a.split_label)}. ` +
      `${escapeHtml(a.member_note)}. <strong>Do not add</strong> ` +
      `authority dollars to the SYIP totals above — authority ` +
      `revenue is one pooled funding source inside those ` +
      `programmed allocations.</p>` +
      `<dl class="school-counters-grid">` +
      `<div><dt>FY${regionalAuthoritiesData.fiscal_year} sales tax (Virginia Tax net)</dt><dd>` +
      `${formatDollarsShort(a.fy2025_sales_tax_virginia_tax)}</dd></div>` +
      `<div><dt>Authority total revenue FY${regionalAuthoritiesData.fiscal_year}</dt><dd>` +
      `${formatDollarsShort(a.fy2025_total_revenue)}</dd></div>` +
      (member && member.fy2025_distribution
        ? `<div><dt>${escapeHtml(loc.locality)} FY${regionalAuthoritiesData.fiscal_year} distribution</dt>` +
          `<dd>${formatDollarsShort(member.fy2025_distribution)}</dd></div>`
        : "") +
      (a.fy2025_distributions
        ? `<div><dt>Distributions FY${regionalAuthoritiesData.fiscal_year} (all)</dt><dd>` +
          `${formatDollarsShort(a.fy2025_distributions)}</dd></div>`
        : "") +
      (a.carry_forward
        ? `<div><dt>Carried forward</dt><dd>` +
          `${formatDollarsShort(a.carry_forward)}</dd></div>`
        : "") +
      `</dl>` +
      `<p class="school-note">Revenue split: sales tax is one ` +
      `stream. <span class="authority-split" role="img" ` +
      `aria-label="Sales tax ${salesPct.toFixed(1)} percent, other ` +
      `revenue ${otherPct.toFixed(1)} percent of authority total ` +
      `revenue"><span class="authority-split-sales" ` +
      `style="width:${salesPct.toFixed(2)}%"></span><span ` +
      `class="authority-split-other" ` +
      `style="width:${otherPct.toFixed(2)}%"></span></span> ` +
      `Sales tax ${salesPct.toFixed(1)}% · other ` +
      `${otherPct.toFixed(1)}% — ${escapeHtml(a.other_revenue_detail)}.</p>` +
      `<p class="school-note">${escapeHtml(a.fy2025_detail)}</p>` +
      `<p class="school-note">${escapeHtml(a.program_detail)}</p>`;
    if (member && !member.fy2025_distribution) {
      html += `<p class="school-note">${escapeHtml(loc.locality)}: ` +
        `${escapeHtml(member.distribution_note)}.</p>`;
    }
    const projects = a.top_projects || [];
    if (projects.length) {
      html += `<h4>Largest ${escapeHtml(a.short_name)} projects ` +
        `(authority portion vs total)</h4>` +
        `<div class="table-scroll" tabindex="0" role="region" ` +
        `aria-label="Largest ${escapeHtml(a.short_name)} projects">` +
        `<table class="breakdown school-spend"><thead><tr>` +
        `<th scope="col">Project</th><th scope="col">Authority</th>` +
        `<th scope="col">Total cost</th><th scope="col">Status</th>` +
        `</tr></thead><tbody>` +
        projects.map((project) =>
          `<tr><td>${escapeHtml(project.project)}` +
          `<span class="transportation-project-meta">` +
          `${project.upc ? `UPC ${escapeHtml(project.upc)} · ` : ""}` +
          `${escapeHtml(project.basis_note)}</span></td>` +
          `<td>${exactDollarsHtml(project.authority_amount)}</td>` +
          `<td>${project.total_cost
            ? exactDollarsHtml(project.total_cost)
            : "not stated"}</td>` +
          `<td>${escapeHtml(project.status)}</td></tr>`).join("") +
        `</tbody></table></div>`;
    }
    html += `<p class="school-note">Source: <a href="${a.source_url}" ` +
      `target="_blank" rel="noopener noreferrer">` +
      `${escapeHtml(a.source_label)}</a>. Dataset: ` +
      `<a href="data/regional_authorities.csv">regional_authorities.csv</a> · ` +
      `<a href="data/regional_authority_members.csv">members</a> · ` +
      `<a href="data/regional_authority_projects.csv">projects</a>.</p>`;
  }
  return html;
}

/* Expended-to-date section inside the Transportation dialog
   (narrow): cumulative TOTAL_EXPEND across the locality's
   mapped, currently listed SYIP capital projects, and the
   eight largest by expended dollars with the same source
   row's PE/RW/CN expended sums, PE/RW/CN estimates, total
   estimate, and allocations. Date-stamped living snapshot
   (retrieved December 11, 2026; service last edited October
   14, 2026): completed / waiting-financial-closure projects
   drop out of later SYIP cycles, so the cumulative is not a
   lifetime total and can fall. No annual or fund-source split
   exists in the source row and none is shown; expended is
   mixed pooled funds, not sales tax; allocations are neither
   cash spent nor the current estimate; maintenance and
   operations sit outside the SYIP capital program. Blank
   allocations in the source stay "not published", never $0,
   and expended over 100% of estimate is shown as published. */
function renderExpendedSection(loc) {
  if (!transportationExpendedTable || !transportationExpendedData) {
    return "";
  }
  const entry = tableEntry(transportationExpendedTable, loc);
  if (!entry) return "";
  const planShort = `FY${String(
    transportationExpendedData.syip_first_year).slice(2)}–` +
    `${String(transportationExpendedData.syip_last_year).slice(2)}`;
  const top = entry.expended_top_projects || [];
  const share = entry.cumulative_expended > 0
    ? ` (${(100 * entry.top_expended_total /
        entry.cumulative_expended).toFixed(1)}% of cumulative)`
    : "";
  let html = `<h3>Expended to date — SYIP capital projects ` +
    `(snapshot December 11, 2026)</h3>` +
    `<dl class="school-counters-grid">` +
    `<div><dt>Cumulative expended, mapped projects</dt><dd>` +
    `${formatDollarsShort(entry.cumulative_expended)}</dd></div>` +
    `<div><dt>Projects in cumulative</dt><dd>` +
    `${formatCount(entry.project_count)}</dd></div>` +
    (top.length
      ? `<div><dt>Top ${top.length} by expended</dt><dd>` +
        `${formatDollarsShort(entry.top_expended_total)}${share}</dd></div>`
      : "") +
    `</dl>`;
  if (top.length) {
    const phase = (label, pe, rw, cn) => (pe === null && rw === null &&
      cn === null)
      ? `${label} not published`
      : `${label} PE ${formatDollarsShort(pe || 0)} · RW ` +
        `${formatDollarsShort(rw || 0)} · CN ${formatDollarsShort(cn || 0)}`;
    html += `<div class="table-scroll" tabindex="0" role="region" ` +
      `aria-label="Largest projects by expended to date">` +
      `<table class="breakdown school-spend"><thead><tr>` +
      `<th scope="col">Project</th><th scope="col">Expended</th>` +
      `<th scope="col">Estimate</th><th scope="col">Allocations</th>` +
      `<th scope="col">Status</th></tr></thead><tbody>` +
      top.map((project) => {
        const meta = [
          project.route,
          `UPC ${project.upc}`,
          project.jurisdiction_desc !== loc.locality
            ? project.jurisdiction_desc : "",
        ].filter(Boolean).join(" · ");
        const pct = project.estimate > 0
          ? `${(100 * project.expenditures / project.estimate)
              .toFixed(1)}% of estimate`
          : "no current estimate";
        const allocations = project.allocations === null
          ? `not published` +
            `<span class="transportation-project-meta">` +
            `${project.syip_allocations === null
              ? `${planShort} not published`
              : `${formatDollarsShort(project.syip_allocations)} ${planShort}`}` +
            `</span>`
          : `${formatDollarsShort(project.allocations)}` +
            `<span class="transportation-project-meta">` +
            `${project.syip_allocations === null
              ? `${planShort} not published`
              : `${formatDollarsShort(project.syip_allocations)} ${planShort}`}` +
            `</span>`;
        return `<tr><td>${escapeHtml(project.description)}` +
          `<span class="transportation-project-meta">` +
          `${escapeHtml(meta)}</span></td>` +
          `<td>${exactDollarsHtml(project.expenditures)}` +
          `<span class="transportation-project-meta">${pct}</span>` +
          `<span class="transportation-project-meta">` +
          `${phase("Expended", project.expenditures_pe,
            project.expenditures_rw, project.expenditures_cn)}</span></td>` +
          `<td>${exactDollarsHtml(project.estimate)}` +
          `<span class="transportation-project-meta">` +
          `${phase("Estimate", project.estimate_pe,
            project.estimate_rw, project.estimate_cn)}</span></td>` +
          `<td>${allocations}</td>` +
          `<td>${escapeHtml(project.status)}</td></tr>`;
      }).join("") +
      `</tbody></table></div>`;
  } else {
    html += `<p class="school-note">No mapped SYIP capital projects ` +
      `are assigned to ${escapeHtml(loc.locality)} in this snapshot, ` +
      `so the cumulative is $0 assigned — not proof no transportation ` +
      `money was spent here.</p>`;
  }
  html += `<p class="school-note"><strong>A living snapshot, not a ` +
    `lifetime total:</strong> retrieved December 11, 2026 from the ` +
    `SYIP service last edited October 14, 2026. Only projects ` +
    `currently listed and mapped to ${escapeHtml(loc.locality)} count; ` +
    `construction-completed and waiting-financial-closure projects ` +
    `drop out of later SYIP cycles, so this cumulative can fall ` +
    `between snapshots. District-wide, multi-jurisdictional, and ` +
    `statewide projects ($3.08B expended statewide) belong to no ` +
    `single locality and are not included. PE is preliminary ` +
    `engineering, RW right of way, CN construction; percentages ` +
    `over 100% are as published (expended can pass a revised ` +
    `estimate), and blank allocations stay “not published”, ` +
    `never $0.</p>` +
    `<p class="school-note">Allocations are programmed authority — ` +
    `neither cash spent nor the current estimate — and expended ` +
    `dollars are mixed pooled funds (Commonwealth Transportation ` +
    `Fund, federal, regional, and local), not sales-tax dollars. ` +
    `The source row carries no annual split and no fund-source ` +
    `split, so none is shown. Highway maintenance and operations ` +
    `sit outside the SYIP capital program and are not in these ` +
    `figures. Dataset: ` +
    `<a href="data/transportation_expended_top_projects.csv">` +
    `transportation_expended_top_projects.csv</a>.</p>`;
  return html;
}

function renderTransportationModal(loc, entry) {
  document.getElementById("transportation-modal-title").textContent =
    `${loc.locality} — transportation projects`;
  const body = document.getElementById("transportation-modal-body");
  const planYears = `FY${entry.syip_first_year}–FY${entry.syip_last_year}`;
  const planShort = `FY${String(entry.syip_first_year).slice(2)}–` +
    `${String(entry.syip_last_year).slice(2)}`;
  const sourceNote =
    `<p class="school-note">Source: Virginia Department of ` +
    `Transportation, <a href="https://syip.virginiadot.org/Pages/allProjects.aspx" target="_blank" rel="noopener noreferrer">Six-Year ` +
    `Improvement Program ${planYears} approved projects</a>, ` +
    `retrieved December 10, 2026 from the ` +
    `<a href="https://data.virginia.gov/dataset/ste-vdot-syip-apprvd-sum" target="_blank" rel="noopener noreferrer">data.virginia.gov ` +
    `SYIP approved-projects dataset</a> (point summary + line layers ` +
    `deduplicated by UPC). Datasets: ` +
    `<a href="data/transportation_projects.csv">transportation_projects.csv</a> · ` +
    `<a href="data/transportation_top_projects.csv">transportation_top_projects.csv</a> · ` +
    `<a href="data/transportation_expended_top_projects.csv">transportation_expended_top_projects.csv</a> ` +
    `(expended snapshot re-retrieved December 11, 2026, same service edition).</p>`;
  const planNote =
    `<p class="school-note"><strong>A plan, not actuals:</strong> the ` +
    `SYIP is programmed allocations for ${planYears}, revised every ` +
    `year — estimates, schedules, and allocations change, and ` +
    `expenditures to date are the only money already spent. Projects ` +
    `are funded from pooled sources — the Commonwealth Transportation ` +
    `Fund (which includes the 0.9% state sales-tax share), federal ` +
    `funds, regional-authority revenue where applicable, and local ` +
    `matches — so no project here is “paid by” ${escapeHtml(loc.locality)}'s ` +
    `sales tax, and these totals are not a return on it.</p>` +
    `<p class="school-note">Projects are assigned by the jurisdiction ` +
    `VDOT publishes (town projects count toward their containing ` +
    `locality). District-wide, multi-jurisdictional, and statewide ` +
    `projects (125 statewide) belong to no single locality and are ` +
    `not in these totals, so work spanning localities is ` +
    `undercounted here; canceled projects are excluded.</p>`;
  if (entry.project_count === 0) {
    body.innerHTML =
      `<p class="school-division-name">SYIP ${planYears} — no ` +
      `assigned projects</p>` +
      `<p>No projects in the retrieved SYIP approved-projects dataset ` +
      `are assigned to ${escapeHtml(loc.locality)}. That is not proof no ` +
      `transportation work is planned here: district-wide and ` +
      `multi-jurisdictional projects are not assigned to any single ` +
      `locality, and maintenance and locally funded work outside the ` +
      `SYIP are not in this dataset.</p>` +
      renderExpendedSection(loc) +
      renderRegionalAuthoritySection(loc) + planNote + sourceNote;
    return;
  }
  const counter = (label, value) =>
    `<div><dt>${label}</dt><dd>${value}</dd></div>`;
  let html = `<p class="school-division-name">Six-Year Improvement ` +
    `Program · ${planYears}</p>` +
    `<dl class="school-counters-grid">` +
    counter("Projects assigned", formatCount(entry.project_count)) +
    counter(`Programmed ${planShort}`,
      formatDollarsShort(entry.syip_allocations)) +
    counter("Total current estimate",
      formatDollarsShort(entry.total_estimate)) +
    counter("Cumulative allocations",
      formatDollarsShort(entry.total_allocations)) +
    counter("Expended to date",
      formatDollarsShort(entry.total_expenditures)) +
    `</dl>` +
    `<p class="school-note">Estimate by phase: preliminary ` +
    `engineering ${formatDollarsShort(entry.estimate_pe)} · right of ` +
    `way ${formatDollarsShort(entry.estimate_rw)} · construction ` +
    `${formatDollarsShort(entry.estimate_cn)}. Cumulative allocations ` +
    `include prior years and can exceed the current estimate after ` +
    `estimate revisions; blank allocations in the source count as $0, ` +
    `so allocation totals are a floor.</p>`;
  if (entry.notes) {
    html += `<p class="school-note">${escapeHtml(entry.notes)}</p>`;
  }
  const top = entry.top_projects || [];
  if (top.length) {
    html += `<h3>Largest projects by current estimate` +
      (entry.project_count > top.length
        ? ` (top ${top.length} of ${formatCount(entry.project_count)})`
        : "") +
      `</h3>` +
      `<div class="table-scroll" tabindex="0" role="region" aria-label="Largest transportation projects"><table class="breakdown school-spend">` +
      `<thead><tr><th scope="col">Project</th><th scope="col">Estimate</th>` +
      `<th scope="col">Allocations</th><th scope="col">Status</th></tr></thead><tbody>` +
      top.map((project) => {
        const meta = [
          project.route,
          `UPC ${project.upc}`,
          project.jurisdiction_desc !== loc.locality
            ? project.jurisdiction_desc : "",
        ].filter(Boolean).join(" · ");
        return `<tr><td>${escapeHtml(project.description)}` +
          `<span class="transportation-project-meta">${escapeHtml(meta)}</span></td>` +
          `<td>${exactDollarsHtml(project.estimate)}</td>` +
          `<td title="Cumulative ${formatDollarsExact(project.allocations)}; ${planShort} ${formatDollarsExact(project.syip_allocations)}">${formatDollarsShort(project.allocations)}` +
          `<span class="transportation-project-meta">${formatDollarsShort(project.syip_allocations)} ${planShort}</span></td>` +
          `<td>${escapeHtml(project.status)}</td></tr>`;
      }).join("") +
      `</tbody></table></div>` +
      `<p class="school-note">Descriptions and statuses are VDOT's, ` +
      `truncated in the source at 60 characters. UPC is VDOT's ` +
      `project ID; phase/status shorthand includes PE (preliminary ` +
      `engineering), RW (right of way), and CN (construction). ` +
      `“Allocations” is cumulative; the ${planShort} line under it is the ` +
      `programmed slice of this six-year plan (SYIP).</p>`;
  }
  html += renderExpendedSection(loc) +
    renderRegionalAuthoritySection(loc) + planNote + sourceNote;
  body.innerHTML = html;
}

/* ---------- Reported taxable sales (Virginia Tax, CY2022-2025) ----------
   Compact line in the detail card; trend, rank, dealers, and the
   largest dealer business classifications in a modal. These are
   dealer-reported taxable sales by NAICS classification. They do
   NOT reconcile with the local-option distributions -- statewide
   the distributions imply a base roughly 1.4x the reported
   total, plausibly because remote-seller/marketplace and use-tax
   sales sourced to the destination locality are under-captured
   in the dealer report -- so the modal never presents them as
   the base the 1% was charged on. Per-resident uses the APA
   FY2025 population; not-reported localities show it unavailable. */
function taxableSalesEntry(loc) {
  return tableEntry(taxableSalesTable, loc);
}

function renderTaxableSales(loc) {
  const counters = document.getElementById("taxable-sales-counters");
  const button = document.getElementById("taxable-sales-button");
  const summary = summaryEntry(loc);
  if (!summary || !summary.taxable_sales) {
    counters.hidden = true;
    button.hidden = true;
    return;
  }
  const [calendarYear, total, rank, perResident] = summary.taxable_sales;
  counters.textContent =
    `CY${calendarYear}: ${formatDollarsShort(total)} reported · ` +
    `#${rank} of 133` +
    (perResident ? ` · ${formatDollars(perResident)} per resident` : "");
  counters.hidden = false;
  button.hidden = false;
}

function renderTaxableSalesModal(loc, entry) {
  document.getElementById("taxable-sales-modal-title").textContent =
    `${loc.locality} — taxable sales`;
  const body = document.getElementById("taxable-sales-modal-body");
  const summary = summaryEntry(loc) || {};
  const perResident = summary.taxable_sales
    ? summary.taxable_sales[3] : null;
  const years = [...entry.years].sort(
    (a, b) => a.calendar_year - b.calendar_year);
  const latest = years[years.length - 1];
  const first = years[0];
  const pct = first.taxable_sales
    ? ((latest.taxable_sales - first.taxable_sales) /
       first.taxable_sales) * 100
    : 0;
  const trend = `${pct > 0 ? "+" : ""}${pct.toFixed(1)}% from ` +
    `CY${first.calendar_year} to CY${latest.calendar_year}`;
  const counter = (label, value) =>
    `<div><dt>${label}</dt><dd>${value}</dd></div>`;
  let html = `<p class="school-division-name">Reported taxable sales · ` +
    `CY${latest.calendar_year}</p>` +
    `<dl class="school-counters-grid">` +
    counter("Taxable sales", formatDollarsShort(latest.taxable_sales)) +
    counter("Rank of 133 localities", `#${latest.rank}`) +
    counter("Dealers reporting", formatCount(latest.dealers)) +
    counter("Per resident",
      perResident ? formatDollars(perResident) : "Unavailable") +
    `</dl>`;
  if (!perResident) {
    html += `<p class="school-note">Per-resident is unavailable: ` +
      `${escapeHtml(loc.locality)} had not reported FY${summary.local_gov ? summary.local_gov[0] : ""} population to the ` +
      `state auditor, and it is not estimated here.</p>`;
  }
  // Trend sparkline, zero baseline; the table below is the text
  // equivalent.
  const values = years.map((y) => y.taxable_sales);
  const width = 640;
  const height = 200;
  const padLeft = 24;
  const padRight = 118;
  const max = Math.max(...values) * 1.12;
  const points = values.map((value, i) => [
    padLeft + (i / (values.length - 1)) * (width - padLeft - padRight),
    18 + (height - 48) - (value / max) * (height - 48),
  ]);
  const baselineY = height - 30;
  html += `<figure class="history-chart">` +
    `<svg viewBox="0 0 ${width} ${height}" role="img" ` +
    `aria-label="Chart of reported taxable sales in ${escapeHtml(loc.locality)}, ` +
    `CY${first.calendar_year} to CY${latest.calendar_year}. ` +
    `${formatDollarsShort(first.taxable_sales)} to ` +
    `${formatDollarsShort(latest.taxable_sales)}, ${trend}. ` +
    `Exact amounts are in the table below.">` +
    `<line class="spark-grid" x1="${padLeft}" y1="${baselineY}" ` +
    `x2="${width - padRight}" y2="${baselineY}"></line>` +
    `<path class="spark-area" d="M${points[0][0].toFixed(1)},${baselineY} ` +
    points.map(([x, y]) => `L${x.toFixed(1)},${y.toFixed(1)}`).join(" ") +
    ` L${points[points.length - 1][0].toFixed(1)},${baselineY} Z"></path>` +
    `<polyline class="spark-total" fill="none" stroke-width="3" ` +
    `stroke-linejoin="round" stroke-linecap="round" ` +
    `points="${pointsAttr(points)}"></polyline>` +
    points.map(([x, y]) =>
      `<circle class="spark-dot-total" cx="${x.toFixed(1)}" ` +
      `cy="${y.toFixed(1)}" r="3.4"></circle>`).join("") +
    `<text class="spark-label" x="${points[0][0].toFixed(1)}" ` +
    `y="${(points[0][1] - 8).toFixed(1)}">` +
    `${formatDollarsShort(first.taxable_sales)}</text>` +
    `<text class="spark-label spark-label-strong" ` +
    `x="${(points[points.length - 1][0] + 8).toFixed(1)}" ` +
    `y="${(points[points.length - 1][1] + 4).toFixed(1)}">` +
    `${formatDollarsShort(latest.taxable_sales)}</text>` +
    years.map((y, i) =>
      `<text class="spark-label" text-anchor="middle" ` +
      `x="${points[i][0].toFixed(1)}" y="${height - 8}">` +
      `CY${String(y.calendar_year).slice(2)}</text>`).join("") +
    `</svg>` +
    `<figcaption>Reported taxable sales ${trend}. Zero baseline; ` +
    `exact amounts in the table below.</figcaption></figure>`;
  html += `<div class="table-scroll" tabindex="0" role="region" ` +
    `aria-label="Reported taxable sales by calendar year">` +
    `<table class="breakdown school-spend">` +
    `<thead><tr><th scope="col">Calendar year</th>` +
    `<th scope="col">Taxable sales</th><th scope="col">Dealers</th>` +
    `<th scope="col">Rank of 133</th></tr></thead><tbody>` +
    years.map((y) =>
      `<tr><th scope="row">CY${y.calendar_year}</th>` +
      `<td>${exactDollarsHtml(y.taxable_sales)}</td>` +
      `<td>${formatCount(y.dealers)}</td><td>#${y.rank}</td></tr>`
    ).join("") +
    `</tbody></table></div>`;
  const categories = entry.top_categories || [];
  if (categories.length) {
    html += `<h3>Largest business classifications, CY${latest.calendar_year}</h3>` +
      `<div class="stack school-stack" aria-hidden="true">` +
      categories.map((cat, i) =>
        `<span style="width:${(100 * cat.amount / latest.taxable_sales).toFixed(2)}%;background:${SPEND_COLORS[i % SPEND_COLORS.length]}"></span>`
      ).join("") + `</div>` +
      `<div class="table-scroll" tabindex="0" role="region" ` +
      `aria-label="Largest business classifications by reported taxable sales">` +
      `<table class="breakdown school-spend">` +
      `<thead><tr><th scope="col">Business classification (NAICS)</th>` +
      `<th scope="col">Taxable sales</th><th scope="col">Share</th>` +
      `<th scope="col">Dealers</th></tr></thead><tbody>` +
      categories.map((cat, i) =>
        `<tr><td><span class="swatch" style="background:${SPEND_COLORS[i % SPEND_COLORS.length]}"></span>` +
        `${escapeHtml(cat.category)} (${escapeHtml(cat.naics)})</td>` +
        `<td>${exactDollarsHtml(cat.amount)}</td>` +
        `<td>${(100 * cat.amount / latest.taxable_sales).toFixed(1)}%</td>` +
        `<td>${formatCount(cat.dealers)}</td></tr>`
      ).join("") +
      `</tbody></table></div>` +
      `<p class="school-note">Classification is the dealer's NAICS ` +
      `business type, not what was sold: a general-merchandise ` +
      `store's grocery sales count under general merchandise, and ` +
      `food-and-beverage stores include Virginia ABC stores. ` +
      `“No NAICS information or unknown” is Virginia Tax's own ` +
      `unclassified bucket.</p>`;
  }
  html += `<p class="school-note"><strong>Reported sales, not the ` +
    `tax base:</strong> dealer-reported taxable sales by business ` +
    `classification; distributions imply a larger base ` +
    `(remote/use-tax sales are under-captured here), so this ` +
    `won't multiply out to the local-option dollars above. ` +
    `Statewide the local-option distributions imply a base ` +
    `roughly 1.4× the reported total, and Virginia Tax publishes ` +
    `no reconciliation. Sales are sourced where the sale occurred ` +
    `(remote/use sales where use occurred), so this is retail ` +
    `gravity, not residents' spending.</p>` +
    `<p class="school-note">Calendar-year figures reflect deposits ` +
    `made February 1–January 31 for sales in that year, including ` +
    `audit settlements for prior periods and correction transfers; ` +
    `deposit, refund, and bad-check adjustments are not reflected. ` +
    `The annual workbook is a separate computation from the ` +
    `quarterly reports (quarterly sums do not yield the annual ` +
    `total). Per-resident uses the state auditor's FY${summary.local_gov ? summary.local_gov[0] : ''} ` +
    `population.</p>` +
    `<p class="school-note">Source: Virginia Department of ` +
    `Taxation, <a href="https://data.virginia.gov/dataset/taxable-sales-data-by-locality-year-${latest.calendar_year}" target="_blank" rel="noopener noreferrer">Taxable ` +
    `Sales Data by Locality, CY${latest.calendar_year}</a> (annual ` +
    `workbooks CY${first.calendar_year}–CY${latest.calendar_year} via ` +
    `the Virginia Open Data Portal). Datasets: ` +
    `<a href="data/taxable_sales.csv">taxable_sales.csv</a> · ` +
    `<a href="data/taxable_sales_top_categories.csv">taxable_sales_top_categories.csv</a>.</p>`;
  body.innerHTML = html;
}

/* ---------- Follow $100 flow ----------
   Sankey-style SVG (hand-rolled, no chart library) tracing the tax
   on a $100 generally-taxable purchase in the selected locality:
   components -> funds/destinations. Statutory splits are exact;
   pooled stages (General Fund, school division, local general
   fund, Commonwealth Transportation Fund) spread the money in
   actual FY2025 spending proportions and are labeled illustrative
   -- no specific dollar is traceable past a pooled fund. The same
   flows are repeated as an accessible table below the diagram. */
function flowMoney(value) {
  return `$${value.toFixed(2)}`;
}

function flowMoneyExact(value) {
  // Three decimals where the statutory split needs them ($2.025).
  const text = value.toFixed(3).replace(/0$/, "");
  return `$${text}`;
}

function topMixRows(entry, labels, total, amount, prefix, fiscalYear, topN = 4) {
  if (!entry || !total) return null;
  const rows = labels
    .map(([field, label]) => ({ label, amount: entry[field] || 0 }))
    .filter((row) => row.amount > 0)
    .sort((a, b) => b.amount - a.amount);
  if (!rows.length) return null;
  const top = rows.slice(0, topN).map((row) => ({
    label: `${prefix}: ${row.label.toLowerCase()}`,
    amount: amount * row.amount / total,
    basis: `Illustrative — pooled, spread in actual FY${fiscalYear} spending proportions`,
  }));
  const rest = rows.slice(topN).reduce((sum, row) => sum + row.amount, 0);
  if (rest > 0) {
    top.push({
      label: `${prefix}: all other functions`,
      amount: amount * rest / total,
      basis: `Illustrative — pooled, spread in actual FY${fiscalYear} spending proportions`,
    });
  }
  return top;
}

function flowModel(loc) {
  const components = [];
  const add = (label, amount, color, destinations) => {
    if (amount > 0) components.push({ label, amount, color, destinations });
  };

  add("State General Fund 2.025%", 2.025, "#4e79a7", [{
    label: "State General Fund pool (health, education, public safety…)",
    amount: 2.025,
    basis: "Pooled — appropriated by the General Assembly; not traceable to a program",
  }]);

  const school = schoolEntry(loc);
  const schoolMix = school && topMixRows(
    school.division, SPEND_LABELS, school.division.total_disbursements,
    1.0, "Schools", school.division.fiscal_year);
  add("K-12 schools 1.375%", 1.375, "#76b7b2", [
    ...(schoolMix || [{
      label: "School division budget (spending mix unavailable)",
      amount: 1.0,
      basis: "Education return by school-age population; division had not reported its spending mix",
    }]),
    {
      label: "Standards of Quality state aid",
      amount: 0.375,
      basis: "Statutory — pooled state aid to divisions",
    },
  ]);

  add("State transportation 0.9%", 0.9, "#f28e2b", [
    {
      label: "Highway maintenance & operations",
      amount: 0.9 * 0.51,
      basis: "Approx. statutory split of the Commonwealth Transportation Fund remainder (51%), after off-the-top deposits; pooled",
    },
    {
      label: "Transportation Trust Fund (construction, transit, rail…)",
      amount: 0.9 * 0.49,
      basis: "Approx. statutory split of the Commonwealth Transportation Fund remainder (49%), after off-the-top deposits; pooled",
    },
  ]);

  const gov = localGovEntry(loc);
  const govMix = gov && gov.status === "reported" && topMixRows(
    gov, LOCAL_GOV_SPEND_LABELS, gov.spend_total, loc.local_rate,
    "Local government", gov.fiscal_year);
  add(`Local tax ${formatRate(loc.local_rate)}`, loc.local_rate, "#59a14f",
    govMix || [{
      label: `${loc.locality} general fund (spending mix unavailable)`,
      amount: loc.local_rate,
      basis: `Pooled in the general fund; locality had not reported FY${gov ? gov.fiscal_year : ""} spending to the state auditor`,
    }]);

  if (loc.regional_rate > 0) {
    const r = loc.regional_rate;
    const splits = {
      "northern-virginia": [
        ["NVTA regional projects", 0.70],
        ["Back to Northern Virginia localities for transportation", 0.30],
      ],
      "central-virginia": [
        ["CVTA regional projects", 0.35],
        ["Back to Central Virginia localities", 0.50],
        ["GRTC transit", 0.15],
      ],
    }[loc.region] || [
      ["Hampton Roads Transportation Fund regional projects", 1.0],
    ];
    add(`Regional transportation ${formatRate(r)}`, r, "#e15759",
      splits.map(([label, share]) => ({
        label,
        amount: r * share,
        basis: "Statutory split; pooled with fuels taxes and other authority revenue",
      })));
  }

  if (loc.additional_local_rate > 0) {
    if (loc.region === "historic-triangle") {
      add(`Historic Triangle ${formatRate(loc.additional_local_rate)}`,
        loc.additional_local_rate, "#b30000", [
          {
            label: "Historic Triangle Marketing Fund (tourism)",
            amount: loc.additional_local_rate * 0.5,
            basis: "Statutory 50% split; pooled for tourism promotion",
          },
          {
            label: `Back to ${loc.locality} for tourism purposes`,
            amount: loc.additional_local_rate * 0.5,
            basis: "Statutory 50% split; may not supplant existing tourism funding",
          },
        ]);
    } else {
      add(`Additional local (schools) ${formatRate(loc.additional_local_rate)}`,
        loc.additional_local_rate, "#b30000", [{
          label: "School construction & renovation capital only",
          amount: loc.additional_local_rate,
          basis: "Restricted by law to voter-approved capital projects, incl. financing; expires",
        }]);
    }
  }
  return components;
}

function flowSvg(loc, components) {
  const total = loc.combined_rate;
  const destinations = components.flatMap((c) =>
    c.destinations.map((d) => ({ ...d, color: c.color })));
  const scale = 58; // px per $1 of tax
  const gap = 7;
  const colH = (nodes) =>
    nodes.reduce((sum, n) => sum + Math.max(3, n.amount * scale), 0) +
    gap * (nodes.length - 1);
  const height = Math.ceil(Math.max(
    colH([{ amount: total }]), colH(components), colH(destinations))) + 8;
  const cols = [8, 300, 620];
  const barW = 14;

  const layout = (nodes) => {
    let y = 4;
    return nodes.map((node) => {
      const h = Math.max(3, node.amount * scale);
      const placed = { ...node, y, h };
      y += h + gap;
      return placed;
    });
  };
  const source = layout([{ label: `Tax on $100`, amount: total }])[0];
  const mids = layout(components);
  const dests = layout(destinations);

  const link = (x0, y0, h0, x1, y1, h1, color) => {
    const mx = (x0 + x1) / 2;
    return `<path class="flow-link" fill="${color}" d="M${x0},${y0.toFixed(1)} ` +
      `C${mx},${y0.toFixed(1)} ${mx},${y1.toFixed(1)} ${x1},${y1.toFixed(1)} ` +
      `L${x1},${(y1 + h1).toFixed(1)} ` +
      `C${mx},${(y1 + h1).toFixed(1)} ${mx},${(y0 + h0).toFixed(1)} ` +
      `${x0},${(y0 + h0).toFixed(1)} Z"/>`;
  };
  const nodeSvg = (node, x, color, anchorLabel) =>
    `<rect x="${x}" y="${node.y.toFixed(1)}" width="${barW}" ` +
    `height="${node.h.toFixed(1)}" fill="${color}"/>` +
    `<text class="flow-label" x="${x + barW + 6}" ` +
    `y="${(node.y + node.h / 2).toFixed(1)}" dominant-baseline="middle">` +
    `${escapeHtml(anchorLabel)}</text>`;

  let links = "";
  let sourceY = source.y;
  mids.forEach((mid) => {
    links += link(cols[0] + barW, sourceY, mid.h, cols[1], mid.y, mid.h,
      mid.color);
    sourceY += mid.h;
  });
  let destIndex = 0;
  mids.forEach((mid) => {
    let midY = mid.y;
    mid.destinations.forEach(() => {
      const dest = dests[destIndex++];
      links += link(cols[1] + barW, midY, dest.h, cols[2], dest.y,
        dest.h, mid.color);
      midY += dest.h;
    });
  });

  return `<svg class="flow-diagram" viewBox="0 0 1020 ${height}" ` +
    `role="img" aria-label="Flow diagram: ${flowMoney(total)} of tax on a ` +
    `$100 purchase in ${escapeHtml(loc.locality)}, split into ` +
    `${components.length} components and their destinations. ` +
    `The table below lists every flow in text.">` +
    links +
    nodeSvg(source, cols[0], "#8f1d04",
      `${flowMoney(total)} tax`) +
    mids.map((mid) => nodeSvg(mid, cols[1], mid.color,
      `${mid.label} · ${flowMoney(mid.amount)}`)).join("") +
    dests.map((dest) => nodeSvg(dest, cols[2], dest.color,
      `${dest.label} · ${flowMoney(dest.amount)}`)).join("") +
    `</svg>`;
}

function renderFlow(loc) {
  document.getElementById("flow-modal-title").textContent =
    `Follow $100 in ${loc.locality}`;
  const components = flowModel(loc);
  const schoolYear = schoolEntry(loc)?.division?.fiscal_year;
  const govYear = localGovEntry(loc)?.fiscal_year;
  const rows = components.flatMap((component) =>
    component.destinations.map((dest) => ({ component, dest })));
  document.getElementById("flow-modal-body").innerHTML =
    `<p>A generally-taxable $100 purchase in ${escapeHtml(loc.locality)} ` +
    `carries <strong>${flowMoney(loc.combined_rate)} of tax</strong> ` +
    `(${formatRate(loc.combined_rate)}). Here is where each piece goes. ` +
    `Statutory splits are exact; where money lands in a pooled fund, ` +
    `the destination split is <strong>illustrative</strong> — spread in ` +
    `the fund's actual FY${schoolYear || govYear || ''} spending proportions, because no ` +
    `specific dollar can be traced past the pool.</p>` +
    `<div class="flow-scroll" tabindex="0" role="region" ` +
    `aria-label="Follow the money flow diagram">` +
    flowSvg(loc, components) + `</div>` +
    `<h3>Every flow, in text</h3>` +
    `<div class="table-scroll" tabindex="0" role="region" ` +
    `aria-label="Tax flows from a 100 dollar purchase"><table class="breakdown school-spend flow-table">` +
    `<thead><tr><th scope="col">Component</th><th scope="col">Amount</th>` +
    `<th scope="col">Destination</th><th scope="col">Amount</th>` +
    `<th scope="col">Basis</th></tr></thead><tbody>` +
    rows.map(({ component, dest }) =>
      `<tr><td><span class="swatch" style="background:${component.color}"></span>` +
      `${escapeHtml(component.label)}</td>` +
      `<td>${flowMoneyExact(component.amount)}</td>` +
      `<td>${escapeHtml(dest.label)}</td>` +
      `<td>${flowMoneyExact(dest.amount)}</td>` +
      `<td class="flow-basis">${escapeHtml(dest.basis)}</td></tr>`
    ).join("") +
    `</tbody><tfoot><tr><th scope="row">Total tax on $100</th>` +
    `<td>${flowMoneyExact(loc.combined_rate)}</td><td></td>` +
    `<td>${flowMoneyExact(rows.reduce((s, r) => s + r.dest.amount, 0))}</td>` +
    `<td></td></tr></tfoot></table></div>` +
    `<p class="school-note">School destinations spread the $1.00 ` +
    `education return (part of the 1.375% K-12 share) in the school ` +
    `division's FY${schoolYear || ''} spending proportions; local-government ` +
    `destinations spread the local 1% in the locality's FY${govYear || ''} ` +
    `spending proportions — its education line is the same division ` +
    `operating dollars reported through the locality, so do not add ` +
    `the layers together. Groceries and essential hygiene are taxed ` +
    `at 1% instead and do not follow this flow. Sources and datasets ` +
    `are listed under Sources &amp; datasets below the map.</p>`;
}

/* ---------- Compare two localities ----------
   The detail strip's Compare button opens a panel with a second
   combobox; the pair is shareable as ?locality=a&compare=b and
   both localities are outlined on the map (solid = first, dashed
   blue = comparison). Everything in the table comes from
   rates.json + the compact detail_summary.json, so comparing
   never triggers the lazy full-dataset loads. */
function updateUrl() {
  const params = new URLSearchParams();
  if (selectedSlug) params.set("locality", selectedSlug);
  if (selectedSlug && compareSlug) params.set("compare", compareSlug);
  const query = params.toString();
  history.replaceState(
    null, "", query ? `?${query}` : window.location.pathname);
}

function stackHtml(loc) {
  return COMPONENTS.filter(([field]) => loc[field] > 0)
    .map(
      ([field, , cls]) =>
        `<span class="${cls}" style="width:${(loc[field] / loc.combined_rate) * 100}%"></span>`
    )
    .join("");
}

function compareDelta(a, b, format) {
  if (a === null || a === undefined || b === null || b === undefined) {
    return "—";
  }
  const diff = b - a;
  if (diff === 0) return "same";
  return `${diff > 0 ? "+" : "−"}${format(Math.abs(diff))}`;
}

function renderCompare() {
  const body = document.getElementById("compare-body");
  const hint = document.getElementById("compare-hint");
  const first = bySlug.get(selectedSlug);
  const second = bySlug.get(compareSlug);
  const swapButton = document.getElementById("compare-swap");
  swapButton.hidden = !second;
  if (first && second) {
    swapButton.setAttribute(
      "aria-label",
      `Swap ${first.locality} and ${second.locality}`
    );
  }
  document.getElementById("compare-clear-button").hidden = !second;
  if (!first || !second) {
    body.hidden = true;
    hint.hidden = false;
    return;
  }
  hint.hidden = true;
  body.hidden = false;
  document.getElementById("compare-title").textContent =
    `${first.locality} vs ${second.locality}`;
  document.getElementById("compare-caption").textContent =
    `Side-by-side comparison of ${first.locality} and ` +
    `${second.locality}; difference is ${second.locality} minus ` +
    `${first.locality}.`;
  const head = (loc) =>
    `<th scope="col">${escapeHtml(loc.locality)}` +
    `<span class="compare-rate">${formatRate(loc.combined_rate)}</span></th>`;
  document.getElementById("compare-head").innerHTML =
    `<tr><th scope="col"><span class="sr-only">Measure</span></th>` +
    head(first) + head(second) +
    `<th scope="col">Difference</th></tr>`;

  const sumA = summaryEntry(first) || {};
  const sumB = summaryEntry(second) || {};
  const money = (v) =>
    v === null || v === undefined ? "—" : formatDollarsShort(v);
  const moneyExact = (v) =>
    v === null || v === undefined
      ? "—"
      : exactDollarsHtml(v);
  const count = (v) =>
    v === null || v === undefined ? "—" : formatCount(v);
  const row = (label, a, b, format, deltaFormat = format) =>
    `<tr><th scope="row">${label}</th><td>${format(a)}</td>` +
    `<td>${format(b)}</td>` +
    `<td class="compare-delta">${compareDelta(a, b, deltaFormat)}</td></tr>`;
  const group = (label) =>
    `<tr class="compare-group"><th scope="colgroup" colspan="4">${label}</th></tr>`;
  const ratePts = (v) => `${v.toFixed(1)} pts`;
  const componentRows = COMPONENTS.filter(
    ([field]) => first[field] > 0 || second[field] > 0
  ).map(([field, label]) => {
    let name = label;
    if (field === "additional_local_rate") {
      const labels = [...new Set(
        [first, second].filter((loc) => loc[field] > 0)
          .map((loc) => additionalLabel(loc)))];
      name = labels.join(" / ");
    }
    return row(
      name,
      first[field], second[field],
      (v) => (v > 0 ? formatRate(v) : "—"),
      ratePts
    );
  }).join("");
  const received = (sum, i) => (sum.received ? sum.received[i] : null);
  const receivedTotal = (sum) =>
    sum.received ? sum.received[1] + sum.received[2] : null;
  const schools = (sum, i) => (sum.schools ? sum.schools[i] : null);
  const govTotal = (sum) =>
    sum.local_gov && sum.local_gov[1] === "reported"
      ? sum.local_gov[2] : null;
  const govPerResident = (sum) =>
    govTotal(sum) !== null && sum.local_gov[3]
      ? govTotal(sum) / sum.local_gov[3] : null;
  const capital = (sum, i) =>
    sum.school_capital ? sum.school_capital[i] : null;
  const capitalCell = (sum) =>
    sum.local_gov && sum.local_gov[1] !== "reported"
      ? "Not yet reported" : moneyExact(capital(sum, 0));
  const govCell = (sum) =>
    sum.local_gov && sum.local_gov[1] !== "reported"
      ? "Not yet reported" : moneyExact(govTotal(sum));
  const transport = (sum, i) =>
    sum.transportation ? sum.transportation[i] : null;
  const taxable = (sum, i) =>
    sum.taxable_sales ? sum.taxable_sales[i] : null;
  const taxableYear = taxable(sumA, 0) || taxable(sumB, 0) || "";
  const fiscalYear = received(sumA, 0) || received(sumB, 0) || "";
  const yearCount = received(sumA, 4) || received(sumB, 4) || "";

  document.getElementById("compare-rows").innerHTML =
    group("Sales tax rate") +
    row("Combined general rate", first.combined_rate,
      second.combined_rate, formatRate, ratePts) +
    `<tr><th scope="row">Rate components</th>` +
    `<td><div class="stack" aria-hidden="true">${stackHtml(first)}</div></td>` +
    `<td><div class="stack" aria-hidden="true">${stackHtml(second)}</div></td>` +
    `<td class="compare-delta">—</td></tr>` +
    componentRows +
    row("Tax on $100", first.combined_rate, second.combined_rate,
      (v) => `$${v.toFixed(2)}`, (v) => `$${v.toFixed(2)}`) +
    row("Groceries & hygiene", first.grocery_rate, second.grocery_rate,
      formatRate, ratePts) +
    group(`What each locality received (FY${fiscalYear})`) +
    `<tr><th scope="row">Total received</th>` +
    `<td>${moneyExact(receivedTotal(sumA))}</td>` +
    `<td>${moneyExact(receivedTotal(sumB))}</td>` +
    `<td class="compare-delta">${compareDelta(
      receivedTotal(sumA), receivedTotal(sumB), money)}</td></tr>` +
    row("Education return", received(sumA, 1), received(sumB, 1),
      moneyExact, money) +
    row("Local option", received(sumA, 2), received(sumB, 2),
      moneyExact, money) +
    row(`${yearCount}-year total received`, received(sumA, 3),
      received(sumB, 3), moneyExact, money) +
    group(`Schools (FY${schools(sumA, 5) || schools(sumB, 5) || fiscalYear} division)`) +
    row("Schools", schools(sumA, 0), schools(sumB, 0), count) +
    row("Students", schools(sumA, 1), schools(sumB, 1), count) +
    row("Teachers (FTE)", schools(sumA, 2), schools(sumB, 2),
      (v) => (v === null || v === undefined ? "—" : formatFte(v)),
      (v) => formatFte(v)) +
    row("Sales tax per pupil", schools(sumA, 3), schools(sumB, 3),
      (v) => (v === null || v === undefined ? "—" : formatDollars(v)),
      formatDollars) +
    row("Operating spending per pupil", schools(sumA, 4),
      schools(sumB, 4),
      (v) => (v === null || v === undefined ? "—" : formatDollars(v)),
      formatDollars) +
    `<tr><th scope="row">School capital + debt (locality books)</th>` +
    `<td>${capitalCell(sumA)}</td><td>${capitalCell(sumB)}</td>` +
    `<td class="compare-delta">${compareDelta(
      capital(sumA, 0), capital(sumB, 0), money)}</td></tr>` +
    row("School capital + debt per pupil", capital(sumA, 1),
      capital(sumB, 1),
      (v) => (v === null || v === undefined ? "—" : formatDollars(v)),
      formatDollars) +
    (capital(sumA, 2) !== null || capital(sumB, 2) !== null
      ? row(`Additional 1% school tax, cumulative thru ` +
          `FY${(sumA.local_gov || sumB.local_gov || [])[0] || fiscalYear}`,
          capital(sumA, 2), capital(sumB, 2), moneyExact, money)
      : "") +
    group(`Local government (FY${(sumA.local_gov || sumB.local_gov || [])[0] || fiscalYear})`) +
    `<tr><th scope="row">Total spending</th><td>${govCell(sumA)}</td>` +
    `<td>${govCell(sumB)}</td>` +
    `<td class="compare-delta">${compareDelta(
      govTotal(sumA), govTotal(sumB), money)}</td></tr>` +
    row("Spending per resident", govPerResident(sumA),
      govPerResident(sumB),
      (v) => (v === null || v === undefined ? "—" : formatDollars(v)),
      formatDollars) +
    group(`Transportation (FY${transport(sumA, 2) || transport(sumB, 2)}–FY${transport(sumA, 3) || transport(sumB, 3)} plan)`) +
    row("Programmed projects", transport(sumA, 0), transport(sumB, 0),
      count) +
    row("Programmed allocations", transport(sumA, 1),
      transport(sumB, 1), moneyExact, money) +
    group(`Reported taxable sales (CY${taxableYear})`) +
    row("Taxable sales", taxable(sumA, 1), taxable(sumB, 1),
      moneyExact, money) +
    row("Rank of 133 (1 = largest)", taxable(sumA, 2),
      taxable(sumB, 2), count) +
    row("Taxable sales per resident", taxable(sumA, 3),
      taxable(sumB, 3),
      (v) => (v === null || v === undefined ? "—" : formatDollars(v)),
      formatDollars);
}

function syncCompareMap() {
  for (const [slug, path] of pathsBySlug) {
    const isCompare = slug === compareSlug;
    path.classList.toggle("is-compare", isCompare);
    const loc = bySlug.get(slug);
    path.setAttribute(
      "aria-label",
      `${loc.locality}: ${formatRate(loc.combined_rate)} combined ` +
      `sales tax${isCompare ? " (comparison locality)" : ""}`
    );
  }
  const comparePath = compareSlug && pathsBySlug.get(compareSlug);
  if (comparePath) localityLayer.appendChild(comparePath);
  const selectedPath = selectedSlug && pathsBySlug.get(selectedSlug);
  if (selectedPath) localityLayer.appendChild(selectedPath);
}

function setComparePanel(open) {
  comparePanelOpen = open;
  document.getElementById("compare-panel").hidden = !open;
  document.getElementById("compare-button")
    .setAttribute("aria-expanded", String(open));
  if (!open) closeCompareList();
}

function setCompare(slug, { announce = true, focusTitle = false } = {}) {
  const loc = bySlug.get(slug);
  if (!loc || slug === selectedSlug) return;
  compareSlug = slug;
  setComparePanel(true);
  document.getElementById("compare-search").value = loc.locality;
  syncCompareClear();
  closeCompareList();
  syncCompareMap();
  renderCompare();
  updateUrl();
  if (announce) {
    const first = bySlug.get(selectedSlug);
    document.getElementById("compare-live").textContent =
      `Comparing ${first.locality} (${formatRate(first.combined_rate)}) ` +
      `with ${loc.locality} (${formatRate(loc.combined_rate)}).`;
  }
  if (focusTitle) {
    document.getElementById("compare-title").focus({ preventScroll: true });
    document.getElementById("compare-panel")
      .scrollIntoView({ behavior: scrollBehavior(), block: "nearest" });
  }
}

function clearCompare({ announce = false } = {}) {
  compareSlug = null;
  document.getElementById("compare-title").textContent =
    "Compare localities";
  document.getElementById("compare-search").value = "";
  syncCompareClear();
  closeCompareList();
  syncCompareMap();
  renderCompare();
  updateUrl();
  if (announce) {
    document.getElementById("compare-live").textContent =
      "Comparison cleared.";
  }
}

function swapCompare() {
  if (!selectedSlug || !compareSlug) return;
  const first = selectedSlug;
  const second = compareSlug;
  // selectLocality would clear a compare equal to the new primary,
  // so clear first, select, then set the old primary as comparison.
  compareSlug = null;
  selectLocality(second, { scrollIfOffscreen: false });
  setCompare(first, { announce: false });
  document.getElementById("compare-live").textContent =
    `Swapped: now comparing ${bySlug.get(second).locality} with ` +
    `${bySlug.get(first).locality}.`;
  // renderCompare transiently hid Swap/Clear; keep focus on Swap
  // instead of dropping it to <body>.
  document.getElementById("compare-swap").focus({ preventScroll: true });
}

/* Single selection path for map click/tap, keyboard, search, and
   deep links: every path syncs the detail panel, map highlight,
   search box, region chips, and the ?locality= URL identically. */
/* ---------- Nov 2026 referenda tracker layer ----------
   Current-rate choropleth is unchanged; the referenda layer is a
   pattern+color overlay loaded lazily (toggle or section in view).
   Authorized is not adopted is not collecting -- see #referenda. */
const REF_LABELS = {
  adopted: "Passed — ordinance adopted",
  pending: "Passed — ordinance pending",
  unknown: "Passed — ordinance unknown",
  failed: "Failed",
  scheduled: "Vote scheduled Apr 6, 2027",
  none: "No Nov 2026 referendum",
};
function referendumEntry(loc) {
  return referendaTable ? tableEntry(referendaTable, loc) : null;
}
function referendumLabel(loc) {
  const entry = referendumEntry(loc);
  if (!entry) return REF_LABELS.none;
  const yes = entry.yes_percent === null ? "" :
    ` (${entry.yes_percent.toFixed(2)}% yes)`;
  return `${REF_LABELS[entry.map_status]}${yes}`;
}
function ensureRefPatterns() {
  if (svg.querySelector("#ref-patterns")) return;
  const defs = document.createElementNS(SVG_NS, "defs");
  defs.id = "ref-patterns";
  const mk = (id, w, h, inner, rotate) => {
    const pat = document.createElementNS(SVG_NS, "pattern");
    pat.id = id;
    pat.setAttribute("width", w);
    pat.setAttribute("height", h);
    pat.setAttribute("patternUnits", "userSpaceOnUse");
    if (rotate) pat.setAttribute("patternTransform", `rotate(${rotate})`);
    pat.innerHTML = inner;
    defs.appendChild(pat);
  };
  const bg = `<rect class="ref-pattern-bg" width="8" height="8"></rect>`;
  mk("ref-adopted", 8, 8, `<rect class="ref-pattern-adopted" width="8" height="8"></rect>`);
  mk("ref-pending", 8, 8, bg + `<path class="ref-pattern-pending" d="M0 8 L8 0" stroke-width="3"></path>`);
  mk("ref-unknown", 8, 8, bg + `<circle class="ref-pattern-unknown" cx="4" cy="4" r="2"></circle>`);
  mk("ref-failed", 8, 8, bg + `<path class="ref-pattern-failed" d="M0 0 L8 8 M8 0 L0 8" stroke-width="1.6"></path>`);
  mk("ref-scheduled", 8, 8, bg + `<path class="ref-pattern-scheduled" d="M4 0 L4 8" stroke-width="3"></path>`);
  mk("ref-none", 8, 8, `<rect class="ref-pattern-none" width="8" height="8"></rect>`);
  svg.insertBefore(defs, svg.firstChild);
}
function applyMapLayer() {
  const legend = document.getElementById("legend");
  if (mapLayer === "referenda") {
    ensureRefPatterns();
    const counts = {};
    for (const loc of localities) {
      const entry = referendumEntry(loc);
      const status = entry ? entry.map_status : "none";
      counts[status] = (counts[status] || 0) + 1;
      const path = pathsBySlug.get(loc.slug);
      if (!path) continue;
      path.setAttribute("fill", `url(#ref-${status})`);
      path.setAttribute("aria-label",
        `${loc.locality}: ${referendumLabel(loc)}; current rate ` +
        `${formatRate(loc.combined_rate)}`);
      const title = path.querySelector("title");
      if (title) title.textContent = `${loc.locality} — ${referendumLabel(loc)}`;
    }
    legend.setAttribute("aria-label",
      "Legend: November 2026 referendum status (pattern and color)");
    legend.innerHTML = Object.keys(REF_LABELS).map((status) =>
      `<span class="legend-item"><span class="swatch swatch-ref-${status}" ` +
      `aria-hidden="true"></span>${REF_LABELS[status]} ` +
      `(${counts[status] || 0})</span>`).join("");
    svg.setAttribute("aria-label",
      "Map of Virginia localities by November 2026 additional-tax " +
      "referendum status, pattern and color. Current rates are " +
      "unchanged; no new tax is collecting. Tab to the map, use " +
      "arrow keys, press Enter to select, or use search above.");
  } else {
    for (const loc of localities) {
      const path = pathsBySlug.get(loc.slug);
      if (!path) continue;
      path.setAttribute("fill", `var(--${rateClass(loc.combined_rate)})`);
      path.setAttribute("aria-label",
        `${loc.locality}: ${formatRate(loc.combined_rate)} combined sales tax`);
      const title = path.querySelector("title");
      if (title) {
        title.textContent = `${loc.locality} — ${formatRate(loc.combined_rate)}`;
      }
    }
    legend.setAttribute("aria-label", "Legend: combined sales tax rate");
    renderLegend();
    svg.setAttribute("aria-label",
      "Choropleth map of Virginia localities colorized by combined " +
      "sales tax rate. Tab to the map, use arrow keys to move " +
      "between localities, and press Enter to select. Or use the " +
      "search box above.");
  }
  document.querySelectorAll("[data-map-layer]").forEach((button) => {
    const active = button.dataset.mapLayer === mapLayer;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-pressed", String(active));
  });
}
async function setMapLayer(layer) {
  if (layer === "referenda") {
    try {
      await loadReferenda();
      renderReferendaTable();
    } catch {
      document.getElementById("map-layer-status").textContent =
        "Referenda data failed to load; showing current rates.";
      return;
    }
  }
  mapLayer = layer;
  applyMapLayer();
  document.getElementById("map-layer-status").textContent =
    layer === "referenda"
      ? "Referenda layer: 15 passed (5 adopted, 5 pending, 5 unknown), " +
        "32 failed, 1 scheduled, 85 no referendum. No new tax collecting."
      : "Current-rates layer.";
  if (selectedSlug) renderReferendum(bySlug.get(selectedSlug));
}
function ordinanceText(entry) {
  const labels = {
    adopted: `Adopted ${entry.ordinance_date}`,
    advanced: "Advanced (not adopted)",
    hearing_scheduled: `Hearing ${entry.next_step_date}`,
    unknown: "Unknown — no action found",
    not_applicable: "—",
    scheduled_election: `Vote ${entry.election_date}`,
  };
  return labels[entry.ordinance_status] || entry.ordinance_status;
}
function renderReferendaTable() {
  const tbody = document.getElementById("referenda-rows");
  if (!tbody || !referendaTable || tbody.children.length) return;
  const rows = materializeAll(referendaTable).sort((a, b) =>
    (b.yes_percent ?? -1) - (a.yes_percent ?? -1) ||
    a.locality.localeCompare(b.locality));
  tbody.innerHTML = rows.map((entry) => {
    const yes = entry.yes_percent === null ? "—" :
      `${entry.yes_percent.toFixed(2)}% ` +
      `(${entry.yes_votes.toLocaleString("en-US")}–` +
      `${entry.no_votes.toLocaleString("en-US")})`;
    return `<tr><td><span class="swatch swatch-ref-${entry.map_status}" ` +
      `aria-hidden="true"></span>${escapeHtml(entry.locality)}</td>` +
      `<td class="ref-badge">${escapeHtml(REF_LABELS[entry.map_status])}</td>` +
      `<td>${yes}</td><td>${escapeHtml(ordinanceText(entry))}</td>` +
      `<td>${escapeHtml(entry.effective_claim || "Not set")}</td>` +
      `<td>No</td></tr>`;
  }).join("");
  const status = document.getElementById("referenda-status");
  if (status) {
    status.textContent =
      `48 rows as of ${referendaData.as_of}: 47 voted Nov 3, 2026 ` +
      `(15 passed, 32 failed) plus Washington County scheduled. ` +
      `Sorted by yes %.`;
  }
  syncScrollRegions();
}
function renderReferendum(loc) {
  const el = document.getElementById("referendum-counters");
  if (!el || !loc) return;
  if (!referendaTable) {
    el.textContent =
      "Tracker loads with the referenda layer or section below.";
    return;
  }
  const entry = referendumEntry(loc);
  el.textContent = entry
    ? `${referendumLabel(loc)} · ${ordinanceText(entry)} · ` +
      `collecting: no. ${entry.notes}`
    : "No Nov 2026 referendum here; current rate unchanged.";
}
function initReferenda() {
  document.querySelectorAll("[data-map-layer]").forEach((button) => {
    button.addEventListener("click", () =>
      setMapLayer(button.dataset.mapLayer));
    for (const type of ["pointerenter", "focus"]) {
      button.addEventListener(type, () => {
        if (button.dataset.mapLayer === "referenda") {
          prefetchLayers(["referenda"]);
        }
      });
    }
  });
  const section = document.getElementById("referenda");
  const load = () => loadReferenda()
    .then(() => {
      renderReferendaTable();
      if (selectedSlug) renderReferendum(bySlug.get(selectedSlug));
    })
    .catch(() => {
      const status = document.getElementById("referenda-status");
      if (status) {
        status.innerHTML =
          `Tracker table failed to load. ` +
          `<button type="button" id="referenda-retry">Retry</button>`;
        document.getElementById("referenda-retry")
          .addEventListener("click", load);
      }
    });
  if ("IntersectionObserver" in window && section) {
    const observer = new IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        observer.disconnect();
        load();
      }
    }, { rootMargin: "400px" });
    observer.observe(section);
  } else {
    load();
  }
}

/* ---------- Meals + lodging stacking ----------
   Additive on the same charge: sales + meals, or sales +
   TOT-local + TOT-regional + flat bed tax (never folded into
   a percentage). Blank meals = not reported, never zero; an
   unverified TOT split (Manassas Park) shows no total. */
function formatRateExact(rate) {
  return `${Number(rate.toFixed(2))}%`;
}
function mealsLodgingEntry(loc) {
  return mealsLodgingTable ? tableEntry(mealsLodgingTable, loc) : null;
}
function renderMealsLodging(loc) {
  const el = document.getElementById("meals-lodging-counters");
  if (!el || !loc) return;
  if (!mealsLodgingTable) {
    el.textContent = "Loading meals + lodging…";
    loadMealsLodging()
      .then(() => {
        if (selectedSlug === loc.slug) renderMealsLodging(loc);
      })
      .catch(() => {
        if (selectedSlug === loc.slug) {
          el.textContent = "Meals + lodging data failed to load.";
        }
      });
    return;
  }
  const e = mealsLodgingEntry(loc);
  if (!e) { el.textContent = "Not in the meals + lodging dataset."; return; }
  const sales = loc.combined_rate;
  const rows = [];
  if (e.meals_rate === null) {
    rows.push("Meals tax: not reported (blank is never zero) — " +
      "$50 meal total not computed.");
  } else {
    const total = 50 * (1 + e.effective_meal_rate / 100);
    rows.push(`Meals ${formatRateExact(e.meals_rate)} ` +
      `(${e.meals_source === "locality" ? "locality-verified" : "Weldon Cooper 2025"}` +
      `${e.meals_effective_from ? `, from ${e.meals_effective_from}` : ""}): ` +
      `$50 meal = ${formatRateExact(sales)} sales + ` +
      `${formatRateExact(e.meals_rate)} meals = ` +
      `${formatRateExact(e.effective_meal_rate)} · ` +
      `${formatDollarsExact(total)}.`);
  }
  if (e.tot_local_rate === null) {
    rows.push(`Lodging TOT chart ${formatRateExact(e.tot_chart_rate)} + ` +
      `${formatRateExact(e.tot_regional_rate)} regional: split ` +
      "unverified — $150 night total not computed.");
  } else {
    const flat = e.bed_flat_per_night || 0;
    const total = 150 * (1 + e.effective_lodging_rate / 100) + flat;
    const parts = [`${formatRateExact(sales)} sales`,
      `${formatRateExact(e.tot_local_rate)} local TOT`];
    if (e.tot_regional_rate) {
      parts.push(`${formatRateExact(e.tot_regional_rate)} regional TOT`);
    }
    rows.push(`Lodging: $150 night = ${parts.join(" + ")} = ` +
      `${formatRateExact(e.effective_lodging_rate)}` +
      `${flat ? ` + ${formatDollarsExact(flat)}/night bed tax` : ""} · ` +
      `${formatDollarsExact(total)}.`);
  }
  if (e.conditional_note) rows.push(e.conditional_note);
  if (e.notes) rows.push(e.notes);
  el.innerHTML = rows.map((row) =>
    `<span class="meals-lodging-row">${escapeHtml(row)}</span>`).join("");
}

function selectLocality(slug,
    { scrollIfOffscreen = true, focusDetail = false } = {}) {
  const loc = bySlug.get(slug);
  if (!loc) return;
  // A locality cannot compare with itself: selecting the comparison
  // locality as the primary drops the comparison.
  if (slug === compareSlug) {
    compareSlug = null;
    document.getElementById("compare-search").value = "";
    syncCompareClear();
    syncCompareMap();
  }
  if (selectedSlug && pathsBySlug.has(selectedSlug)) {
    pathsBySlug.get(selectedSlug).classList.remove("is-selected");
    pathsBySlug.get(selectedSlug).setAttribute("aria-pressed", "false");
  }
  selectedSlug = slug;
  const path = pathsBySlug.get(slug);
  if (path) {
    path.classList.add("is-selected");
    path.setAttribute("aria-pressed", "true");
    // Raise above neighbouring localities only — appending to the
    // locality layer keeps the path below the region-label layer.
    // (Appending to the <svg> here used to move selected paths after
    // the labels, so their fills covered the label text.)
    localityLayer.appendChild(path);
  }

  document.getElementById("detail-name").textContent = loc.locality;
  // Concise live announcement; the full panel is not a live region,
  // so screen readers are not read the entire breakdown/history.
  document.getElementById("detail-live").textContent =
    `${loc.locality}: ${formatRate(loc.combined_rate)} combined general sales tax rate.`;
  document.getElementById("detail-summary").textContent =
    `${loc.locality_type === "city" ? "Independent city" : "County"} · ` +
    `${REGION_LABELS[loc.region]}`;
  document.getElementById("detail-combined").textContent = formatRate(loc.combined_rate);

  const stack = document.getElementById("detail-stack");
  stack.innerHTML = COMPONENTS.filter(([field]) => loc[field] > 0)
    .map(
      ([field, , cls]) =>
        `<span class="${cls}" style="width:${(loc[field] / loc.combined_rate) * 100}%"></span>`
    )
    .join("");

  document.getElementById("detail-breakdown").innerHTML = COMPONENTS.filter(
    ([field]) => loc[field] > 0
  )
    .map(([field, label]) => {
      const name = field === "additional_local_rate" ? additionalLabel(loc) : label;
      return `<tr><td>${escapeHtml(name)}</td><td>${formatRate(loc[field])}</td></tr>`;
    })
    .join("");

  document.getElementById("detail-hundred").textContent =
    `$${loc.combined_rate.toFixed(2)}`;
  document.getElementById("detail-grocery").textContent = formatRate(loc.grocery_rate);
  const detailCode = document.getElementById("detail-fips");
  detailCode.textContent =
    `Virginia locality code ${loc.locality_code} · ` +
    `Census FIPS code ${loc.fips}`;
  detailCode.hidden = false;
  renderReceived(loc);
  renderSchools(loc);
  renderLocalGov(loc);
  renderTransportation(loc);
  renderTaxableSales(loc);
  renderReferendum(loc);
  renderMealsLodging(loc);
  // Dialog bodies (incl. Follow $100) render on open, cached per
  // locality -- building all five here made every selection pay
  // for dialogs the reader may never open.
  document.getElementById("detail-placeholder").hidden = true;
  document.getElementById("detail-body").hidden = false;

  // Sync every other control to this selection, whichever path chose it.
  document.getElementById("locality-search").value = loc.locality;
  syncComboboxClear();
  closeLocalityList();
  // If a region filter is active and this locality is outside it, follow
  // the selection (without forcing a zoom change) so the selected
  // locality is never dimmed under a contradicting chip. On "All
  // Virginia" there is nothing to contradict, so the chip stays put.
  if (activeRegion !== "all" && activeRegion !== loc.region) {
    setRegion(loc.region, { zoom: false });
  }
  updateUrl();
  // Keep an open comparison in sync with the new primary.
  if (comparePanelOpen) renderCompare();
  syncScrollRegions();
  if (compareSlug) syncCompareMap();

  setMapRoving(loc.slug);
  // Scroll the detail panel into view only when it is off-screen.
  // Keyboard/search selection also moves focus to the detail
  // heading: scrolling away from a focus point left on the search
  // box (now off-screen) strands keyboard/screen-reader users.
  const detail = document.getElementById("detail");
  const rect = detail.getBoundingClientRect();
  if (focusDetail) {
    document.getElementById("detail-name")
      .focus({ preventScroll: true });
  }
  if ((scrollIfOffscreen || focusDetail) &&
      (rect.bottom < 0 || rect.top > window.innerHeight)) {
    detail.scrollIntoView({ behavior: scrollBehavior(), block: "nearest" });
  }
}

/* Inverse of selectLocality: back to the placeholder state — detail
   panel, map highlight, search text, region chip, and ?locality=
   all reset together. */
function clearSelection() {
  if (selectedSlug && pathsBySlug.has(selectedSlug)) {
    pathsBySlug.get(selectedSlug).classList.remove("is-selected");
    pathsBySlug.get(selectedSlug).setAttribute("aria-pressed", "false");
  }
  selectedSlug = null;
  compareSlug = null;
  document.getElementById("compare-search").value = "";
  document.getElementById("compare-title").textContent =
    "Compare localities";
  syncCompareClear();
  syncCompareMap();
  setComparePanel(false);
  document.getElementById("detail-name").textContent = "Select a locality";
  document.getElementById("detail-summary").textContent =
    "Click or tap a county or city on the map or search by name " +
    "to see how its rate is built.";
  document.getElementById("detail-live").textContent = "Selection cleared.";
  document.getElementById("detail-body").hidden = true;
  document.getElementById("detail-placeholder").hidden = false;
  document.getElementById("detail-fips").hidden = true;
  document.getElementById("locality-search").value = "";
  setRegion("all");
  updateUrl();
  closeLocalityList();
  syncComboboxClear();
}

function setRegion(region, { zoom = true, announce = false } = {}) {
  activeRegion = region;
  document.querySelectorAll(".region-chips .chip").forEach((chip) => {
    const isActive = chip.dataset.region === region;
    chip.classList.toggle("is-active", isActive);
    chip.setAttribute("aria-pressed", String(isActive));
  });
  for (const [slug, path] of pathsBySlug) {
    const loc = bySlug.get(slug);
    path.classList.toggle(
      "is-dimmed",
      region !== "all" && loc.region !== region
    );
  }
  if (announce) {
    const count = region === "all"
      ? localities.length
      : localities.filter((loc) => loc.region === region).length;
    const label = region === "all" ? "All Virginia" : REGION_LABELS[region];
    document.getElementById("region-status").textContent =
      `${label}: ${count} ${count === 1 ? "locality" : "localities"} ` +
      (region === "all" ? "shown." : "highlighted.");
  }
  if (!zoom) return;
  if (region === "all" || region === "general") {
    view = { ...fullView };
    applyView();
  } else if (regionBounds[region]) {
    zoomToBounds(regionBounds[region], 0.18);
  }
}

/* ---------- Fiscal dollar history (state 4.3% cards) ---------- */
function formatBillions(value) {
  return `$${(value / 1e9).toFixed(2)}B`;
}

async function renderFiscalHistory() {
  // Independent of the map: if this fails, the static fallback figures
  // in index.html (guard-tested against the CSV) simply stay.
  let payload;
  try {
    const response = await fetch("data/fiscal_history.json");
    if (!response.ok) return;
    payload = await response.json();
  } catch {
    return;
  }
  if (!isTable(payload.fiscal_years) || payload.fiscal_years.rows.length === 0) {
    return;
  }
  const years = materializeAll(payload.fiscal_years);
  const latest = years[years.length - 1];
  const prior = years.slice(0, -1);
  document.querySelectorAll("[data-fiscal-amount]").forEach((el) => {
    const field = el.dataset.fiscalAmount;
    if (typeof latest[field] !== "number") return;
    const star = field === "general_fund_unrestricted" ? "*" : "";
    el.innerHTML =
      `≈ ${formatBillions(latest[field])} ` +
      `<small>FY${latest.fiscal_year} actual${star}</small>`;
  });
  document.querySelectorAll("[data-fiscal-history]").forEach((el) => {
    const field = el.dataset.fiscalHistory;
    el.textContent = prior
      .filter((year) => typeof year[field] === "number")
      .map((year) => `FY${year.fiscal_year} ≈ ${formatBillions(year[field])}`)
      .join(" · ");
  });
  const totals = document.querySelector("[data-fiscal-totals]");
  if (totals) {
    const parts = years.map(
      (year) => `${formatBillions(year.total)} in FY${year.fiscal_year}`
    );
    totals.textContent =
      parts.length > 1
        ? `${parts.slice(0, -1).join(", ")}, and ${parts[parts.length - 1]}`
        : parts[0];
  }
}

/* ---------- Locality combobox ----------
   Custom dropdown (AdminLTE/Bootstrap dropdown + list-group pattern,
   adapted — no framework) replacing the native datalist popup, which
   Chrome renders full-height, unstyled, and offset from the input.
   Rows carry the rate chip + region; selection routes through the
   same selectLocality path as map click, index, and deep links. */
const REGION_SHORT_LABELS = {
  general: "General rate",
  "northern-virginia": "Northern Virginia",
  "central-virginia": "Central Virginia",
  "hampton-roads": "Hampton Roads",
  "historic-triangle": "Historic Triangle",
  "additional-local": "Additional local tax",
};

/* One combobox implementation, two instances: the primary search
   and the compare picker. getSelectedSlug is the slug this box
   checkmarks/syncs to; onChoose/onClear are the instance's actions. */
function createCombobox({ boxId, inputId, listboxId, toggleId, clearId,
    statusId, optionPrefix, getSelectedSlug, onChoose, onClear,
    multicolumn = false }) {
  const box = document.getElementById(boxId);
  const input = document.getElementById(inputId);
  const listbox = document.getElementById(listboxId);
  const toggle = document.getElementById(toggleId);
  const clearButton = document.getElementById(clearId);
  const statusEl = document.getElementById(statusId);
  let filtered = localities;
  let activeIndex = -1;
  let isOpen = false;
  let lastQuery = "";

  // Multicolumn primary menu (compare picker stays single-column):
  // 3 columns >=64rem, 2 at 48-64rem, 1 below; <=8 results
  // collapse to one column so short lists don't sprawl. The
  // matchMedia breakpoints mirror style.css exactly so the JS
  // arrow-key step and the CSS grid never disagree.
  const mqThreeCol = window.matchMedia("(min-width: 64rem)");
  const mqTwoCol = window.matchMedia("(min-width: 48rem)");
  function columnCount() {
    if (!multicolumn || filtered.length <= 8) return 1;
    if (mqThreeCol.matches) return 3;
    if (mqTwoCol.matches) return 2;
    return 1;
  }
  function syncColumns() {
    const cols = columnCount();
    listbox.classList.toggle("is-multicolumn", cols > 1);
    listbox.dataset.columns = String(cols);
    return cols;
  }
  if (multicolumn) {
    const onBreakpointChange = () => {
      syncColumns();
      if (isOpen) scrollActiveIntoList();
    };
    mqThreeCol.addEventListener("change", onBreakpointChange);
    mqTwoCol.addEventListener("change", onBreakpointChange);
  }

  function highlightedName(loc, query) {
    const name = loc.locality;
    const at = query ? name.toLowerCase().indexOf(query) : -1;
    if (at < 0) return escapeHtml(name);
    return (
      escapeHtml(name.slice(0, at)) +
      `<mark>${escapeHtml(name.slice(at, at + query.length))}</mark>` +
      escapeHtml(name.slice(at + query.length))
    );
  }

  // Rows are built once (on idle after init, or first open) and
  // then toggled/reordered: rebuilding 133 rows via innerHTML on
  // every open/keystroke was a measurable long task on slow
  // devices. Render diffs against the previous state so a
  // keystroke only writes the rows that actually changed.
  const rowBySlug = new Map();
  let rowsBuilt = false;
  let lastVisible = new Set();
  let lastOrderKey = "";
  const emptyRow = document.createElement("li");
  emptyRow.className = "combobox-empty";
  emptyRow.setAttribute("role", "option");
  emptyRow.setAttribute("aria-selected", "false");
  emptyRow.setAttribute("aria-disabled", "true");
  emptyRow.hidden = true;

  function buildRows() {
    if (rowsBuilt) return;
    rowsBuilt = true;
    for (const loc of localities) {
      const tier = loc.combined_rate.toFixed(1).replace(".", "");
      const li = document.createElement("li");
      li.className = "combobox-option";
      li.setAttribute("role", "option");
      li.id = `${optionPrefix}-option-${loc.slug}`;
      li.dataset.slug = loc.slug;
      li.setAttribute("aria-selected", "false");
      li.title = loc.locality;
      li.hidden = true;
      li.innerHTML =
        `<span class="combobox-check" aria-hidden="true"></span>` +
        `<span class="combobox-name">${escapeHtml(loc.locality)}</span>` +
        `<span class="combobox-meta">` +
        `<span class="combobox-region${loc.region === "general" ? " combobox-region-general" : ""}">${REGION_SHORT_LABELS[loc.region]}</span>` +
        `<span class="combobox-rate"><span class="combobox-dot swatch-${tier}" ` +
        `aria-hidden="true"></span>${formatRate(loc.combined_rate)}</span>` +
        `</span>`;
      rowBySlug.set(loc.slug, {
        li,
        check: li.querySelector(".combobox-check"),
        name: li.querySelector(".combobox-name"),
        highlight: null,
        selected: false,
      });
      listbox.appendChild(li);
    }
    listbox.appendChild(emptyRow);
  }
  if ("requestIdleCallback" in window) {
    requestIdleCallback(buildRows, { timeout: 3000 });
  }

  function scrollActiveIntoList() {
    const active = filtered[activeIndex] &&
      rowBySlug.get(filtered[activeIndex].slug).li;
    if (!active || listbox.hidden) return;
    // Scroll only the listbox; scrollIntoView also scrolls page
    // ancestors (the scroll-trap class).
    const top = active.offsetTop;
    const bottom = top + active.offsetHeight;
    if (top < listbox.scrollTop) listbox.scrollTop = top;
    else if (bottom > listbox.scrollTop + listbox.clientHeight) {
      listbox.scrollTop = bottom - listbox.clientHeight;
    }
  }
  function render(query) {
    lastQuery = query;
    buildRows();
    syncColumns();
    const visible = new Set(filtered.map((loc) => loc.slug));
    const orderKey = filtered.map((loc) => loc.slug).join(",");
    const reorder = orderKey !== lastOrderKey;
    lastOrderKey = orderKey;
    filtered.forEach((loc, i) => {
      const row = rowBySlug.get(loc.slug);
      const selected = loc.slug === getSelectedSlug();
      if (row.li.hidden) row.li.hidden = false;
      row.li.classList.toggle("is-active", i === activeIndex);
      if (row.selected !== selected) {
        row.selected = selected;
        row.li.classList.toggle("is-selected", selected);
        row.li.setAttribute("aria-selected", String(selected));
        row.check.textContent = selected ? "✓" : "";
      }
      const highlight = highlightedName(loc, query);
      if (row.highlight !== highlight) {
        row.highlight = highlight;
        row.name.innerHTML = highlight;
      }
      if (reorder) listbox.appendChild(row.li);
    });
    for (const slug of lastVisible) {
      if (!visible.has(slug)) rowBySlug.get(slug).li.hidden = true;
    }
    lastVisible = visible;
    if (filtered.length === 0) {
      emptyRow.textContent =
        `No localities match \u201c${input.value.trim()}\u201d`;
      emptyRow.hidden = false;
      listbox.appendChild(emptyRow);
      statusEl.textContent = "No localities match your search.";
    } else {
      emptyRow.hidden = true;
      statusEl.textContent =
        `${filtered.length} ${filtered.length === 1 ? "locality" : "localities"} available.`;
    }
    input.setAttribute(
      "aria-activedescendant",
      activeIndex >= 0 && filtered[activeIndex]
        ? `${optionPrefix}-option-${filtered[activeIndex].slug}`
        : ""
    );
    scrollActiveIntoList();
  }

  function applyFilter(rawQuery, { preferSelected = false } = {}) {
    const query = rawQuery.trim().toLowerCase();
    filtered = query
      ? localities
          .filter(
            (loc) =>
              loc.locality.toLowerCase().includes(query) ||
              loc.slug.replaceAll("-", " ").includes(query)
          )
          .sort((a, b) => {
            const rank = (loc) =>
              loc.locality.toLowerCase().startsWith(query) ? 0 : 1;
            return rank(a) - rank(b) || a.locality.localeCompare(b.locality);
          })
      : localities;
    const selectedAt = filtered.findIndex((loc) => loc.slug === getSelectedSlug());
    activeIndex = preferSelected && selectedAt >= 0
      ? selectedAt
      : filtered.length
        ? 0
        : -1;
    render(query);
  }

  function open({ showAll = false } = {}) {
    // Reopening with the selected name still in the box (the synced
    // state after any selection) shows the full list at the selected
    // row instead of a one-row filter of its own name.
    const selectedName = bySlug.get(getSelectedSlug())?.locality;
    const showAllNow = showAll || input.value.trim() === selectedName;
    // Unhide first so render can position the list
    // at the active (selected) row instead of the top.
    listbox.hidden = false;
    applyFilter(showAllNow ? "" : input.value, { preferSelected: showAllNow });
    isOpen = true;
    input.setAttribute("aria-expanded", "true");
    toggle.setAttribute("aria-expanded", "true");
    toggle.setAttribute("aria-label", "Hide locality list");
    toggle.title = "Hide locality list";
  }

  function close() {
    if (!isOpen) return;
    listbox.hidden = true;
    isOpen = false;
    activeIndex = -1;
    input.setAttribute("aria-expanded", "false");
    input.setAttribute("aria-activedescendant", "");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-label", "Show locality list");
    toggle.title = "Show locality list";
  }
  function syncClear() {
    clearButton.hidden = !(getSelectedSlug() || input.value.trim());
  }
  syncClear();

  function setActive(index) {
    if (!filtered.length) return;
    // Toggle classes in place rather than re-rendering: replacing the
    // row nodes under the pointer on hover would flicker and break
    // the pending mousedown/click on the row being pointed at.
    const previous = filtered[activeIndex] &&
      rowBySlug.get(filtered[activeIndex].slug).li;
    if (previous) previous.classList.remove("is-active");
    activeIndex = (index + filtered.length) % filtered.length;
    const active = rowBySlug.get(filtered[activeIndex].slug).li;
    active.classList.add("is-active");
    input.setAttribute(
      "aria-activedescendant",
      `${optionPrefix}-option-${filtered[activeIndex].slug}`
    );
    scrollActiveIntoList();
  }

  // After a choice, the trailing click/focus bounce must not
  // reopen the list just dismissed (click retargeting when the
  // option hides between mousedown/mouseup varies by browser).
  let suppressOpenUntil = 0;
  function choose(loc) {
    if (!loc) return;
    suppressOpenUntil = Date.now() + 350;
    close();
    onChoose(loc);
  }

  // Refocusing the input after clear/toggle-close must not reopen
  // the list the user just dismissed.
  let suppressFocusOpen = false;
  function focusInput() {
    suppressFocusOpen = true;
    input.focus();
    suppressFocusOpen = false;
  }
  input.addEventListener("focus", () => {
    if (!suppressFocusOpen && Date.now() >= suppressOpenUntil) open();
  });
  input.addEventListener("click", () => {
    if (!isOpen && Date.now() >= suppressOpenUntil) open();
  });
  input.addEventListener("input", () => {
    syncClear();
    applyFilter(input.value);
    listbox.hidden = false;
    isOpen = true;
    input.setAttribute("aria-expanded", "true");
    toggle.setAttribute("aria-expanded", "true");
    toggle.setAttribute("aria-label", "Hide locality list");
    toggle.title = "Hide locality list";
  });
  // Chevron is a real toggle button inside the field. mousedown
  // preventDefault keeps focus in the input so focusout/document
  // handlers can't close the list before the click lands.
  toggle.addEventListener("mousedown", (event) => event.preventDefault());
  toggle.addEventListener("click", () => {
    if (isOpen) {
      close();
    } else {
      open();
      focusInput();
    }
  });
  clearButton.addEventListener("mousedown", (event) => event.preventDefault());
  clearButton.addEventListener("click", () => {
    onClear();
    focusInput();
  });
  input.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (!isOpen) open();
      else setActive(activeIndex + columnCount());
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      if (!isOpen) open();
      else setActive(activeIndex - columnCount());
    } else if (event.key === "ArrowRight" && isOpen && multicolumn) {
      event.preventDefault();
      setActive(activeIndex + 1);
    } else if (event.key === "ArrowLeft" && isOpen && multicolumn) {
      event.preventDefault();
      setActive(activeIndex - 1);
    } else if (event.key === "PageDown" && isOpen) {
      event.preventDefault();
      setActive(Math.min(
        activeIndex + 10 * columnCount(), filtered.length - 1));
    } else if (event.key === "PageUp" && isOpen) {
      event.preventDefault();
      setActive(Math.max(activeIndex - 10 * columnCount(), 0));
    } else if (event.key === "Home" && isOpen) {
      event.preventDefault();
      setActive(0);
    } else if (event.key === "End" && isOpen) {
      event.preventDefault();
      setActive(filtered.length - 1);
    } else if (event.key === "Enter") {
      if (isOpen && activeIndex >= 0) {
        event.preventDefault();
        choose(filtered[activeIndex]);
      }
    } else if (event.key === "Escape" && isOpen) {
      event.preventDefault();
      close();
      // Revert a half-typed filter to the synced selection (or empty).
      input.value = bySlug.get(getSelectedSlug())?.locality ?? "";
      syncClear();
    } else if (event.key === "Escape") {
      // Closed-list Escape only reverts unsynced typed text; it
      // must not silently clear the whole selection/compare.
      const synced = bySlug.get(getSelectedSlug())?.locality ?? "";
      if (input.value !== synced) {
        event.preventDefault();
        input.value = synced;
        syncClear();
      }
    } else if (event.key === "Tab") {
      close();
    }
  });
  // Press on an option, release on an option to choose the row
  // under the cursor at release (native select behavior);
  // dragging off the menu cancels. Requiring press and release
  // on the exact same row silently cancelled real clicks that
  // drifted a few pixels or shifted under layout/scroll between
  // mousedown and mouseup, leaving the menu frozen open.
  // preventDefault keeps focus in the input so blur can't close
  // first.
  let pendingOption = null;
  let pointerInBox = false;
  box.addEventListener("pointerdown", () => { pointerInBox = true; });
  window.addEventListener("pointerup", () => {
    setTimeout(() => { pointerInBox = false; }, 0);
  });
  listbox.addEventListener("mousedown", (event) => {
    const option = event.target.closest(".combobox-option[data-slug]");
    if (!option) return; // scrollbar: let the drag happen
    event.preventDefault();
    pendingOption = option;
  });
  listbox.addEventListener("mouseup", (event) => {
    const option = event.target.closest(".combobox-option[data-slug]");
    const pending = pendingOption;
    pendingOption = null;
    if (pending && option) {
      choose(bySlug.get(option.dataset.slug));
    }
  });
  // Release outside the listbox cancels and must not leave a
  // stale pending press for a later mouseup to act on.
  window.addEventListener("mouseup", () => { pendingOption = null; });
  listbox.addEventListener("mousemove", (event) => {
    const option = event.target.closest(".combobox-option[data-slug]");
    if (!option) return;
    const index = filtered.findIndex((loc) => loc.slug === option.dataset.slug);
    if (index >= 0 && index !== activeIndex) setActive(index);
  });
  document.addEventListener("click", (event) => {
    if (isOpen && !box.contains(event.target)) close();
  });
  box.addEventListener("focusout", (event) => {
    // Scrollbar drag moves focus to <body> (relatedTarget null)
    // while the pointer is still in the box; don't close under it.
    if (pointerInBox && !event.relatedTarget) return;
    if (!box.contains(event.relatedTarget)) close();
  });
  return { close, syncClear };
}

function initCombobox() {
  const primary = createCombobox({
    boxId: "locality-combobox",
    inputId: "locality-search",
    listboxId: "locality-listbox",
    toggleId: "locality-toggle",
    clearId: "locality-clear",
    statusId: "locality-search-status",
    optionPrefix: "locality",
    multicolumn: true,
    getSelectedSlug: () => selectedSlug,
    onChoose: (loc) => selectLocality(loc.slug, { focusDetail: true }),
    onClear: () => clearSelection(),
  });
  closeLocalityList = primary.close;
  syncComboboxClear = primary.syncClear;
}

function initCompare() {
  const compare = createCombobox({
    boxId: "compare-combobox",
    inputId: "compare-search",
    listboxId: "compare-listbox",
    toggleId: "compare-toggle",
    clearId: "compare-clear",
    statusId: "compare-search-status",
    optionPrefix: "compare",
    getSelectedSlug: () => compareSlug,
    onChoose: (loc) => {
      if (loc.slug === selectedSlug) {
        document.getElementById("compare-live").textContent =
          `${loc.locality} is already the selected locality — ` +
          `pick a different one to compare.`;
        document.getElementById("compare-search").value =
          bySlug.get(compareSlug)?.locality ?? "";
        syncCompareClear();
        return;
      }
      setCompare(loc.slug, { focusTitle: true });
    },
    onClear: () => clearCompare({ announce: true }),
  });
  closeCompareList = compare.close;
  syncCompareClear = compare.syncClear;

  const search = document.getElementById("compare-search");
  search.addEventListener("change", () => {
    const wanted = search.value.trim().toLowerCase();
    const loc = localities.find(
      (l) => l.locality.toLowerCase() === wanted || l.slug === wanted
    );
    if (loc && loc.slug !== selectedSlug) {
      setCompare(loc.slug, { focusTitle: true });
    }
  });
  document.getElementById("compare-button")
    .addEventListener("click", () => {
      setComparePanel(!comparePanelOpen);
      if (comparePanelOpen) {
        renderCompare();
        document.getElementById("compare-search").focus();
      }
    });
  document.getElementById("compare-swap")
    .addEventListener("click", swapCompare);
  document.getElementById("compare-clear-button")
    .addEventListener("click", () => {
      clearCompare({ announce: true });
      document.getElementById("compare-search").focus();
    });
}


async function init() {
  let ratesPayload, pathsPayload, summaryPayload;
  try {
    [ratesPayload, pathsPayload, summaryPayload] = await Promise.all([
      fetch("data/rates.json").then((r) => {
        if (!r.ok) throw new Error(`rates.json ${r.status}`);
        return r.json();
      }),
      fetch("data/map_paths.json").then((r) => {
        if (!r.ok) throw new Error(`map_paths.json ${r.status}`);
        return r.json();
      }),
      // Compact counters only; a failure hides the counter blocks
      // but must not take the map down with it.
      fetch("data/detail_summary.json")
        .then((r) => (r.ok ? r.json() : null))
        .catch(() => null),
    ]);
  } catch (error) {
    status.textContent =
      "Map data failed to load. If you opened this file directly, serve the " +
      "folder over HTTP instead (see README: python3 tools/serve.py).";
    return;
  }

  try {
    if (!isTable(ratesPayload.localities) ||
        !isTable(pathsPayload) || !pathsPayload.rows.length) {
      throw new Error("unexpected data shape");
    }
    localities = materializeAll(ratesPayload.localities);
    bySlug = new Map(localities.map((loc) => [loc.slug, loc]));
    summaryTable = summaryPayload?.localities &&
        isTable(summaryPayload.localities)
      ? indexTable(summaryPayload.localities) : null;
  } catch (error) {
    status.setAttribute("role", "alert");
    status.textContent =
      "Map data loaded but could not be read (the site may be " +
      "mid-update). Reload to try again.";
    const retry = document.createElement("button");
    retry.type = "button";
    retry.textContent = "Reload";
    retry.addEventListener("click", () => location.reload());
    status.append(" ", retry);
    return;
  }

  // Fiscal cards are below the fold with guard-tested static
  // fallback figures; refresh them when the browser is idle.
  if ("requestIdleCallback" in window) {
    requestIdleCallback(() => renderFiscalHistory(), { timeout: 3000 });
  } else {
    setTimeout(renderFiscalHistory, 1000);
  }
  try {
    renderLegend();
    renderMap(pathsPayload);
    initReferenda();
    initCombobox();
    initCompare();
    syncScrollRegions();
  } catch (error) {
    status.setAttribute("role", "alert");
    status.textContent =
      "The map failed to render. Reload to try again; the " +
      "definitions below still work.";
    const retry = document.createElement("button");
    retry.type = "button";
    retry.textContent = "Reload";
    retry.addEventListener("click", () => location.reload());
    status.append(" ", retry);
    return;
  }

  const search = document.getElementById("locality-search");
  search.addEventListener("change", () => {
    const wanted = search.value.trim().toLowerCase();
    const loc = localities.find(
      (l) => l.locality.toLowerCase() === wanted || l.slug === wanted
    );
    if (loc) selectLocality(loc.slug, { focusDetail: true });
  });

  document.querySelectorAll(".region-chips .chip").forEach((chip) =>
    chip.addEventListener("click", () =>
      setRegion(chip.dataset.region, { announce: true }))
  );

  document.getElementById("zoom-in").addEventListener("click", () => zoomBy(0.6));
  document.getElementById("zoom-out").addEventListener("click", () => zoomBy(1 / 0.6));
  document.getElementById("zoom-reset").addEventListener("click", () => {
    view = { ...fullView };
    applyView();
  });
  // Plain wheel scrolls the page (the full-width map must not trap
  // scrolling); Ctrl/Cmd+wheel zooms the map. Trackpad pinch arrives
  // as Ctrl+wheel in Chrome/Firefox, so pinch zooms too.
  svg.addEventListener("wheel", (event) => {
    if (!event.ctrlKey && !event.metaKey) return;
    event.preventDefault();
    const rect = svg.getBoundingClientRect();
    const cx = view.x + ((event.clientX - rect.left) / rect.width) * view.w;
    const cy = view.y + ((event.clientY - rect.top) / rect.height) * view.h;
    zoomBy(event.deltaY < 0 ? 0.8 : 1.25, cx, cy);
  }, { passive: false });

  // Mouse/pen drag pans; one-finger touch scrolls the page
  // (touch-action: pan-y) and tap still selects; two-finger touch
  // pans + pinch-zooms the map.
  const pointers = new Map();
  let drag = null;
  let pinch = null;
  const suppressNextClick = () => {
    svg.addEventListener("click", (clickEvent) => {
      clickEvent.stopPropagation();
      clickEvent.preventDefault();
    }, { capture: true, once: true });
  };
  svg.addEventListener("pointerdown", (event) => {
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    try { svg.setPointerCapture(event.pointerId); } catch (e) { /* noop */ }
    if (pointers.size === 2) {
      const [a, b] = [...pointers.values()];
      pinch = {
        dist: Math.hypot(a.x - b.x, a.y - b.y),
        midX: (a.x + b.x) / 2,
        midY: (a.y + b.y) / 2,
      };
      drag = null;
    } else if (pointers.size === 1) {
      drag = {
        x: event.clientX,
        y: event.clientY,
        view: { ...view },
        moved: false,
        type: event.pointerType,
        // Pointer capture retargets the eventual click to the <svg>, so
        // the locality path's own click handler never fires. Remember
        // which locality was pressed; select on pointerup if the press
        // turns out to be a tap/click rather than a drag/scroll.
        slug: event.target.dataset?.slug ?? null,
      };
    }
  });
  svg.addEventListener("pointermove", (event) => {
    if (!pointers.has(event.pointerId)) return;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
    const rect = svg.getBoundingClientRect();
    if (pinch && pointers.size >= 2) {
      const [a, b] = [...pointers.values()];
      const dist = Math.hypot(a.x - b.x, a.y - b.y);
      const midX = (a.x + b.x) / 2;
      const midY = (a.y + b.y) / 2;
      if (dist > 0 && pinch.dist > 0) {
        const cx = view.x + ((midX - rect.left) / rect.width) * view.w;
        const cy = view.y + ((midY - rect.top) / rect.height) * view.h;
        zoomBy(pinch.dist / dist, cx, cy);
      }
      view = {
        ...view,
        x: view.x - ((midX - pinch.midX) / rect.width) * view.w,
        y: view.y - ((midY - pinch.midY) / rect.height) * view.h,
      };
      applyView();
      pinch = { dist, midX, midY };
      return;
    }
    if (!drag) return;
    const totalDx = event.clientX - drag.x;
    const totalDy = event.clientY - drag.y;
    if (Math.abs(totalDx) + Math.abs(totalDy) > 4) {
      drag.moved = true;
    }
    if (drag.type === "touch") {
      // touch-action: pan-y gives vertical gestures to page scroll
      // (pointercancel follows) and delivers horizontal ones here:
      // a clearly-horizontal one-finger drag pans the map.
      if (!drag.touchPan && Math.abs(totalDx) > 12 &&
          Math.abs(totalDx) > Math.abs(totalDy) * 1.5) {
        drag.touchPan = true;
      }
      if (!drag.touchPan) return;
    }
    const dx = ((event.clientX - drag.x) / rect.width) * drag.view.w;
    const dy = ((event.clientY - drag.y) / rect.height) * drag.view.h;
    view = { ...drag.view, x: drag.view.x - dx, y: drag.view.y - dy };
    applyView();
  });
  const endPointer = (event, cancelled) => {
    const wasPinch = pinch !== null;
    pointers.delete(event.pointerId);
    if (pointers.size < 2) pinch = null;
    if (!cancelled && !wasPinch && drag && !drag.moved && drag.slug) {
      selectLocality(drag.slug);
    } else if (drag?.moved || wasPinch) {
      suppressNextClick();
    }
    if (pointers.size === 0) drag = null;
    try { svg.releasePointerCapture(event.pointerId); } catch (e) { /* already released */ }
  };
  svg.addEventListener("pointerup", (event) => endPointer(event, false));
  svg.addEventListener("pointercancel", (event) => endPointer(event, true));

  annotateExternalLinks();
  const params = new URLSearchParams(location.search);
  const initial = params.get("locality");
  const initialCompare = params.get("compare");
  const notices = [];
  if (initial && bySlug.has(initial)) {
    selectLocality(initial, { scrollIfOffscreen: false });
  } else if (initial) {
    notices.push(
      `We couldn't find a locality called “${initial}” — ` +
      `search above or pick from the map.`);
  }
  if (initialCompare) {
    if (!bySlug.has(initialCompare)) {
      notices.push(
        `We couldn't find a comparison locality called ` +
        `“${initialCompare}”.`);
    } else if (!selectedSlug) {
      notices.push(
        "A comparison needs a selected locality first — " +
        "pick one, then use Compare.");
    } else if (initialCompare === selectedSlug) {
      notices.push(
        "A locality can't be compared with itself — " +
        "pick a different comparison locality.");
    } else {
      setCompare(initialCompare, { announce: false });
    }
  }
  if (notices.length) {
    const notice = document.getElementById("deep-link-notice");
    notice.textContent = notices.join(" ");
    notice.hidden = false;
    updateUrl();
  }
}

/* ---------- Accordions (AdminLTE FAQ pattern, native details) ----------
   Definitions/sources sections and the referenda / meals+lodging
   panels collapse; "How each rate is built" stays visible. The
   Expand/Collapse all buttons live in Definitions and scope to
   definitions+sources only; print expands every accordion. Hash
   targets (incl. skip links) and the modal's "Full definitions"
   link auto-open the section they point at. A legacy #index hash
   (the removed A-Z index) is a graceful no-op: no target matches,
   nothing opens, the page stays at the top. */
function openAccordionFor(target) {
  if (!target) return;
  const item = target.closest(".accordion-item");
  if (item) item.open = true;
  target.querySelectorAll?.(".accordion-item").forEach((el) => { el.open = true; });
}
(function initAccordions() {
  const items = () => [...document.querySelectorAll(".accordion-item")];
  const scopedItems = () => items().filter(
    (el) => el.closest("#definitions, #sources"));
  document.getElementById("accordion-expand-all")
    .addEventListener("click", () =>
      scopedItems().forEach((el) => { el.open = true; }));
  document.getElementById("accordion-collapse-all")
    .addEventListener("click", () =>
      scopedItems().forEach((el) => { el.open = false; }));
  function openFromHash() {
    if (!location.hash) return;
    let target = null;
    try { target = document.querySelector(location.hash); } catch { return; }
    if (!target) return;
    openAccordionFor(target);
    // Opening shifts layout (and content-visibility panels render
    // on approach), so re-anchor to the target after the open.
    requestAnimationFrame(() => target.scrollIntoView({ block: "start" }));
  }
  window.addEventListener("hashchange", openFromHash);
  // Find-in-page into a closed accordion / content-visibility
  // panel: open it and force rendering so the match can scroll.
  document.addEventListener("beforematch", (event) => {
    openAccordionFor(event.target);
    event.target.closest?.(".panel")?.classList.add("cv-visible");
  });
  document.querySelectorAll(".skip-link").forEach((link) => {
    link.addEventListener("click", () => {
      const target = document.querySelector(link.getAttribute("href"));
      if (!target) return;
      openAccordionFor(target);
      const heading = target.querySelector("h2, h3") || target;
      if (!heading.hasAttribute("tabindex")) heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
    });
  });
  openFromHash();
  // Print with everything expanded, then restore the reader's state.
  let printState = null;
  window.addEventListener("beforeprint", () => {
    printState = items().map((el) => el.open);
    items().forEach((el) => { el.open = true; });
  });
  window.addEventListener("afterprint", () => {
    if (printState) items().forEach((el, i) => { el.open = printState[i]; });
    printState = null;
  });
})();

/* Shared modal behavior: Escape/backdrop close, focus trap that skips
   links hidden inside closed <details>, focus return to the opener.
   Page scroll is locked while any modal is open (refcounted, so
   overlapping opens can't unlock early); every close path --
   button, backdrop, Escape -- goes through close() and restores. */
let openModalCount = 0;
const modalStack = []; // backdrops in open order; only the top
// modal answers Escape/Tab (the General Fund dialog can open over
// the component modal from its cloned state card).
function setPageScrollLocked(locked) {
  document.documentElement.classList.toggle("modal-open", locked);
  document.body.classList.toggle("modal-open", locked);
}
const inertedElements = new Map();
function setBackgroundInert(backdrop, inert) {
  for (const el of document.body.children) {
    if (el === backdrop || el.contains(backdrop)) continue;
    if (inert) {
      if (!inertedElements.has(el)) inertedElements.set(el, el.inert);
      el.inert = true;
    } else if (inertedElements.has(el)) {
      el.inert = inertedElements.get(el);
      inertedElements.delete(el);
    }
  }
}
function wireModal(backdrop, closeButton) {
  let opener = null;
  function close({ restoreFocus = true } = {}) {
    if (backdrop.hidden) return;
    backdrop.hidden = true;
    const stackAt = modalStack.indexOf(backdrop);
    if (stackAt !== -1) modalStack.splice(stackAt, 1);
    openModalCount = Math.max(0, openModalCount - 1);
    if (openModalCount === 0) {
      setPageScrollLocked(false);
      setBackgroundInert(backdrop, false);
    }
    if (restoreFocus && opener) opener.focus();
    opener = null;
  }
  function open(button) {
    opener = button;
    annotateExternalLinks(backdrop);
    if (backdrop.hidden) {
      backdrop.hidden = false;
      modalStack.push(backdrop);
      openModalCount += 1;
      setPageScrollLocked(true);
      setBackgroundInert(backdrop, true);
    }
    closeButton.focus();
    // content-visibility layout settles after first paint;
    // re-sync once it has, or overflowing scrollers lose tabindex.
    requestAnimationFrame(() => syncScrollRegions(backdrop));
    setTimeout(() => syncScrollRegions(backdrop), 300);
  }
  closeButton.addEventListener("click", () => close());
  // Close only when press AND release land on the backdrop, so
  // drag-selecting modal text out to the backdrop doesn't close.
  let backdropPress = false;
  backdrop.addEventListener("pointerdown", (event) => {
    backdropPress = event.target === backdrop;
  });
  backdrop.addEventListener("pointerup", (event) => {
    if (backdropPress && event.target === backdrop) close();
    backdropPress = false;
  });
  document.addEventListener("keydown", (event) => {
    if (backdrop.hidden) return;
    if (modalStack[modalStack.length - 1] !== backdrop) return;
    if (event.key === "Escape") {
      // One Escape closes one modal: stop the same event reaching
      // the modal underneath (now top of stack) listeners.
      event.stopImmediatePropagation();
      close();
      return;
    }
    if (event.key !== "Tab") return;
    const focusable = Array.from(
      backdrop.querySelectorAll(
        'button:not([disabled]), a[href], summary, ' +
        'input:not([disabled]), select:not([disabled]), ' +
        'textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
      )
    ).filter((el) => {
      if (el.disabled || el.getClientRects().length === 0) return false;
      const closed = el.closest("details:not([open])");
      return !closed || el.tagName === "SUMMARY";
    });
    if (!focusable.length) { event.preventDefault(); return; }
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    const activeAt = focusable.indexOf(document.activeElement);
    if (event.shiftKey && activeAt <= 0) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && (activeAt === -1 ||
        activeAt === focusable.length - 1)) {
      event.preventDefault();
      first.focus();
    }
  });
  return { open, close };
}

/* ---------- Lazy data dialogs ----------
   Each dialog fetches its layer dataset(s) on first open (prefetched
   on button hover/focus), renders its body then, and caches the
   rendered body per locality -- selection itself builds none of
   them. Loading and error states live in the dialog body; a failed
   load can be retried without closing. */
const modalBodyCache = new Map();
function initLazyModal({ key, buttonId, buttonIds, backdropId, closeId,
    titleId, bodyId, layers, loadingTitle, render, noLocality }) {
  const backdrop = document.getElementById(backdropId);
  const title = document.getElementById(titleId);
  const body = document.getElementById(bodyId);
  const buttons = (buttonIds || [buttonId])
    .map((id) => document.getElementById(id)).filter(Boolean);
  const modal = wireModal(backdrop, document.getElementById(closeId));
  // History dialog's static explanation lives in the body; the
  // loading state replaces it, so restore before rendering.
  const initialHtml = body.innerHTML;
  let openToken = 0;

  async function prepare() {
    const loc = bySlug.get(selectedSlug);
    if (!loc) {
      // Second entry points can precede any selection: explain
      // instead of opening an empty dialog.
      if (noLocality) {
        title.textContent = noLocality.title;
        body.innerHTML = noLocality.html;
        annotateExternalLinks(backdrop);
      }
      return;
    }
    const token = ++openToken;
    const cacheKey = `${key}:${loc.slug}`;
    const cached = modalBodyCache.get(cacheKey);
    if (cached) {
      title.textContent = cached.title;
      body.innerHTML = cached.html;
      annotateExternalLinks(backdrop);
      return;
    }
    title.textContent = loadingTitle(loc);
    body.innerHTML =
      `<p class="modal-loading" role="status">Loading ${loc.locality} data…</p>`;
    body.setAttribute("aria-busy", "true");
    try {
      await Promise.all(layers.map((name) => loadLayer(name)));
    } catch {
      if (token !== openToken || backdrop.hidden) return;
      body.removeAttribute("aria-busy");
      body.innerHTML =
        `<p role="alert">This data failed to load. Check your ` +
        `connection and try again.</p>` +
        `<p><button type="button" class="modal-retry">Retry</button></p>`;
      body.querySelector(".modal-retry")
        .addEventListener("click", prepare);
      return;
    }
    if (token !== openToken || backdrop.hidden ||
        selectedSlug !== loc.slug) {
      return;
    }
    body.innerHTML = initialHtml;
    try {
      render(loc);
    } catch {
      body.removeAttribute("aria-busy");
      body.innerHTML =
        `<p role="alert">This data loaded but could not be ` +
        `displayed (the site may be mid-update).</p>` +
        `<p><button type="button" class="modal-retry">Retry</button></p>`;
      body.querySelector(".modal-retry")
        .addEventListener("click", prepare);
      return;
    }
    body.removeAttribute("aria-busy");
    requestAnimationFrame(() => syncScrollRegions(backdrop));
    setTimeout(() => syncScrollRegions(backdrop), 300);
    annotateExternalLinks(backdrop);
    modalBodyCache.set(cacheKey, { title: title.textContent, html: body.innerHTML });
  }

  buttons.forEach((button) => {
    button.addEventListener("click", (event) => {
      modal.open(event.currentTarget);
      prepare();
    });
    // Anticipate the open: hover/focus starts the fetch so the
    // dialog usually renders instantly on click/Enter.
    button.addEventListener("pointerenter", () => prefetchLayers(layers));
    button.addEventListener("focus", () => prefetchLayers(layers));
  });
}

initLazyModal({
  key: "history",
  buttonId: "received-history-button",
  backdropId: "history-modal-backdrop",
  closeId: "history-modal-close",
  titleId: "history-modal-title",
  bodyId: "history-modal-body",
  layers: ["distributions"],
  loadingTitle: (loc) => `${loc.locality} — history & how this works`,
  render: renderHistoryModal,
});
initLazyModal({
  key: "schools",
  buttonId: "school-button",
  backdropId: "school-modal-backdrop",
  closeId: "school-modal-close",
  titleId: "school-modal-title",
  bodyId: "school-modal-body",
  // Illustrative column needs the education return too; the
  // capital/debt section loads its own lazy dataset.
  layers: ["schools", "distributions", "schoolCapital"],
  loadingTitle: (loc) => `${loc.locality} — schools & spending`,
  render: (loc) => renderSchoolModal(loc, schoolEntry(loc)),
});
initLazyModal({
  key: "local-gov",
  buttonId: "local-gov-button",
  backdropId: "local-gov-modal-backdrop",
  closeId: "local-gov-modal-close",
  titleId: "local-gov-modal-title",
  bodyId: "local-gov-modal-body",
  // Illustrative column needs the local option too.
  layers: ["localGov", "distributions"],
  loadingTitle: (loc) => `${loc.locality} — local government`,
  render: (loc) => renderLocalGovModal(loc, localGovEntry(loc)),
});
initLazyModal({
  key: "transportation",
  buttonId: "transportation-button",
  backdropId: "transportation-modal-backdrop",
  closeId: "transportation-modal-close",
  titleId: "transportation-modal-title",
  bodyId: "transportation-modal-body",
  layers: ["transportation", "transportationExpended", "regionalAuthorities"],
  loadingTitle: (loc) => `${loc.locality} — transportation projects`,
  render: (loc) => renderTransportationModal(loc, transportationEntry(loc)),
});
initLazyModal({
  key: "taxable-sales",
  buttonId: "taxable-sales-button",
  backdropId: "taxable-sales-modal-backdrop",
  closeId: "taxable-sales-modal-close",
  titleId: "taxable-sales-modal-title",
  bodyId: "taxable-sales-modal-body",
  layers: ["taxableSales"],
  loadingTitle: (loc) => `${loc.locality} — taxable sales`,
  render: (loc) => renderTaxableSalesModal(loc, taxableSalesEntry(loc)),
});
initLazyModal({
  key: "flow",
  buttonIds: ["flow-button", "flow-button-how"],
  noLocality: {
    title: "Follow $100",
    html: "<p>Follow $100 traces a $100 purchase through the " +
      "selected locality's rate stack, so it needs a locality " +
      "first. Close this dialog, pick a locality on the map or " +
      "in the search box at the top of the page, then use " +
      "Follow $100 again.</p>",
  },
  backdropId: "flow-modal-backdrop",
  closeId: "flow-modal-close",
  titleId: "flow-modal-title",
  bodyId: "flow-modal-body",
  // School/local-government spending mixes shape the pooled splits.
  layers: ["schools", "localGov"],
  loadingTitle: (loc) => `Follow $100 in ${loc.locality}`,
  render: renderFlow,
});


/* ---------- State General Fund actuals dialog ----------
   Opened from the 2.025% state card's "Where it went" details
   (also inside the cloned component modal, hence delegation on
   [data-general-fund-open] rather than an id). Statewide, not
   per-locality, so it does not use initLazyModal. Function bars
   use the audited ACFR total as denominator; service-area bars
   use the preliminary cash-basis RD451 total -- the bases are
   labeled and never mixed. The pro-rata column spreads the
   sales-tax slice in actual spending proportions, illustrative
   only: the fund is pooled and no slice dollar can be traced. */
const GENERAL_FUND_COLORS = [
  "#4e79a7", "#59a14f", "#f28e2b", "#e15759",
  "#b07aa1", "#76b7b2", "#edc948", "#9c755f",
];
function generalFundContext(label) {
  const row = generalFundData.context.find(
    (item) => item.service_area === label);
  return row ? row.amount : null;
}
function generalFundBarRows(rows, denominator, slice, colorFor) {
  return rows.map((row) => {
    const pct = 100 * row.amount / denominator;
    const label = row.service_area || row.function;
    return `<tr><td><span class="swatch" style="background:${colorFor(row)}"></span>` +
      `${escapeHtml(label)}</td>` +
      `<td>${exactDollarsHtml(row.amount)}</td>` +
      `<td><span class="gf-bar" aria-hidden="true"><span ` +
      `style="width:${pct.toFixed(2)}%;background:${colorFor(row)}"></span></span>` +
      `${pct.toFixed(1)}%</td>` +
      `<td>${formatDollarsShort(slice * row.amount / denominator)}</td></tr>`;
  }).join("");
}
function renderGeneralFundModal() {
  const data = generalFundData;
  const fy = data.fiscal_year;
  const slice = data.sales_tax_slice;
  const sliceShare = 100 * slice / data.audited_total;
  const incomeTax = generalFundContext(
    "Individual and fiduciary income tax");
  const transfersIn = generalFundContext("Operating transfers in");
  const transfersOut = generalFundContext("Operating transfers out");
  const rebate = generalFundContext(
    "Individual income tax rebate (committed, issued FY" + (fy + 1) + ")");
  const toLocalities = generalFundContext("Distributions to localities");
  const toComponents = generalFundContext(
    "Transfers to component units");
  const functionColor = new Map(data.functions.map(
    (row, i) => [row.function,
      GENERAL_FUND_COLORS[i % GENERAL_FUND_COLORS.length]]));
  const serviceColor = (row) =>
    functionColor.get(row.function) || "#bab0ac";
  const tableHead = (first) =>
    `<thead><tr><th scope="col">${first}</th><th scope="col">Spent</th>` +
    `<th scope="col">Share (bar = share)</th>` +
    `<th scope="col">Illustrative pro-rata share of the ` +
    `${formatDollarsShort(slice)} slice</th></tr></thead>`;
  const totalRow = (label, total) =>
    `<tfoot><tr><th scope="row">${label}</th>` +
    `<td>${formatDollarsShort(total)}</td><td>100%</td>` +
    `<td>${formatDollarsShort(slice)}</td></tr></tfoot>`;

  let html = `<p>The 2.025% share collected ` +
    `<strong>${formatDollarsShort(slice)}</strong> in FY${fy} and ` +
    `joined income tax and other revenue in the state General ` +
    `Fund — a pooled fund, so no specific sales-tax dollar can ` +
    `be traced to a specific program. For scale, that slice is ` +
    `about <strong>${sliceShare.toFixed(1)}%</strong> of the ` +
    `fund's audited FY${fy} expenditures of ` +
    `<strong>${formatDollarsShort(data.audited_total)}</strong>. ` +
    `That is a scale ratio, not a funding share: revenues, ` +
    `transfers, and fund balance all feed the pool.</p>` +
    `<dl class="school-counters-grid">` +
    `<div><dt>Audited expenditures</dt><dd>` +
    `${formatDollarsShort(data.audited_total)}</dd></div>` +
    `<div><dt>Sales-tax slice (2.025%)</dt><dd>` +
    `${formatDollarsShort(slice)} · ${sliceShare.toFixed(1)}%</dd></div>` +
    `<div><dt>Individual income tax</dt><dd>` +
    `${formatDollarsShort(incomeTax)}</dd></div>` +
    `<div><dt>Distributions to localities</dt><dd>` +
    `about ${formatDollarsShort(toLocalities)}</dd></div></dl>`;

  html += `<h3>By function — audited actuals</h3>` +
    `<p>Denominator: audited General Fund expenditures ` +
    `${formatDollars(data.audited_total)} (Department of ` +
    `Accounts FY${fy} Annual Comprehensive Financial Report, ` +
    `modified accrual). Bar length is the share of that total.</p>` +
    `<div class="table-scroll" tabindex="0" role="region" ` +
    `aria-label="General Fund expenditures by function">` +
    `<table class="breakdown gf-table">${tableHead("Function")}` +
    `<tbody>${generalFundBarRows(data.functions, data.audited_total,
      slice, (row) => functionColor.get(row.function))}</tbody>` +
    `${totalRow("Total audited expenditures", data.audited_total)}` +
    `</table></div>`;

  html += `<h3>By service area — preliminary cash basis</h3>` +
    `<p>Denominator: preliminary (unaudited) cash-basis ` +
    `expenditures ${formatDollars(data.cash_total)} ` +
    `(Comptroller's FY${fy} General Fund report, RD451) — ` +
    `${formatDollarsShort(data.audited_total - data.cash_total)} ` +
    `below the audited total, a basis/timing difference of ` +
    `about 0.2%. Shares below use the cash total, so they do ` +
    `not mix bases with the audited table above. Rows keep ` +
    `RD451's function grouping; bar color matches that ` +
    `function above (gray = RD451's "Other" group).</p>` +
    `<div class="table-scroll" tabindex="0" role="region" ` +
    `aria-label="General Fund expenditures by service area">` +
    `<table class="breakdown gf-table">` +
    `${tableHead("Service area (grouped by function)")}<tbody>`;
  let lastFunction = null;
  for (const row of data.service_areas) {
    if (row.function !== lastFunction) {
      lastFunction = row.function;
      html += `<tr class="gf-group"><th scope="rowgroup" colspan="4">` +
        `${escapeHtml(row.function)}</th></tr>`;
    }
    html += generalFundBarRows([row], data.cash_total, slice,
      serviceColor);
  }
  html += `</tbody>${totalRow("Total cash-basis expenditures",
    data.cash_total)}</table></div>`;

  html += `<h3>How to read this</h3><ul>` +
    `<li><strong>Pooled, illustrative only.</strong> The last ` +
    `column spreads the ${formatDollarsShort(slice)} slice in ` +
    `the same proportions the fund actually spent. It does not ` +
    `mean the slice funded any listed function or service ` +
    `area; appropriations decide spending from the whole pool.</li>` +
    `<li><strong>Income tax dominates the pool.</strong> ` +
    `Individual and fiduciary income tax was ` +
    `${formatDollarsShort(incomeTax)} (cash basis) — roughly ` +
    `${(incomeTax / slice).toFixed(1)}x the sales-tax slice. ` +
    `Operating transfers added ${formatDollarsShort(transfersIn)} ` +
    `in (lottery, ABC, and other funds) and ` +
    `${formatDollarsShort(transfersOut)} out; transfers out are ` +
    `other financing uses, outside the expenditure totals.</li>` +
    `<li><strong>Much of it is pass-through aid.</strong> By ` +
    `object, about ${formatDollarsShort(toLocalities)} ` +
    `(roughly 49%) was distributions to localities and about ` +
    `${formatDollarsShort(toComponents)} transfers to component ` +
    `units (RD451, published in millions) — function totals are ` +
    `not state operations alone, and K-12/Medicaid dollars then ` +
    `overlap the school and local-government layers on this ` +
    `site; never add the layers together.</li>` +
    `<li><strong>The rebate is not in these totals.</strong> ` +
    `The estimated ${formatDollarsShort(rebate)} individual ` +
    `income tax rebate was committed fund balance at June 30, ` +
    `${fy} and issued in FY${fy + 1}; it is excluded from every ` +
    `denominator above.</li>` +
    `<li><strong>Adopted is not actual.</strong> This site ` +
    `previously quoted adopted FY${fy} General Fund operating ` +
    `spending of about $31.8B from the budget overview. That ` +
    `was an adopted-budget operating figure, not audited total ` +
    `expenditures (RD451's original-budget total was ` +
    `${formatDollarsShort(generalFundContext(
      "Original budget total expenditures"))} and its final ` +
    `budget ${formatDollarsShort(generalFundContext(
      "Final budget total expenditures"))} after amendments). ` +
    `The audited actual above replaces it.</li></ul>` +
    `<p class="school-note">Sources: Virginia Department of ` +
    `Accounts, <a href="${data.acfr_page_url}" target="_blank" ` +
    `rel="noopener noreferrer">FY${fy} Annual Comprehensive ` +
    `Financial Report</a> (Major Governmental Funds statement); ` +
    `Comptroller, <a href="${data.rd451_url}" target="_blank" ` +
    `rel="noopener noreferrer">General Fund Preliminary ` +
    `(Unaudited) Annual Report FY${fy} (RD451)</a>; slice from ` +
    `Virginia Tax annual report Tables 4.1/4.3. Dataset: ` +
    `<a href="data/general_fund.csv">general_fund.csv</a>.</p>`;
  document.getElementById("general-fund-modal-body").innerHTML = html;
}

(function initGeneralFundModal() {
  const backdrop = document.getElementById(
    "general-fund-modal-backdrop");
  const body = document.getElementById("general-fund-modal-body");
  const modal = wireModal(
    backdrop, document.getElementById("general-fund-modal-close"));
  let rendered = false;
  async function prepare() {
    if (rendered) return;
    body.innerHTML =
      `<p class="modal-loading" role="status">Loading General ` +
      `Fund data…</p>`;
    body.setAttribute("aria-busy", "true");
    try {
      await loadGeneralFund();
      renderGeneralFundModal();
      rendered = true;
    } catch {
      body.innerHTML =
        `<p role="alert">This data failed to load. Check your ` +
        `connection and try again.</p>` +
        `<p><button type="button" class="modal-retry">Retry</button></p>`;
      body.querySelector(".modal-retry")
        .addEventListener("click", prepare);
    }
    body.removeAttribute("aria-busy");
    annotateExternalLinks(backdrop);
    requestAnimationFrame(() => syncScrollRegions(backdrop));
    setTimeout(() => syncScrollRegions(backdrop), 300);
  }
  // Delegated: the opener lives in the state card's details and
  // in its clone inside the component modal.
  document.addEventListener("click", (event) => {
    const button = event.target.closest?.("[data-general-fund-open]");
    if (!button) return;
    modal.open(button);
    prepare();
  });
  for (const type of ["pointerenter", "focusin"]) {
    document.addEventListener(type, (event) => {
      if (event.target.closest?.("[data-general-fund-open]")) {
        prefetchLayers(["generalFund"]);
      }
    }, true);
  }
})();

/* ---------- Component explanation modal ----------
   Breakdown pills in "How each rate is built" open a modal whose
   content is cloned from the definitions section's component table
   (data-component-row), so the explanation has a single source. */
(function initComponentModal() {
  const backdrop = document.getElementById("component-modal-backdrop");
  const title = document.getElementById("component-modal-title");
  const body = document.getElementById("component-modal-body");
  const fullLink = document.getElementById("component-modal-full");
  const modal = wireModal(
    backdrop, document.getElementById("component-modal-close"));
  let lastKey = null;

  function openModal(key, button) {
    const row = document.querySelector(`[data-component-row="${key}"]`);
    if (!row) return;
    lastKey = key;
    const cells = row.querySelectorAll("td");
    // First cell is "Name<br>rate"; render as "Name — rate".
    // textContent, not innerText: the row sits in a closed accordion.
    title.textContent = cells[0].textContent
      .replace(/\s+/g, " ").trim()
      .replace(/\s*(\d+\.\d+%)$/, " — $1");
    const list = document.createElement("dl");
    [["Set by", cells[1]], ["Where the money goes", cells[2]]].forEach(
      ([label, cell]) => {
        const term = document.createElement("dt");
        term.textContent = label;
        const definition = document.createElement("dd");
        definition.innerHTML = cell.innerHTML;
        list.append(term, definition);
      }
    );
    body.replaceChildren(list);
    const extra = document.querySelector(`[data-component-extra="${key}"]`);
    if (extra) body.appendChild(extra.cloneNode(true));
    // Cloned spending details start closed in the modal even if the
    // definitions copy was expanded.
    body.querySelectorAll("details[open]").forEach((details) => {
      details.open = false;
    });
    body.querySelectorAll('a[href^="http"]').forEach((link) => {
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    });
    modal.open(button);
  }

  document.querySelectorAll(".component-pill").forEach((button) =>
    button.addEventListener("click", () =>
      openModal(button.dataset.component, button)
    )
  );
  fullLink.addEventListener("click", (event) => {
    event.preventDefault();
    modal.close({ restoreFocus: false });
    // Auto-open the accordion section(s) the explanation came from.
    openAccordionFor(document.getElementById("definitions-components"));
    if (lastKey === "state") {
      openAccordionFor(document.getElementById("definitions-state-split"));
    }
    const heading = document.getElementById("definitions-title");
    heading.focus({ preventScroll: true });
    document
      .getElementById("definitions")
      .scrollIntoView({ behavior: scrollBehavior(), block: "start" });
  });
})();


/* Sticky section nav: click opens folded panels (hashchange
   alone misses repeat clicks); IO scrollspy, no scroll listener. */
(function initSectionNav() {
  const links = [...document.querySelectorAll(".section-nav a")];
  if (!links.length) return;
  const byId = new Map();
  links.forEach((link) => {
    const id = link.getAttribute("href").slice(1);
    const target = document.getElementById(id);
    if (!target) return;
    byId.set(id, link);
    link.addEventListener("click", () => openAccordionFor(target));
  });
  if (!("IntersectionObserver" in window)) return;
  const visible = new Set();
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) visible.add(entry.target.id);
      else visible.delete(entry.target.id);
    });
    // First visible in nav order wins.
    const current = [...byId.keys()].find((id) => visible.has(id));
    if (!current) return;
    byId.forEach((link, id) => {
      if (id === current) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    });
    // Keep active pill visible in the mobile scroller (nav
    // scrollLeft only; scrollIntoView would fight page scroll).
    const nav = links[0].closest(".section-nav");
    const active = byId.get(current);
    if (nav && active && nav.scrollWidth > nav.clientWidth) {
      const left = active.offsetLeft;
      const right = left + active.offsetWidth;
      if (left < nav.scrollLeft) nav.scrollLeft = left - 8;
      else if (right > nav.scrollLeft + nav.clientWidth) {
        nav.scrollLeft = right - nav.clientWidth + 8;
      }
    }
  }, { rootMargin: "-30% 0px -55% 0px" });
  byId.forEach((link, id) =>
    observer.observe(document.getElementById(id)));
})();

init();
