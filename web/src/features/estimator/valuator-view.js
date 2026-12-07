/**
 * Valuator DOM Renderer: ZipCode options, valuation output, drivers & real comps (<= 150 LOC)
 */

import { formatCurrency, formatSignedCurrency, formatInteger, animateValue } from '../../core/config.js';
import { KING_COUNTY_DATA, getCluster, findComparables } from '../../services/data-service.js';

export function populateZipDropdown() {
  const select = document.getElementById('input-zip');
  if (!select) return;
  const current = select.value || '98004';
  const entries = Object.entries(KING_COUNTY_DATA.zipcodes)
    .sort((a, b) => b[1].medianPrice - a[1].medianPrice);

  const frag = document.createDocumentFragment();
  entries.forEach(([zip, meta]) => {
    const opt = document.createElement('option');
    opt.value = zip;
    opt.textContent = `${zip} — ${meta.name} (${formatCurrency(meta.medianPrice)} median)`;
    if (zip === current) opt.selected = true;
    frag.appendChild(opt);
  });
  select.replaceChildren(frag);
  if (!select.value && entries.length) select.value = entries[0][0];
}

export function renderComparables(lat, lon) {
  const container = document.getElementById('comps-list');
  if (!container) return;
  const comps = findComparables(lat, lon, 3);
  const frag = document.createDocumentFragment();

  comps.forEach(c => {
    const row = document.createElement('div');
    row.className = 'comp-item';
    const left = document.createElement('div');
    const title = document.createElement('div');
    title.className = 'text-sm';
    const strongTitle = document.createElement('strong');
    strongTitle.textContent = `${c.district} (ZIP ${c.zip}) · ${c.id}`;
    title.appendChild(strongTitle);

    const detail = document.createElement('div');
    detail.className = 'text-caption mono';
    detail.textContent = `${c.beds} KT · ${c.baths} KM · ${formatInteger(c.sqft)} sq.ft · Grade ${c.grade} · ${c.distanceMiles.toFixed(1)} mi`;
    left.append(title, detail);

    const price = document.createElement('strong');
    price.className = 'mono';
    price.textContent = formatCurrency(c.price);
    row.append(left, price);
    frag.appendChild(row);
  });
  container.replaceChildren(frag);
}

function setDriverRow(valId, barId, amount) {
  const valEl = document.getElementById(valId);
  const barEl = document.getElementById(barId);
  if (!valEl || !barEl) return;
  const isPos = amount >= 0;
  valEl.textContent = formatSignedCurrency(amount);
  valEl.className = isPos ? 'mono text-positive' : 'mono text-negative';
  const ratio = Math.min(Math.max(Math.abs(amount) / 250000, 0.08), 1);
  barEl.style.transform = `scaleX(${ratio.toFixed(3)})`;
  barEl.className = `driver-fill ${isPos ? 'driver-fill-pos' : 'driver-fill-neg'}`;
}

export function updateValuationDOM(val, p10, p90, ppsqft, zipMeta, sqft, grade, baths, isWaterfront) {
  const sqmEl = document.getElementById('display-sqm');
  if (sqmEl) sqmEl.textContent = `sq.ft (${Math.round(sqft * 0.092903)} m²)`;

  const valEl = document.getElementById('display-valuation');
  if (valEl) animateValue(valEl, val);
  const p10El = document.getElementById('display-p10');
  const p90El = document.getElementById('display-p90');
  const ppsqftEl = document.getElementById('display-ppsqft');
  if (p10El) p10El.textContent = formatCurrency(p10);
  if (p90El) p90El.textContent = formatCurrency(p90);
  if (ppsqftEl) ppsqftEl.textContent = `${formatCurrency(ppsqft)} / sq.ft`;

  const tierBadge = document.getElementById('display-tier-badge');
  if (tierBadge) {
    const isEntry = val < 350000;
    const isMid = val >= 350000 && val <= 700000;
    tierBadge.textContent = isEntry ? 'Entry-Level (<$350k)' : (isMid ? 'Mid-Market ($350k–$700k)' : 'Luxury (>$700k)');
    tierBadge.className = `badge ${isEntry ? 'badge-tier-entry' : (isMid ? 'badge-tier-mid' : 'badge-tier-luxury')}`;
  }

  const clusterBadge = document.getElementById('display-cluster-badge');
  const cluster = getCluster(zipMeta.cluster);
  if (clusterBadge && cluster) clusterBadge.textContent = `Klaster ${cluster.id}: ${cluster.name}`;

  setDriverRow('shap-sqft-val', 'shap-sqft-bar', Math.round((sqft - 1910) * zipMeta.ppsqft * 0.55));
  setDriverRow('shap-grade-val', 'shap-grade-bar', Math.round((grade - 7) * (val * 0.11)));
  setDriverRow('shap-loc-val', 'shap-loc-bar', Math.round(zipMeta.medianPrice - KING_COUNTY_DATA.summary.medianPrice));
  setDriverRow('shap-bath-val', 'shap-bath-bar', Math.round((baths - 2.0) * 24000));

  const wfRow = document.getElementById('shap-wf-row');
  if (wfRow) {
    wfRow.hidden = !isWaterfront;
    if (isWaterfront) setDriverRow('shap-wf-val', 'shap-wf-bar', Math.round(val * 0.42));
  }
  renderComparables(zipMeta.lat, zipMeta.lon);
}
