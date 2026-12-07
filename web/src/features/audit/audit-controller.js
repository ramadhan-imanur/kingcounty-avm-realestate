/**
 * Institutional Model Audit & Diagnostics Controller (<= 150 LOC)
 * Koordinasi hidrasi metrik IAAO, diagnostik residual, tabel, dan permutation importance.
 */

import { formatCurrency } from '../../core/config.js';
import { KING_COUNTY_DATA } from '../../services/data-service.js';
import { renderBenchmarkTable, renderStrataTable, renderClusterAuditTable } from './audit-tables.js';

export function initAuditReport() {
  if (!document.getElementById('tab-audit')) return;
  renderAuditSummaryAndDiagnostics();
  renderBenchmarkTable();
  renderStrataTable();
  renderClusterAuditTable();
  renderFeatureImportance();
}

function renderAuditSummaryAndDiagnostics() {
  const s = KING_COUNTY_DATA.summary;
  const rd = KING_COUNTY_DATA.residualDiagnostics;
  const setTxt = (id, txt) => {
    const el = document.getElementById(id);
    if (el) el.textContent = txt;
  };

  setTxt('audit-cod-val', `${s.cod.toFixed(2)}%`);
  setTxt('audit-prd-val', s.prd.toFixed(4));
  setTxt('audit-prb-val', s.prb.toFixed(4));
  setTxt('audit-r2-val', `R² ${s.rSquared.toFixed(4)}`);
  setTxt('audit-mape-mae', `${s.testMAPE.toFixed(2)}% (${formatCurrency(s.maeDollars)})`);
  setTxt('audit-cv-std', `Std R² = ${s.cv5R2Std.toFixed(4)}`);

  if (rd) {
    setTxt('audit-bp-badge', `Breusch-Pagan p = ${rd.bp_p_value.toFixed(4)}`);
    setTxt('diag-bp-tag', `p = ${rd.bp_p_value.toFixed(4)}`);
    setTxt('diag-cdf-tag', `${s.within10Pct.toFixed(2)}% <= 10%`);
    setTxt('diag-cdf-text', `Pada test set, ${s.within10Pct.toFixed(2)}% prediksi berada dalam galat <= 10% dan ${s.within15Pct.toFixed(2)}% dalam galat <= 15%.`);
    setTxt('diag-qq-tag', `Skew ${rd.skewness.toFixed(2)}`);
    setTxt('diag-qq-text', `Residual memiliki skewness ${rd.skewness.toFixed(4)} dan kurtosis berlebih ${rd.kurtosis_excess.toFixed(4)} (Jarque-Bera p = ${rd.jarque_bera_p}), sehingga selang P10–P90 memakai kuantil konformal empiris.`);
    setTxt('audit-duan-val', rd.duan_smearing_factor.toFixed(5));
  }
}

function renderFeatureImportance() {
  const container = document.getElementById('audit-importance-list');
  const ranked = (KING_COUNTY_DATA.featureImportance || []).slice(0, 8);
  if (!container || !ranked.length) return;

  const maxScore = ranked[0][1] || 1;
  const frag = document.createDocumentFragment();
  ranked.forEach(([feat, score], idx) => {
    const row = document.createElement('div');
    row.className = 'stack-sm';
    const top = document.createElement('div');
    top.className = 'meta-row';
    const name = document.createElement('span');
    name.textContent = `${idx + 1}. ${feat}`;
    const val = document.createElement('strong');
    val.className = 'mono text-accent';
    val.textContent = `${score.toFixed(4)} (ΔR²)`;
    top.append(name, val);

    const track = document.createElement('div');
    track.className = 'driver-track';
    const fill = document.createElement('div');
    fill.className = idx < 2 ? 'driver-fill driver-fill-pos' : (idx < 4 ? 'driver-fill driver-fill-info' : 'driver-fill driver-fill-neutral');
    fill.style.transform = `scaleX(${Math.max(0.04, score / maxScore).toFixed(3)})`;
    track.appendChild(fill);

    row.append(top, track);
    frag.appendChild(row);
  });
  container.replaceChildren(frag);
}
