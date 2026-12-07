/**
 * KingCounty-AVM Application Bootstrap Entry Point (< 45 LOC)
 * Memuat payload JSON terverifikasi sebelum menginisialisasi seluruh controller.
 */

import { loadDashboardPayload } from './services/data-service.js';
import { initNavigation, initSidebarToggle } from './features/navigation/nav-controller.js';
import { initValuator } from './features/estimator/valuator-controller.js';
import { initRenovationSimulator } from './features/simulator/renovation-controller.js';
import { initSpatialMapInteractions } from './features/map/spatial-controller.js';
import { initMarketAnalytics } from './features/analytics/market-controller.js';
import { initAuditReport } from './features/audit/audit-controller.js';

let isBootstrapped = false;

export async function bootstrap() {
  if (isBootstrapped) return;
  isBootstrapped = true;

  await loadDashboardPayload();
  initSidebarToggle();
  initNavigation();
  initValuator();
  initRenovationSimulator();
  initSpatialMapInteractions();
  initMarketAnalytics();
  initAuditReport();
}

if (typeof window !== 'undefined' && typeof document !== 'undefined') {
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => { bootstrap(); });
  } else {
    bootstrap();
  }
}
