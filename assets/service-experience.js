/* Public information in one accessible, on-demand panel. No customer state is
 * serialized or stored; existing form/Terms/consent controllers remain owners. */
(() => {
  'use strict';
  const configNode = document.querySelector('[data-service-experience-config]');
  const dialog = document.getElementById('mrServiceInformation');
  if (!configNode || !dialog || !window.HTMLDialogElement || window.MrServiceInformation) return;
  let config;
  try { config = JSON.parse(configNode.textContent); } catch { return; }
  if (!Array.isArray(config.topics) || !config.topics.length) return;
  const topics = new Map();
  for (const row of config.topics) {
    if (!row || !/^[a-z]+$/.test(row.id) || typeof row.label !== 'string' ||
        row.asset !== '/assets/service-information/' + row.id + '.json' ||
        typeof row.route !== 'string' || !row.route.startsWith('/') || row.route.startsWith('//')) return;
    topics.set(row.id, row);
  }
  const body = dialog.querySelector('[data-service-info-content]');
  const home = dialog.querySelector('[data-service-info-home]');
  const view = dialog.querySelector('[data-service-info-view]');
  const article = dialog.querySelector('[data-service-info-article]');
  const status = dialog.querySelector('[data-service-info-status]');
  const back = dialog.querySelector('[data-service-info-back]');
  const closeButton = dialog.querySelector('[data-service-info-close]');
  const title = document.getElementById('mrServiceInfoTitle');
  const cache = new Map(), stack = [];
  let opener, position, token = null, waitingHistory = false, request = null, current = null, sequence = 0;
  let consentParent = null, consentNext = null, movedConsent = null;
  let scheduled = false;
  let afterHistoryClose = null;
  let full = false, restoringSize = false, halfReading = 0;
  const sizeButton = dialog.querySelector('[data-service-info-size]');
  function size(expanded) {
    // A desktop full sheet can fit the whole guide and clamp scrollTop to zero.
    // Preserve the compact reading position when that full sheet cannot scroll.
    const reading = !expanded && full && body.scrollHeight <= body.clientHeight + 1 ? halfReading : body.scrollTop, focused = document.activeElement;
    if (expanded && !full) halfReading = body.scrollTop;
    full = expanded;
    dialog.classList.toggle('mr-service-info-full', full);
    if (sizeButton) {
      sizeButton.textContent = full ? 'Restore half' : 'Expand';
      sizeButton.setAttribute('aria-label', full ? 'Restore half-screen information panel' : 'Expand information panel to full screen');
      sizeButton.setAttribute('aria-expanded', String(full));
    }
    sheetHandle?.setAttribute('aria-expanded',String(full));
    const resizeOption=dialog.querySelector('[data-sheet-resize]');if(resizeOption)resizeOption.textContent=full?'Restore compact view':'Full screen';
    back.hidden = !full && !current;
    back.setAttribute('aria-label', full ? 'Restore half-screen information panel' : config.directTopic ? 'Back to the service page' : 'Back to information topics');
    requestAnimationFrame(() => {
      body.scrollTop = reading;
      if (focused?.isConnected && dialog.contains(focused)) focused.focus({preventScroll: true});
    });
  }
  function resizePanel() {
    if (waitingHistory || restoringSize) return;
    if (full) {
      if (token && history.state?.mrServiceInformationFull === token) { restoringSize = true; history.back(); }
      else size(false);
    } else {
      try { history.pushState({...history.state, mrServiceInformationFull: token}, '', location.href); }
      catch { return; }
      size(true);
    }
  }
  sizeButton?.addEventListener('click', resizePanel);
  // A mobile sheet handle changes only presentation; the existing history/topic controller stays authoritative.
  const sheetHandle=document.createElement('button');sheetHandle.type='button';sheetHandle.className='mr-sheet-handle';sheetHandle.setAttribute('aria-label','Resize ordering guide. Drag up for full screen, down to compact or close.');sheetHandle.setAttribute('aria-expanded','false');sheetHandle.innerHTML='<span aria-hidden="true"></span>';dialog.prepend(sheetHandle);
  back.innerHTML='<span aria-hidden="true">←</span>';
  let sheetDrag=null,suppressHandleClick=false;
  sheetHandle.addEventListener('pointerdown',event=>{sheetDrag={id:event.pointerId,x:event.clientX,y:event.clientY};suppressHandleClick=false;sheetHandle.setPointerCapture(event.pointerId);dialog.classList.add('mr-sheet-dragging');});
  sheetHandle.addEventListener('pointermove',event=>{if(!sheetDrag||sheetDrag.id!==event.pointerId)return;const dy=event.clientY-sheetDrag.y;if(Math.abs(dy)>8)suppressHandleClick=true;dialog.style.setProperty('--sheet-offset',Math.max(0,dy)+'px');event.preventDefault();},{passive:false});
  const resetSheetDrag=()=>{sheetDrag=null;dialog.classList.remove('mr-sheet-dragging');dialog.style.removeProperty('--sheet-offset');};
  sheetHandle.addEventListener('pointerup',event=>{if(!sheetDrag)return;const dy=event.clientY-sheetDrag.y,dx=event.clientX-sheetDrag.x;resetSheetDrag();if(Math.abs(dy)<44||Math.abs(dx)>Math.abs(dy))return;suppressHandleClick=true;if(dy<0){if(!full)resizePanel();}else if(full)resizePanel();else close();});
  sheetHandle.addEventListener('pointercancel',resetSheetDrag);
  sheetHandle.addEventListener('click',()=>{if(suppressHandleClick){suppressHandleClick=false;return;}resizePanel();});
  sheetHandle.addEventListener('keydown',event=>{if(event.key==='ArrowUp'){event.preventDefault();if(!full)resizePanel();}else if(event.key==='ArrowDown'){event.preventDefault();if(full)resizePanel();else close();}});
  dialog.addEventListener('click',event=>{if(event.target!==dialog)return;const b=dialog.getBoundingClientRect();if(event.clientX<b.left||event.clientX>b.right||event.clientY<b.top||event.clientY>b.bottom)close();});


  function returnConsent() {
    if (movedConsent?.isConnected && movedConsent.parentNode === dialog) {
      if (consentParent?.isConnected) consentParent.insertBefore(movedConsent,
        consentNext?.parentNode === consentParent ? consentNext : null);
      else document.body.append(movedConsent);
    }
    movedConsent = consentParent = consentNext = null;
  }
  function flag(name, value) {
    if (document.body.classList.contains(name) !== !!value) document.body.classList.toggle(name, !!value);
  }
  function syncObstructions() {
    scheduled = false;
    const banner = document.querySelector('.mr-tracking-consent');
    flag('mr-service-consent-visible', !!banner);
    if (dialog.open && banner && banner.parentNode !== dialog) {
      // Move the existing interface, never clone it or alter its handlers/choice.
      consentParent = banner.parentNode; consentNext = banner.nextSibling; movedConsent = banner;
      dialog.insertBefore(banner, dialog.querySelector('[data-service-panel-contact]'));
    } else if (!dialog.open) returnConsent();
    const field = document.activeElement;
    const textInput = !!field && (field.matches('textarea,[contenteditable="true"]') ||
      field.matches('input:not([type="checkbox"]):not([type="radio"]):not([type="button"]):not([type="submit"]):not([type="hidden"])'));
    const viewport = window.visualViewport;
    const keyboard = textInput && (!viewport || viewport.height < window.innerHeight * 0.82 || innerWidth < 700);
    flag('mr-service-input-active', !!keyboard);
    const otherModal = [...document.querySelectorAll('dialog[open]')].some(node => node !== dialog);
    flag('mr-service-other-modal', otherModal);
  }
  function scheduleSync() {
    if (scheduled) return; scheduled = true;
    requestAnimationFrame(syncObstructions);
  }
  const observer = new MutationObserver(records => {
    if (records.some(record => record.type === 'childList' || record.attributeName === 'open' ||
        record.attributeName === 'class' && record.target === document.body)) scheduleSync();
  });
  observer.observe(document.body, {subtree: true, childList: true, attributes: true, attributeFilter: ['open', 'class']});
  document.addEventListener('focusin', scheduleSync);
  document.addEventListener('focusout', scheduleSync);
  window.visualViewport?.addEventListener('resize', scheduleSync);
  window.addEventListener('resize', scheduleSync, {passive: true});
  document.body.classList.add('mr-service-active');

  function stopRequest() { sequence += 1; request?.abort(); request = null; }
  function informationViewed() {
    if (!token || !/^[A-Za-z0-9-]{5,64}$/.test(token)) return;
    const service = config.service === 'suits' ? 'custom-tailoring' : config.service;
    try {
      // Reuse the panel's existing interaction identity and sequence. This is
      // engagement only; the central controller still owns privacy and consent.
      window.dispatchEvent(new CustomEvent('mrsewing:measurement-input', {detail: {
        eventName: 'service_information_open', eventId: token + '-' + sequence,
        ...(['custom-tailoring','alterations','garment-care','mobile-fitting','vip'].includes(service) ? {service} : {})
      }}));
    } catch {}
  }
  function showHome(focus = true) {
    stopRequest(); current = null; stack.length = 0;
    body.removeAttribute('aria-busy'); status.hidden = true; status.textContent = '';
    title.textContent = config.heading || 'Service Information & Options';
    home.hidden = false; view.hidden = true; back.hidden = true;
    body.scrollTop = 0;
    back.hidden = !full;
    if (focus) home.querySelector('a')?.focus({preventScroll: true});
  }
  function open(trigger, explicitTopic = false) {
    if (waitingHistory) return false;
    if (dialog.open) return true;
    opener = trigger || document.activeElement;
    position = {x: scrollX, y: scrollY};
    token = window.crypto?.randomUUID?.() || 'service-info-' + Date.now();
    try { history.pushState({...history.state, mrServiceInformation: token}, '', location.href); }
    catch { token = null; }
    size(false); showHome(false); document.body.classList.add('mr-service-info-open');
    dialog.showModal(); document.querySelector('[data-service-information-open]')?.setAttribute('aria-expanded', 'true');
    informationViewed();
    syncObstructions(); (matchMedia('(max-width:699px), (max-width:900px) and (max-height:500px) and (pointer:coarse)').matches?sheetHandle:closeButton).focus({preventScroll: true});
    if (config.directTopic && !explicitTopic) topic(config.topics[0].id, '', false);
    return true;
  }
  function finish() {
    if (!dialog.open) return;
    stopRequest(); body.removeAttribute('aria-busy'); status.hidden = true;
    returnConsent(); dialog.close();
    document.querySelector('[data-service-information-open]')?.setAttribute('aria-expanded', 'false');
    document.body.classList.remove('mr-service-info-open');
    const target = opener, restore = position; opener = position = null;
    requestAnimationFrame(() => {
      if (restore) window.scrollTo(restore.x, restore.y);
      if (target?.isConnected) target.focus({preventScroll: true});
      syncObstructions();
    });
  }
  function close(fromHistory = false) {
    if (!dialog.open) return;
    const ownEntry = token && history.state?.mrServiceInformation === token;
    const entries = full && history.state?.mrServiceInformationFull === token ? 2 : 1;
    finish();
    if (!fromHistory && ownEntry) { waitingHistory = true; history.go(-entries); }
    else token = null;
  }
  function currentFragment(payload, id) {
    if (!payload || payload.schemaVersion !== 1 || payload.id !== id ||
        payload.route !== topics.get(id).route || typeof payload.html !== 'string' ||
        payload.html.length > 500000 || typeof payload.title !== 'string') throw Error('Unexpected information');
    const template = document.createElement('template'); template.innerHTML = payload.html;
    if (template.content.querySelector('script,style,iframe,object,embed,form,link,base')) throw Error('Unexpected active content');
    const ids = new Map();
    for (const node of template.content.querySelectorAll('*')) {
      for (const attribute of node.attributes) {
        if (/^on/i.test(attribute.name) || /^(?:href|src|action)$/i.test(attribute.name) &&
            /^\s*(?:javascript|data|vbscript):/i.test(attribute.value)) throw Error('Unsafe information');
      }
      if (node.id) { const next = 'mr-info-' + id + '-' + node.id; ids.set(node.id, next); node.id = next; }
    }
    for (const node of template.content.querySelectorAll('[aria-labelledby],[aria-describedby],[for],a[href^="#"]')) {
      for (const name of ['aria-labelledby', 'aria-describedby', 'for']) {
        if (node.hasAttribute(name)) node.setAttribute(name, node.getAttribute(name).split(/\s+/).map(value => ids.get(value) || value).join(' '));
      }
      if (node.matches('a[href^="#"]')) {
        const value = node.getAttribute('href').slice(1);
        if (ids.has(value)) node.setAttribute('href', '#' + ids.get(value));
      }
    }
    return template.content;
  }
  async function topic(id, anchor = '', remember = true) {
    if (!topics.has(id)) return false;
    if (!dialog.open && !open(null, true)) return false;
    if (remember && current) stack.push({id: current, scroll: body.scrollTop});
    stopRequest(); const ticket = sequence;
    current = id; home.hidden = true; view.hidden = false; back.hidden = false;
    back.setAttribute('aria-label', full ? 'Restore half-screen information panel' : config.directTopic ? 'Back to the service page' : 'Back to information topics');
    title.textContent = topics.get(id).label; article.replaceChildren();
    status.hidden = false; status.textContent = 'Loading information…'; body.scrollTop = 0;
    const fallback = document.createElement('a');
    fallback.href = topics.get(id).route; fallback.dataset.serviceInfoFallback = '';
    fallback.textContent = 'Open the full guide';
    status.append(document.createTextNode(' '), fallback);
    body.setAttribute('aria-busy', 'true');
    let deadline;
    try {
      let payload = cache.get(id);
      if (!payload) {
        request = new AbortController();
        const controller = request;
        deadline = setTimeout(() => controller.abort(), 12000);
        const response = await fetch(topics.get(id).asset, {credentials: 'same-origin', signal: request.signal, headers: {Accept: 'application/json'}});
        if (!response.ok) throw Error('Unavailable');
        payload = await response.json(); currentFragment(payload, id); cache.set(id, payload);
      }
      if (!dialog.open || ticket !== sequence) return true;
      article.replaceChildren(currentFragment(payload, id)); status.hidden = true;
      informationViewed();
      body.removeAttribute('aria-busy'); body.focus({preventScroll: true});
      if (anchor && /^#[A-Za-z0-9_-]{1,100}$/.test(anchor)) {
        const node = document.getElementById('mr-info-' + id + '-' + anchor.slice(1));
        if (node && article.contains(node)) body.scrollTop = node.offsetTop - body.offsetTop - 16;
      }
    } catch (error) {
      if (ticket !== sequence || !dialog.open) return true;
      body.removeAttribute('aria-busy'); status.textContent = 'This information could not load. Your page and selections are preserved. ';
      const retry = document.createElement('button'); retry.type = 'button'; retry.textContent = 'Try Again';
      retry.addEventListener('click', () => topic(id, anchor, false)); status.append(retry, document.createTextNode(' '), fallback);
      body.focus({preventScroll: true});
    } finally { clearTimeout(deadline); }
    return true;
  }
  back.addEventListener('click', async () => {
    if (full) return resizePanel();
    if (config.directTopic && !stack.length) return close();
    const previous = stack.pop();
    if (!previous) return showHome();
    await topic(previous.id, '', false); body.scrollTop = previous.scroll;
  });
  closeButton.addEventListener('click', () => close());
  dialog.addEventListener('cancel', event => { event.preventDefault(); if (full) resizePanel(); else close(); });
  dialog.addEventListener('close', () => {
    document.body.classList.remove('mr-service-info-open'); returnConsent(); scheduleSync();
  });
  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    const trigger = event.target.closest?.('[data-service-information-open]');
    if (trigger) { event.preventDefault(); open(trigger); return; }
    const link = event.target.closest?.('a[href]');
    if (!link || link.hasAttribute('download') || link.hasAttribute('data-service-info-fallback')) return;
    if (link.matches('[data-service-contact="quote"]')) {
      let url; try { url = new URL(link.href, location.href); } catch { return; }
      const target = url.origin === location.origin && url.pathname === location.pathname && url.hash
        ? document.getElementById(url.hash.slice(1)) : null;
      if (target) {
        event.preventDefault();
        const navigate = () => requestAnimationFrame(() => requestAnimationFrame(() => {
          if (location.hash !== url.hash) history.pushState({...history.state}, '', location.pathname + location.search + url.hash);
          target.style.scrollMarginTop = ((document.getElementById('site-header')?.getBoundingClientRect().height || 100) + 16) + 'px';
          target.scrollIntoView({block: 'start'});
          if (!target.hasAttribute('tabindex')) { target.tabIndex = -1; target.addEventListener('blur', () => target.removeAttribute('tabindex'), {once: true}); }
          target.focus({preventScroll: true});
        }));
        if (dialog.open) close();
        if (waitingHistory) afterHistoryClose = navigate; else navigate();
        return;
      }
    }
    let id = link.dataset.serviceTopic, anchor = '';
    if (!id && dialog.open && dialog.contains(link)) {
      let url; try { url = new URL(link.href, location.href); } catch { return; }
      if (url.origin !== location.origin || url.pathname.startsWith('/terms-and-conditions/')) return;
      if (url.pathname === location.pathname && url.hash.startsWith('#mr-info-')) {
        const node = document.getElementById(url.hash.slice(1));
        if (node && article.contains(node)) { event.preventDefault(); body.scrollTop = node.offsetTop - body.offsetTop - 16; }
        return;
      }
      const row = [...topics.values()].find(value => value.id !== 'policies' && new URL(value.route, location.origin).pathname === url.pathname);
      if (row) { id = row.id; anchor = url.hash; }
    }
    if (!topics.has(id)) return;
    event.preventDefault(); if (!dialog.open) open(link); topic(id, anchor);
  });
  window.addEventListener('popstate', () => {
    restoringSize = false;
    if (waitingHistory) { waitingHistory = false; token = null; const next = afterHistoryClose; afterHistoryClose = null; next?.(); return; }
    if (dialog.open && history.state?.mrServiceInformation !== token) close(true);
    else if (dialog.open) size(history.state?.mrServiceInformationFull === token);
  });
  window.MrServiceInformation = Object.freeze({open: id => {
    if (!open(null, !!id)) return false; if (id && topics.has(id)) topic(id); return true;
  }, close: () => close(), isOpen: () => dialog.open});
  syncObstructions();
})();
