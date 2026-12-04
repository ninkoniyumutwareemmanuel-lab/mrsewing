/* Shared, on-demand quotation UI. Recovery contains validated catalogue IDs and
 * choices only. Contact, schedule, address and free text stay in memory. */
const scope = document.querySelector('body[data-universal-quotation], main[data-universal-quotation]');
if (scope) initialiseQuotation();

function initialiseQuotation() {
  'use strict';
  const storageKey = 'mrsewing.quotation.v1';
  const expressAssessmentNotice = 'Express is a preference for staff assessment. Availability, applicable estimated charges, final pricing and completion deadlines require team confirmation before acceptance or payment.';
  const hostname = location.hostname;
  const staging = ['localhost', '127.0.0.1'].includes(hostname) || hostname.endsWith('.mrsewing-staging.pages.dev') && hostname !== 'main.mrsewing-staging.pages.dev';
  let catalogue, engine, loading, dialog, content, title, opener, position, token, contactCall, contactWhatsApp, consentFooter;
  let closingHistory = false, items = [], currentView, editIndex = -1, busy = false;
  let contactDraft = {}, groupDraft = {}, requestKey = '', requestId = '';
  let popup = null, foreignRecovery = null, announcementTimer;
  let movedConsent = null, consentParent = null, consentNext = null, consentScheduled = false;
  const uid = () => crypto.randomUUID();
  // Reuse the existing first-party contract. The central controller retains
  // consent, private-DOM, URL, staging and vendor-transport safeguards.
  function supportEvent(eventName, { service, fabricPreference, step } = {}) {
    if (!['design_view', 'design_selection', 'fabric_selection', 'request_started', 'request_step_completed', 'request_submission_failed'].includes(eventName)) return;
    try {
      const detail = { eventName, eventId: uid() };
      if (['custom-tailoring', 'alterations', 'garment-care', 'mobile-fitting'].includes(service)) detail.service = service;
      if (['choose', 'advice', 'own'].includes(fabricPreference)) detail.fabricPreference = fabricPreference;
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
  const badge = button('My Quotation (' + recovered.length + ')', () => open('basket'));
  badge.className = 'mr-quotation-launcher';
  badge.setAttribute('aria-haspopup', 'dialog');
  document.body.append(badge);
  const announcement = node('div', '', 'mr-q-announcement');
  announcement.setAttribute('role', 'status');
  announcement.setAttribute('aria-live', 'polite');
  document.body.append(announcement);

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
  function updateCount() { badge.textContent = 'My Quotation (' + items.length + ')'; }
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
    const basket = button('My Quotation', () => { if (!busy && catalogue) showBasket(); }, true);
    contacts.append(contactCall, contactWhatsApp, basket); header.append(contacts);
    if (catalogue) contactCall.href = 'tel:' + catalogue.contacts.telephone;
    content = node('div', null, 'mr-q-content');
    consentFooter = node('footer', null, 'mr-q-consent-footer'); consentFooter.hidden = true;
    dialog.append(header, content, consentFooter); document.body.append(dialog);
    dialog.addEventListener('cancel', event => { event.preventDefault(); closeDialog(); });
    dialog.addEventListener('click', event => { if (event.target === dialog && !busy) closeDialog(); });
  }
  function setView(name, heading) {
    currentView = name; title.textContent = heading; content.replaceChildren();
    content.scrollTop = 0;
    requestAnimationFrame(() => { if (dialog.open && currentView === name) title.focus({ preventScroll: true }); });
  }
  function closePopup() {
    if (!popup) return;
    const old = popup; popup = null;
    if (old.open) old.close(); old.remove();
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
    setView('loading', 'My Quotation'); content.append(paragraph('Loading quotation options…'));
    try {
      await load();
      if (!dialog.open) return;
      if (foreignRecovery) { items = engine.recoverableQuotation(foreignRecovery, catalogue); foreignRecovery = null; updateCount(); }
      if (kind === 'view') showViewer(id);
      else if (kind === 'basket') showBasket();
      else showConfiguration(kind === 'design' ? 'garment' : kind, id, categoryId);
    } catch (error) {
      setView('error', 'Quotation options unavailable');
      content.append(paragraph(error.message), button('Try Again', () => open(kind, id, trigger, categoryId)));
    }
  }
  function showPopup(heading, build) {
    closePopup();
    popup = node('dialog', null, 'mr-q-popup');
    const current = popup;
    const h = node('h3', heading); h.id = 'mrQuotationPopupTitle';
    current.setAttribute('aria-labelledby', h.id);
    current.append(h); build(current);
    current.append(button('Close', closePopup, true));
    current.addEventListener('cancel', event => { event.preventDefault(); closePopup(); });
    document.body.append(current); current.showModal();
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
    return catalogue.designs.find(d => d.id === canonical);
  }
  function field(parent, label, type = 'text', value = '', options = {}) {
    const wrap = node('label', null, 'mr-q-field');
    const caption = node('span', label); wrap.append(caption);
    const input = node(type === 'textarea' ? 'textarea' : type === 'select' ? 'select' : 'input');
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

  function showViewer(id) {
    const design = designById(id);
    if (!design) { setView('viewer', 'Design unavailable'); content.append(paragraph('Please select a published design or ask for design advice.')); return; }
    setView('viewer', design.name);
    const layout = node('div', null, 'mr-q-viewer');
    const frame = node('div', null, 'mr-q-photo-frame'), photo = node('img');
    photo.draggable = false; frame.append(photo); layout.append(frame);
    const details = node('div', null, 'mr-q-viewer-details');
    const controls = node('div', null, 'mr-q-image-controls');
    const count = node('span'); count.setAttribute('aria-live', 'polite');
    let index = 0, zoom = false, startX = null;
    function paint() {
      const image = design.images[index];
      photo.src = image.src; photo.alt = image.alt || design.name;
      photo.width = image.width || 600; photo.height = image.height || 800;
      photo.style.objectPosition = image.position || 'center';
      count.textContent = (index + 1) + ' of ' + design.images.length;
      zoom = false; frame.classList.remove('mr-q-zoomed'); zoomButton.setAttribute('aria-pressed', 'false'); zoomButton.textContent = 'Zoom image';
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
    frame.tabIndex = 0;
    frame.addEventListener('keydown', event => {
      if (design.images.length > 1 && ['ArrowLeft', 'ArrowRight'].includes(event.key)) {
        event.preventDefault(); index = (index + (event.key === 'ArrowLeft' ? -1 : 1) + design.images.length) % design.images.length; paint();
      }
    });
    details.append(controls, zoomButton, paragraph(design.description), paragraph(design.workmanshipLabel), paragraph(design.availability), button('Request This Design', () => showConfiguration('garment', id)));
    details.append(paragraph('Viewing this reference does not add it to your quotation.'));
    layout.append(details); content.append(layout);
    if (design.images.length) paint(); else { photo.remove(); frame.append(paragraph('Ask us about this design.')); controls.hidden = true; zoomButton.hidden = true; }
    supportEvent('design_view', { service: 'custom-tailoring' });
  }

  function showConfiguration(kind, designId, categoryId, existing, index = -1) {
    if (!['garment', 'alterations', 'garment-care', 'onsite'].includes(kind)) kind = 'garment';
    editIndex = index;
    const design = designById(designId || existing?.designId);
    const item = existing ? structuredClone(existing) : {
      id: uid(), kind, quantity: 1, options: { priority: 'standard', workCodes: [], careCodes: [], checkFix: false, washing: false, delivery: false },
      ...(kind === 'garment' ? { categoryId: categoryId || design?.categoryIds[0] || catalogue.categories[0]?.id, designSource: design ? 'catalogue' : 'advice', ...(design ? { designId: design.id } : {}), fabric: { choice: 'advice' } } : {}),
      ...(['alterations', 'garment-care'].includes(kind) ? { categoryId: 'suit' } : {}),
      ...(kind === 'onsite' ? { appointment: { purpose: 'independent', region: 'kigali', duration: 1, activities: catalogue.onsite.activities.map(a => a.id) } } : {})
    };
    const serviceName = kind === 'garment' ? 'Configure Your Garment' : catalogue.services.find(s => s.id === kind)?.name || 'On-site Service';
    setView('configuration', serviceName);
    const form = privateArea(node('form', null, 'mr-q-form')); form.noValidate = true;
    const error = errorsAt(form), controls = node('div', null, 'mr-q-grid');
    form.append(controls);
    let readMain;
    if (kind === 'garment') readMain = garmentFields(controls, item);
    else if (kind === 'onsite') readMain = onsiteFields(controls, item);
    else readMain = serviceFields(controls, item);
    let quantity;
    if (kind !== 'onsite') quantity = field(controls, 'Quantity', 'number', item.quantity, { min: 1, max: 9999, required: true });
    const priority = kind !== 'onsite' ? field(controls, 'Service priority', 'select', item.options?.priority || 'standard', { choices: [{ id: 'standard', name: 'Standard — completion subject to confirmation' }, { id: 'express', name: 'Express — feasibility and quotation required' }] }) : null;
    if (['alterations', 'garment-care'].includes(kind)) {
      const expressNotice = paragraph(expressAssessmentNotice); expressNotice.classList.add('mr-q-full');
      const syncPriorityNotice = () => { expressNotice.hidden = priority.value !== 'express'; };
      priority.addEventListener('change', syncPriorityNotice); syncPriorityNotice(); controls.append(expressNotice);
    }
    const delivery = kind !== 'onsite' ? check(controls, 'Request delivery / collection assessment', item.options?.delivery) : null;
    const requirements = field(form, ['alterations', 'garment-care'].includes(kind) ? 'Garment condition, affected areas and desired result' : 'Additional requirements (optional)', 'textarea', item.requirements || '', { maxLength: 4000 });
    form.append(paragraph('Availability, suitability, charges and completion are confirmed after review. No work or payment is authorized by adding an item.'));
    const actions = node('div', null, 'mr-q-actions');
    const save = button(index >= 0 ? 'Save Changes to My Quotation' : 'Add to My Quotation', () => form.requestSubmit());
    actions.append(save, button('My Quotation', showBasket, true)); form.append(actions);
    form.addEventListener('submit', event => {
      event.preventDefault();
      if (!form.reportValidity()) return;
      const result = readMain();
      const draft = { ...item, ...result, quantity: quantity ? Number(quantity.value) : 1, requirements: requirements.value.trim(), options: { ...item.options, ...result.options, ...(priority ? { priority: priority.value } : {}), ...(delivery ? { delivery: delivery.checked } : {}) } };
      if (draft.designSource !== 'catalogue') delete draft.designId;
      const validation = engine.validateConfiguration(draft, catalogue, { submission: false });
      if (!validation.valid) { showErrors(error, validation.errors); return; }
      if (index < 0 && items.length >= 50) { showErrors(error, ['This quotation already contains 50 items. Update existing quantities or contact us for a larger quotation.']); return; }
      if (index >= 0) items[index] = validation.value; else items.push(validation.value);
      persist(); closeDialog(); announce(index >= 0 ? 'Your quotation item was updated.' : 'Added to My Quotation. Continue browsing or open your quotation.');
      if (index < 0 && validation.value.kind === 'garment') {
        supportEvent('design_selection', { service: 'custom-tailoring' });
        supportEvent('fabric_selection', { service: 'custom-tailoring', fabricPreference: validation.value.fabric.choice === 'select' ? 'choose' : validation.value.fabric.choice });
      }
    });
    content.append(form);
  }

  function garmentFields(parent, item) {
    const category = field(parent, 'Clothing category', 'select', item.categoryId, { choices: catalogue.categories, required: true });
    const groupOrder = check(parent, 'This is an organization or group order requiring special assessment', item.options?.groupOrder || item.categoryId === 'uniforms-group-orders');
    const source = field(parent, 'Design source', 'select', item.designSource, { choices: [{ id: 'catalogue', name: 'Choose a website design reference' }, { id: 'customer', name: 'I have my own design' }, { id: 'advice', name: 'I would like design advice' }] });
    const designWrap = node('div', null, 'mr-q-full'); parent.append(designWrap);
    const design = field(designWrap, 'Design reference', 'select', item.designId, { choices: [] });
    const preview = node('div', null, 'mr-q-selection-preview'); designWrap.append(preview);
    const customerNote = paragraph('Describe your design below. No photograph or upload is required; reference images can be discussed manually with the team.'); parent.append(customerNote);
    function fillDesigns() {
      const selected = design.value || item.designId;
      const choices = catalogue.designs.filter(d => d.categoryIds.includes(category.value));
      design.replaceChildren(...choices.map(d => { const o = node('option', d.name); o.value = d.id; return o; }));
      if (choices.some(d => d.id === selected)) design.value = selected;
      if (!choices.length && source.value === 'catalogue') source.value = 'advice';
      syncDesign();
    }
    function syncDesign() {
      designWrap.hidden = source.value !== 'catalogue'; design.required = source.value === 'catalogue';
      customerNote.hidden = source.value !== 'customer'; preview.replaceChildren();
      const d = designById(design.value);
      if (source.value === 'catalogue' && d?.images[0]) {
        const img = node('img'); img.src = d.images[0].thumb || d.images[0].src; img.alt = d.images[0].alt || d.name; img.width = 90; img.height = 110;
        preview.append(img, paragraph(d.name));
      }
    }
    category.addEventListener('change', fillDesigns); source.addEventListener('change', syncDesign); design.addEventListener('change', syncDesign); fillDesigns();
    const fabricArea = group(parent, 'Fabric preference'); fabricArea.classList.add('mr-q-full');
    const fabricChoice = field(fabricArea, 'How would you like to choose fabric?', 'select', item.fabric?.choice || 'advice', { choices: [{ id: 'select', name: 'Choose a catalogue preference' }, { id: 'advice', name: 'I would like fabric advice' }, { id: 'own', name: 'I will provide fabric for assessment' }] });
    const selections = node('div', null, 'mr-q-grid'); fabricArea.append(selections);
    const fabrics = catalogue.fabrics.filter(f => f.selectable === true);
    const fabric = field(selections, 'Fabric reference', 'select', item.fabric?.id || '', { choices: [{ id: '', name: 'Choose a fabric reference' }, ...fabrics.map(f => ({ id: f.id, name: f.name + (f.collectionName ? ' — ' + f.collectionName : '') }))] });
    function filterFabrics() {
      const chosen = fabric.value;
      const available = fabrics.filter(f => !f.suitableCategories?.length || f.suitableCategories.includes(category.value));
      fabric.replaceChildren(...[{ id: '', name: 'Choose a fabric reference' }, ...available.map(f => ({ id: f.id, name: f.name + (f.collectionName ? ' — ' + f.collectionName : '') }))].map(row => { const option = node('option', row.name); option.value = row.id; return option; }));
      if (available.some(f => f.id === chosen)) fabric.value = chosen;
      if (category.value === 'uniforms-group-orders') groupOrder.checked = true;
    }
    category.addEventListener('change', filterFabrics); filterFabrics();
    const colour = field(selections, 'Illustrative colour preference (optional)', 'select', item.fabric?.colourId || '', { choices: [{ id: '', name: 'Discuss colours with the team' }, ...catalogue.colours] });
    const pattern = field(selections, 'Appearance preference (optional)', 'select', item.fabric?.patternId || '', { choices: [{ id: '', name: 'Discuss appearance with the team' }, ...catalogue.patterns] });
    selections.append(button('About This Fabric', () => {
      const row = fabrics.find(f => f.id === fabric.value);
      showPopup(row?.name || 'About Fabric Preferences', box => {
        box.append(paragraph(row?.description || 'Choose a fabric reference to read its source information.'), paragraph('A preference does not confirm composition, colour stock, commercial tier, suitability or availability. The team will confirm the actual fabric and quotation.'));
        if (row?.collectionName) box.append(paragraph('Reference collection: ' + row.collectionName));
        if (typeof row?.collectionInformation === 'string' && row.collectionInformation) box.append(paragraph(row.collectionInformation));
        for (const [key, label] of [['family', 'Fabric family'], ['composition', 'Composition'], ['construction', 'Construction'], ['appearance', 'Appearance'], ['commercialTier', 'Commercial tier']]) {
          if (typeof row?.[key] === 'string' && row[key] && row[key] !== 'unverified') box.append(paragraph(label + ': ' + row[key]));
        }
        if (row?.legacyTier !== null && row?.legacyTier !== undefined) box.append(paragraph('Legacy reference tier: ' + row.legacyTier + '. This does not establish a Standard or Top Tier mapping.'));
        const categories = row?.suitableCategories?.map(id => catalogue.categories.find(c => c.id === id)?.name).filter(Boolean);
        if (categories?.length) box.append(paragraph('Recorded category suitability: ' + categories.join(', ')));
        if (!row?.composition || !row?.commercialTier || !categories?.length) box.append(paragraph('Composition, commercial tier and suitability require confirmation wherever the source record does not establish them.'));
        if (row?.availability) box.append(paragraph('Availability: ' + row.availability));
      });
    }, true));
    const fabricNote = paragraph('Fabric references and colours express preferences. Patterned & Special fabrics require availability, sourcing and individual quotation; appearance does not determine material or commercial tier.'); fabricArea.append(fabricNote);
    function syncFabric() { selections.hidden = fabricChoice.value !== 'select'; fabric.required = fabricChoice.value === 'select'; }
    fabricChoice.addEventListener('change', syncFabric); syncFabric();
    return () => ({ categoryId: category.value, designSource: source.value, ...(source.value === 'catalogue' ? { designId: design.value } : {}), options: { groupOrder: groupOrder.checked }, fabric: { choice: fabricChoice.value, ...(fabricChoice.value === 'select' ? { id: fabric.value, ...(pattern.value ? { patternId: pattern.value } : {}), ...(colour.value ? { colourId: colour.value } : {}) } : {}) } });
  }

  function serviceFields(parent, item) {
    const service = catalogue.services.find(s => s.id === item.kind);
    const garment = field(parent, 'Garment', 'select', item.categoryId, { choices: service.garments });
    let work = () => [], care = () => [];
    if (item.kind === 'alterations') work = optionChecks(parent, 'Work to assess — select all that apply', service.workOptions, item.options?.workCodes);
    care = optionChecks(parent, item.kind === 'alterations' ? 'Optional care assessment' : 'Care requirements to assess', service.careOptions, item.options?.careCodes);
    const checkFix = check(parent, 'Request Check & Fix inspection and a repair quotation', item.options?.checkFix);
    parent.append(paragraph('Inspection does not authorize repairs. Suitability, work scope and any charge need your agreement before work.'));
    if (item.kind === 'garment-care') parent.append(paragraph('Other treatments are considered only after garment and fabric assessment. Unconfirmed treatments are not guaranteed services.'));
    return () => ({ categoryId: garment.value, options: { workCodes: work(), careCodes: care(), checkFix: checkFix.checked } });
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
    }
    if (item.options?.delivery) parts.push('Delivery / collection assessment');
    if (item.kind !== 'onsite') parts.push(item.options?.priority === 'express' ? 'Express preference — feasibility and quotation required' : 'Standard preference');
    return parts.filter(Boolean).join(' · ');
  }
  function summaryPanel(parent) {
    const summary = engine.summarizeQuotation(items, catalogue, { staging });
    const box = node('section', null, 'mr-q-summary');
    box.append(node('h3', summary.journey === 'group' ? 'Special group quotation' : 'Quotation overview'));
    if (summary.knownSubtotal > 0) box.append(paragraph('Known subtotal: ' + money(summary.knownSubtotal)));
    if (summary.discount > 0) box.append(paragraph('Staging quantity discount estimate: ' + money(summary.discount)));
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
      ['requestedCompletionDate', 'Preferred group completion date (optional)', 'date', false, 20],
      ['requirements', 'Group purpose, sizing, participants and requirements (optional)', 'textarea', false, 2000]
    ];
    definitions.forEach(([key, label, type, required, maxLength]) => {
      const input = field(box, label, type, groupDraft[key] || '', { required, maxLength });
      input.addEventListener('input', () => { groupDraft[key] = input.value; });
    });
  }
  function showBasket() {
    setView('basket', 'My Quotation'); editIndex = -1;
    if (!items.length) {
      content.append(paragraph('Your quotation is empty. Choose a garment, alteration, care assessment or on-site appointment.'));
      addAnother(content); safeView(); return;
    }
    const list = privateArea(node('div', null, 'mr-q-item-list'));
    items.forEach((item, index) => {
      const card = node('article', null, 'mr-q-item');
      const d = designById(item.designId);
      if (d?.images[0]) { const img = node('img'); img.src = d.images[0].thumb || d.images[0].src; img.alt = d.images[0].alt || d.name; img.loading = 'lazy'; img.width = 80; img.height = 100; card.append(img); }
      const details = node('div'); details.append(node('h3', itemName(item)), paragraph(itemDescription(item)));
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
      const actions = node('div', null, 'mr-q-actions');
      actions.append(button('Edit', () => showConfiguration(item.kind, item.designId, item.categoryId, item, index), true), button('Remove', () => { items.splice(index, 1); persist(); showBasket(); announce('Item removed from My Quotation.'); }, true));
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
    actions.append(button('Request Quote on WhatsApp', showWhatsApp), button('Have a Quote Here', showContact), button('Clear Quotation', () => showPopup('Clear My Quotation?', box => {
      box.append(paragraph('Remove every quotation item?'), button('Yes, Clear Quotation', () => { items = []; groupDraft = {}; persist(); closePopup(); showBasket(); announce('My Quotation was cleared.'); }));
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
      if (item.designId) lines.push(new URL(designById(item.designId).route, 'https://mrsewingfashion.com').href);
      if (item.requirements) lines.push('Requirements: ' + item.requirements);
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
    if (groupDraft.requirements) lines.push('Group requirements: ' + groupDraft.requirements);
    const summary = engine.summarizeQuotation(items, catalogue, { staging });
    if (summary.knownSubtotal > 0) lines.push('Known subtotal for review: ' + money(summary.knownSubtotal));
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
    const accepted = check(row, 'I have read and agree to the current Terms & Conditions and Privacy Policy.'); accepted.required = true;
    parent.append(row); return accepted;
  }
  function showWhatsApp() {
    setView('whatsapp', 'Request Quote on WhatsApp');
    const form = privateArea(node('form', null, 'mr-q-form'));
    const message = field(form, 'Review and edit your message', 'textarea', draftText(), { required: true, maxLength: 16000 }); message.rows = 14;
    form.append(paragraph('This opens an editable WhatsApp draft. Nothing is sent until you choose Send in WhatsApp. Photographs are not attached automatically.'));
    const agreement = termsControls(form), error = errorsAt(form);
    form.append(button('Open WhatsApp Draft', () => form.requestSubmit()), button('Back to My Quotation', showBasket, true));
    form.addEventListener('submit', event => {
      event.preventDefault(); if (!form.reportValidity() || !agreement.checked) return;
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

  function showContact() {
    if (!items.length) { showBasket(); return; }
    setView('contact', 'Have a Quote Here');
    const form = privateArea(node('form', null, 'mr-q-form'));
    form.id = 'mrUniversalQuoteForm';
    form.dataset.universalQuotationForm = ''; form.dataset.quotationForm = ''; form.dataset.kind = 'quotation'; form.noValidate = true;
    const inputs = {}, error = errorsAt(form), fields = node('div', null, 'mr-q-grid');
    if (items.some(item => ['alterations', 'garment-care'].includes(item.kind) && item.options?.priority === 'express')) form.append(paragraph(expressAssessmentNotice));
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
    form.append(paragraph('Dates are preferences subject to feasibility and confirmation. For appointments, complete the preferred date, time and address by editing the appointment in My Quotation.'));
    const summary = summaryPanel(form); if (summary.journey === 'group') groupFields(form);
    const review = node('details', null, 'mr-q-review'); review.open = true; review.append(node('summary', 'Review quotation items'));
    items.forEach(item => review.append(node('h3', itemName(item) + ' × ' + item.quantity), paragraph(itemDescription(item)))); form.append(review);
    const honeypot = field(form, 'Leave this field blank', 'text', '', { name: 'botcheck', autocomplete: 'off' }); honeypot.parentElement.className = 'mr-q-honeypot'; honeypot.tabIndex = -1;
    const agreement = termsControls(form);
    const submit = button('Submit Quotation Request for Review', () => form.requestSubmit());
    const back = button('Back to My Quotation', () => { remember(); showBasket(); }, true);
    const status = paragraph(''); status.setAttribute('role', 'status');
    form.append(status, submit, back); content.append(form);
    supportEvent('request_started', { service: quotationService() });
    supportEvent('request_step_completed', { service: quotationService(), step: 1 });
    function remember() { Object.entries(inputs).forEach(([name, input]) => { contactDraft[name] = input.value; }); }
    form.addEventListener('submit', async event => {
      event.preventDefault(); if (busy) return;
      remember(); if (!form.reportValidity() || !agreement.checked) return;
      const validations = items.map(item => engine.validateConfiguration(item, catalogue, { submission: true }));
      const errors = validations.flatMap((validation, i) => validation.valid ? [] : validation.errors.map(t => 'Item ' + (i + 1) + ': ' + t));
      const requestedDate = inputs['Requested Completion Date'].value, requestedTime = inputs['Requested Completion Time'].value;
      if (!!requestedDate !== !!requestedTime) errors.push('Provide both the preferred completion date and time, or leave both empty.');
      if (errors.length) { showErrors(error, errors); return; }
      const values = {};
      Object.entries(inputs).forEach(([name, input]) => { if (input.value.trim()) values[name] = input.value.trim(); });
      if (requestedDate) values['Requested Completion Time Zone'] = 'Africa/Kigali (UTC+02:00)';
      const body = { universalQuotation: { version: 1, items: validations.map(v => v.value) }, fields: values, termsAccepted: true, botcheck: honeypot.value };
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
      try {
        const endpoint = window.MrPublicAPI?.url(catalogue.api.endpoint) || catalogue.api.endpoint;
        const response = await fetch(endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: encodedBody, signal: controller.signal });
        const result = await response.json();
        if (!response.ok || result.success !== true || typeof result.reference !== 'string' || !result.reference.trim()) throw Error(result.error || 'Provider acceptance could not be confirmed.');
        const service = quotationService();
        window.MrEnquiryMeasurement?.providerAccepted(form, 'quotation', service, { inline: true });
        contactDraft = {}; groupDraft = {}; items = []; persist(); requestKey = ''; requestId = '';
        showSuccess(result);
      } catch (failure) {
        supportEvent('request_submission_failed', { service: quotationService() });
        status.textContent = '';
        showErrors(error, [failure.name === 'AbortError' ? 'Confirmation timed out. Your information is preserved. Retry with this same request, or contact us before starting a duplicate enquiry.' : failure.message || 'The request was not confirmed. Your information is preserved; please retry.']);
      } finally {
        clearTimeout(timeout); busy = false; disabled.forEach(({ input, previous }) => { input.disabled = previous; }); submit.disabled = false; back.disabled = false; form.removeAttribute('aria-busy');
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
      box.append(paragraph(catalogue.payment.reason), paragraph('Bank Transfer and MobileMoney channels are unavailable until approved recipient details and your final payable amount are verified. No gateway or payment collection is active.'), paragraph('A screenshot or customer payment declaration is not verified receipt. Discuss any proof manually with the team through the approved contact channel.'));
      const bank = button('Bank Transfer — awaiting configuration', () => {}), momo = button('MobileMoney — awaiting configuration', () => {}); bank.disabled = true; momo.disabled = true; box.append(bank, momo);
    }), true));
    content.append(confirmation); confirmation.focus({ preventScroll: true }); safeView();
  }

  document.addEventListener('click', event => {
    if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const target = event.target.closest?.('[data-quotation-view], [data-quotation-design], [data-quotation-open], [data-quotation-filter], [data-quotation-style-prev], [data-quotation-style-next]');
    if (!target || !scope.contains(target) && !target.closest('[data-universal-quotation]')) return;
    if (event.button !== 0 || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    event.stopImmediatePropagation();
    if (target.hasAttribute('data-quotation-style-prev') || target.hasAttribute('data-quotation-style-next')) {
      event.preventDefault();
      const filters = target.parentElement.querySelector('.p2-style-filters');
      filters?.scrollBy({ left: filters.clientWidth * .8 * (target.hasAttribute('data-quotation-style-prev') ? -1 : 1), behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
      return;
    }
    if (target.hasAttribute('data-quotation-filter')) {
      event.preventDefault(); const value = target.dataset.quotationFilter;
      const area = target.closest('[data-quotation-category]') || scope;
      area.querySelectorAll('[data-styles]').forEach(card => { card.hidden = value !== 'all' && !card.dataset.styles.split(/\s+/).includes(value); });
      area.querySelectorAll('[data-quotation-filter]').forEach(tab => tab.setAttribute('aria-pressed', String(tab === target)));
      return;
    }
    event.preventDefault();
    const category = target.closest('[data-quotation-category]')?.dataset.quotationCategory || scope.dataset.quotationCategory;
    if (target.hasAttribute('data-quotation-view')) open('view', target.dataset.quotationView, target, category);
    else if (target.hasAttribute('data-quotation-design')) open('design', target.dataset.quotationDesign, target, category);
    else open(target.dataset.quotationOpen, null, target, category);
  }, true);
  window.addEventListener('popstate', () => {
    if (closingHistory) { closingHistory = false; token = null; return; }
    if (dialog?.open && history.state?.mrQuotation !== token && !window.MrTermsReader?.isOpen?.()) closeDialog(true);
  });
  window.addEventListener('storage', event => {
    if (event.key !== storageKey) return;
    const restored = restore();
    if (!engine) { badge.textContent = 'My Quotation (' + restored.length + ')'; return; }
    if (dialog?.open) { foreignRecovery = restored; announce('Your quotation changed in another tab. Your current form is preserved; reopen My Quotation to review those changes.'); return; }
    items = engine.recoverableQuotation(restored, catalogue); updateCount();
  });
  document.addEventListener('keydown', event => {
    const current = event.target.closest?.('[data-quotation-filter]');
    if (!current || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    const tabs = [...current.parentElement.querySelectorAll('[data-quotation-filter]')];
    if (!tabs.length) return;
    event.preventDefault();
    const index = tabs.indexOf(current), next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
    tabs[next].focus(); tabs[next].scrollIntoView({ block: 'nearest', inline: 'nearest' }); tabs[next].click();
  });
}
