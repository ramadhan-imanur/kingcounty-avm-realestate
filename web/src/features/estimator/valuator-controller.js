/**
 * Smart AVM Valuation Engine Controller (<= 150 LOC)
 * Event bindings, input clamping, calculation & screen-reader live announcement.
 */

import { formatCurrency, debounce } from '../../core/config.js';
import { store } from '../../core/state.js';
import { KING_COUNTY_DATA, getZipcode } from '../../services/data-service.js';
import { populateZipDropdown, updateValuationDOM } from './valuator-view.js';

const VALUATOR_DEFAULTS = Object.freeze({
  'input-zip': '98004', 'slider-sqft': 2450, 'input-sqft': 2450,
  'slider-grade': 8, 'slider-bath': 2.5, 'slider-bed': 3,
  'select-condition': '3', 'select-view': '0',
});

const SQFT_MIN = 500;
const SQFT_MAX = 10000;

function clampSqft(raw) {
  const num = Number(raw);
  if (Number.isNaN(num)) return 2450;
  return Math.min(SQFT_MAX, Math.max(SQFT_MIN, num));
}

const announceValuation = debounce((val, p10, p90) => {
  const liveEl = document.getElementById('valuation-live-status');
  if (liveEl) {
    liveEl.textContent = `Estimasi diperbarui: ${formatCurrency(val)}, rentang P10 ${formatCurrency(p10)} sampai P90 ${formatCurrency(p90)}.`;
  }
}, 400);

export function initValuator() {
  const sqftSlider = document.getElementById('slider-sqft');
  if (!sqftSlider) return;
  populateZipDropdown();

  const debouncedCalc = debounce(calculateValuation, 40);
  const sqftInput = document.getElementById('input-sqft');
  const gradeSlider = document.getElementById('slider-grade');

  sqftSlider.addEventListener('input', () => {
    if (sqftInput) sqftInput.value = sqftSlider.value;
    debouncedCalc();
  });
  sqftInput?.addEventListener('input', () => {
    sqftSlider.value = String(clampSqft(sqftInput.value));
    debouncedCalc();
  });
  sqftInput?.addEventListener('blur', () => {
    const clamped = clampSqft(sqftInput.value);
    sqftInput.value = String(clamped);
    sqftSlider.value = String(clamped);
    calculateValuation();
  });

  gradeSlider?.addEventListener('input', () => {
    const g = parseInt(gradeSlider.value, 10);
    const numEl = document.getElementById('val-grade');
    const lblEl = document.getElementById('label-grade-desc');
    if (numEl) numEl.textContent = String(g);
    if (lblEl && KING_COUNTY_DATA.grades[g]) lblEl.textContent = `Grade ${g} — ${KING_COUNTY_DATA.grades[g]}`;
    debouncedCalc();
  });

  [['slider-bath', 'val-bath'], ['slider-bed', 'val-bed']].forEach(([sid, vid]) => {
    const el = document.getElementById(sid);
    el?.addEventListener('input', () => {
      const target = document.getElementById(vid);
      if (target) target.textContent = el.value;
      debouncedCalc();
    });
  });

  ['input-zip', 'select-condition', 'select-view', 'toggle-waterfront'].forEach(id => {
    document.getElementById(id)?.addEventListener('change', debouncedCalc);
  });

  document.getElementById('btn-reset-valuator')?.addEventListener('click', () => {
    Object.entries(VALUATOR_DEFAULTS).forEach(([id, val]) => {
      const el = document.getElementById(id);
      if (el) el.value = String(val);
    });
    const wf = document.getElementById('toggle-waterfront');
    if (wf) wf.checked = false;
    const numEl = document.getElementById('val-grade');
    const lblEl = document.getElementById('label-grade-desc');
    if (numEl) numEl.textContent = '8';
    if (lblEl) lblEl.textContent = `Grade 8 — ${KING_COUNTY_DATA.grades[8]}`;
    const bv = document.getElementById('val-bath');
    const bedv = document.getElementById('val-bed');
    if (bv) bv.textContent = '2.5';
    if (bedv) bedv.textContent = '3';
    calculateValuation();
  });

  calculateValuation();
}

export function calculateValuation() {
  const zip = document.getElementById('input-zip')?.value || '98004';
  const sqft = clampSqft(document.getElementById('input-sqft')?.value || '2450');
  const grade = parseInt(document.getElementById('slider-grade')?.value || '8', 10);
  const baths = parseFloat(document.getElementById('slider-bath')?.value || '2.5');
  const beds = parseInt(document.getElementById('slider-bed')?.value || '3', 10);
  const condition = parseInt(document.getElementById('select-condition')?.value || '3', 10);
  const view = parseInt(document.getElementById('select-view')?.value || '0', 10);
  const isWaterfront = Boolean(document.getElementById('toggle-waterfront')?.checked);

  const zipMeta = getZipcode(zip);
  const rawVal = sqft * zipMeta.ppsqft * Math.pow(1.14, grade - 7)
    * (1.0 + (baths - 2.0) * 0.035 + (beds - 3) * 0.015)
    * (1.0 + (condition - 3) * 0.045) * (1.0 + view * 0.075) * (isWaterfront ? 1.85 : 1.0);

  const finalVal = Math.round(rawVal / 500) * 500;
  const p10 = Math.round((finalVal * KING_COUNTY_DATA.summary.p10Multiplier) / 500) * 500;
  const p90 = Math.round((finalVal * KING_COUNTY_DATA.summary.p90Multiplier) / 500) * 500;
  const effectivePpsqft = Math.round(finalVal / Math.max(1, sqft));

  store.set('valuation', { zip, sqft, grade, baths, beds, condition, view, isWaterfront, estimatedPrice: finalVal, p10, p90, effectivePpsqft });
  updateValuationDOM(finalVal, p10, p90, effectivePpsqft, zipMeta, sqft, grade, baths, isWaterfront);
  announceValuation(finalVal, p10, p90);
}
