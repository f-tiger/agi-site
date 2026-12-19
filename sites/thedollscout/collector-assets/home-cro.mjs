// Progressive enhancement for homepage 2-Click Quick-Finder & 16-item verified shelf tabs.
// Local UI state only: never sends selections, writes storage, or injects HTML.
const initQuickFinder = () => {
  const root = document.querySelector('[data-hero-finder]');
  if (!root || root.dataset.finderReady === '1') return;
  root.dataset.finderReady = '1';
  const buttons = [...root.querySelectorAll('[data-finder-step]')];
  const panels = [...root.querySelectorAll('[data-finder-panel]')];
  const select = id => {
    for (const btn of buttons) {
      const active = btn.dataset.finderStep === id;
      btn.setAttribute('aria-pressed', String(active));
    }
    for (const panel of panels) {
      panel.hidden = panel.dataset.finderPanel !== id;
    }
  };
  root.addEventListener('click', event => {
    const btn = event.target.closest('[data-finder-step]');
    if (!btn || !root.contains(btn)) return;
    select(btn.dataset.finderStep);
  });
};

const initShelfTabs = () => {
  for (const section of document.querySelectorAll('[data-shelf-filterable]')) {
    if (section.dataset.shelfReady === '1') continue;
    section.dataset.shelfReady = '1';
    const tabs = [...section.querySelectorAll('[data-shelf-tab]')];
    const cards = [...section.querySelectorAll('.us-asin-card[data-shelf-cats]')];
    const status = section.querySelector('[data-shelf-status]');
    const showAllBtn = section.querySelector('[data-shelf-show-all]');
    const total = cards.length;
    const apply = cat => {
      section.dataset.shelfActive = cat;
      let visible = 0;
      for (const card of cards) {
        const cats = (card.dataset.shelfCats || '').split(/\s+/).filter(Boolean);
        const match = cat === 'all' || cats.includes(cat);
        card.hidden = !match;
        if (match) visible++;
      }
      for (const tab of tabs) {
        tab.setAttribute('aria-pressed', String(tab.dataset.shelfTab === cat));
      }
      if (status) {
        const tpl = status.dataset.template || 'Showing {visible} of {total} verified picks';
        status.textContent = tpl.replace('{visible}', String(visible)).replace('{total}', String(total));
      }
      if (showAllBtn) {
        showAllBtn.hidden = cat === 'all';
      }
    };
    section.addEventListener('click', event => {
      const tab = event.target.closest('[data-shelf-tab]');
      if (tab && section.contains(tab)) {
        apply(tab.dataset.shelfTab);
        return;
      }
      const allBtn = event.target.closest('[data-shelf-show-all]');
      if (allBtn && section.contains(allBtn)) {
        apply('all');
      }
    });
    apply(section.dataset.shelfActive || 'top6');
  }
};

initQuickFinder();
initShelfTabs();
