"use strict";

/* Virginia Sales Tax Map
   Data: data/rates.json (generated from data/rates.csv) joined to
   data/virginia-localities.geojson (Census cartographic boundaries)
   on FIPS/GEOID; dollar history from data/fiscal_history.json and
   per-locality distributions from data/locality_distributions.json
   (both generated from their CSVs), with matching static fallback
   text in index.html. No analytics, no external requests
   beyond those files. */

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
// Respect prefers-reduced-motion for programmatic scrolling.
const scrollBehavior = () =>
  window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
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
    options.forEach((option) =>
      option.setAttribute("aria-checked", String(option.dataset.themeMode === mode))
    );
  }
  apply(storedMode());

  button.addEventListener("click", () => {
    const open = menu.hidden;
    menu.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
  });
  options.forEach((option) =>
    option.addEventListener("click", () => {
      const mode = option.dataset.themeMode;
      try {
        localStorage.setItem(THEME_KEY, mode);
      } catch (e) { /* storage unavailable: apply for this visit only */ }
      apply(mode);
      menu.hidden = true;
      button.setAttribute("aria-expanded", "false");
      button.focus();
    })
  );
  document.addEventListener("click", (event) => {
    if (!menu.hidden && !event.target.closest(".theme-picker")) {
      menu.hidden = true;
      button.setAttribute("aria-expanded", "false");
    }
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !menu.hidden) {
      menu.hidden = true;
      button.setAttribute("aria-expanded", "false");
      button.focus();
    }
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
    if (next) {
      event.preventDefault();
      next.focus();
    }
  });
  button.addEventListener("keydown", (event) => {
    if (event.key === "ArrowDown" && menu.hidden) {
      event.preventDefault();
      menu.hidden = false;
      button.setAttribute("aria-expanded", "true");
      (options.find((o) => o.getAttribute("aria-checked") === "true") || options[0]).focus();
    }
  });
})();

/* ---------- Albers equal-area projection (Virginia-tuned) ---------- */
const DEG = Math.PI / 180;
const PHI1 = 37.0 * DEG;
const PHI2 = 39.5 * DEG;
const PHI0 = 37.8 * DEG;
const LAMBDA0 = -78.5 * DEG;
const ALBERS_N = 0.5 * (Math.sin(PHI1) + Math.sin(PHI2));
const ALBERS_C = Math.cos(PHI1) ** 2 + 2 * ALBERS_N * Math.sin(PHI1);
function albersRho(phi) {
  return Math.sqrt(ALBERS_C - 2 * ALBERS_N * Math.sin(phi)) / ALBERS_N;
}
const RHO0 = albersRho(PHI0);
function project(lon, lat) {
  const rho = albersRho(lat * DEG);
  const theta = ALBERS_N * (lon * DEG - LAMBDA0);
  return [rho * Math.sin(theta), -(RHO0 - rho * Math.cos(theta))];
}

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
let distributionsBySlug = null; // slug -> {locality, years[]} once loaded
let activeRegion = "all";
let featuresByRegion = {};
let fullView = null; // {x, y, w, h} in projected units
let view = null;

function ringPath(ring, scale, offsetX, offsetY) {
  return ring
    .map(([lon, lat], i) => {
      const [x, y] = project(lon, lat);
      return `${i === 0 ? "M" : "L"}${(x * scale + offsetX).toFixed(1)},${(y * scale + offsetY).toFixed(1)}`;
    })
    .join(" ") + " Z";
}

function geometryRings(geometry) {
  const polygons =
    geometry.type === "MultiPolygon" ? geometry.coordinates : [geometry.coordinates];
  return polygons.flat();
}

function projectedBounds(features) {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const feature of features) {
    for (const ring of geometryRings(feature.geometry)) {
      for (const [lon, lat] of ring) {
        const [x, y] = project(lon, lat);
        minX = Math.min(minX, x); maxX = Math.max(maxX, x);
        minY = Math.min(minY, y); maxY = Math.max(maxY, y);
      }
    }
  }
  return { minX, minY, maxX, maxY };
}

function applyView() {
  svg.setAttribute("viewBox", `${view.x} ${view.y} ${view.w} ${view.h}`);
}

function zoomToBounds(bounds, padFraction = 0.08) {
  const bw = bounds.maxX - bounds.minX;
  const bh = bounds.maxY - bounds.minY;
  const scale = Math.min(VIEW_W / bw, VIEW_H / bh) * (1 - padFraction);
  const w = VIEW_W / scale;
  const h = VIEW_H / scale;
  view = {
    x: (bounds.minX + bounds.maxX) / 2 - w / 2,
    y: (bounds.minY + bounds.maxY) / 2 - h / 2,
    w, h,
  };
  // Path coordinates are pre-scaled to VIEW_W x VIEW_H space; convert the
  // projected-unit view into that space via the stored transform.
  const t = svg.dataset.transform.split(",").map(Number);
  view = {
    x: view.x * t[0] + t[1],
    y: view.y * t[0] + t[2],
    w: view.w * t[0],
    h: view.h * t[0],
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
  document.getElementById("legend").innerHTML = Object.keys(RATE_CLASSES)
    .map(
      (rate) =>
        `<span class="legend-item"><span class="swatch swatch-${rate.replace(".", "")}" aria-hidden="true"></span>` +
        `${rate}% (${counts[rate] || 0})</span>`
    )
    .join("");
}

function renderMap(features) {
  const bounds = projectedBounds(features);
  const pad = 12;
  const scale = Math.min(
    (VIEW_W - pad * 2) / (bounds.maxX - bounds.minX),
    (VIEW_H - pad * 2) / (bounds.maxY - bounds.minY)
  );
  const offsetX = (VIEW_W - (bounds.maxX - bounds.minX) * scale) / 2 - bounds.minX * scale;
  const offsetY = (VIEW_H - (bounds.maxY - bounds.minY) * scale) / 2 - bounds.minY * scale;
  svg.dataset.transform = `${scale},${offsetX},${offsetY}`;

  const byFips = new Map(localities.map((loc) => [loc.fips, loc]));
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
  for (const feature of features) {
    const loc = byFips.get(feature.properties.geoid);
    if (!loc) continue;
    const path = document.createElementNS(SVG_NS, "path");
    path.setAttribute(
      "d",
      geometryRings(feature.geometry)
        .map((ring) => ringPath(ring, scale, offsetX, offsetY))
        .join(" ")
    );
    path.setAttribute("fill", `var(--${RATE_CLASSES[loc.combined_rate.toFixed(1)]})`);
    path.setAttribute("fill-rule", "evenodd");
    path.classList.add("locality");
    path.dataset.slug = loc.slug;
    path.dataset.region = loc.region;
    path.setAttribute("tabindex", "0");
    path.setAttribute("role", "button");
    path.setAttribute(
      "aria-label",
      `${loc.locality}: ${formatRate(loc.combined_rate)} combined sales tax`
    );
    const title = document.createElementNS(SVG_NS, "title");
    title.textContent = `${loc.locality} — ${formatRate(loc.combined_rate)}`;
    path.appendChild(title);
    path.addEventListener("click", () => selectLocality(loc.slug));
    path.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectLocality(loc.slug);
      }
    });
    path.addEventListener("mousemove", (event) => showTooltip(event, loc));
    path.addEventListener("mouseleave", () => { tooltip.hidden = true; });
    pathsBySlug.set(loc.slug, path);
    fragment.appendChild(path);
  }
  localityLayer.appendChild(fragment);
  svg.appendChild(localityLayer);

  // Region labels at the centroid of each region's locality bbox centers.
  const labelRegions = ["northern-virginia", "central-virginia", "hampton-roads", "historic-triangle"];
  for (const region of labelRegions) {
    const members = features.filter(
      (f) => byFips.get(f.properties.geoid)?.region === region
    );
    if (!members.length) continue;
    const b = projectedBounds(members);
    const [cx, cy] = [(b.minX + b.maxX) / 2, (b.minY + b.maxY) / 2];
    const text = document.createElementNS(SVG_NS, "text");
    text.setAttribute("x", (cx * scale + offsetX).toFixed(1));
    text.setAttribute("y", (cy * scale + offsetY).toFixed(1));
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

  fullView = { x: 0, y: 0, w: VIEW_W, h: VIEW_H };
  view = { ...fullView };
  applyView();
  status.remove();
}

function showTooltip(event, loc) {
  const wrap = document.getElementById("map-wrap").getBoundingClientRect();
  tooltip.textContent = `${loc.locality} — ${formatRate(loc.combined_rate)}`;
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
  if (Math.abs(value) >= 1e9) return `$${(value / 1e9).toFixed(2)}B`;
  if (Math.abs(value) >= 1e6) return `$${(value / 1e6).toFixed(1)}M`;
  if (Math.abs(value) >= 1e3) return `$${Math.round(value / 1e3)}k`;
  return formatDollars(value);
}

function receivedCell(value) {
  const exact = formatDollarsExact(value);
  return `<td title="${exact}" aria-label="${exact}">${formatDollarsShort(value)}</td>`;
}

function renderReceived(loc) {
  const section = document.getElementById("detail-received");
  const entry = distributionsBySlug && distributionsBySlug[loc.slug];
  if (!entry || !Array.isArray(entry.years) || entry.years.length === 0) {
    section.hidden = true;
    return;
  }
  const years = [...entry.years].sort((a, b) => a.fiscal_year - b.fiscal_year);
  const latest = years[years.length - 1];
  const prior = years.slice(0, -1);
  document.getElementById("received-title").textContent =
    `What ${loc.locality} received`;
  document.getElementById("history-modal-title").textContent =
    `${loc.locality} — history & how this works`;
  document.getElementById("received-total").textContent = formatDollars(
    latest.education_return + latest.local_option
  );
  document.getElementById("received-total-label").textContent =
    `in FY${latest.fiscal_year}`;
  document.getElementById("received-education").textContent =
    formatDollars(latest.education_return);
  document.getElementById("received-local").textContent =
    formatDollars(latest.local_option);
  document.getElementById("received-history").innerHTML = prior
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
    cell.title = exact;
    cell.setAttribute("aria-label", exact);
  };
  setShort("received-five-year-education", sum("education_return"));
  setShort("received-five-year-local", sum("local_option"));
  setShort(
    "received-five-year-total",
    sum("education_return") + sum("local_option")
  );
  section.hidden = false;
}

async function loadDistributions() {
  // Independent of the map: if this fails, the received section simply
  // stays hidden and the rest of the detail panel still works.
  try {
    const response = await fetch("data/locality_distributions.json");
    if (!response.ok) return;
    const payload = await response.json();
    if (!payload.localities) return;
    distributionsBySlug = payload.localities;
  } catch {
    return;
  }
  if (selectedSlug && bySlug.has(selectedSlug)) {
    renderReceived(bySlug.get(selectedSlug));
  }
}

/* Single selection path for map click/tap, keyboard, search, A-Z index,
   and deep links: every path syncs the detail panel, map highlight,
   search box, index active state, region chips, and the ?locality= URL
   identically. */
function selectLocality(slug, { scrollIfOffscreen = true } = {}) {
  const loc = bySlug.get(slug);
  if (!loc) return;
  if (selectedSlug && pathsBySlug.has(selectedSlug)) {
    pathsBySlug.get(selectedSlug).classList.remove("is-selected");
  }
  selectedSlug = slug;
  const path = pathsBySlug.get(slug);
  if (path) {
    path.classList.add("is-selected");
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
      return `<tr><td>${name}</td><td>${formatRate(loc[field])}</td></tr>`;
    })
    .join("");

  document.getElementById("detail-hundred").textContent =
    `$${loc.combined_rate.toFixed(2)}`;
  document.getElementById("detail-grocery").textContent = formatRate(loc.grocery_rate);
  document.getElementById("detail-region").textContent = REGION_LABELS[loc.region];
  document.getElementById("detail-fips").textContent = `${loc.locality_code} (${loc.fips})`;
  renderReceived(loc);
  document.getElementById("detail-body").hidden = false;

  // Sync every other control to this selection, whichever path chose it.
  document.getElementById("locality-search").value = loc.locality;
  document.querySelectorAll("#locality-index button[data-slug]").forEach((button) => {
    const isActive = button.dataset.slug === loc.slug;
    button.classList.toggle("is-active", isActive);
    if (isActive) {
      button.setAttribute("aria-current", "true");
    } else {
      button.removeAttribute("aria-current");
    }
  });
  // If a region filter is active and this locality is outside it, follow
  // the selection (without forcing a zoom change) so the selected
  // locality is never dimmed under a contradicting chip. On "All
  // Virginia" there is nothing to contradict, so the chip stays put.
  if (activeRegion !== "all" && activeRegion !== loc.region) {
    setRegion(loc.region, { zoom: false });
  }
  history.replaceState(null, "", `?locality=${loc.slug}`);

  // Scroll the detail panel into view only when it is off-screen, so
  // click, search, index, and keyboard all behave the same.
  const detail = document.getElementById("detail");
  const rect = detail.getBoundingClientRect();
  if (scrollIfOffscreen && (rect.bottom < 0 || rect.top > window.innerHeight)) {
    detail.scrollIntoView({ behavior: scrollBehavior(), block: "nearest" });
  }
}

function setRegion(region, { zoom = true } = {}) {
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
  if (!zoom) return;
  if (region === "all" || region === "general") {
    view = { ...fullView };
    applyView();
  } else if (featuresByRegion[region]) {
    zoomToBounds(projectedBounds(featuresByRegion[region]), 0.18);
  }
}

function renderIndex() {
  const list = document.getElementById("locality-index");
  list.innerHTML = localities
    .map(
      (loc) =>
        `<li><button type="button" data-slug="${loc.slug}">` +
        `<span class="swatch swatch-${loc.combined_rate.toFixed(1).replace(".", "")}" aria-hidden="true"></span>` +
        `${loc.locality} <span class="index-rate">${formatRate(loc.combined_rate)}</span>` +
        `</button></li>`
    )
    .join("");
  list.querySelectorAll("button[data-slug]").forEach((button) =>
    button.addEventListener("click", () =>
      selectLocality(button.dataset.slug)
    )
  );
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
  const years = payload.fiscal_years;
  if (!Array.isArray(years) || years.length === 0) return;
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

async function init() {
  let ratesPayload, geojson;
  try {
    [ratesPayload, geojson] = await Promise.all([
      fetch("data/rates.json").then((r) => {
        if (!r.ok) throw new Error(`rates.json ${r.status}`);
        return r.json();
      }),
      fetch("data/virginia-localities.geojson").then((r) => {
        if (!r.ok) throw new Error(`geojson ${r.status}`);
        return r.json();
      }),
    ]);
  } catch (error) {
    status.textContent =
      "Map data failed to load. If you opened this file directly, serve the " +
      "folder over HTTP instead (see README: python3 tools/serve.py).";
    return;
  }

  localities = ratesPayload.localities;
  bySlug = new Map(localities.map((loc) => [loc.slug, loc]));

  renderFiscalHistory();
  loadDistributions();
  renderLegend();
  renderMap(geojson.features);
  renderIndex();

  const datalist = document.getElementById("locality-list");
  datalist.innerHTML = localities
    .map((loc) => `<option value="${loc.locality}"></option>`)
    .join("");

  // The address bar already carries ?locality= for the current
  // selection (replaceState in selectLocality), so copying the page
  // URL is copying a link straight to this locality.
  const copyLink = document.getElementById("detail-copy-link");
  let copyResetTimer = null;
  copyLink.addEventListener("click", async () => {
    const url = window.location.href;
    let copied = false;
    try {
      await navigator.clipboard.writeText(url);
      copied = true;
    } catch {
      const helper = document.createElement("textarea");
      helper.value = url;
      helper.setAttribute("readonly", "");
      helper.style.position = "fixed";
      helper.style.opacity = "0";
      document.body.appendChild(helper);
      helper.select();
      try {
        copied = document.execCommand("copy");
      } catch {
        copied = false;
      }
      helper.remove();
    }
    if (!copied) {
      window.prompt("Copy this link:", url);
      return;
    }
    copyLink.textContent = "Copied!";
    window.clearTimeout(copyResetTimer);
    copyResetTimer = window.setTimeout(() => {
      copyLink.textContent = "Copy link to this locality";
    }, 2000);
  });

  const search = document.getElementById("locality-search");
  search.addEventListener("change", () => {
    const wanted = search.value.trim().toLowerCase();
    const loc = localities.find(
      (l) => l.locality.toLowerCase() === wanted || l.slug === wanted
    );
    if (loc) selectLocality(loc.slug);
  });

  const byFips = new Map(localities.map((loc) => [loc.fips, loc]));
  featuresByRegion = {};
  for (const feature of geojson.features) {
    const region = byFips.get(feature.properties.geoid)?.region;
    if (region) (featuresByRegion[region] ||= []).push(feature);
  }
  document.querySelectorAll(".region-chips .chip").forEach((chip) =>
    chip.addEventListener("click", () => setRegion(chip.dataset.region))
  );

  document.getElementById("zoom-in").addEventListener("click", () => zoomBy(0.6));
  document.getElementById("zoom-out").addEventListener("click", () => zoomBy(1 / 0.6));
  document.getElementById("zoom-reset").addEventListener("click", () => {
    view = { ...fullView };
    applyView();
  });
  svg.addEventListener("wheel", (event) => {
    event.preventDefault();
    const rect = svg.getBoundingClientRect();
    const cx = view.x + ((event.clientX - rect.left) / rect.width) * view.w;
    const cy = view.y + ((event.clientY - rect.top) / rect.height) * view.h;
    zoomBy(event.deltaY < 0 ? 0.8 : 1.25, cx, cy);
  }, { passive: false });

  // Drag to pan (pointer events cover mouse + touch).
  let drag = null;
  svg.addEventListener("pointerdown", (event) => {
    drag = {
      x: event.clientX,
      y: event.clientY,
      view: { ...view },
      moved: false,
      // Pointer capture retargets the eventual click to the <svg>, so the
      // locality path's own click handler never fires for mouse/touch.
      // Remember which locality was pressed and select it on pointerup
      // if the press turns out to be a tap/click rather than a pan drag.
      slug: event.target.dataset?.slug ?? null,
    };
    svg.setPointerCapture(event.pointerId);
  });
  svg.addEventListener("pointermove", (event) => {
    if (!drag) return;
    const rect = svg.getBoundingClientRect();
    const dx = ((event.clientX - drag.x) / rect.width) * drag.view.w;
    const dy = ((event.clientY - drag.y) / rect.height) * drag.view.h;
    if (Math.abs(event.clientX - drag.x) + Math.abs(event.clientY - drag.y) > 4) {
      drag.moved = true;
    }
    view = { ...drag.view, x: drag.view.x - dx, y: drag.view.y - dy };
    applyView();
  });
  svg.addEventListener("pointerup", (event) => {
    if (drag && !drag.moved && drag.slug) {
      selectLocality(drag.slug);
    }
    // A drag that ends on a locality should not also select it.
    if (drag?.moved) {
      const suppress = (clickEvent) => {
        clickEvent.stopPropagation();
        clickEvent.preventDefault();
      };
      svg.addEventListener("click", suppress, { capture: true, once: true });
    }
    drag = null;
    try { svg.releasePointerCapture(event.pointerId); } catch (e) { /* already released */ }
  });

  const filter = document.getElementById("index-filter");
  filter.addEventListener("input", () => {
    const wanted = filter.value.trim().toLowerCase();
    document.querySelectorAll("#locality-index li").forEach((item) => {
      item.hidden = wanted !== "" && !item.textContent.toLowerCase().includes(wanted);
    });
  });

  const initial = new URLSearchParams(location.search).get("locality");
  if (initial && bySlug.has(initial)) {
    selectLocality(initial, { scrollIfOffscreen: false });
  }
}

/* ---------- Accordions (AdminLTE FAQ pattern, native details) ----------
   Definitions/sources sections collapse; "How each rate is built" and
   the A-Z index stay visible. Hash targets and the modal's "Full
   definitions" link auto-open the section they point at. */
function openAccordionFor(target) {
  if (!target) return;
  const item = target.closest(".accordion-item");
  if (item) item.open = true;
  target.querySelectorAll?.(".accordion-item").forEach((el) => { el.open = true; });
}
(function initAccordions() {
  const items = () => [...document.querySelectorAll(".accordion-item")];
  document.getElementById("accordion-expand-all")
    .addEventListener("click", () => items().forEach((el) => { el.open = true; }));
  document.getElementById("accordion-collapse-all")
    .addEventListener("click", () => items().forEach((el) => { el.open = false; }));
  function openFromHash() {
    if (!location.hash) return;
    let target = null;
    try { target = document.querySelector(location.hash); } catch { return; }
    if (target) openAccordionFor(target);
  }
  window.addEventListener("hashchange", openFromHash);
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
   links hidden inside closed <details>, focus return to the opener. */
function wireModal(backdrop, closeButton) {
  let opener = null;
  function close() {
    backdrop.hidden = true;
    if (opener) opener.focus();
    opener = null;
  }
  function open(button) {
    opener = button;
    backdrop.hidden = false;
    closeButton.focus();
  }
  closeButton.addEventListener("click", close);
  backdrop.addEventListener("click", (event) => {
    if (event.target === backdrop) close();
  });
  document.addEventListener("keydown", (event) => {
    if (backdrop.hidden) return;
    if (event.key === "Escape") { close(); return; }
    if (event.key !== "Tab") return;
    const focusable = Array.from(
      backdrop.querySelectorAll(
        'button, a[href], summary, [tabindex]:not([tabindex="-1"])'
      )
    ).filter((el) => el.getClientRects().length > 0);
    if (!focusable.length) return;
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  });
  return { open, close };
}

/* ---------- Locality history modal ----------
   FY2021-FY2024 received history + explanation live in a dialog so
   expanding them never stretches the detail (or map) card. Content
   is rendered by renderReceived on every selection. */
(function initHistoryModal() {
  const backdrop = document.getElementById("history-modal-backdrop");
  const modal = wireModal(
    backdrop, document.getElementById("history-modal-close"));
  document.getElementById("received-history-button")
    .addEventListener("click", (event) => modal.open(event.currentTarget));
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
    modal.close();
    // Auto-open the accordion section(s) the explanation came from.
    openAccordionFor(document.getElementById("definitions-components"));
    if (lastKey === "state") {
      openAccordionFor(document.getElementById("definitions-state-split"));
    }
    document
      .getElementById("definitions")
      .scrollIntoView({ behavior: scrollBehavior(), block: "start" });
  });
})();

init();
