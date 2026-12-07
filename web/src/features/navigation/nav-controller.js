/**
 * Accessible Navigation & Collapsible Sidebar Controller (<= 150 LOC)
 * Mengikuti pola ARIA APG Tabs (roving tabindex + arrow keys) dan SPA Vercel routing.
 */

import { store } from '../../core/state.js';

const TAB_ALIASES = Object.freeze({
  valuator: 'tab-valuator',
  kalkulator: 'tab-valuator',
  market: 'tab-market',
  pasar: 'tab-market',
  'jelajah-pasar': 'tab-market',
  renovation: 'tab-renovation',
  renovasi: 'tab-renovation',
  audit: 'tab-audit',
  kualitas: 'tab-audit',
  'audit-model': 'tab-audit',
});

const TAB_TITLES = Object.freeze({
  'tab-valuator': 'Kalkulator Nilai — KingCounty-AVM',
  'tab-market': 'Jelajah Pasar — KingCounty-AVM',
  'tab-renovation': 'Simulasi Renovasi — KingCounty-AVM',
  'tab-audit': 'Kualitas & Audit Model — KingCounty-AVM',
});

function resolveInitialTab() {
  let hash = window.location.hash.replace('#', '').toLowerCase();
  if (TAB_ALIASES[hash]) hash = TAB_ALIASES[hash];
  if (hash && document.getElementById(hash)) return hash;

  const seg = window.location.pathname.replace(/^\/+|\/+$/g, '').replace(/\.html$/, '').toLowerCase();
  if (TAB_ALIASES[seg] && document.getElementById(TAB_ALIASES[seg])) {
    return TAB_ALIASES[seg];
  }
  return document.body.getAttribute('data-default-tab') || 'tab-valuator';
}

export function activateTabById(targetId, updateUrl = true) {
  const navLinks = Array.from(document.querySelectorAll('#main-sidebar [data-tab-target]'));
  const panels = document.querySelectorAll('.tab-panel');

  panels.forEach(panel => {
    const isTarget = panel.id === targetId;
    panel.classList.toggle('active', isTarget);
    panel.hidden = !isTarget;
  });

  navLinks.forEach(link => {
    const isActive = link.getAttribute('data-tab-target') === targetId;
    link.classList.toggle('active', isActive);
    link.setAttribute('aria-selected', String(isActive));
    link.setAttribute('tabindex', isActive ? '0' : '-1');
  });

  if (TAB_TITLES[targetId]) document.title = TAB_TITLES[targetId];

  const mainWorkspace = document.getElementById('main-content');
  if (mainWorkspace) mainWorkspace.scrollTop = 0;
  window.scrollTo(0, 0);

  if (updateUrl && window.location.protocol !== 'file:') {
    try {
      window.history?.replaceState?.(null, '', `#${targetId}`);
    } catch (_err) {}
  }
  store.set('activeTab', targetId);
}

export function initNavigation() {
  const navLinks = Array.from(document.querySelectorAll('#main-sidebar [data-tab-target]'));

  navLinks.forEach((link, idx) => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      activateTabById(link.getAttribute('data-tab-target'), true);
    });

    link.addEventListener('keydown', (e) => {
      let nextIdx = null;
      if (e.key === 'ArrowRight' || e.key === 'ArrowDown') nextIdx = (idx + 1) % navLinks.length;
      if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') nextIdx = (idx - 1 + navLinks.length) % navLinks.length;
      if (e.key === 'Home') nextIdx = 0;
      if (e.key === 'End') nextIdx = navLinks.length - 1;
      if (nextIdx !== null) {
        e.preventDefault();
        const nextLink = navLinks[nextIdx];
        activateTabById(nextLink.getAttribute('data-tab-target'), true);
        nextLink.focus();
      }
    });
  });

  window.addEventListener('hashchange', () => {
    activateTabById(resolveInitialTab(), false);
  });

  activateTabById(resolveInitialTab(), false);
}

export function initSidebarToggle() {
  const body = document.body;
  const toggleBtn = document.getElementById('sidebar-toggle-btn');
  const toggleText = document.getElementById('sidebar-toggle-text');

  function setSidebarState(collapsed) {
    body.classList.toggle('sidebar-collapsed', collapsed);
    if (toggleText) toggleText.textContent = collapsed ? 'Buka Menu' : 'Tutup Menu';
    if (toggleBtn) {
      const label = collapsed ? 'Buka menu navigasi' : 'Tutup menu navigasi';
      toggleBtn.setAttribute('aria-expanded', String(!collapsed));
      toggleBtn.setAttribute('aria-label', label);
      toggleBtn.setAttribute('title', label);
    }
    try { localStorage.setItem('kingcounty_sidebar_collapsed', String(collapsed)); } catch (_e) {}
    store.set('isSidebarCollapsed', collapsed);
  }

  toggleBtn?.addEventListener('click', (e) => {
    e.preventDefault();
    setSidebarState(!body.classList.contains('sidebar-collapsed'));
  });

  try {
    const saved = localStorage.getItem('kingcounty_sidebar_collapsed') === 'true';
    setSidebarState(saved && window.innerWidth >= 900);
  } catch (_e) {
    setSidebarState(false);
  }
}
