/**
 * Accessible Geospatial Map Controller (<= 150 LOC)
 * Merender 12 marker submarket sebagai <button> terproyeksi persentase (bebas clipping).
 */

import { KING_COUNTY_BOUNDS, formatCurrency } from '../../core/config.js';
import { store } from '../../core/state.js';
import { KING_COUNTY_DATA, getZipcode, getCluster } from '../../services/data-service.js';
import { activateTabById } from '../navigation/nav-controller.js';

const FEATURED_MAP_ZIPS = Object.freeze([
  '98004', '98033', '98040', '98052', '98105', '98115',
  '98117', '98119', '98011', '98055', '98031', '98001',
]);

function projectToPercent(lat, lon) {
  const xRatio = (lon - KING_COUNTY_BOUNDS.minLon) / (KING_COUNTY_BOUNDS.maxLon - KING_COUNTY_BOUNDS.minLon);
  const yRatio = (KING_COUNTY_BOUNDS.maxLat - lat) / (KING_COUNTY_BOUNDS.maxLat - KING_COUNTY_BOUNDS.minLat);
  const xPct = Math.min(88, Math.max(16, 14 + xRatio * 74));
  const yPct = Math.min(86, Math.max(14, 12 + yRatio * 74));
  return { x: `${xPct.toFixed(1)}%`, y: `${yPct.toFixed(1)}%` };
}

function tierMarkerColor(tier) {
  if (tier === 'luxury') return 'var(--tier-luxury)';
  if (tier === 'mid') return 'var(--tier-mid)';
  return 'var(--tier-entry)';
}

function tierBadgeClass(tier) {
  if (tier === 'luxury') return 'badge badge-tier-luxury mono';
  if (tier === 'mid') return 'badge badge-tier-mid mono';
  return 'badge badge-tier-entry mono';
}

export function initSpatialMapInteractions() {
  const layer = document.getElementById('map-markers-layer');
  if (!layer) return;

  const cardTitle = document.getElementById('map-card-title');
  const cardPrice = document.getElementById('map-card-price');
  const cardPpsqft = document.getElementById('map-card-ppsqft');
  const cardZip = document.getElementById('map-card-zip');
  const cardCluster = document.getElementById('map-card-cluster');
  const applyBtn = document.getElementById('map-apply-valuator');

  let activeZip = store.get('selectedSubmarket') || '98004';
  const buttons = [];

  function selectSubmarket(zip) {
    const data = getZipcode(zip);
    if (!data) return;
    activeZip = zip;

    if (cardTitle) cardTitle.textContent = data.name;
    if (cardPrice) cardPrice.textContent = formatCurrency(data.medianPrice);
    if (cardPpsqft) cardPpsqft.textContent = `${formatCurrency(data.ppsqft)} / sq.ft`;
    if (cardZip) {
      cardZip.textContent = `Area ${zip}`;
      cardZip.className = tierBadgeClass(data.tier);
    }
    const cl = getCluster(data.cluster);
    if (cardCluster) cardCluster.textContent = cl ? `Klaster ${cl.id}` : `Klaster ${data.cluster}`;

    buttons.forEach(btn => {
      btn.setAttribute('aria-pressed', String(btn.getAttribute('data-submarket') === zip));
    });
    store.set('selectedSubmarket', zip);
  }

  const frag = document.createDocumentFragment();
  FEATURED_MAP_ZIPS.forEach(zip => {
    const data = KING_COUNTY_DATA.zipcodes[zip];
    if (!data) return;
    const pos = projectToPercent(data.lat, data.lon);
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'map-point';
    btn.setAttribute('data-submarket', zip);
    btn.setAttribute('aria-label', `${data.name}, kode pos ${zip}, median ${formatCurrency(data.medianPrice)}`);
    btn.setAttribute('aria-pressed', String(zip === activeZip));
    btn.title = `${data.name} (${zip})`;
    btn.style.setProperty('--x', pos.x);
    btn.style.setProperty('--y', pos.y);
    btn.style.setProperty('--marker-color', tierMarkerColor(data.tier));

    btn.addEventListener('click', () => selectSubmarket(zip));
    btn.addEventListener('focus', () => selectSubmarket(zip));
    buttons.push(btn);
    frag.appendChild(btn);
  });
  layer.replaceChildren(frag);

  applyBtn?.addEventListener('click', () => {
    const zipSelect = document.getElementById('input-zip');
    if (zipSelect && zipSelect.querySelector(`option[value="${activeZip}"]`)) {
      zipSelect.value = activeZip;
      zipSelect.dispatchEvent(new Event('change'));
    }
    activateTabById('tab-valuator', true);
  });

  selectSubmarket(activeZip);
}
