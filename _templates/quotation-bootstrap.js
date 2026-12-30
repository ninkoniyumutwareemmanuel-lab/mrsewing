/* Essential quotation entry points only. Full interface, styling, catalogue and
 * calculation code are never fetched until deliberate customer interaction. */
const scope = document.querySelector('body[data-universal-quotation], main[data-universal-quotation]');
if (scope) startQuotationShell(scope);

function startQuotationShell(scope) {
  'use strict';
  if(scope.dataset.quotationShellMounted==='true')return;scope.dataset.quotationShellMounted='true';
  const storageKey = 'mrsewing.quotation.v1';
  const restoreCount = () => {
    try {
      const raw = JSON.parse(localStorage.getItem(storageKey) || 'null');
      return raw?.version === 1 && Array.isArray(raw.items) && raw.items.length <= 50 ? raw.items.length : 0;
    } catch { return 0; }
  };
  const badge = document.createElement('button');
  // Saved choices belong to the catalogue/design context, never the contact
  // rail. A detached badge still supplies the existing shared UI/state contract
  // on informational pages. Resizing never reparents it into fixed controls.
  const context = document.querySelector('[data-quotation-context]');
  const showLauncher = context && scope.dataset.quotationLauncher !== 'hidden';
  badge.type = 'button'; badge.className = 'mr-quotation-launcher';
  badge.textContent = 'Quotation (' + restoreCount() + ')';
  badge.setAttribute('aria-haspopup', 'dialog');
  badge.setAttribute('aria-label', 'Quotation: ' + restoreCount() + ' saved configuration' + (restoreCount() === 1 ? '' : 's'));
  // V20: saved recovery is reached through Request a Quote, never a standalone counter.
  badge.hidden = true;
  const announcement = document.createElement('div'); announcement.className = 'mr-q-announcement';
  announcement.setAttribute('role', 'status'); announcement.setAttribute('aria-live', 'polite');
  document.body.append(announcement);
  let application, loading, stylesheet, intent = 0;

  function loadStyles() {
    if (stylesheet) return stylesheet;
    stylesheet = new Promise((resolve, reject) => {
      const link = document.createElement('link'); link.rel = 'stylesheet';
      link.href = '/assets/universal-quotation.css';
      link.setAttribute('data-universal-quotation-modal-style', '');
      link.onload = () => resolve();
      link.onerror = () => { link.remove(); stylesheet = null; reject(Error('Quotation presentation could not be loaded. Please try again.')); };
      document.head.append(link);
    });
    return stylesheet;
  }
  async function loadApplication() {
    if (application) return application;
    if (!loading) loading = Promise.all([
      import('/assets/universal-quotation.js?v=terms-binding1'), loadStyles()
    ]).then(([module]) => {
      application = module.startQuotation({ badge, announcement });
      if (!application) throw Error('Quotation options are unavailable on this page.');
      return application;
    }).catch(error => { loading = null; throw error; });
    return loading;
  }
  async function request(kind, id, trigger, category) {
    const current = ++intent;
    trigger?.setAttribute('aria-busy', 'true');
    announcement.textContent = 'Loading quotation options…';
    try {
      const client = await loadApplication();
      if (current !== intent || !trigger?.isConnected) return;
      announcement.textContent = '';
      await client.open(kind, id, trigger, category);
    } catch (error) {
      if (current !== intent) return;
      announcement.textContent = error.message || 'Quotation options could not be loaded. Please try again, or use the contact actions.';
      trigger?.focus({ preventScroll: true });
    } finally { trigger?.removeAttribute('aria-busy'); }
  }
  badge.addEventListener('click', () => request('basket', null, badge));
  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const quote = event.target.closest?.('[data-service-contact="quote"]');
    const selected = window.MrSelectedPhotoContext;
    if (quote && selected?.origin === location.pathname && /^MS-\d+$/.test(selected.id||'') && !selected.privateReviewOnly && !/^\/services\/(curtains|event-textiles)\//.test(location.pathname)) { event.preventDefault(); event.stopImmediatePropagation(); request('design',selected.id,quote,selected.categoryId); return; }

    if (quote && restoreCount() > 0 && scope.dataset.quotationLauncher !== 'hidden' && !/^\/services\/(curtains|event-textiles)\//.test(location.pathname)) { event.preventDefault(); event.stopImmediatePropagation(); request('basket', null, quote); return; }
    const target = event.target.closest?.('[data-quotation-view], [data-quotation-design], [data-quotation-open], [data-quotation-filter], [data-quotation-style-prev], [data-quotation-style-next]');
    if (!target || !scope.contains(target) && !target.closest('[data-universal-quotation]')) return;
    event.preventDefault(); event.stopImmediatePropagation();
    if (target.hasAttribute('data-quotation-style-prev') || target.hasAttribute('data-quotation-style-next')) {
      const filters = target.parentElement.querySelector('.p2-style-filters');
      filters?.scrollBy({ left: filters.clientWidth * .8 * (target.hasAttribute('data-quotation-style-prev') ? -1 : 1), behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
      return;
    }
    if (target.hasAttribute('data-quotation-filter')) {
      const area = target.closest('[data-quotation-category]') || scope, value = target.dataset.quotationFilter;
      area.querySelectorAll('[data-styles]').forEach(card => { card.hidden = value !== 'all' && !card.dataset.styles.split(/\s+/).includes(value); });
      area.querySelectorAll('[data-quotation-filter]').forEach(tab => tab.setAttribute('aria-pressed', String(tab === target)));
      return;
    }
    const category = target.closest('[data-quotation-category]')?.dataset.quotationCategory || scope.dataset.quotationCategory;
    if (target.hasAttribute('data-quotation-view')) request('view', target.dataset.quotationView, target, category);
    else if (target.hasAttribute('data-quotation-design')) request('design', target.dataset.quotationDesign, target, category);
    else request(target.dataset.quotationOpen, null, target, category);
  }, true);
  document.addEventListener('keydown', event => {
    const current = event.target.closest?.('[data-quotation-filter]');
    if (!current || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    const tabs = [...current.parentElement.querySelectorAll('[data-quotation-filter]')];
    if (!tabs.length) return;
    event.preventDefault();
    const index = tabs.indexOf(current), next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
    tabs[next].focus(); tabs[next].scrollIntoView({ block: 'nearest', inline: 'nearest' }); tabs[next].click();
  });
  window.addEventListener('storage', event => {
    if (event.key === storageKey && !application) { const count = restoreCount(); badge.textContent = 'Quotation (' + count + ')'; badge.setAttribute('aria-label', 'Quotation: ' + count + ' saved configuration' + (count === 1 ? '' : 's')); }
  });
}
