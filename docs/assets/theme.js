/* SPDX-License-Identifier: GPL-3.0-only; Copyright (C) 2026 Manuel Rosa. */
/* Run before first paint. Storage may be unavailable for local files. */
(() => {
  let theme;
  try { theme = localStorage.getItem('aurora-docs-theme'); } catch (_) {}
  if (theme !== 'light' && theme !== 'dark') {
    theme = window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  }
  document.documentElement.dataset.theme = theme;
})();
