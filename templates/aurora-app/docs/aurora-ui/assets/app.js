/* SPDX-License-Identifier: GPL-3.0-only; Copyright (C) 2026 Manuel Rosa. */
/* Progressive enhancements: no network access or third-party dependencies. */
(() => {
  'use strict';
  const script = document.currentScript || document.querySelector('script[data-root]');
  const root = new URL((script && script.dataset.root) || '.', location.href);
  const button = document.querySelector('.theme-toggle');
  button.addEventListener('click', () => {
    const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('aurora-docs-theme', theme); } catch (_) {}
    button.setAttribute('aria-label', `Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`);
  });
  const sidebar = document.querySelector('#sidebar');
  const menu = document.querySelector('.menu-toggle');
  const closeNav = () => {
    sidebar.classList.remove('open');
    menu.setAttribute('aria-expanded', 'false');
  };
  menu.addEventListener('click', () => {
    const expanded = sidebar.classList.toggle('open');
    menu.setAttribute('aria-expanded', String(expanded));
  });
  document.addEventListener('click', event => {
    if (!sidebar.contains(event.target) && !menu.contains(event.target)) closeNav();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && sidebar.classList.contains('open')) {
      closeNav(); menu.focus();
    }
  });
  document.querySelectorAll('.codehilite').forEach(block => {
    const pre = block.querySelector('pre');
    if (!pre) return;
    const bar = document.createElement('div');
    bar.className = 'code-toolbar';
    const label = document.createElement('span');
    label.textContent = /(^|\n)(import |from |def |class |with )/.test(pre.textContent) ? 'PYTHON' : 'CODE';
    const copy = document.createElement('button');
    copy.className = 'copy-button'; copy.textContent = 'Copy';
    copy.setAttribute('aria-label', 'Copy code to clipboard');
    copy.addEventListener('click', async () => {
      const text = pre.textContent;
      let copied = false;
      try {
        if (!navigator.clipboard) throw new Error('Clipboard unavailable');
        await navigator.clipboard.writeText(text); copied = true;
      } catch (_) {
        const textarea = document.createElement('textarea');
        textarea.value = text; textarea.style.position = 'fixed'; textarea.style.opacity = '0';
        document.body.append(textarea); textarea.select();
        try { copied = document.execCommand('copy'); } catch (_) {}
        textarea.remove(); copy.focus();
      }
      copy.textContent = copied ? 'Copied!' : 'Select code to copy';
      setTimeout(() => { copy.textContent = 'Copy'; }, 2200);
    });
    bar.append(label, copy); block.prepend(bar);
  });
  const dialog = document.querySelector('#search-dialog');
  const input = document.querySelector('#search-input');
  const results = document.querySelector('#search-results');
  const status = document.querySelector('#search-status');
  const documents = (window.AURORA_SEARCH || []).map(page => ({...page, haystack: `${page.title} ${page.section} ${page.text}`.toLowerCase()}));
  let selected = -1;
  let opener;
  const select = index => {
    const links = [...results.querySelectorAll('a')];
    if (!links.length) return;
    selected = (index + links.length) % links.length;
    links.forEach((link, i) => link.classList.toggle('selected', i === selected));
    links[selected].scrollIntoView({block: 'nearest'});
    links[selected].focus();
  };
  const render = () => {
    selected = -1; results.replaceChildren();
    const query = input.value.toLowerCase().trim();
    const terms = query.split(/\s+/).filter(Boolean);
    if (!terms.length) { status.textContent = 'Type to search guides, components and examples.'; return; }
    const matches = documents.filter(page => terms.every(term => page.haystack.includes(term)))
      .map(page => ({page, score: terms.reduce((score, term) => score + (page.title.toLowerCase() === term ? 40 : 0) +
        (page.title.toLowerCase().includes(term) ? 15 : 0) + (page.section.toLowerCase().includes(term) ? 5 : 0), 0)}))
      .sort((a, b) => b.score - a.score || a.page.title.localeCompare(b.page.title));
    status.textContent = matches.length ? `${matches.length} results. Showing the first ${Math.min(12, matches.length)}.` : 'No results. Try a component name or a shorter phrase.';
    matches.slice(0, 12).forEach(({page}, index) => {
      const link = document.createElement('a'); link.className = 'search-result';
      link.href = new URL(page.url, root).href;
      const category = document.createElement('small'); category.textContent = page.section;
      const title = document.createElement('strong'); title.textContent = page.title;
      const excerpt = document.createElement('p');
      const position = page.text.toLowerCase().indexOf(terms[0]);
      const start = Math.max(0, position - 45);
      excerpt.textContent = (start ? '…' : '') + page.text.slice(start, start + 170) + '…';
      link.append(category, title, excerpt);
      link.addEventListener('pointermove', () => { selected = index; results.querySelectorAll('a').forEach(item => item.classList.toggle('selected', item === link)); });
      results.append(link);
    });
  };
  const openSearch = () => {
    if (dialog.open) return;
    opener = document.activeElement;
    dialog.showModal(); render(); input.focus();
  };
  const closeSearch = () => dialog.close();
  dialog.addEventListener('close', () => { if (opener && opener.focus) opener.focus(); });
  document.querySelector('.search-trigger').addEventListener('click', openSearch);
  document.querySelector('.close-search').addEventListener('click', closeSearch);
  dialog.addEventListener('click', event => { if (event.target === dialog) {
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) closeSearch();
  }});
  input.addEventListener('input', render);
  dialog.addEventListener('keydown', event => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault(); select(selected < 0 ? (event.key === 'ArrowDown' ? 0 : results.querySelectorAll('a').length - 1) : selected + (event.key === 'ArrowDown' ? 1 : -1));
    } else if (event.key === 'Enter' && event.target === input) {
      const links = results.querySelectorAll('a');
      if (links.length) { event.preventDefault(); links[Math.max(0, selected)].click(); }
    }
  });
  document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); openSearch(); }
  });
  const tocLinks = [...document.querySelectorAll('.page-toc .toc a')];
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => {
      const first = entries.find(entry => entry.isIntersecting);
      if (first) tocLinks.forEach(link => link.classList.toggle('current', decodeURIComponent(link.hash).slice(1) === first.target.id));
    }, {rootMargin: '-90px 0px -65% 0px'});
    document.querySelectorAll('article h2[id], article h3[id]').forEach(heading => observer.observe(heading));
  }
})();
