/**
 * King County Dataset & Metadata Service (<= 150 LOC)
 * Single Source of Truth sinkron dengan web/data/dashboard_payload.json.
 */

import { haversineDistance } from '../core/math/haversine.js';

export const KING_COUNTY_DATA = {
  summary: {
    totalUnits: 22748,
    trainSamples: 18198,
    testSamples: 4550,
    medianPrice: 450000,
    avgPricePerSqFt: 240,
    coverage: 'King County, Washington',
    modelName: 'HistGradientBoosting Regressor',
    clfAccuracy: 87.78,
    rSquared: 0.8848,
    rmseLog: 0.1926,
    testMAPE: 13.39,
    maeDollars: 72329,
    cod: 13.49,
    prd: 1.049,
    prb: -0.0654,
    medianRatio: 0.9893,
    within10Pct: 55.58,
    within15Pct: 71.69,
    p10Multiplier: 0.8269,
    p90Multiplier: 1.2184,
    cv5R2Mean: 0.8801,
    cv5R2Std: 0.0095,
    spatialCvR2Mean: 0.8483,
  },
  marketTiers: {
    entry: { label: 'Entry-Level (<$350k)', pct: 31.8 },
    mid: { label: 'Mid-Market ($350k-$700k)', pct: 47.2 },
    luxury: { label: 'Luxury (>$700k)', pct: 21.0 },
  },
  benchmarkRegression: {},
  strataIAAO: [],
  residualDiagnostics: {
    skewness: -1.1796,
    kurtosis_excess: 12.8306,
    jarque_bera_p: 0.0,
    bp_corr_r2: 0.00026,
    bp_p_value: 0.276829,
    duan_smearing_factor: 1.02163,
  },
  clusteringMetrics: {
    inertia: 19691.06,
    silhouette: 0.3120,
    calinski_harabasz: 11215.17,
    davies_bouldin: 1.0748,
  },
  featureImportance: [],
  zipcodes: {
    '98004': { name: 'Bellevue Downtown / Medina Border', tier: 'luxury', medianPrice: 1177500, ppsqft: 450, lat: 47.62148, lon: -122.20488, cluster: 3 },
    '98039': { name: 'Medina Waterfront Exclusive', tier: 'luxury', medianPrice: 2187730, ppsqft: 590, lat: 47.6248, lon: -122.2345, cluster: 3 },
    '98040': { name: 'Mercer Island Estates', tier: 'luxury', medianPrice: 1042000, ppsqft: 376, lat: 47.5682, lon: -122.2266, cluster: 3 },
    '98033': { name: 'Kirkland Waterfront District', tier: 'mid', medianPrice: 685000, ppsqft: 320, lat: 47.6802, lon: -122.192, cluster: 1 },
    '98052': { name: 'Redmond Tech Corridor', tier: 'mid', medianPrice: 622000, ppsqft: 272, lat: 47.6788, lon: -122.119, cluster: 1 },
    '98105': { name: 'Seattle Laurelhurst / U-District', tier: 'mid', medianPrice: 684150, ppsqft: 378, lat: 47.665, lon: -122.286, cluster: 2 },
    '98115': { name: 'Seattle Green Lake / Wedgwood', tier: 'mid', medianPrice: 550000, ppsqft: 327, lat: 47.6852, lon: -122.2974, cluster: 2 },
    '98117': { name: 'Seattle Ballard / Crown Hill', tier: 'mid', medianPrice: 535000, ppsqft: 332, lat: 47.6879, lon: -122.3782, cluster: 2 },
    '98119': { name: 'Seattle Queen Anne West', tier: 'luxury', medianPrice: 743000, ppsqft: 410, lat: 47.6384, lon: -122.3651, cluster: 2 },
    '98011': { name: 'Bothell North / Sammamish River', tier: 'mid', medianPrice: 458000, ppsqft: 221, lat: 47.75397, lon: -122.20224, cluster: 2 },
    '98055': { name: 'Renton Highlands & South Core', tier: 'entry', medianPrice: 280000, ppsqft: 169, lat: 47.4601, lon: -122.2015, cluster: 5 },
    '98031': { name: 'Kent East Hill Submarket', tier: 'entry', medianPrice: 269925, ppsqft: 153, lat: 47.4034, lon: -122.189, cluster: 0 },
    '98001': { name: 'Auburn Valley & Lake Tapps', tier: 'entry', medianPrice: 263200, ppsqft: 145, lat: 47.31798, lon: -122.27404, cluster: 5 },
    '98023': { name: 'Federal Way & Puget Sound', tier: 'entry', medianPrice: 268500, ppsqft: 142, lat: 47.30713, lon: -122.36163, cluster: 5 },
    '98022': { name: 'Enumclaw & Foothills Rural', tier: 'entry', medianPrice: 273975, ppsqft: 163, lat: 47.20717, lon: -121.99923, cluster: 0 },
  },
  clusters: [],
  grades: {
    4: 'Kabin Rendah / Bangunan Sederhana',
    5: 'Standar Minimum Ekonomi',
    6: 'Kualitas Rendah Standar',
    7: 'Rata-rata Standar King County (Median)',
    8: 'Sedikit Di Atas Rata-rata (Finishing Baik)',
    9: 'Kualitas Bagus (Desain Kontemporer)',
    10: 'Kualitas Arsitektur Khusus',
    11: 'Custom Luxury',
    12: 'Mansion Kustom Penuh',
    13: 'Estate Kaliber Nasional',
  },
  comparables: [],
};

const zipLookupCache = new Map();

function applyPayload(payload) {
  if (!payload || typeof payload !== 'object') return;
  if (payload.summary) Object.assign(KING_COUNTY_DATA.summary, payload.summary);
  if (payload.marketTiers) KING_COUNTY_DATA.marketTiers = payload.marketTiers;
  if (payload.benchmarkRegression) KING_COUNTY_DATA.benchmarkRegression = payload.benchmarkRegression;
  if (Array.isArray(payload.strataIAAO)) KING_COUNTY_DATA.strataIAAO = payload.strataIAAO;
  if (payload.residualDiagnostics) Object.assign(KING_COUNTY_DATA.residualDiagnostics, payload.residualDiagnostics);
  if (payload.clusteringMetrics) Object.assign(KING_COUNTY_DATA.clusteringMetrics, payload.clusteringMetrics);
  if (Array.isArray(payload.featureImportance)) KING_COUNTY_DATA.featureImportance = payload.featureImportance;
  if (payload.zipcodes) KING_COUNTY_DATA.zipcodes = { ...KING_COUNTY_DATA.zipcodes, ...payload.zipcodes };
  if (Array.isArray(payload.clusters) && payload.clusters.length) KING_COUNTY_DATA.clusters = payload.clusters;
  if (Array.isArray(payload.comparables)) KING_COUNTY_DATA.comparables = payload.comparables;
  zipLookupCache.clear();
}

export async function loadDashboardPayload() {
  if (typeof window === 'undefined') return KING_COUNTY_DATA;
  if (window.__KINGCOUNTY_PAYLOAD__) applyPayload(window.__KINGCOUNTY_PAYLOAD__);
  if (window.location.protocol === 'file:') return KING_COUNTY_DATA;
  try {
    const res = await fetch('./data/dashboard_payload.json', { cache: 'no-cache' });
    if (res.ok) applyPayload(await res.json());
  } catch (_err) {
    // Tetap gunakan payload inline bila fetch tidak tersedia
  }
  return KING_COUNTY_DATA;
}

export function getZipcode(zip) {
  if (zipLookupCache.has(zip)) return zipLookupCache.get(zip);
  const result = KING_COUNTY_DATA.zipcodes[zip] || KING_COUNTY_DATA.zipcodes['98004'];
  zipLookupCache.set(zip, result);
  return result;
}

export function getCluster(clusterId) {
  return KING_COUNTY_DATA.clusters.find(c => c.id === clusterId) || KING_COUNTY_DATA.clusters[0] || null;
}

export function findComparables(lat, lon, limit = 3) {
  return KING_COUNTY_DATA.comparables
    .map(c => ({ ...c, distanceMiles: haversineDistance(lat, lon, c.lat, c.lon, 'miles') }))
    .sort((a, b) => a.distanceMiles - b.distanceMiles)
    .slice(0, limit);
}
