/* Shared, on-demand quotation UI. Recovery contains validated catalogue IDs and
 * choices only. Contact, schedule, address and free text stay in memory. */
let application;

export function startQuotation(shell = {}) {
  if (application) return application;
  const scope = document.querySelector('body[data-universal-quotation], main[data-universal-quotation]');
  if (!scope) return null;
  application = initialiseQuotation(scope, shell);
  return application;
}

function initialiseQuotation(scope, shell) {
  'use strict';
  const storageKey = 'mrsewing.quotation.v1';
  const expressAssessmentNotice = 'Express is a preference for staff assessment. Availability, applicable estimated charges, final pricing and completion deadlines require team confirmation before acceptance or payment.';
  const hostname = location.hostname;
  const staging = ['localhost', '127.0.0.1'].includes(hostname) || hostname.endsWith('.mrsewing-staging.pages.dev') && hostname !== 'main.mrsewing-staging.pages.dev';
  let catalogue, engine, loading, dialog, content, title, opener, position, token, contactCall, contactWhatsApp, consentFooter;
  let closingHistory = false, items = [], currentView, editIndex = -1, busy = false;
  let contactDraft = {}, groupDraft = {}, requestKey = '', requestId = '';
  let popup = null, popupOpener = null, foreignRecovery = null, announcementTimer;
  const photoPositions = new Map();
  const submissionStateKey = 'mrsewing.quotation.submission.v1';
  let uncertainSubmission = null;
  try {
    const pending = JSON.parse(sessionStorage.getItem(submissionStateKey) || 'null');
    if (pending && /^[A-Za-z0-9_-]{1,64}$/.test(pending.requestId) && (!pending.reference || /^[A-Za-z0-9_-]{1,80}$/.test(pending.reference))) uncertainSubmission = pending;
  } catch {}
  let movedConsent = null, consentParent = null, consentNext = null, consentScheduled = false;
  const uid = () => crypto.randomUUID();
  // Reuse the existing first-party contract. The central controller retains
  // consent, private-DOM, URL, staging and vendor-transport safeguards.
  function supportEvent(eventName, { service, fabricPreference, step, publicDesignId, publicPhotoIndex, publicAction } = {}) {
    if (!['design_view', 'photo_open', 'design_selection', 'fabric_selection', 'fabric_information_open', 'request_started', 'request_step_completed', 'request_submission_failed'].includes(eventName)) return;
    try {
      const detail = { eventName, eventId: uid() };
      if (['custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting'].includes(service)) detail.service = service;
      if (['choose', 'advice', 'own'].includes(fabricPreference)) detail.fabricPreference = fabricPreference;
      if (typeof publicDesignId === 'string' && /^MS-[A-Za-z0-9_-]{1,50}$/.test(publicDesignId)) detail.publicDesignId = publicDesignId;
      if (Number.isInteger(publicPhotoIndex) && publicPhotoIndex >= 0 && publicPhotoIndex < 50) detail.publicPhotoIndex = publicPhotoIndex;
      const actions = { request_started: ['configuration_open', 'appointment_configuration'], design_selection: ['quotation_addition'], request_step_completed: ['quotation_addition', 'quotation_review'] };
      if (actions[eventName]?.includes(publicAction)) detail.publicAction = publicAction;
      if (Number.isInteger(step) && step >= 1 && step <= 6) detail.step = step;
      window.dispatchEvent(new CustomEvent('mrsewing:measurement-input', { detail }));
    } catch {} // Measurement must never prevent an essential customer action.
  }
  function quotationService() {
    return items.some(i => i.kind === 'garment') ? 'custom-tailoring' : items.some(i => i.kind === 'onsite') ? 'mobile-fitting' : items[0]?.kind;
  }
  const node = (tag, text, className) => {
    const el = document.createElement(tag);
    if (text !== undefined && text !== null) el.textContent = String(text);
    if (className) el.className = className;
    return el;
  };
  const button = (text, action, secondary = false) => {
    const el = node('button', text, secondary ? 'mr-q-button mr-q-secondary' : 'mr-q-button');
    el.type = 'button';
    el.addEventListener('click', action);
    return el;
  };
  const paragraph = text => node('p', text, 'mr-q-note');
  const money = amount => new Intl.NumberFormat('en-RW').format(amount) + ' RWF';
  const privateArea = el => { el.setAttribute('data-quotation-private', ''); return el; };
  const restore = () => {
    try {
      const raw = JSON.parse(localStorage.getItem(storageKey) || 'null');
      return raw?.version === 1 && Array.isArray(raw.items) && raw.items.length <= 50 ? raw.items : [];
    } catch { return []; }
  };
  const recovered = restore();
  const badge = shell.badge || button('quotation (' + recovered.length + ')', () => open('basket'));
  badge.className = 'mr-quotation-launcher';
  badge.setAttribute('aria-haspopup', 'dialog');
  if (!shell.badge) document.querySelector('[data-quotation-context]')?.append(badge);
  const announcement = shell.announcement || node('div', '', 'mr-q-announcement');
  announcement.setAttribute('role', 'status');
  announcement.setAttribute('aria-live', 'polite');
  if (!shell.announcement) document.body.append(announcement);

  async function load() {
    if (catalogue) return;
    if (!loading) loading = Promise.all([
      fetch('/assets/universal-quotation-catalogue.json', { credentials: 'same-origin' }).then(r => {
        if (!r.ok) throw Error('The quotation catalogue could not be loaded.');
        return r.json();
      }),
      import('/assets/universal-quotation-engine.mjs')
    ]).then(([data, module]) => {
      if (data.schemaVersion !== 1 || !Array.isArray(data.designs)) throw Error('The quotation catalogue is unavailable.');
      catalogue = data; engine = module;
      if (contactCall) contactCall.href = 'tel:' + catalogue.contacts.telephone;
      if (contactWhatsApp) contactWhatsApp.disabled = false;
      items = engine.recoverableQuotation(restore(), catalogue);
      updateCount();
    }).catch(error => { loading = null; throw error; });
    await loading;
  }
  function persist() {
    const safe = engine.recoverableQuotation(items, catalogue);
    foreignRecovery = null;
    try { localStorage.setItem(storageKey, JSON.stringify({ version: 1, items: safe })); } catch {}
    updateCount();
  }
  function updateCount() { badge.textContent = 'quotation (' + items.length + ')'; badge.setAttribute('aria-label', 'quotation: ' + items.length + ' saved configuration' + (items.length === 1 ? '' : 's')); }
  function announce(text) {
    announcement.textContent = text;
    clearTimeout(announcementTimer);
    announcementTimer = setTimeout(() => { announcement.textContent = ''; }, 8500);
  }
  function safeView() {
    // The tracking queue may flush only after every private field is gone.
    if (!document.querySelector('[data-quotation-private]')) window.dispatchEvent(new CustomEvent('mrsewing:quotation-safe-view'));
  }
  function makeDialog() {
    if (dialog) return;
    dialog = node('dialog', null, 'mr-quotation-dialog');
    dialog.id = 'mrUniversalQuotation';
    dialog.setAttribute('aria-labelledby', 'mrQuotationTitle');
    const header = node('header', null, 'mr-q-header');
    title = node('h2'); title.id = 'mrQuotationTitle'; title.tabIndex = -1;
    const close = button('×', () => closeDialog(), true);
    close.className = 'mr-q-close'; close.setAttribute('aria-label', 'Close quotation');
    header.append(title, close);
    const contacts = node('nav', null, 'mr-q-permanent-contacts'); contacts.setAttribute('aria-label', 'Quotation contact and basket actions');
    contactCall = node('a', 'Call Us', 'mr-q-button mr-q-secondary');
    const existingTelephone = document.querySelector('a[href^="tel:"]')?.getAttribute('href');
    if (existingTelephone && /^tel:\+?[0-9 ()-]{6,30}$/.test(existingTelephone)) contactCall.href = existingTelephone;
    contactWhatsApp = button('WhatsApp', event => {
      const message = 'Hello Mr Sewing Fashion. I would like assistance with my quotation.';
      if (window.MrSewingWhatsApp?.open) window.MrSewingWhatsApp.open(message, event.currentTarget);
      else if (catalogue) {
        window.MrEnquiryMeasurement?.whatsappClick(event);
        window.open('https://wa.me/' + catalogue.contacts.whatsappDigits + '?text=' + encodeURIComponent(message), '_blank', 'noopener,noreferrer');
      }
    }, true);
    contactWhatsApp.setAttribute('aria-label', 'WhatsApp quotation assistance'); contactWhatsApp.disabled = !catalogue && !window.MrSewingWhatsApp?.open;
    const basket = button('Review quotation', () => { if (!busy && catalogue) showBasket(); }, true);
    basket.dataset.dialogQuotationLink='';contacts.append(contactCall, contactWhatsApp, basket); header.append(contacts);
    if (catalogue) contactCall.href = 'tel:' + catalogue.contacts.telephone;
    content = node('div', null, 'mr-q-content');
    consentFooter = node('footer', null, 'mr-q-consent-footer'); consentFooter.hidden = true;
    dialog.append(header, content, consentFooter); document.body.append(dialog);
    dialog.addEventListener('cancel', event => { event.preventDefault(); closeDialog(); });
    dialog.addEventListener('click', event => { if (event.target === dialog && !busy) closeDialog(); });
  }
  function setView(name, heading) {
    currentView = name; title.textContent = heading;const basketLink=dialog.querySelector('[data-dialog-quotation-link]');if(basketLink)basketLink.hidden=['basket','contact','whatsapp','confirmation'].includes(name);content.replaceChildren();
    content.scrollTop = 0;
    requestAnimationFrame(() => { if (dialog.open && currentView === name) title.focus({ preventScroll: true }); });
  }
  function closePopup() {
    if (!popup) return;
    const old = popup; popup = null;
    const target = popupOpener; popupOpener = null;
    if (old.open) old.close(); old.remove();
    if (target?.isConnected) target.focus({ preventScroll: true });
  }
  function closeDialog(fromHistory = false) {
    if (!dialog?.open || busy) return;
    closePopup();
    returnConsent();
    content.replaceChildren(); dialog.close(); currentView = null;
    document.body.classList.remove('mr-quotation-open');
    const own = token && history.state?.mrQuotation === token;
    if (!fromHistory && own) { closingHistory = true; history.back(); } else token = null;
    const target = opener, saved = position;
    requestAnimationFrame(() => {
      if (saved) window.scrollTo(saved.x, saved.y);
      if (target?.isConnected) target.focus({ preventScroll: true });
      safeView();
    });
  }
  async function open(kind, id, trigger = document.activeElement, categoryId) {
    makeDialog();
    if (!dialog.open) {
      opener = trigger; position = { x: window.scrollX, y: window.scrollY };
      token = uid();
      try { history.pushState({ ...history.state, mrQuotation: token }, '', location.href); } catch { token = null; }
      document.body.classList.add('mr-quotation-open'); dialog.showModal();
      syncConsent();
    }
    setView('loading', 'Quotation'); content.append(paragraph('Loading quotation options…'));
    try {
      await load();
      if (!dialog.open) return;
      if (foreignRecovery) { items = engine.recoverableQuotation(foreignRecovery, catalogue); foreignRecovery = null; updateCount(); }
      const selected = window.MrSelectedPhotoContext;
      if (selected?.origin === location.pathname && selected.id === id && !selected.privateReviewOnly) {
        const design = designById(id), at = design?.images.findIndex(p => p.src === selected.photo);
        if (at >= 0) photoPositions.set(id,at);
      }
      if (kind === 'view') showViewer(id, categoryId);
      else if (kind === 'basket') showBasket();
      else showConfiguration(kind === 'design' ? 'garment' : kind, id, categoryId, undefined, -1, { workCode: trigger?.dataset.quotationWork, careCode: trigger?.dataset.quotationCare, styleContext: trigger?.dataset.quotationStyle || document.querySelector('[data-quotation-style]')?.dataset.quotationStyle, assessmentNote: trigger?.dataset.quotationAssessmentNote });
    } catch (error) {
      setView('error', 'Quotation options unavailable');
      content.append(paragraph(error.message), button('Try Again', () => open(kind, id, trigger, categoryId)));
    }
  }
  function showPopup(heading, build) {
    closePopup();
    popupOpener = document.activeElement;
    popup = node('dialog', null, 'mr-q-popup');
    const current = popup;
    const h = node('h3', heading); h.id = 'mrQuotationPopupTitle';
    current.setAttribute('aria-labelledby', h.id);
    current.append(h); build(current);
    current.append(button('Close', closePopup, true));
    current.addEventListener('cancel', event => { event.preventDefault(); closePopup(); });
    current.addEventListener('click', event => { if (event.target === current) { const r = current.getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) closePopup(); } });
    h.tabIndex = -1;
    document.body.append(current); current.showModal();
    h.focus({ preventScroll: true }); current.scrollTop = 0;
  }
  function returnConsent() {
    if (movedConsent?.isConnected && movedConsent.parentNode === consentFooter) {
      if (consentParent?.isConnected) consentParent.insertBefore(movedConsent, consentNext?.parentNode === consentParent ? consentNext : null);
      else document.body.append(movedConsent);
    }
    movedConsent = consentParent = consentNext = null;
    if (consentFooter) consentFooter.hidden = true;
  }
  function syncConsent() {
    consentScheduled = false;
    if (!dialog?.open) return;
    const banner = document.querySelector('.mr-tracking-consent');
    if (banner && banner.parentNode !== consentFooter) {
      // Keep the original element, listeners and consent owner. Never infer or
      // change a choice merely because the essential quotation is opened.
      movedConsent = banner; consentParent = banner.parentNode; consentNext = banner.nextSibling;
      consentFooter.append(banner);
    }
    consentFooter.hidden = !banner;
  }
  new MutationObserver(() => {
    if (!dialog?.open || consentScheduled) return;
    consentScheduled = true; requestAnimationFrame(syncConsent);
  }).observe(document.body, { childList: true, subtree: true });
  function designById(id) {
    const canonical = catalogue.designAliases?.[id] || id;
    return catalogue.designs.find(d => d.id === canonical) || (staging && catalogue.reviewFixtures?.enabled && catalogue.reviewFixtures.stagingOnly ? catalogue.reviewFixtures.designs?.find(d => d.id === id && d.reviewOnly === true) : undefined);
  }
  function field(parent, label, type = 'text', value = '', options = {}) {
    const wrap = node('label', null, 'mr-q-field');
    const caption = node('span', label); wrap.append(caption);
    const input = node(type === 'textarea' ? 'textarea' : type === 'select' ? 'select' : 'input');
    caption.id = 'mr-q-field-' + uid(); input.setAttribute('aria-labelledby', caption.id);
    if (input.tagName === 'INPUT') input.type = type;
    if (options.choices) options.choices.forEach(row => {
      const option = node('option', row.name); option.value = row.id; input.append(option);
    });
    input.value = value === undefined || value === null ? '' : String(value);
    if (options.required) input.required = true;
    if (options.maxLength) input.maxLength = options.maxLength;
    if (options.min !== undefined) input.min = String(options.min);
    if (options.max !== undefined) input.max = String(options.max);
    if (options.step) input.step = String(options.step);
    if (options.autocomplete) input.autocomplete = options.autocomplete;
    if (options.name) input.name = options.name;
    wrap.append(input); parent.append(wrap); return input;
  }
  function check(parent, text, checked = false) {
    const label = node('label', null, 'mr-q-check');
    const input = node('input'); input.type = 'checkbox'; input.checked = checked;
    label.append(input, node('span', text)); parent.append(label); return input;
  }
  function group(parent, heading) {
    const fieldset = node('fieldset', null, 'mr-q-fieldset'); fieldset.append(node('legend', heading)); parent.append(fieldset); return fieldset;
  }
  function optionChecks(parent, heading, choices, values = []) {
    const fieldset = group(parent, heading), inputs = [];
    choices.forEach(row => inputs.push({ id: row.id, input: check(fieldset, row.name, values.includes(row.id)) }));
    return () => inputs.filter(row => row.input.checked).map(row => row.id);
  }
  function errorsAt(parent) {
    const error = node('div', '', 'mr-q-error'); error.setAttribute('role', 'alert'); parent.append(error); return error;
  }
  function showErrors(el, messages) { el.replaceChildren(...messages.map(message => node('p', message))); el.scrollIntoView({ block: 'nearest' }); }

  function cataloguePhotoLine(item) {
    const design = designById(item.designId), ref = item.cataloguePhoto;
    if (!design || ref?.designId !== design.id || !Number.isSafeInteger(ref.index) || !design.images[ref.index]) return '';
    const link = new URL(design.route, 'https://mrsewingfashion.com');
    link.searchParams.set('viewPhoto', design.images[ref.index].src);
    return 'Selected design photograph: ' + link.href;
  }
  function designPresentation(design, categoryId, view = {}) {
    const presentation = node('section', null, 'mr-q-design-presentation');
    const category = catalogue.categories.find(c => c.id === categoryId && design.categoryIds.includes(c.id)) || catalogue.categories.find(c => design.categoryIds.includes(c.id));
    if (category) presentation.append(paragraph(category.name));
    presentation.append(node('h3', design.name));
    const frame = node('div', null, 'mr-q-photo-frame'), photo = node('img');
    photo.draggable = false; frame.append(photo); presentation.append(frame);
    const controls = node('div', null, 'mr-q-image-controls');
    const count = node('span'); count.setAttribute('aria-live', 'polite');
    let index = Number.isSafeInteger(view.index) ? view.index : Math.min(photoPositions.get(design.id) || 0, Math.max(0, design.images.length - 1)), zoom = false, startX = null;
    function paint(changed = true) {
      const image = design.images[index];
      photo.src = image.src; photo.alt = image.alt || design.name;
      if (image.srcset) photo.srcset = image.srcset;
      else photo.removeAttribute('srcset');
      photo.sizes = '(max-width: 600px) calc(100vw - 2rem), 430px';
      photo.width = image.width || 600; photo.height = image.height || 800;
      photo.style.objectPosition = image.position || 'center';
      if (!design.reviewOnly) { photo.dataset.publicDesignId = design.id; photo.dataset.publicPhotoIndex = String(index); }
      photoPositions.set(design.id, index);
      if (changed) view.onChange?.(index);
      count.textContent = (index + 1) + ' of ' + design.images.length;
      zoom = false; frame.classList.remove('mr-q-zoomed'); zoomButton.setAttribute('aria-pressed', 'false'); zoomButton.textContent = 'Zoom image';
      if (currentView === 'viewer' && frame.isConnected && !design.reviewOnly) safeView();
    }
    const previous = button('Previous image', () => { index = (index + design.images.length - 1) % design.images.length; paint(); }, true);
    const next = button('Next image', () => { index = (index + 1) % design.images.length; paint(); }, true);
    controls.append(previous, count, next); controls.hidden = design.images.length < 2;
    const zoomButton = button('Zoom image', () => {
      zoom = !zoom; frame.classList.toggle('mr-q-zoomed', zoom);
      zoomButton.setAttribute('aria-pressed', String(zoom)); zoomButton.textContent = zoom ? 'Fit image' : 'Zoom image';
    }, true);
    zoomButton.setAttribute('aria-pressed', 'false');
    frame.addEventListener('pointerdown', event => { startX = event.clientX; });
    frame.addEventListener('pointerup', event => {
      if (!zoom && startX !== null && Math.abs(event.clientX - startX) > 60 && design.images.length > 1) {
        index = (index + (event.clientX > startX ? -1 : 1) + design.images.length) % design.images.length; paint();
      }
      startX = null;
    });
    frame.addEventListener('pointercancel', () => { startX = null; });
    frame.tabIndex = 0; frame.setAttribute('aria-label', 'Design photographs. Use left and right arrow keys to change angle.');
    frame.addEventListener('keydown', event => {
      if (design.images.length > 1 && ['ArrowLeft', 'ArrowRight'].includes(event.key)) {
        event.preventDefault(); index = (index + (event.key === 'ArrowLeft' ? -1 : 1) + design.images.length) % design.images.length; paint();
      }
    });
    presentation.append(controls, zoomButton, paragraph(design.description));
    const styles = design.styleTags?.map(s => s.name) || design.styles?.map(id => category?.styles?.find(s => s.id === id || s.id.endsWith('-' + id))?.name || id.replaceAll('-', ' '));
    if (styles?.length) presentation.append(paragraph('Style: ' + styles.join(', ')));
    const price = design.pricing;
    presentation.append(paragraph(price?.status === 'approved-publication' && price.currency === 'RWF' && Number.isFinite(price.startingPrice) && price.startingPrice > 0 ? 'Starting from ' + money(price.startingPrice) + '. Your selected configuration requires its own quotation.' : 'Starting price: individual quotation required.'));
    presentation.append(paragraph(design.workmanshipLabel), paragraph(design.availability));
    if (design.reviewOnly) presentation.append(paragraph('Protected staging illustration for visual review. This is not an approved design, capability or commercial selection.'));
    if (design.images.length) paint(false); else { photo.remove(); frame.append(paragraph('Ask us about this design.')); controls.hidden = true; zoomButton.hidden = true; }
    return presentation;
  }
  function showViewer(id, categoryId) {
    const design = designById(id);
    if (!design) { setView('viewer', 'Design unavailable'); content.append(paragraph('Please select a published design or ask for design advice.')); return; }
    setView('viewer', design.name);
    content.append(designPresentation(design, categoryId), window.MrDesignSharing?.buttons(design.route||'',id)||paragraph('Use Contact to discuss this reference.'), paragraph('Viewing this reference does not add it to your quotation.'));
    if (!design.reviewOnly) {
      supportEvent('design_view', { service: 'custom-tailoring', publicDesignId: design.id });
      supportEvent('photo_open', { service: 'custom-tailoring', publicDesignId: design.id, publicPhotoIndex: photoPositions.get(design.id) || 0 });
      safeView();
    }
  }

  function quantityField(parent, value, label, onChange) {
    const controls = node('div', null, 'mr-q-quantity-controls');
    const input = field(controls, label || 'Quantity', 'number', value, { min: 1, max: 9999, required: true });
    const minus = button('−', () => adjust(-1), true), plus = button('+', () => adjust(1), true);
    minus.setAttribute('aria-label', 'Decrease quantity'); plus.setAttribute('aria-label', 'Increase quantity');
    controls.prepend(minus); controls.append(plus); parent.append(controls);
    function sync() { minus.disabled = Number(input.value) <= 1; plus.disabled = Number(input.value) >= 9999; onChange?.(); }
    function adjust(delta) { input.value = String(Math.max(1, Math.min(9999, (Number(input.value) || 1) + delta))); input.dispatchEvent(new Event('input', { bubbles: true })); sync(); }
    input.addEventListener('input', sync); sync();
    return input;
  }
  function priceDetails(parent, item, quote, heading = 'Item estimate') {
    const box = node('section', null, 'mr-q-item-price'); box.append(node('h3', heading));
    box.append(paragraph('Quantity: ' + item.quantity));
    if (item.kind === 'garment') box.append(paragraph(catalogue.categories.find(c => c.id === item.categoryId)?.garment === 'suit' ? (catalogue.rules.commercialGuidance?.discountNotice || 'Customer discount eligibility requires staff confirmation.') : 'Separate-piece and combination discount eligibility requires staff confirmation; discounts do not stack.'));
    if (quote?.knownSubtotal > 0) {
      box.append(paragraph('Known unit amount: ' + money(quote.knownSubtotal / item.quantity)), paragraph('Known subtotal: ' + money(quote.knownSubtotal)));
    } else box.append(paragraph('Unit price: individual quotation required.'), paragraph('Item subtotal: individual quotation required.'));
    box.append(paragraph(quote?.discount > 0 ? 'Staging quantity discount: ' + money(quote.discount) + ' (' + Math.round(quote.discount / quote.knownSubtotal * 100) + '%).' : 'Quantity discount: none currently applied.'));
    if (quote?.knownSubtotal > 0 && quote.discount > 0) box.append(paragraph('Known subtotal after discount: ' + money(quote.knownSubtotal - quote.discount)));
    box.append(paragraph(quote?.amount !== null && quote?.amount !== undefined && catalogue.rules?.taxTreatment === 'confirmed-included' ? 'Status: estimated — final acceptance requires confirmation.' : 'Status: individual quotation required. Unknown charges are not zero.'));
    const unknowns = [...(quote?.unknowns || [])];
    if (catalogue.rules?.taxTreatment !== 'confirmed-included') unknowns.push('Tax treatment and the complete payable amount require confirmation.');
    if (unknowns.length) { const list = node('ul'); [...new Set(unknowns)].forEach(text => list.append(node('li', text))); box.append(list); }
    parent.append(box); return box;
  }
  function showConfiguration(kind, designId, categoryId, existing, index = -1, preset = {}) {
    if (!['garment', 'alterations', 'garment-care', 'onsite'].includes(kind)) kind = 'garment';
    editIndex = index;
    const design = designById(designId || existing?.designId);
    const item = existing ? structuredClone(existing) : {
      id: uid(), kind, quantity: 1, options: { priority: 'standard', workCodes: [], careCodes: [], checkFix: false, washing: false, delivery: false },
      ...(kind === 'garment' ? { categoryId: categoryId && (!design || design.categoryIds.includes(categoryId)) ? categoryId : design?.categoryIds[0] || catalogue.categories[0]?.id, designSource: design ? 'catalogue' : 'advice', ...(design ? { designId: design.id } : {}), fabric: { choice: 'advice' } } : {}),
      ...(['alterations', 'garment-care'].includes(kind) ? { categoryId: 'suit', serviceFabric: { choice: 'unknown' } } : {}),
      ...(kind === 'onsite' ? { appointment: { purpose: 'independent', region: 'kigali', duration: 1, activities: catalogue.onsite.activities.map(a => a.id) } } : {})
    };
    if (!existing && kind === 'garment' && catalogue.categories.find(c=>c.id===item.categoryId)?.styles.some(s=>s.id===preset.styleContext)) {
      item.styleContext=preset.styleContext;
      item.customization={...(preset.styleContext.includes('double-breasted')?{fastening:'double-breasted'}:preset.styleContext.includes('single-breasted')?{fastening:'single-breasted'}:{}),...(preset.styleContext.includes('three-piece')?{suitPieces:'three-piece'}:{})};
    }
    const selected = window.MrSelectedPhotoContext;
    if (!existing && design && selected?.origin === location.pathname && selected.id === design.id && design.images.some(p=>p.src===selected.photo)) {
      item.cataloguePhoto = { designId: design.id, index: design.images.findIndex(p => p.src === selected.photo) };
    }
    if (!existing && ['alterations', 'garment-care'].includes(kind)) {
      const service = catalogue.services.find(s => s.id === kind);
      if (service.workOptions.some(row => row.id === preset.workCode)) item.options.workCodes = [preset.workCode];
      if (service.careOptions.some(row => row.id === preset.careCode)) item.options.careCodes = [preset.careCode];
      if (typeof preset.assessmentNote === 'string' && preset.assessmentNote.length <= 200 && !/[\u0000-\u001f\u007f]/.test(preset.assessmentNote)) item.requirements = preset.assessmentNote;
    }
    setView('configuration', kind === 'garment' ? 'Configure Your Garment' : catalogue.services.find(s => s.id === kind)?.name || 'On-site Service');
    const layout = node('div', null, kind === 'garment' ? 'mr-q-configuration-layout' : 'mr-q-service-configuration-layout');
    const media = node('aside', null, 'mr-q-configuration-media');
    if (kind === 'garment') layout.append(media);
    const form = privateArea(node('form', null, 'mr-q-form')); form.noValidate = true;
    const error = errorsAt(form), controls = node('div', null, 'mr-q-grid'); form.append(controls);
    let readMain, quantity, priority, delivery, requirements, live, save, variant;
    let photoReference = item.cataloguePhoto ? { ...item.cataloguePhoto } : null;
    let selectedPhotoLine = '';
    function selectPhotograph(selected, index) {
      const previous = selectedPhotoLine;
      photoReference = selected && !selected.reviewOnly && Number.isSafeInteger(index) && selected.images[index] ? { designId: selected.id, index } : null;
      selectedPhotoLine = photoReference ? cataloguePhotoLine({ designId: selected.id, cataloguePhoto: photoReference }) : '';
      const text = requirements ? requirements.value : item.requirements || '';
      const lines = previous ? text.split('\n').filter(line => line !== previous) : text.split('\n');
      if (selectedPhotoLine && !lines.includes(selectedPhotoLine)) lines.unshift(selectedPhotoLine);
      if (requirements) requirements.value = lines.join('\n').trim();
      else item.requirements = lines.join('\n').trim();
    }
    if (photoReference && design) selectPhotograph(design, photoReference.designId === design.id ? photoReference.index : -1);
    function showSelectedDesign(selected, selectedCategory) {
      // An intentional design/source change clears the old reference, never the customer's other notes.
      if (photoReference && photoReference.designId !== selected?.id) selectPhotograph(null, -1);
      media.replaceChildren(); media.hidden = !selected; layout.classList.toggle('mr-q-no-design', !selected);
      if (selected) media.append(designPresentation(selected, selectedCategory, { index: photoReference?.designId === selected.id ? photoReference.index : 0, onChange: index => selectPhotograph(selected, index) }));
    }
    if (kind === 'garment') readMain = garmentFields(controls, item, showSelectedDesign);
    else if (kind === 'onsite') readMain = onsiteFields(controls, item);
    else readMain = serviceFields(controls, item);
    if (kind !== 'onsite') quantity = quantityField(controls, item.quantity);
    priority = kind !== 'onsite' ? field(controls, 'Service priority', 'select', item.options?.priority || 'standard', { choices: [{ id: 'standard', name: 'Standard — completion subject to confirmation' }, { id: 'express', name: 'Express — feasibility and quotation required' }] }) : null;
    if (kind !== 'onsite') {
      const notice = paragraph(expressAssessmentNotice); notice.classList.add('mr-q-full');
      const sync = () => { notice.hidden = priority.value !== 'express'; };
      priority.addEventListener('change', sync); sync(); controls.append(notice);
    }
    delivery = kind !== 'onsite' ? check(controls, 'Request delivery / collection assessment', item.options?.delivery) : null;
    requirements = field(form, ['alterations', 'garment-care'].includes(kind) ? 'Garment condition, affected areas and desired result' : 'Additional requirements (optional)', 'textarea', item.requirements || '', { maxLength: 4000 });
    live = node('div', null, 'mr-q-live-price'); live.setAttribute('aria-live', 'polite'); form.append(live);
    function draft() {
      const result = readMain();
      const value = { ...item, ...result, quantity: quantity ? Number(quantity.value) : 1, requirements: requirements.value.trim(), options: { ...item.options, ...result.options, ...(priority ? { priority: priority.value } : {}), ...(delivery ? { delivery: delivery.checked } : {}) } };
      if (!result.styleContext) delete value.styleContext;
      if (value.designSource !== 'catalogue') delete value.designId;
      if (photoReference && value.designSource === 'catalogue' && photoReference.designId === value.designId) value.cataloguePhoto = { ...photoReference };
      else delete value.cataloguePhoto;
      if (kind === 'garment' && catalogue.categories.find(c => c.id === value.categoryId)?.garment !== 'outfit') delete value.components;
      return value;
    }
    function updatePrice() {
      if (!live) return;
      live.replaceChildren();
      const value = draft(), selected = designById(value.designId);
      if (save) save.disabled = selected?.reviewOnly === true;
      if (variant) variant.disabled = selected?.reviewOnly === true;
      if (selected?.reviewOnly) { live.append(paragraph('Protected staging illustration. Commercial pricing and quotation submission are unavailable for this review design.')); return; }
      const validation = engine.validateConfiguration(value, catalogue, { submission: false });
      if (!validation.valid) { live.append(paragraph('Complete valid selections to review this item estimate. Unknown prices and extras require individual quotation.')); return; }
      const combined = items.filter((_, i) => i !== index).concat(validation.value);
      const summary = engine.summarizeQuotation(combined, catalogue, { staging });
      priceDetails(live, validation.value, summary.itemQuotes.find(q => q.id === validation.value.id), 'Live item estimate');
      if (summary.journey === 'group') live.append(paragraph('This selection requires special group assessment. All garment quantities are retained; ordinary quantity discounts do not apply.'));
    }
    form.addEventListener('input', updatePrice); form.addEventListener('change', updatePrice);
    form.append(paragraph('Availability, suitability, charges and completion are confirmed after review. No work or payment is authorized by adding an item.'));
    const actions = node('div', null, 'mr-q-actions');
    save = button(index >= 0 ? 'Save changes' : 'Save selection', () => form.requestSubmit());
    save.setAttribute('aria-description', 'Save this configuration and return to your previous browsing position.');
    actions.append(save);
    if (kind === 'garment') { variant = button('Add Another Colour or Fabric', () => saveConfiguration(true), true); actions.append(variant); }
    form.append(actions);
    function saveConfiguration(another = false) {
      if (!form.reportValidity()) return;
      const value = draft();
      if (designById(value.designId)?.reviewOnly) { showErrors(error, ['This illustration is for protected visual review only. Choose an approved published design or request design advice for a quotation.']); return; }
      const validation = engine.validateConfiguration(value, catalogue, { submission: false });
      if (!validation.valid) { showErrors(error, validation.errors); return; }
      if (index < 0 && items.length >= 50) { showErrors(error, ['This quotation already contains 50 items. Update existing quantities or contact us for a larger quotation.']); return; }
      if (index >= 0) items[index] = validation.value; else items.push(validation.value);
      persist();
      if (another) { showConfiguration(kind, validation.value.designId, validation.value.categoryId, { ...validation.value, id: uid(), quantity: 1 }, -1); announce('Configuration saved. Choose the next colour or fabric; each variation stays in quotation.'); }
      else { closeDialog(); announce(index >= 0 ? 'Your quotation item was updated.' : 'Added to quotation. Continue browsing or open your quotation.'); }
      if (index < 0 && validation.value.kind === 'garment') {
        supportEvent('design_selection', { service: 'custom-tailoring', publicAction: 'quotation_addition' });
        supportEvent('fabric_selection', { service: 'custom-tailoring', fabricPreference: validation.value.fabric.choice === 'select' ? 'choose' : validation.value.fabric.choice });
      }
      if (index < 0 && validation.value.kind !== 'garment') supportEvent('request_step_completed', { service: validation.value.kind === 'onsite' ? 'mobile-fitting' : validation.value.kind, step: 1, publicAction: 'quotation_addition' });
    }
    form.addEventListener('submit', event => { event.preventDefault(); saveConfiguration(); });
    layout.append(form); content.append(layout); updatePrice();
    supportEvent('request_started', { service: kind === 'garment' ? 'custom-tailoring' : kind === 'onsite' ? 'mobile-fitting' : kind, publicAction: kind === 'onsite' ? 'appointment_configuration' : 'configuration_open' });
  }

  function garmentFields(parent, item, onDesignChange) {
    const designControls = node('div', null, 'mr-q-design-choices mr-q-grid mr-q-full'); parent.append(designControls);
    const category = field(designControls, 'Clothing category', 'select', item.categoryId, { choices: catalogue.categories, required: true });
    const groupOrder = check(parent, 'This is an organization or group order requiring special assessment', item.options?.groupOrder || item.categoryId === 'uniforms-group-orders');
    const source = field(designControls, 'Design source', 'select', item.designSource, { choices: [{ id: 'catalogue', name: 'Choose a website design reference' }, { id: 'customer', name: 'I have my own design' }, { id: 'advice', name: 'I would like design advice' }] });
    const designWrap = node('div', null, 'mr-q-full'); designControls.append(designWrap);
    const design = field(designWrap, 'Design reference', 'select', item.designId, { choices: [] });
    const preview = node('div', null, 'mr-q-selection-preview'); designWrap.append(preview);
    if (item.designSource === 'catalogue' && designById(item.designId)) {
      designControls.hidden = true;
      const change = button('Change Design', () => { designControls.hidden = !designControls.hidden; change.setAttribute('aria-expanded', String(!designControls.hidden)); if (!designControls.hidden) category.focus(); }, true);
      change.setAttribute('aria-expanded', 'false'); parent.prepend(change);
    }
    const customerNote = paragraph('Describe your design below. No photograph or upload is required; reference images can be discussed manually with the team.'); parent.append(customerNote);
    function fillDesigns() {
      const selected = design.value || item.designId;
      const choices = [...catalogue.designs, ...(staging && catalogue.reviewFixtures?.enabled && catalogue.reviewFixtures.stagingOnly ? catalogue.reviewFixtures.designs || [] : [])].filter(d => d.categoryIds.includes(category.value));
      design.replaceChildren(...choices.map(d => { const o = node('option', d.name); o.value = d.id; return o; }));
      if (choices.some(d => d.id === selected)) design.value = selected;
      if (!choices.length && source.value === 'catalogue') source.value = 'advice';
      syncDesign();
    }
    function syncDesign() {
      designWrap.hidden = source.value !== 'catalogue'; design.required = source.value === 'catalogue';
      customerNote.hidden = source.value !== 'customer'; preview.replaceChildren();
      const d = designById(design.value);
      onDesignChange?.(source.value === 'catalogue' ? d : null, category.value);
      if (source.value === 'catalogue' && d?.images[0]) {
        const img = node('img'); img.src = d.images[0].thumb || d.images[0].src; img.alt = d.images[0].alt || d.name; img.width = 90; img.height = 110;
        preview.append(img, paragraph(d.name));
      }
    }
    category.addEventListener('change', fillDesigns); source.addEventListener('change', syncDesign); design.addEventListener('change', syncDesign); fillDesigns();
    const styleWrap=node('div',null,'mr-q-full');parent.append(styleWrap);let style;function styleChoices(){const current=style?.value||item.styleContext||'';styleWrap.replaceChildren();const choices=catalogue.categories.find(c=>c.id===category.value)?.styles.filter(s=>s.id!=='all')||[];style=field(styleWrap,'Style or subtype preference','select',choices.some(s=>s.id===current)?current:'',{choices:[{id:'',name:'Discuss with the team'},...choices]});}styleChoices();category.addEventListener('change',()=>{item.styleContext=undefined;styleChoices();});
    const readFabric = fabricFields(parent, item, category);
    const readCustomization = customizationControls(parent, category, item.customization);
    const components = group(parent, 'Complete Outfit components'); components.classList.add('mr-q-full');
    components.append(paragraph('List the clothing components, fabric and colour preferences for each outfit. Quantities describe your request only. The team must confirm component specifications, billable garment count and each component quotation; automatic manufacturing discounts are held during this assessment. Photographs are references, never extra billable garments.'));
    const readComponents = outfitComponentFields(components, item.components || []);
    function syncComponents() { components.hidden = catalogue.categories.find(c => c.id === category.value)?.garment !== 'outfit'; readComponents.setEnabled(!components.hidden); }
    category.addEventListener('change', syncComponents); syncComponents();
    return () => ({ categoryId: category.value, ...(style?.value?{styleContext:style.value}:{}), designSource: source.value, ...(source.value === 'catalogue' ? { designId: design.value } : {}), options: { groupOrder: groupOrder.checked }, fabric: readFabric(), customization: readCustomization(), ...(components.hidden ? {} : { components: readComponents() }) });
  }

  function customizationControls(parent, category, initial = {}) {
    const area = group(parent, 'Customization preferences — for staff assessment'); area.classList.add('mr-q-full');
    const note = paragraph('These are customer preferences. The team must assess the design, fabric, suitability, availability and individual quotation; a listed preference does not guarantee that option. Choose Discuss with the team to leave a preference open.');
    const controls = node('div', null, 'mr-q-grid'), selections = new Map();
    let selectedCategory = category.value, inputs = [];
    selections.set(selectedCategory, initial || {});
    function read() { return Object.fromEntries(inputs.filter(row => row.input.value).map(row => [row.id, row.input.value])); }
    function paint() {
      const fields = engine.customizationFields(category.value, catalogue), saved = selections.get(category.value) || {};
      area.hidden = !fields.length; controls.replaceChildren(); inputs = [];
      fields.forEach(row => inputs.push({ id: row.id, input: field(controls, row.name, 'select', saved[row.id] || '', { choices: [{ id: '', name: 'Discuss with the team' }, ...row.choices] }) }));
    }
    category.addEventListener('change', () => { selections.set(selectedCategory, read()); selectedCategory = category.value; paint(); });
    area.append(note, controls); paint(); return read;
  }

  function outfitComponentFields(parent, initial) {
    const list = node('div', null, 'mr-q-component-list'), rows = [];
    let enabled = true;
    const choices = catalogue.categories.filter(c => ['suit', 'shirt', 'trousers', 'jacket'].includes(c.garment));
    const add = button('Add Outfit Component', () => appendComponent(), true);
    parent.append(list, add);
    function changed() { add.disabled = !enabled || rows.length >= 12; parent.dispatchEvent(new Event('change', { bubbles: true })); }
    function appendComponent(value = {}) {
      if (rows.length >= 12) return;
      const area = group(list, 'Outfit component'), controls = node('div', null, 'mr-q-grid'); area.append(controls);
      const category = field(controls, 'Component clothing category', 'select', value.categoryId || '', { choices: [{ id: '', name: 'Choose a component category' }, ...choices], required: true });
      const quantity = field(controls, 'Requested component units per outfit — for assessment', 'number', value.quantity || 1, { min: 1, max: 9999, required: true });
      const fabric = fabricFields(controls, value, category), customization = customizationControls(controls, category, value.customization);
      const requirements = field(area, 'Component design and requirements (optional)', 'textarea', value.requirements || '', { maxLength: 1000 });
      const row = { read: () => ({ categoryId: category.value, quantity: Number(quantity.value), fabric: fabric(), customization: customization(), ...(requirements.value.trim() ? { requirements: requirements.value.trim() } : {}) }) };
      rows.push(row);
      area.append(button('Remove Component', () => { rows.splice(rows.indexOf(row), 1); area.remove(); changed(); }, true));
      changed();
    }
    initial.slice(0, 12).forEach(appendComponent); add.disabled = rows.length >= 12;
    const read = () => rows.map(row => row.read());
    read.setEnabled = value => { enabled = value; list.querySelectorAll('input,select,textarea,button').forEach(control => { control.disabled = !enabled; }); add.disabled = !enabled || rows.length >= 12; };
    return read;
  }
  function fabricInformation(row) {
    supportEvent('fabric_information_open', { service: 'custom-tailoring' });
    showPopup(row?.name || 'Fabric Guide', box => {
      if (row) {
        box.append(paragraph(row.description || 'Confirm this fabric reference with the team.'));
        const images = row.images?.length ? row.images : row.image ? [row.image] : [];
        if (images.length) {
          const photos = node('div', null, 'mr-q-fabric-photos');
          images.forEach(value => { const source = typeof value === 'string' ? { src: value } : value; if (typeof source?.src !== 'string' || !source.src.startsWith('/')) return; const image = node('img'); image.src = source.src; image.alt = source.alt || row.name + ' reference image'; image.width = source.width || 300; image.height = source.height || 200; image.loading = 'lazy'; photos.append(image); });
          box.append(photos);
        }
        if (row.collectionName) box.append(paragraph('Reference collection: ' + row.collectionName));
        if (typeof row.collectionInformation === 'string' && row.collectionInformation) box.append(paragraph(row.collectionInformation));
        for (const [key, label] of [['family', 'Fabric family'], ['composition', 'Composition'], ['construction', 'Construction'], ['appearance', 'Appearance'], ['commercialTier', 'Commercial tier']]) {
          if (typeof row[key] === 'string' && row[key] && row[key] !== 'unverified') box.append(paragraph(label + ': ' + row[key]));
        }
        if (row.legacyTier !== null && row.legacyTier !== undefined) box.append(paragraph('Legacy reference tier: ' + row.legacyTier + '. This does not establish a Standard or Top Tier mapping.'));
        const categories = row.suitableCategories?.map(id => catalogue.categories.find(c => c.id === id)?.name).filter(Boolean);
        if (categories?.length) box.append(paragraph('Recorded category suitability: ' + categories.join(', ')));
        if (row.availability) box.append(paragraph('Availability: ' + row.availability));
        const colours = row.colourIds?.map(id => catalogue.colours.find(c => c.id === id)?.name).filter(Boolean);
        if (colours?.length) box.append(paragraph('Recorded colour references: ' + colours.join(', ')));
        if (typeof row.colourStatus === 'string' && row.colourStatus) box.append(paragraph('Colour status: ' + row.colourStatus));
        if (row.swatches?.length) {
          const swatches = node('div', null, 'mr-q-colour-swatches');
          row.swatches.forEach(value => { if (!value || typeof value.name !== 'string') return; const swatch = node('span', value.name, 'mr-q-swatch'); if (/^#[0-9a-f]{6}$/i.test(value.hex || '')) { const sample = node('span', null, 'mr-q-swatch-sample'); sample.style.backgroundColor = value.hex; sample.setAttribute('aria-hidden', 'true'); swatch.prepend(sample); } const source = typeof value.image === 'string' ? { src: value.image } : value.image; if (source?.src?.startsWith('/')) { const image = node('img'); image.src = source.src; image.alt = source.alt || ''; image.width = 40; image.height = 40; swatch.prepend(image); } swatches.append(swatch); });
          box.append(swatches);
        }
        const price = row.pricing;
        if (price?.approvalStatus === 'approved' && typeof price.approvalReference === 'string' && price.approvalReference.trim() && price.currency === 'RWF' && Number.isFinite(price.amount) && price.amount > 0 && typeof price.unitLabel === 'string' && price.unitLabel.trim()) box.append(paragraph('Recorded fabric reference price: ' + money(price.amount) + ' ' + price.unitLabel + '. Your garment configuration and final payable amount require confirmation.'));
        else box.append(paragraph('Fabric price: individual quotation required.'));
      }
      box.append(node('h3', 'From the shared Fabric Guide'));
      Object.values(catalogue.fabricSummaries || {}).forEach(text => { if (typeof text === 'string') box.append(paragraph(text)); });
      box.append(paragraph('A preference does not confirm composition, colour stock, commercial tier, suitability or availability. The team will confirm the actual fabric and quotation.'));
    });
  }
  function fabricFields(parent, item, category) {
    const area = group(parent, 'Fabric preference'); area.classList.add('mr-q-full');
    const choice = field(area, 'How would you like to choose fabric?', 'select', item.fabric?.choice || 'advice', { choices: [{ id: 'select', name: 'Choose a catalogue preference' }, { id: 'advice', name: 'I would like fabric advice' }, { id: 'own', name: 'I will provide fabric for assessment' }] });
    const selections = node('div', null, 'mr-q-grid'); area.append(selections);
    const fabrics = catalogue.fabrics.filter(f => f.selectable === true);
    const fabric = field(selections, 'Fabric reference', 'select', item.fabric?.id || '', { choices: [{ id: '', name: 'Choose a fabric reference' }, ...fabrics] });
    const browse = node('details', null, 'mr-q-full'); browse.append(node('summary', 'Browse fabric references'));
    const cards = node('div', null, 'mr-q-fabric-cards'); browse.append(cards); selections.append(browse);
    const colour = field(selections, 'Illustrative colour preference (optional)', 'select', item.fabric?.colourId || '', { choices: [{ id: '', name: 'Discuss colours with the team' }, ...catalogue.colours] });
    const pattern = field(selections, 'Appearance preference (optional)', 'select', item.fabric?.patternId || '', { choices: [{ id: '', name: 'Discuss appearance with the team' }, ...catalogue.patterns] });
    const swatches = node('div', null, 'mr-q-colour-swatches mr-q-full'); swatches.setAttribute('aria-label', 'Illustrative colour preferences'); selections.append(swatches);
    selections.append(button('About This Fabric', () => fabricInformation(fabrics.find(f => f.id === fabric.value)), true));
    area.append(button('Fabric Guide', () => fabricInformation(), true));
    area.append(paragraph('Fabric references and screen colours express preferences. Actual shade, material and suitability need confirmation. Patterned & Special requires availability, sourcing and individual quotation; appearance does not determine material or commercial tier.'));
    function syncSelected() {
      cards.querySelectorAll('button[data-fabric-id]').forEach(card => card.setAttribute('aria-pressed', String(card.dataset.fabricId === fabric.value)));
      const row = fabrics.find(f => f.id === fabric.value), selected = colour.value;
      const available = catalogue.colours.filter(c => !row?.colourIds?.length || row.colourIds.includes(c.id));
      colour.replaceChildren(...[{ id: '', name: 'Discuss colours with the team' }, ...available].map(c => { const o = node('option', c.name); o.value = c.id; return o; }));
      if (available.some(c => c.id === selected)) colour.value = selected;
      swatches.replaceChildren(...available.filter(c => /^#[0-9a-f]{6}$/i.test(c.hex || '')).map(c => {
        const swatch = button(c.name, () => { colour.value = c.id; colour.dispatchEvent(new Event('change', { bubbles: true })); }, true);
        swatch.classList.add('mr-q-swatch'); swatch.setAttribute('aria-pressed', String(colour.value === c.id)); swatch.dataset.colourId = c.id;
        const sample = node('span', null, 'mr-q-swatch-sample'); sample.style.backgroundColor = c.hex; sample.setAttribute('aria-hidden', 'true'); swatch.prepend(sample); return swatch;
      }));
    }
    function filterFabrics() {
      const selected = fabric.value;
      const available = fabrics.filter(f => !f.suitableCategories?.length || f.suitableCategories.includes(category.value));
      fabric.replaceChildren(...[{ id: '', name: 'Choose a fabric reference' }, ...available.map(f => ({ id: f.id, name: f.name + (f.collectionName ? ' — ' + f.collectionName : '') }))].map(row => { const o = node('option', row.name); o.value = row.id; return o; }));
      if (available.some(f => f.id === selected)) fabric.value = selected;
      cards.replaceChildren(...available.map(row => {
        const card = button('', () => { fabric.value = row.id; syncSelected(); fabric.dispatchEvent(new Event('change', { bubbles: true })); }, true);
        card.classList.add('mr-q-fabric-card'); card.dataset.fabricId = row.id; card.setAttribute('aria-pressed', String(row.id === fabric.value));
        const value = row.images?.[0] || row.image, image = typeof value === 'string' ? { src: value } : value;
        if (image && typeof image.src === 'string' && image.src.startsWith('/')) { const img = node('img'); img.src = image.src; img.alt = image.alt || row.name + ' fabric reference'; img.loading = 'lazy'; img.width = image.width || 180; img.height = image.height || 120; card.append(img); }
        card.append(node('strong', row.name), node('span', row.collectionName || 'Fabric reference'), node('span', 'Availability and quotation require confirmation.'));
        const option = node('div', null, 'mr-q-fabric-option');
        const information = button('Fabric Information', () => fabricInformation(row), true);
        information.classList.add('mr-q-fabric-information'); information.dataset.fabricInformation = row.id;
        information.setAttribute('aria-label', 'About ' + row.name + (row.collectionName ? ' — ' + row.collectionName : ''));
        option.append(card, information); return option;
      }));
      syncSelected();
    }
    function syncChoice() { selections.hidden = choice.value !== 'select'; fabric.required = choice.value === 'select'; }
    category.addEventListener('change', filterFabrics); fabric.addEventListener('change', syncSelected);
    colour.addEventListener('change', () => swatches.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.colourId === colour.value))));
    choice.addEventListener('change', syncChoice); filterFabrics(); syncChoice();
    return () => ({ choice: choice.value, ...(choice.value === 'select' ? { id: fabric.value, ...(pattern.value ? { patternId: pattern.value } : {}), ...(colour.value ? { colourId: colour.value } : {}) } : {}) });
  }

  function serviceFields(parent, item) {
    const service = catalogue.services.find(s => s.id === item.kind);
    const garment = field(parent, 'Garment', 'select', item.categoryId, { choices: service.garments });
    const fabricChoice = field(parent, 'Garment fabric / material', 'select', item.serviceFabric?.choice || 'unknown', { choices: [{ id: 'unknown', name: 'Not Sure — assess the material' }, { id: 'known', name: 'Choose a known fabric reference' }] });
    const serviceFabric = field(parent, 'Known fabric reference', 'select', item.serviceFabric?.id || '', { choices: [{ id: '', name: 'Choose a reference' }, ...catalogue.fabrics, ...(catalogue.educationalFabrics || []).filter(row => !catalogue.fabrics.some(f => f.id === row.id))] });
    const materialDescription = field(parent, 'Material description (optional)', 'textarea', item.serviceFabric?.description || '', { maxLength: 500 });
    function syncServiceFabric() { serviceFabric.parentElement.hidden = fabricChoice.value !== 'known'; serviceFabric.required = fabricChoice.value === 'known'; materialDescription.parentElement.hidden = fabricChoice.value !== 'unknown'; }
    fabricChoice.addEventListener('change', syncServiceFabric); syncServiceFabric();
    parent.append(paragraph('Material names are assessment references. The care label and garment inspection determine suitable work; no treatment or charge is guaranteed.'));
    let work = () => [], care = () => [];
    if (item.kind === 'alterations') work = optionChecks(parent, 'Work to assess — select all that apply', service.workOptions, item.options?.workCodes);
    care = optionChecks(parent, item.kind === 'alterations' ? 'Optional care assessment' : 'Care requirements to assess', service.careOptions, item.options?.careCodes);
    const checkFix = check(parent, 'Request Check & Fix inspection and a repair quotation', item.options?.checkFix);
    parent.append(paragraph('Inspection does not authorize repairs. Suitability, work scope and any charge need your agreement before work.'));
    if (item.kind === 'garment-care') parent.append(paragraph('Other treatments are considered only after garment and fabric assessment. Unconfirmed treatments are not guaranteed services.'));
    return () => ({ categoryId: garment.value, serviceFabric: fabricChoice.value === 'known' ? { choice: 'known', id: serviceFabric.value } : { choice: 'unknown', ...(materialDescription.value.trim() ? { description: materialDescription.value.trim() } : {}) }, options: { workCodes: work(), careCodes: care(), checkFix: checkFix.checked } });
  }

  function onsiteFields(parent, item) {
    const appointment = item.appointment || {};
    const intro = node('div', null, 'mr-q-full'); parent.append(intro);
    intro.append(paragraph(catalogue.onsite.description));
    const activities = node('details'); activities.append(node('summary', 'All seven included activities'));
    const list = node('ul'); catalogue.onsite.activities.forEach(a => list.append(node('li', a.name))); activities.append(list); intro.append(activities);
    intro.append(paragraph('One package within the reserved time. Activities are not charged separately and there is no personnel surcharge. Garment work, materials, extra hours and repeat visits require separate agreement.'));
    const purpose = field(parent, 'Appointment purpose', 'select', appointment.purpose || 'independent', { choices: [{ id: 'independent', name: 'Independent appointment' }, { id: 'custom-tailoring', name: 'Connected to a Custom Tailoring order — verification required' }, { id: 'alterations', name: 'Connected to Alterations — individual review' }, { id: 'garment-care', name: 'Connected to Garment Care — individual review' }] });
    const region = field(parent, 'Region', 'select', appointment.region || 'kigali', { choices: [{ id: 'kigali', name: 'Within Kigali' }, { id: 'outside', name: 'Outside Kigali' }] });
    const duration = field(parent, 'Reserved service duration', 'select', appointment.duration || 1, { choices: catalogue.onsite.durations.map(h => ({ id: String(h), name: h + (h === 1 ? ' hour' : ' hours') })) });
    const price = paragraph(''); price.classList.add('mr-q-full'); parent.append(price);
    const date = field(parent, 'Preferred date', 'date', appointment.date || '');
    const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'Africa/Kigali', year: 'numeric', month: '2-digit', day: '2-digit' }).format(new Date());
    if (/^\d{4}-\d{2}-\d{2}$/.test(today)) date.min = today;
    const start = field(parent, 'Preferred start time (Africa/Kigali)', 'time', appointment.startTime || '10:00', { min: '10:00', max: '15:00', step: 60 });
    const end = field(parent, 'Estimated reserved end time', 'text', ''); end.readOnly = true;
    const address = field(parent, 'Appointment address', 'textarea', appointment.address || '', { maxLength: 500 });
    const participants = field(parent, 'Expected participants', 'number', appointment.participants || 1, { min: 1, max: 9999 });
    const workload = field(parent, 'Participants, garments and expected workload', 'textarea', appointment.workload || '', { maxLength: 1000 });
    const reference = field(parent, 'Existing order reference (if applicable)', 'text', appointment.orderReference || '', { maxLength: 100 });
    const notice = paragraph('Preferences are not confirmed slots. Standard reserved service is 10:00–16:00 Africa/Kigali; travel is outside the reserved duration. Scope, workload, availability and tax treatment need confirmation. An independent appointment requires 100% of the agreed fee before attendance or dispatch.'); notice.classList.add('mr-q-full'); parent.append(notice);
    const read = () => ({ purpose: purpose.value, region: region.value, duration: Number(duration.value), ...(date.value ? { date: date.value } : {}), ...(start.value ? { startTime: start.value } : {}), ...(address.value.trim() ? { address: address.value.trim() } : {}), ...(participants.value ? { participants: Number(participants.value) } : {}), ...(workload.value.trim() ? { workload: workload.value.trim() } : {}), ...(reference.value.trim() ? { orderReference: reference.value.trim() } : {}), activities: catalogue.onsite.activities.map(a => a.id) });
    function update() {
      const hours = Number(duration.value), latest = 16 - hours;
      start.max = String(latest).padStart(2, '0') + ':00';
      const [h, m] = start.value.split(':').map(Number);
      end.value = Number.isFinite(h) && Number.isFinite(m) ? String(h + hours).padStart(2, '0') + ':' + String(m).padStart(2, '0') : '';
      const quote = engine.appointmentQuote(read(), catalogue);
      price.textContent = quote.baseFee !== null ? 'Known appointment base fee: ' + money(quote.baseFee) + '. Tax and final payable amount require confirmation.' : quote.eligibility === 'staff-verification-required' ? 'Order-linked appointment: individual quotation and staff verification required. A customer declaration does not grant a complimentary visit or confirm payment eligibility.' : 'Complete valid appointment preferences to calculate the known base fee. Final amount, availability and tax treatment require confirmation.';
    }
    [purpose, region, duration, start, reference].forEach(el => el.addEventListener('input', update)); update();
    return () => ({ appointment: read() });
  }

  function itemName(item) {
    if (item.kind === 'garment') return designById(item.designId)?.name || catalogue.categories.find(c => c.id === item.categoryId)?.name || 'Custom garment';
    return catalogue.services.find(s => s.id === item.kind)?.name || 'Service';
  }
  function itemDescription(item) {
    const parts = [];
    if (item.kind === 'garment') {
      if (item.designSource !== 'catalogue') parts.push(item.designSource === 'customer' ? 'Customer design' : 'Design advice');
      parts.push(item.fabric?.choice === 'select' ? catalogue.fabrics.find(f => f.id === item.fabric.id)?.name || 'Fabric preference' : item.fabric?.choice === 'own' ? 'Customer fabric assessment' : 'Fabric advice');
      if (item.fabric?.colourId) parts.push(catalogue.colours.find(c => c.id === item.fabric.colourId)?.name);
      if (item.fabric?.patternId) parts.push(catalogue.patterns.find(p => p.id === item.fabric.patternId)?.name);
      if (Object.keys(item.customization || {}).length) parts.push(customizationDescription(item.categoryId, item.customization));
      if (catalogue.categories.find(c => c.id === item.categoryId)?.garment === 'outfit') parts.push('Manufactured count and component quotations require staff assessment');
    } else if (item.kind === 'onsite') {
      const a = item.appointment;
      parts.push((a.region === 'outside' ? 'Outside Kigali' : 'Within Kigali') + ', ' + a.duration + ' hour(s)');
      parts.push(a.purpose === 'independent' ? 'Independent package' : 'Order-linked assessment');
    } else {
      const service = catalogue.services.find(s => s.id === item.kind);
      parts.push(service.garments.find(g => g.id === item.categoryId)?.name);
      const options = [...service.workOptions, ...service.careOptions];
      [...(item.options?.workCodes || []), ...(item.options?.careCodes || [])].forEach(id => parts.push(options.find(o => o.id === id)?.name));
      if (item.options?.checkFix) parts.push('Check & Fix inspection only');
      if (item.serviceFabric) parts.push(item.serviceFabric.choice === 'known' ? 'Material reference: ' + ([...catalogue.fabrics, ...(catalogue.educationalFabrics || [])].find(f => f.id === item.serviceFabric.id)?.name || 'Assessment reference') : 'Material: Not Sure — assessment requested' + (item.serviceFabric.description ? ' (' + item.serviceFabric.description + ')' : ''));
    }
    if (item.options?.delivery) parts.push('Delivery / collection assessment');
    if (item.kind !== 'onsite') parts.push(item.options?.priority === 'express' ? 'Express preference — feasibility and quotation required' : 'Standard preference');
    return parts.filter(Boolean).join(' · ');
  }
  function customizationDescription(categoryId, values) {
    return engine.customizationFields(categoryId, catalogue).filter(row => values?.[row.id]).map(row => row.name + ': ' + row.choices.find(choice => choice.id === values[row.id])?.name).join('; ');
  }
  function componentDescriptions(item) {
    return (item.components || []).map((component, index) => {
      const category = catalogue.categories.find(c => c.id === component.categoryId), material = catalogue.fabrics.find(f => f.id === component.fabric?.id);
      const details = ['Component ' + (index + 1) + ': ' + (category?.name || 'Clothing assessment'), 'requested units per outfit: ' + component.quantity, 'fabric: ' + (component.fabric?.choice === 'select' ? material?.name : component.fabric?.choice === 'own' ? 'customer fabric for assessment' : 'fabric advice')];
      if (component.fabric?.colourId) details.push('colour preference: ' + catalogue.colours.find(c => c.id === component.fabric.colourId)?.name);
      if (component.fabric?.patternId) details.push('pattern reference: ' + catalogue.patterns.find(p => p.id === component.fabric.patternId)?.name);
      if (Object.keys(component.customization || {}).length) details.push(customizationDescription(component.categoryId, component.customization));
      if (component.requirements) details.push('requirements: ' + component.requirements);
      details.push('component quotation and billable garment count: staff assessment required');
      return details.join(' · ');
    });
  }
  function summaryPanel(parent) {
    const summary = engine.summarizeQuotation(items, catalogue, { staging });
    const box = node('section', null, 'mr-q-summary');
    box.append(node('h3', summary.journey === 'group' ? 'Special group quotation' : 'Quotation overview'));
    if (summary.knownSubtotal > 0) box.append(paragraph('Known subtotal: ' + money(summary.knownSubtotal)));
    if (summary.discount > 0) box.append(paragraph('Staging quantity discount estimate: ' + money(summary.discount)));
    if (summary.manufacturedCountRequiresAssessment) box.append(paragraph('Manufactured count requires staff assessment. Known non-outfit manufactured quantity: ' + summary.knownGarmentQuantity + '. Outfit component quantities do not establish billable garment pieces. Automatic manufacturing quantity discounts are held pending confirmation.'));
    box.append(paragraph(summary.amount !== null ? 'Estimated amount: ' + money(summary.amount) : 'Final amount: individual quotation required. Unknown charges are not zero.'));
    if (summary.unknowns?.length) {
      const details = node('details'); details.append(node('summary', 'What still needs confirmation'));
      const list = node('ul'); summary.unknowns.forEach(t => list.append(node('li', t))); details.append(list); box.append(details);
    }
    if (summary.journey === 'group') box.append(paragraph('Your manufactured garments are retained for group assessment. Ordinary quantity discounts are not automatically applied to a group quotation. Reduce quantities to return to an ordinary quotation when applicable.'));
    parent.append(box); return summary;
  }
  function groupFields(parent) {
    const box = privateArea(group(parent, 'Group / organization requirements'));
    const definitions = [
      ['organisationName', 'Organization / group name', 'text', true, 160],
      ['organisationType', 'Organization / group type', 'text', true, 100],
      ['contactRole', 'Your role for this group', 'text', true, 160],
      ['measurementArrangements', 'Proposed measurement arrangements', 'textarea', true, 1000],
      ['garmentSpecifications', 'Garment quantities and specifications (optional)', 'textarea', false, 1000],
      ['sizeList', 'Individual sizes or measurement list (optional)', 'textarea', false, 1000],
      ['logoRequirements', 'Logo or branding requirements (optional)', 'textarea', false, 500],
      ['fabricPreference', 'Fabric and colour requirements (optional)', 'textarea', false, 500],
      ['sampleReference', 'Sample or reference link (optional)', 'url', false, 500],
      ['location', 'Group location / assessed delivery destination (optional)', 'text', false, 500],
      ['requestedCompletionDate', 'Preferred group completion date (optional)', 'date', false, 20],
      ['requirements', 'Group purpose, sizing, participants and requirements (optional)', 'textarea', false, 2000]
    ];
    definitions.forEach(([key, label, type, required, maxLength]) => {
      const input = field(box, label, type, groupDraft[key] || '', { required, maxLength });
      input.addEventListener('input', () => { groupDraft[key] = input.value; });
    });
  }
  function showBasket() {
    setView('basket', 'Review quotation'); editIndex = -1;
    if (!items.length) {
      content.append(paragraph('Your quotation is empty. Choose a garment, alteration, care assessment or on-site appointment.'));
      addAnother(content); safeView(); return;
    }
    const pricing = engine.summarizeQuotation(items, catalogue, { staging });
    const list = privateArea(node('div', null, 'mr-q-item-list'));
    items.forEach((item, index) => {
      const card = node('article', null, 'mr-q-item');
      const d = designById(item.designId);
      const image = d?.images[item.cataloguePhoto?.designId === d.id ? item.cataloguePhoto.index : 0];
      if (image) { const img = node('img'); img.src = image.thumb || image.src; img.alt = image.alt || d.name; img.loading = 'lazy'; img.width = 80; img.height = 100; card.append(img); }
      const details = node('div'); details.append(node('h3', itemName(item)), paragraph(itemDescription(item)));
      if(item.styleContext)details.append(paragraph('Style preference: '+(catalogue.categories.find(c=>c.id===item.categoryId)?.styles.find(s=>s.id===item.styleContext)?.name||'')));
      if (item.kind !== 'onsite') {
        const quantityControls = node('div', null, 'mr-q-quantity-controls');
        quantityControls.dataset.quotationItemIndex = String(index);
        const decrease = button('−', () => changeQuantity(-1), true);
        const increase = button('+', () => changeQuantity(1), true);
        decrease.setAttribute('aria-label', 'Decrease quantity for ' + itemName(item));
        increase.setAttribute('aria-label', 'Increase quantity for ' + itemName(item));
        decrease.disabled = item.quantity <= 1; increase.disabled = item.quantity >= 9999;
        const quantity = field(quantityControls, 'Quantity', 'number', item.quantity, { min: 1, max: 9999 });
        quantityControls.prepend(decrease); quantityControls.append(increase); details.append(quantityControls);
        function changeQuantity(delta) {
          quantity.value = String(item.quantity + delta);
          quantity.dispatchEvent(new Event('change'));
          const nextControls = content.querySelector('.mr-q-quantity-controls[data-quotation-item-index="' + index + '"]');
          const target = nextControls?.querySelector(delta < 0 ? 'button:first-child' : 'button:last-child');
          requestAnimationFrame(() => {
            if (currentView !== 'basket' || !target?.isConnected) return;
            (target.disabled ? nextControls.querySelector('input') : target)?.focus({ preventScroll: true });
          });
        }
        quantity.addEventListener('change', () => {
          const result = engine.validateConfiguration({ ...item, quantity: Number(quantity.value) }, catalogue, { submission: false });
          if (!result.valid) { quantity.value = String(item.quantity); announce(result.errors.join(' ')); return; }
          items[index] = result.value; persist(); showBasket();
        });
      }
      const selectedLine = cataloguePhotoLine(item);
      if (selectedLine && !item.requirements?.split('\n').includes(selectedLine)) details.append(paragraph(selectedLine));
      if (item.requirements) details.append(paragraph('Requirements: ' + item.requirements));
      componentDescriptions(item).forEach(text => details.append(paragraph(text)));
      if (item.serviceFabric) details.append(paragraph(item.serviceFabric.choice === 'known' ? 'Material reference: ' + ([...catalogue.fabrics, ...(catalogue.educationalFabrics || [])].find(f => f.id === item.serviceFabric.id)?.name || 'Assessment reference') : 'Material: Not Sure — assessment requested' + (item.serviceFabric.description ? '. ' + item.serviceFabric.description : '')));
      priceDetails(details, item, pricing.itemQuotes.find(q => q.id === item.id));
      const actions = node('div', null, 'mr-q-actions');
      actions.append(button('Edit', () => showConfiguration(item.kind, item.designId, item.categoryId, item, index), true), button('Remove', () => { items.splice(index, 1); persist(); showBasket(); announce('Item removed from quotation.'); }, true));
      if (item.kind === 'garment') actions.append(button('Add Another Colour or Fabric', () => {
        showConfiguration(item.kind, item.designId, item.categoryId, { ...item, id: uid(), quantity: 1 }, -1);
      }, true));
      details.append(actions); card.append(details); list.append(card);
    });
    content.append(list);
    const summary = summaryPanel(content);
    if (summary.journey === 'group') groupFields(content);
    addAnother(content);
    const actions = node('div', null, 'mr-q-actions');
    actions.append(button('Request Quote on WhatsApp', showWhatsApp), button('Have a Quote Here', showContact), button('Clear Quotation', () => showPopup('Clear quotation?', box => {
      box.append(paragraph('Remove every quotation item?'), button('Yes, Clear Quotation', () => { items = []; groupDraft = {}; persist(); closePopup(); showBasket(); announce('quotation was cleared.'); }));
    }), true));
    content.append(actions);
    if (summary.journey !== 'group') safeView();
  }
  function addAnother(parent) {
    const details = node('details', null, 'mr-q-add-another'); details.append(node('summary', 'Add Another Garment or Service'));
    const actions = node('div', null, 'mr-q-actions');
    [['garment', 'Custom garment'], ['alterations', 'Alterations & Repairs'], ['garment-care', 'Garment Care'], ['onsite', 'On-site Service']].forEach(([kind, label]) => actions.append(button(label, () => showConfiguration(kind), true)));
    details.append(actions); parent.append(details);
  }

  function draftText() {
    const lines = ['Hello Mr Sewing Fashion. I would like a quotation for:'];
    items.forEach((item, i) => {
      lines.push((i + 1) + '. ' + itemName(item) + ' × ' + item.quantity, itemDescription(item));
      if(item.styleContext)lines.push('Style preference: '+(catalogue.categories.find(c=>c.id===item.categoryId)?.styles.find(s=>s.id===item.styleContext)?.name||''));
      if (item.designId) lines.push(new URL(designById(item.designId).route, 'https://mrsewingfashion.com').href);
      const selectedLine = cataloguePhotoLine(item);
      if (selectedLine && !item.requirements?.split('\n').includes(selectedLine)) lines.push(selectedLine);
      if (item.requirements) lines.push('Requirements: ' + item.requirements);
      componentDescriptions(item).forEach(text => lines.push(text));
      if (item.kind === 'onsite') {
        const a = item.appointment;
        if (a.date || a.startTime) lines.push('Preferred: ' + (a.date || 'date to discuss') + ' ' + (a.startTime || '') + ' Africa/Kigali');
        if (a.address) lines.push('Address: ' + a.address);
        if (a.participants) lines.push('Participants: ' + a.participants);
        if (a.workload) lines.push('Workload: ' + a.workload);
        if (a.orderReference) lines.push('Order reference for staff verification: ' + a.orderReference);
      }
    });
    if (groupDraft.organisationName) lines.push('Organization / group: ' + groupDraft.organisationName);
    if (groupDraft.organisationType) lines.push('Group type: ' + groupDraft.organisationType);
    if (groupDraft.contactRole) lines.push('Contact role: ' + groupDraft.contactRole);
    if (groupDraft.measurementArrangements) lines.push('Measurement arrangements: ' + groupDraft.measurementArrangements);
    if (groupDraft.requestedCompletionDate) lines.push('Preferred group completion: ' + groupDraft.requestedCompletionDate);
    [['garmentSpecifications', 'Garment quantities/specifications'], ['sizeList', 'Individual sizes'], ['logoRequirements', 'Logo requirements'], ['fabricPreference', 'Fabric/colours'], ['sampleReference', 'Sample reference'], ['location', 'Group location']].forEach(([key, label]) => { if (groupDraft[key]) lines.push(label + ': ' + groupDraft[key]); });
    if (groupDraft.requirements) lines.push('Group requirements: ' + groupDraft.requirements);
    const summary = engine.summarizeQuotation(items, catalogue, { staging });
    if (summary.knownSubtotal > 0) lines.push('Known subtotal for review: ' + money(summary.knownSubtotal));
    if (summary.manufacturedCountRequiresAssessment) lines.push('Manufactured count requires staff assessment. Known non-outfit manufactured quantity: ' + summary.knownGarmentQuantity + '. Automatic manufacturing quantity discounts are held pending outfit counting and component pricing confirmation.');
    if (items.some(item => item.kind !== 'onsite' && item.options?.priority === 'express')) lines.push(expressAssessmentNotice);
    lines.push('Final amount: individual quotation required; unknown charges are not zero.');
    lines.push('Please confirm scope, suitability, availability, tax, full quotation and applicable payment conditions. This is an enquiry, not a confirmed order or appointment.');
    return lines.join('\n');
  }
  function termsControls(parent) {
    const row = node('div', null, 'mr-q-legal');
    row.append(button('Read Current Terms & Conditions', event => {
      const trigger = event.currentTarget;
      if (window.MrTermsReader?.open) window.MrTermsReader.open({ trigger });
      else showPopup('Terms Reader', box => { box.append(paragraph('The Terms reader is unavailable. Please retry after reloading this page. Your quotation items remain available.')); });
    }, true));
    const privacy = node('a', 'Read Privacy Policy'); privacy.href = '/privacy-policy/'; privacy.target = '_blank'; privacy.rel = 'noopener'; row.append(privacy);
    const accepted = check(row, 'I have read and agree to the current Terms & Conditions and Privacy Policy.'); accepted.required = true; accepted.dataset.termsConsent=''; window.MrTermsConsent?.bind(accepted);
    parent.append(row); return accepted;
  }
  function showWhatsApp() {
    setView('whatsapp', 'Request Quote on WhatsApp');
    const form = privateArea(node('form', null, 'mr-q-form'));
    const message = field(form, 'Review and edit your message', 'textarea', draftText(), { required: true, maxLength: 16000 }); message.rows = 14;
    form.append(paragraph('This opens an editable WhatsApp draft. Nothing is sent until you choose Send in WhatsApp. Photographs are not attached automatically.'));
    const agreement = termsControls(form), error = errorsAt(form);
    form.append(button('Open WhatsApp Draft', () => form.requestSubmit()), button('Review quotation', showBasket, true));
    form.addEventListener('submit', event => {
      event.preventDefault(); if (!form.reportValidity() || !agreement.checked) return;
      try { window.MrTermsConsent.acceptance(agreement); } catch (failure) { showErrors(error,[failure.message]); return; }
      const text = message.value.trim();
      if (encodeURIComponent(text).length > 6000) { showErrors(error, ['This draft is too long for a reliable WhatsApp link. Copy the reviewed message manually into WhatsApp, or use Have a Quote Here.']); return; }
      const url = 'https://wa.me/' + catalogue.contacts.whatsappDigits + '?text=' + encodeURIComponent(text);
      const opened = window.open(url, '_blank', 'noopener,noreferrer');
      // Browsers may return null for a successful noopener window. Always leave
      // an explicit reviewed link without claiming the app opened or sent.
      error.replaceChildren();
      const link = node('a', 'Continue to your WhatsApp draft'); link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; error.append(link);
      window.MrEnquiryMeasurement?.whatsappClick(event);
    }); content.append(form);
  }

  function markUncertain(reference) {
    uncertainSubmission = { requestId: requestId || uid(), ...(typeof reference === 'string' && /^[A-Za-z0-9_-]{1,80}$/.test(reference) ? { reference } : {}) };
    try { sessionStorage.setItem(submissionStateKey, JSON.stringify(uncertainSubmission)); } catch {}
  }
  function uncertainNotice(parent) {
    const notice = node('section', null, 'mr-q-summary mr-q-submission-uncertain');
    notice.setAttribute('role', 'status');
    notice.append(node('h3', 'Submission needs staff confirmation'), paragraph('Acceptance could not be confirmed. Your current quotation and entered fields are preserved. To avoid duplicate enquiries, further submission is paused. Contact the team before starting another request.'));
    if (uncertainSubmission?.reference) notice.append(paragraph('Support reference: ' + uncertainSubmission.reference));
    const call = node('a', 'Call Us for Quotation Assistance', 'mr-q-button mr-q-secondary'); call.href = 'tel:' + catalogue.contacts.telephone; notice.append(call); parent.append(notice);
  }
  function showContact() {
    if (!items.length) { showBasket(); return; }
    setView('contact', 'Have a Quote Here');
    const form = privateArea(node('form', null, 'mr-q-form'));
    form.id = 'mrUniversalQuoteForm';
    form.dataset.universalQuotationForm = ''; form.dataset.quotationForm = ''; form.dataset.kind = 'quotation'; form.noValidate = true;
    const inputs = {}, error = errorsAt(form), fields = node('div', null, 'mr-q-grid');
    if (items.some(item => item.kind !== 'onsite' && item.options?.priority === 'express')) form.append(paragraph(expressAssessmentNotice));
    form.append(fields);
    const definitions = [
      ['Full Name', 'Full name', 'text', true, 'name'], ['Phone Number', 'Phone / WhatsApp number', 'tel', true, 'tel'],
      ['Email Address', 'Email address (optional)', 'email', false, 'email'], ['Country', 'Country', 'text', true, 'country-name'],
      ['Delivery Location / Address', 'Delivery / collection location (optional)', 'textarea', false, 'street-address'],
      ['Requested Completion Date', 'Preferred garment completion date (optional)', 'date', false, 'off'],
      ['Requested Completion Time', 'Preferred garment completion time (optional, Africa/Kigali)', 'time', false, 'off'],
      ['Customer Message', 'Remaining requirements / message (optional)', 'textarea', false, 'off']
    ];
    definitions.forEach(([name, label, type, required, autocomplete]) => {
      const maxLength = { 'Full Name': 160, 'Phone Number': 40, 'Email Address': 254, Country: 160, 'Customer Message': 4000, 'Delivery Location / Address': 500 }[name] || 200;
      inputs[name] = field(fields, label, type, contactDraft[name] || (name === 'Country' ? 'Rwanda' : ''), { name, required, autocomplete, maxLength });
      inputs[name].addEventListener('input', () => { contactDraft[name] = inputs[name].value; });
    });
    form.append(paragraph('Dates are preferences subject to feasibility and confirmation. For appointments, complete the preferred date, time and address by editing the appointment in quotation.'));
    const summary = summaryPanel(form); if (summary.journey === 'group') groupFields(form);
    const review = node('details', null, 'mr-q-review'); review.open = true; review.append(node('summary', 'Review quotation items'));
    items.forEach(item => review.append(node('h3', itemName(item) + ' × ' + item.quantity), paragraph(itemDescription(item)))); form.append(review);
    const honeypot = field(form, 'Leave this field blank', 'text', '', { name: 'botcheck', autocomplete: 'off' }); honeypot.parentElement.className = 'mr-q-honeypot'; honeypot.tabIndex = -1;
    const agreement = termsControls(form);
    const submit = button('Submit Quotation Request for Review', () => form.requestSubmit());
    if (uncertainSubmission) { submit.disabled = true; uncertainNotice(form); }
    const back = button('Review quotation', () => { remember(); showBasket(); }, true);
    const status = paragraph(''); status.setAttribute('role', 'status');
    form.append(status, submit, back); content.append(form);
    supportEvent('request_step_completed', { service: quotationService(), step: 1, publicAction: 'quotation_review' });
    function remember() { Object.entries(inputs).forEach(([name, input]) => { contactDraft[name] = input.value; }); }
    form.addEventListener('submit', async event => {
      event.preventDefault(); if (busy || uncertainSubmission) return;
      remember(); if (!form.reportValidity() || !agreement.checked) return;
      try { window.MrTermsConsent.acceptance(agreement); } catch (failure) { showErrors(error,[failure.message]); return; }
      const validations = items.map(item => engine.validateConfiguration(item, catalogue, { submission: true }));
      const errors = validations.flatMap((validation, i) => validation.valid ? [] : validation.errors.map(t => 'Item ' + (i + 1) + ': ' + t));
      const requestedDate = inputs['Requested Completion Date'].value, requestedTime = inputs['Requested Completion Time'].value;
      if (!!requestedDate !== !!requestedTime) errors.push('Provide both the preferred completion date and time, or leave both empty.');
      if (errors.length) { showErrors(error, errors); return; }
      const values = {};
      Object.entries(inputs).forEach(([name, input]) => { if (input.value.trim()) values[name] = input.value.trim(); });
      if (requestedDate) values['Requested Completion Time Zone'] = 'Africa/Kigali (UTC+02:00)';
      const body = { universalQuotation: { version: 1, items: validations.map(v => v.value) }, fields: values, termsAccepted: window.MrTermsConsent.acceptance(agreement), botcheck: honeypot.value };
      if (summary.journey === 'group') body.groupDetails = Object.fromEntries(Object.entries(groupDraft).filter(([, value]) => value.trim()).map(([key, value]) => [key, value.trim()]));
      const key = JSON.stringify(body);
      if (requestKey !== key) { requestKey = key; requestId = uid(); }
      body.requestId = requestId;
      const encodedBody = JSON.stringify(body);
      if (new TextEncoder().encode(encodedBody).length > 30000) { showErrors(error, ['This request is too long for the enquiry service. Shorten written requirements or contact us for assistance. All quotation items and fields are preserved.']); return; }
      busy = true; submit.disabled = true; back.disabled = true; form.setAttribute('aria-busy', 'true'); status.textContent = 'Submitting your quotation request for review…'; error.replaceChildren();
      const disabled = [...form.querySelectorAll('input,select,textarea,button')].map(input => ({ input, previous: input.disabled }));
      disabled.forEach(({ input }) => { input.disabled = true; });
      const controller = new AbortController(), timeout = setTimeout(() => controller.abort(), 25000);
      // A tab may disappear while the provider accepts the request. Retain only
      // the random request token before transport, never private payload data.
      markUncertain();
      try {
        const endpoint = window.MrPublicAPI?.url(catalogue.api.endpoint) || catalogue.api.endpoint;
        const response = await fetch(endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: encodedBody, signal: controller.signal });
        const result = await response.json();
        if (!response.ok || result.success !== true || typeof result.reference !== 'string' || !result.reference.trim()) {
          const failure = Error(result.error || 'Provider acceptance could not be confirmed.');
          failure.retryAllowed = result.retryAllowed === true && ['SUBMISSION_REJECTED', 'SUBMISSION_NOT_SENT'].includes(result.code);
          failure.supportReference = result.reference;
          if(result.termsReviewRequired)window.MrTermsConsent.reset(agreement);
          throw failure;
        }
        const service = quotationService();
        window.MrEnquiryMeasurement?.providerAccepted(form, 'quotation', service, { inline: true });
        contactDraft = {}; groupDraft = {}; items = []; persist(); requestKey = ''; requestId = '';
        uncertainSubmission = null;
        try { sessionStorage.removeItem(submissionStateKey); } catch {}
        showSuccess(result);
      } catch (failure) {
        supportEvent('request_submission_failed', { service: quotationService() });
        status.textContent = '';
        if (failure.retryAllowed === true) {
          uncertainSubmission = null;
          try { sessionStorage.removeItem(submissionStateKey); } catch {}
          showErrors(error, [failure.message || 'The provider rejected this request. Your information is preserved; you can retry.']);
        } else {
          markUncertain(failure.supportReference);
          showErrors(error, ['Acceptance could not be confirmed. Your information is preserved. Contact the team before another submission to avoid a duplicate enquiry.']);
          uncertainNotice(form);
        }
      } finally {
        clearTimeout(timeout); busy = false; disabled.forEach(({ input, previous }) => { input.disabled = previous; }); submit.disabled = !!uncertainSubmission; back.disabled = false; form.removeAttribute('aria-busy');
      }
    });
  }
  function showSuccess(result) {
    setView('success', 'Quotation Request Accepted for Review');
    const confirmation = node('section', null, 'mr-q-success'); confirmation.tabIndex = -1;
    confirmation.append(node('h3', 'Reference: ' + result.reference), paragraph('Thank you. Your quotation request has been submitted for review. Mr Sewing Fashion will review your requirements and contact you. This does not confirm a final quotation, production order or appointment.'), paragraph('Requested priorities and dates remain preferences requiring team confirmation.'));
    const quotation = result.quotation;
    if (quotation?.knownSubtotal > 0) confirmation.append(paragraph('Known subtotal for review: ' + money(quotation.knownSubtotal)));
    confirmation.append(paragraph('Payment awaits confirmation of the agreed amount, tax treatment and verified payment details.'));
    const pay = button('Pay Now', () => {}); pay.disabled = true; pay.setAttribute('aria-describedby', 'mrQuotationPaymentReason');
    const reason = paragraph(catalogue.payment.reason); reason.id = 'mrQuotationPaymentReason';
    const call = node('a', 'Call Us for Payment Assistance', 'mr-q-button mr-q-secondary'); call.href = 'tel:' + catalogue.contacts.telephone;
    confirmation.append(pay, reason, call, button('Payment Information', () => showPopup('Payment Awaits Confirmation', box => {
      privateArea(box);
      box.append(paragraph(catalogue.payment.reason), paragraph('Bank Transfer, MobileMoney and MoMo Merchant Code channels are unavailable until approved recipient details and your final payable amount are verified. No gateway or payment collection is active.'));
      ['Bank Transfer', 'MobileMoney', 'MoMo Merchant Code'].forEach(name => { const method = button(name + ' — awaiting configuration', () => {}); method.disabled = true; box.append(method); });
      box.append(paragraph('For accepted enquiry reference ' + result.reference + ': after verified payment instructions and actual payment, send proof manually through the official WhatsApp contact and include this reference. Do not send PINs or passwords. A screenshot or customer payment declaration is not verified receipt; staff must verify actual receipt. This enquiry reference does not confirm a paid order or appointment.'));
      const proof = button('Send Payment Proof on WhatsApp — awaiting verified instructions', () => {}, true); proof.disabled = true;
      box.append(proof, paragraph('Payment proof handover stays disabled until the team confirms the quotation, applicable payment conditions and verified instructions. No proof is uploaded, stored or marked as paid by this website.'));
    }), true));
    content.append(confirmation); confirmation.focus({ preventScroll: true }); safeView();
  }

  window.addEventListener('popstate', () => {
    if (closingHistory) { closingHistory = false; token = null; return; }
    if (dialog?.open && history.state?.mrQuotation !== token && !window.MrTermsReader?.isOpen?.()) closeDialog(true);
  });
  window.addEventListener('storage', event => {
    if (event.key !== storageKey) return;
    const restored = restore();
    if (!engine) { badge.textContent = 'quotation (' + restored.length + ')'; return; }
    if (dialog?.open) { foreignRecovery = restored; announce('Your quotation changed in another tab. Your current form is preserved; reopen quotation to review those changes.'); return; }
    items = engine.recoverableQuotation(restored, catalogue); updateCount();
  });
  return Object.freeze({ open });
}
