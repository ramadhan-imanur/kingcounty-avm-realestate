/**
 * Audit Tab DOM Table Renderers: Benchmark, IAAO Strata & K-Means Clusters (<= 150 LOC)
 */

import { formatCurrency, formatInteger } from '../../core/config.js';
import { KING_COUNTY_DATA } from '../../services/data-service.js';

const AUDIT_MODEL_PARADIGMS = Object.freeze({
  'OLS Linear Regression': ['Classical Hedonic Econometrics', 'Baseline Linier'],
  'Ridge Regression (L2)': ['Regularized L2 Shrinkage', 'Regularisasi'],
  'Lasso Regression (L1)': ['Regularized L1 Sparsity', 'Seleksi Fitur'],
  'Elastic Net Regression': ['Hybrid L1 + L2 Penalty', 'Hybrid'],
  'Decision Tree Regressor': ['Non-Linear Partitioning', 'Pohon Tunggal'],
  'Random Forest Regressor': ['Bootstrap Aggregating', 'Ensemble Bagging'],
  'HistGradientBoosting Regressor': ['Histogram Gradient Boosting', 'PRODUKSI UTAMA'],
});

function makeAuditCell(text, cls = '') {
  const td = document.createElement('td');
  if (cls) td.className = cls;
  td.textContent = text;
  return td;
}

export function renderBenchmarkTable() {
  const tbody = document.getElementById('audit-benchmark-body');
  const models = Object.entries(KING_COUNTY_DATA.benchmarkRegression || {});
  if (!tbody || !models.length) return;

  const frag = document.createDocumentFragment();
  models.forEach(([name, m]) => {
    const isBest = name === KING_COUNTY_DATA.summary.modelName;
    const [paradigm, statusLabel] = AUDIT_MODEL_PARADIGMS[name] || ['Supervised Regression', 'Benchmark'];
    const tr = document.createElement('tr');
    if (isBest) tr.className = 'row-highlight';

    const statusTd = document.createElement('td');
    statusTd.className = 'col-center';
    const badge = document.createElement('span');
    badge.className = isBest ? 'badge badge-solid' : 'badge badge-neutral';
    badge.textContent = statusLabel;
    statusTd.appendChild(badge);

    tr.append(
      makeAuditCell(name),
      makeAuditCell(paradigm, 'text-secondary'),
      makeAuditCell(m.R2_log.toFixed(4), 'col-num'),
      makeAuditCell(m.RMSE_log.toFixed(4), 'col-num'),
      makeAuditCell(`${m.MAPE.toFixed(2)}%`, 'col-num'),
      makeAuditCell(formatCurrency(m.MAE_dollars), 'col-num'),
      statusTd
    );
    frag.appendChild(tr);
  });
  tbody.replaceChildren(frag);
}

export function renderStrataTable() {
  const tbody = document.getElementById('audit-strata-body');
  const strata = KING_COUNTY_DATA.strataIAAO || [];
  if (!tbody || !strata.length) return;

  const frag = document.createDocumentFragment();
  strata.forEach(row => {
    const tr = document.createElement('tr');
    tr.append(
      makeAuditCell(row.tier),
      makeAuditCell(formatInteger(row.count), 'col-num'),
      makeAuditCell(row.median_ratio.toFixed(4), 'col-num'),
      makeAuditCell(`${row.cod_pct.toFixed(2)}%`, 'col-num'),
      makeAuditCell(row.prd.toFixed(4), 'col-num'),
      makeAuditCell(`${row.mape_pct.toFixed(2)}%`, 'col-num')
    );
    frag.appendChild(tr);
  });

  const s = KING_COUNTY_DATA.summary;
  const totalTr = document.createElement('tr');
  totalTr.className = 'row-highlight';
  totalTr.append(
    makeAuditCell('Total Holdout (King County)'),
    makeAuditCell(formatInteger(s.testSamples), 'col-num'),
    makeAuditCell(s.medianRatio.toFixed(4), 'col-num'),
    makeAuditCell(`${s.cod.toFixed(2)}%`, 'col-num'),
    makeAuditCell(s.prd.toFixed(4), 'col-num'),
    makeAuditCell(`${s.testMAPE.toFixed(2)}%`, 'col-num')
  );
  frag.appendChild(totalTr);
  tbody.replaceChildren(frag);
}

export function renderClusterAuditTable() {
  const tbody = document.getElementById('audit-clusters-body');
  const ledger = document.getElementById('audit-cluster-ledger');
  const clusters = [...(KING_COUNTY_DATA.clusters || [])].sort((a, b) => a.id - b.id);
  const cm = KING_COUNTY_DATA.clusteringMetrics;

  const silBadge = document.getElementById('audit-silhouette-badge');
  if (silBadge && cm) silBadge.textContent = `Silhouette: ${cm.silhouette.toFixed(4)}`;

  if (tbody && clusters.length) {
    const frag = document.createDocumentFragment();
    clusters.forEach(cl => {
      const tr = document.createElement('tr');
      tr.append(
        makeAuditCell(`Klaster ${cl.id}`, 'mono'),
        makeAuditCell(cl.name),
        makeAuditCell(`${cl.lat.toFixed(3)}° N, ${cl.lon.toFixed(3)}°`, 'mono text-secondary'),
        makeAuditCell(formatCurrency(cl.medianPrice), 'col-num'),
        makeAuditCell(formatInteger(cl.units), 'col-num'),
        makeAuditCell(`${(cl.sharePct ?? 0).toFixed(2)}%`, 'col-num')
      );
      frag.appendChild(tr);
    });
    tbody.replaceChildren(frag);
  }

  if (ledger && cm) {
    const items = [
      ['Inertia / WCSS', cm.inertia.toLocaleString('en-US', { maximumFractionDigits: 2 }), 'Total jarak kuadrat dalam klaster'],
      ['Silhouette Score', cm.silhouette.toFixed(4), 'Kohesi vs separasi klaster'],
      ['Calinski-Harabasz', cm.calinski_harabasz.toLocaleString('en-US', { maximumFractionDigits: 2 }), 'Rasio dispersi antar-klaster'],
      ['Davies-Bouldin', cm.davies_bouldin.toFixed(4), 'Ambang pemisahan baik < 1.20'],
    ];
    const lFrag = document.createDocumentFragment();
    items.forEach(([label, val, desc]) => {
      const tile = document.createElement('div');
      tile.className = 'ledger-tile';
      const lEl = document.createElement('span');
      lEl.className = 'text-caption';
      lEl.textContent = label;
      const vEl = document.createElement('strong');
      vEl.className = 'mono';
      vEl.textContent = val;
      const dEl = document.createElement('span');
      dEl.className = 'text-caption';
      dEl.textContent = desc;
      tile.append(lEl, vEl, dEl);
      lFrag.appendChild(tile);
    });
    ledger.replaceChildren(lFrag);
  }
}
