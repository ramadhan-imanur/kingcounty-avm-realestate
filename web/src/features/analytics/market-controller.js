/**
 * Market Analytics & Distribution Controller (<= 150 LOC)
 * Merender KPI pasar, tabel perbandingan submarket, dan 6 klaster K-Means via DOM API.
 */

import { formatCurrency, formatInteger } from '../../core/config.js';
import { KING_COUNTY_DATA } from '../../services/data-service.js';

const COMPARATIVE_ZIPS = Object.freeze([
  '98004', '98040', '98033', '98105', '98052', '98055', '98031', '98001',
]);

export function initMarketAnalytics() {
  if (!document.getElementById('tab-market')) return;
  renderMarketKpis();
  renderSubmarketTable();
  renderClusterHighlights();
}

function renderMarketKpis() {
  const s = KING_COUNTY_DATA.summary;
  const tiers = KING_COUNTY_DATA.marketTiers;

  const setTxt = (id, txt) => {
    const el = document.getElementById(id);
    if (el) el.textContent = txt;
  };
  setTxt('kpi-total-units', formatInteger(s.totalUnits));
  setTxt('kpi-split-counts', `${formatInteger(s.trainSamples)} / ${formatInteger(s.testSamples)}`);
  setTxt('kpi-median-price', formatCurrency(s.medianPrice));
  setTxt('kpi-clf-acc', `${s.clfAccuracy.toFixed(2)}% Akurasi`);
  setTxt('kpi-median-ppsqft', formatCurrency(s.avgPricePerSqFt));

  if (tiers?.entry && tiers?.mid && tiers?.luxury) {
    const ePct = `${tiers.entry.pct}%`;
    const mPct = `${tiers.mid.pct}%`;
    const lPct = `${tiers.luxury.pct}%`;
    const barE = document.getElementById('bar-tier-entry');
    const barM = document.getElementById('bar-tier-mid');
    const barL = document.getElementById('bar-tier-luxury');
    if (barE) barE.style.width = ePct;
    if (barM) barM.style.width = mPct;
    if (barL) barL.style.width = lPct;
  }
}

function renderSubmarketTable() {
  const tbody = document.getElementById('submarket-table-body');
  if (!tbody) return;

  const frag = document.createDocumentFragment();
  COMPARATIVE_ZIPS.forEach(zip => {
    const z = KING_COUNTY_DATA.zipcodes[zip];
    if (!z) return;
    const tr = document.createElement('tr');

    const tdName = document.createElement('td');
    tdName.textContent = `${z.name.split('/')[0].trim()} (${zip})`;

    const tdMedian = document.createElement('td');
    tdMedian.className = 'col-num';
    const strongMed = document.createElement('strong');
    strongMed.textContent = formatCurrency(z.medianPrice);
    tdMedian.appendChild(strongMed);

    const tdPpsf = document.createElement('td');
    tdPpsf.className = 'col-num text-secondary';
    tdPpsf.textContent = formatCurrency(z.ppsqft);

    tr.append(tdName, tdMedian, tdPpsf);
    frag.appendChild(tr);
  });
  tbody.replaceChildren(frag);
}

export function renderClusterHighlights() {
  const clusterGrid = document.getElementById('market-clusters-summary');
  if (!clusterGrid) return;

  const sorted = [...KING_COUNTY_DATA.clusters].sort((a, b) => b.medianPrice - a.medianPrice);
  const frag = document.createDocumentFragment();

  sorted.forEach(cl => {
    const item = document.createElement('div');
    item.className = 'cluster-summary-item';

    const left = document.createElement('div');
    const title = document.createElement('strong');
    title.textContent = `Klaster ${cl.id}: ${cl.name}`;
    const sub = document.createElement('div');
    sub.className = 'text-caption mono';
    sub.textContent = `${formatInteger(cl.units)} unit (${cl.sharePct ?? '—'}%)`;
    left.append(title, sub);

    const right = document.createElement('div');
    right.style.textAlign = 'right';
    const price = document.createElement('strong');
    price.className = 'mono text-accent';
    price.textContent = formatCurrency(cl.medianPrice);
    const lbl = document.createElement('div');
    lbl.className = 'text-caption';
    lbl.textContent = 'Median';
    right.append(price, lbl);

    item.append(left, right);
    frag.appendChild(item);
  });
  clusterGrid.replaceChildren(frag);
}
