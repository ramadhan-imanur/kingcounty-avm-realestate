/**
 * Renovation ROI Simulator Controller (<= 150 LOC)
 * Format USD seragam, sanitasi input numerik, dan pengumuman screen-reader.
 */

import { formatCurrency, formatSignedCurrency, animateValue, debounce } from '../../core/config.js';
import { store } from '../../core/state.js';

const RENOVATION_UPGRADES = Object.freeze([
  { id: 'renov-bath', cost: 24000, valueGain: 38500 },
  { id: 'renov-kitchen', cost: 48000, valueGain: 72000 },
  { id: 'renov-basement', cost: 36000, valueGain: 52000 },
  { id: 'renov-deck', cost: 16000, valueGain: 22500 },
  { id: 'renov-grade', cost: 65000, valueGain: 125000 },
  { id: 'renov-energy', cost: 15000, valueGain: 19500 },
]);

function sanitizeBaseValue(raw) {
  const num = parseFloat(raw);
  if (Number.isNaN(num)) return 650000;
  return Math.min(15000000, Math.max(50000, num));
}

const announceRenovation = debounce((projectedVal, netProfit, roiPct) => {
  const liveEl = document.getElementById('renov-live-status');
  if (liveEl) {
    liveEl.textContent = `Nilai proyeksi ${formatCurrency(projectedVal)}, ekuitas bersih ${formatSignedCurrency(netProfit)}, ROI ${roiPct} persen.`;
  }
}, 400);

export function initRenovationSimulator() {
  const baseValueInput = document.getElementById('renov-base-value');
  const checkboxes = document.querySelectorAll('.renov-toggle');
  if (!checkboxes.length) return;

  const debouncedCalc = debounce(calculateRenovationROI, 40);
  checkboxes.forEach(cb => cb.addEventListener('change', debouncedCalc));

  baseValueInput?.addEventListener('input', debouncedCalc);
  baseValueInput?.addEventListener('blur', () => {
    baseValueInput.value = String(sanitizeBaseValue(baseValueInput.value));
    calculateRenovationROI();
  });

  calculateRenovationROI();
}

export function calculateRenovationROI() {
  const baseVal = sanitizeBaseValue(document.getElementById('renov-base-value')?.value || '650000');
  let totalCost = 0;
  let totalAppreciation = 0;

  RENOVATION_UPGRADES.forEach(u => {
    const el = document.getElementById(u.id);
    if (el && el.checked) {
      totalCost += u.cost;
      totalAppreciation += u.valueGain;
    }
  });

  const netProfit = totalAppreciation - totalCost;
  const roiPct = totalCost > 0 ? Math.round((totalAppreciation / totalCost) * 100) : 0;
  const projectedVal = baseVal + totalAppreciation;

  store.set('renovation', { baseValue: baseVal, totalCost, totalAppreciation, netProfit, roiPct, projectedVal });

  const totalCostEl = document.getElementById('renov-total-cost');
  const appreciationEl = document.getElementById('renov-total-appreciation');
  const netProfitEl = document.getElementById('renov-net-profit');
  const roiBadgeEl = document.getElementById('renov-roi-badge');
  const projectedValEl = document.getElementById('renov-projected-val');

  if (totalCostEl) totalCostEl.textContent = formatCurrency(totalCost);
  if (appreciationEl) appreciationEl.textContent = formatSignedCurrency(totalAppreciation);

  if (netProfitEl) {
    netProfitEl.textContent = formatSignedCurrency(netProfit);
    netProfitEl.className = netProfit >= 0 ? 'mono text-positive' : 'mono text-negative';
  }

  if (roiBadgeEl) {
    roiBadgeEl.textContent = `${roiPct}% ROI Gross`;
    roiBadgeEl.className = roiPct >= 120 ? 'badge badge-positive mono' : 'badge badge-info mono';
  }

  if (projectedValEl) animateValue(projectedValEl, projectedVal);
  announceRenovation(projectedVal, netProfit, roiPct);
}
