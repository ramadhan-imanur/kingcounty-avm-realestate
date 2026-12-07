/**
 * KingCounty-AVM Core Configuration & Formatting Helpers (<= 150 LOC)
 */

export const KING_COUNTY_BOUNDS = Object.freeze({
  minLat: 47.15,
  maxLat: 47.78,
  minLon: -122.54,
  maxLon: -121.75,
  center: [47.55, -122.25],
  defaultZoom: 10,
});

export const MODEL_METRICS = Object.freeze({
  pipelineVersion: 'HistGradientBoosting + K-Means (k=6)',
  modelAccuracy: '87.78%',
  testMAPE: 0.1339,
  rSquared: 0.8848,
  cod: 13.49,
  prd: 1.049,
  prb: -0.0654,
});

const activeAnimFrames = new WeakMap();

export function formatCurrency(amount) {
  if (amount == null || Number.isNaN(Number(amount))) return '$0';
  const rounded = Math.round(Number(amount));
  const sign = rounded < 0 ? '-' : '';
  return `${sign}$${Math.abs(rounded).toLocaleString('en-US')}`;
}

export function formatSignedCurrency(amount) {
  if (amount == null || Number.isNaN(Number(amount))) return '$0';
  const rounded = Math.round(Number(amount));
  const prefix = rounded > 0 ? '+' : (rounded < 0 ? '-' : '');
  return `${prefix}$${Math.abs(rounded).toLocaleString('en-US')}`;
}

export function formatInteger(value) {
  if (value == null || Number.isNaN(Number(value))) return '0';
  return Math.round(Number(value)).toLocaleString('en-US');
}

export function animateValue(element, endVal, duration = 220) {
  if (!element) return;
  const prevId = activeAnimFrames.get(element);
  if (prevId) cancelAnimationFrame(prevId);

  const reducedMotion = typeof window !== 'undefined'
    && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  if (reducedMotion || duration <= 0) {
    element.textContent = formatCurrency(endVal);
    return;
  }

  const rawText = element.textContent || '';
  const startVal = parseInt(rawText.replace(/[^0-9-]/g, ''), 10) || 0;
  if (startVal === endVal) {
    element.textContent = formatCurrency(endVal);
    return;
  }

  const startTime = performance.now();
  function step(now) {
    const progress = Math.min((now - startTime) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    element.textContent = formatCurrency(startVal + (endVal - startVal) * eased);
    if (progress < 1) {
      activeAnimFrames.set(element, requestAnimationFrame(step));
    } else {
      activeAnimFrames.delete(element);
      element.textContent = formatCurrency(endVal);
    }
  }
  activeAnimFrames.set(element, requestAnimationFrame(step));
}

export function debounce(fn, delayMs = 50) {
  let timer = null;
  return function debounced(...args) {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      timer = null;
      fn.apply(this, args);
    }, delayMs);
  };
}

export function throttle(fn, limitMs = 50) {
  let inThrottle = false;
  return function throttled(...args) {
    if (!inThrottle) {
      fn.apply(this, args);
      inThrottle = true;
      setTimeout(() => { inThrottle = false; }, limitMs);
    }
  };
}
