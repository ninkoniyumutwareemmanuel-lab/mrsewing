/* Generated from _templates/shared/navigation.js. */
/* Shared navigation: native links/disclosures plus a focus-safe mobile menu. */
(function setupHomepageMenu() {
  window.MrInitNavigation = setupHomepageMenu;
  const button = document.querySelector('.home-menu-toggle');
  const menu = document.getElementById('home-navigation');
  if (!button || !menu || button.dataset.mrNavigationBound === "true") return;
  button.dataset.mrNavigationBound = "true";
  const mobile = matchMedia('(max-width: 1099px)');
  const disclosures = [...menu.querySelectorAll('details')];
  const background = new Map();
  const backdrop = document.createElement('div');
  backdrop.className = 'home-nav-backdrop';
  backdrop.hidden = true;
  backdrop.setAttribute('aria-hidden', 'true');
  document.body.append(backdrop);
  function open() { return mobile.matches && button.getAttribute('aria-expanded') === 'true'; }
  function visibleTargets(disclosure) {
    return [...disclosure.querySelectorAll('a[href],summary,button:not([disabled])')]
      .filter(node => node !== disclosure.querySelector(':scope>summary') && node.getClientRects().length && !node.closest('[inert]'));
  }
  function setBackground(blocked) {
    if (blocked) {
      for (const node of document.querySelectorAll('main,body>footer,#site-footer,.selected-design-bar,.mr-service-tools[data-service-experience],.mr-service-contact-bar[data-service-contact-bar]')) {
        if (background.has(node)) continue;
        background.set(node, node.inert);
        node.inert = true;
      }
    } else {
      for (const [node, inert] of background) node.inert = inert;
      background.clear();
    }
  }
  function setOpen(value, restoreFocus = false) {
    const show = value && mobile.matches;
    button.setAttribute('aria-expanded', String(show));
    button.setAttribute('aria-label', show ? 'Close navigation' : 'Open navigation');
    menu.dataset.open = String(show);
    backdrop.hidden = !show;
    document.documentElement.classList.toggle('home-navigation-open', show);
    if (show) {
      const bottom = menu.closest('.homepage-header')?.getBoundingClientRect().bottom || 110;
      menu.style.setProperty('--home-nav-top', Math.max(0, bottom) + 'px');
    } else {
      for (const disclosure of disclosures) disclosure.open = false;
    }
    setBackground(show);
    if (restoreFocus) button.focus({ preventScroll: true });
  }
  for (const disclosure of disclosures) {
    const summary = disclosure.querySelector(':scope>summary');
    if (!summary) continue;
    summary.setAttribute('aria-expanded', String(disclosure.open));
    disclosure.addEventListener('toggle', () => {
      summary.setAttribute('aria-expanded', String(disclosure.open));
      // A nested garment group closes its siblings, never its open ancestor.
      // Native details[name] supplies the same grouping without JavaScript.
      if (disclosure.open) for (const other of disclosures) {
        if (other !== disclosure && other.parentElement?.parentElement === disclosure.parentElement?.parentElement) other.open = false;
      }
    });
    disclosure.addEventListener('keydown', event => {
      if (event.key === 'Escape' && disclosure.open) {
        event.preventDefault(); event.stopPropagation();
        disclosure.open = false; summary.focus();
      } else if (event.target === summary && ['ArrowDown', 'ArrowUp'].includes(event.key)) {
        event.preventDefault(); disclosure.open = true;
        const links = visibleTargets(disclosure);
        (event.key === 'ArrowDown' ? links[0] : links.at(-1))?.focus();
      }
    });
  }
  button.addEventListener('click', () => setOpen(!open()));
  backdrop.addEventListener('click', () => setOpen(false, true));
  menu.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link) return;
    setOpen(false);
    const url = new URL(link.href, location.href);
    if (url.pathname === location.pathname && url.hash) {
      const section = document.getElementById(decodeURIComponent(url.hash.slice(1)));
      const target = section && (section.querySelector('h1,h2') || section);
      if (target) {
        target.tabIndex = -1;
        requestAnimationFrame(() => target.focus({ preventScroll: true }));
      }
    }
  });
  document.addEventListener('click', event => {
    const trigger = !event.defaultPrevented && event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey
      ? event.target.closest?.('[data-nav-open="what-we-make"]') : null;
    if (trigger) {
      event.preventDefault();
      const choices = document.getElementById('what-we-make');
      if (!choices) return;
      if (mobile.matches) setOpen(true);
      choices.open = true;
      requestAnimationFrame(() => {
        const target = visibleTargets(choices)[0] || choices.querySelector(':scope>summary');
        target?.focus({preventScroll:true});
        target?.scrollIntoView({block:'nearest',inline:'nearest'});
      });
      return;
    }
    if (!menu.contains(event.target) && !button.contains(event.target)) setOpen(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && open()) { event.preventDefault(); setOpen(false, true); return; }
    if (event.key !== 'Tab' || !open()) return;
    const targets = [button, ...menu.querySelectorAll('a[href],summary,button:not([disabled])')]
      .filter(node => node.getClientRects().length && !node.closest('[inert]'));
    const current = targets.indexOf(document.activeElement);
    // The toggle follows the nav in DOM order; explicitly keep a logical loop
    // rather than allowing Tab to leave the menu or skip its first link.
    event.preventDefault();
    const next = current < 0 ? (event.shiftKey ? targets.length - 1 : 0)
      : (current + (event.shiftKey ? -1 : 1) + targets.length) % targets.length;
    targets[next]?.focus();
  });
  mobile.addEventListener('change', () => setOpen(false));
  addEventListener('pageshow', () => setOpen(false));
})();

/* Preserve legacy order bookmarks using the existing homepage flow. */
if (location.hash === "#orderModal") location.replace("/#orderModal");
/* Native service disclosure, populated from the header component at build time. */
(()=>{'use strict';for(const menu of document.querySelectorAll('[data-service-picker]')){const summary=menu.querySelector('summary'),links=[...menu.querySelectorAll('a')];summary.setAttribute('aria-expanded',String(menu.open));menu.addEventListener('toggle',()=>summary.setAttribute('aria-expanded',String(menu.open)));menu.addEventListener('keydown',e=>{if(e.key==='Escape'&&menu.open){e.preventDefault();menu.open=false;summary.focus();return;}if(e.target===summary&&['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();menu.open=true;(e.key==='ArrowDown'?links[0]:links.at(-1)).focus();return;}const current=links.indexOf(document.activeElement);if(current<0)return;const target=e.key==='Home'?0:e.key==='End'?links.length-1:e.key==='ArrowDown'?(current+1)%links.length:e.key==='ArrowUp'?(current+links.length-1)%links.length:-1;if(target>=0){e.preventDefault();links[target].focus();}});document.addEventListener('click',e=>{if(!menu.contains(e.target))menu.open=false;});menu.addEventListener('click',e=>{if(e.target.closest('a'))menu.open=false;});}})();
