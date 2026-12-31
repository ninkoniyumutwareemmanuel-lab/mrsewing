/* Shared browser/server quotation rules. Catalogue amounts are authoritative;
 * this engine never accepts prices, paid status or eligibility from a client.
 * Estimates and appointment preferences never confirm an order or payable sum.
 */
const ITEM_KEYS = ['id', 'kind', 'designSource', 'designId', 'cataloguePhoto', 'styleContext', 'categoryId', 'quantity', 'fabric', 'customization', 'components', 'serviceFabric', 'options', 'requirements', 'appointment'];
const OPTION_KEYS = ['priority', 'workCodes', 'careCodes', 'checkFix', 'washing', 'delivery', 'groupOrder'];
const APPOINTMENT_KEYS = ['purpose', 'region', 'duration', 'date', 'startTime', 'address', 'participants', 'workload', 'activities', 'orderReference'];
const PURPOSES = ['independent', 'custom-tailoring', 'alterations', 'garment-care'];
const KINDS = ['garment', 'alterations', 'garment-care', 'onsite'];
const MAX_ITEMS = 50;
const MAX_QUANTITY = 9999;
const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const plain = o => o !== null && typeof o === 'object' && !Array.isArray(o) && [Object.prototype, null].includes(Object.getPrototypeOf(o));
const integer = (n, min, max) => Number.isSafeInteger(n) && n >= min && n <= max;
const record = (rows, id) => Array.isArray(rows) ? rows.find(r => r.id === id) : undefined;
const unique = values => [...new Set(values)];
const text = (value, max, min = 0) => typeof value === 'string' && value.length <= max && value.trim().length >= min && !/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value);
const calendarDate = value => {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const [year, month, day] = value.split('-').map(Number);
  if (year < 2000 || year > 2100) return false;
  const parsed = new Date(Date.UTC(year, month - 1, day));
  return parsed.getUTCFullYear() === year && parsed.getUTCMonth() + 1 === month && parsed.getUTCDate() === day;
};
const minutes = value => typeof value === 'string' && /^(?:[01]\d|2[0-3]):[0-5]\d$/.test(value) ? Number(value.slice(0, 2)) * 60 + Number(value.slice(3)) : null;

// Source-owned preference vocabulary, shared by the browser and the server.
// These describe customer requests, never approved capabilities, tier mappings,
// available stock or priced modifications. Category garment/audience identities
// come from the authoritative catalogue rather than submitted UI metadata.
const preference = (id, name, choices) => ({ id, name, choices: choices.map(([id, name]) => ({ id, name })) });
const PREFERENCES = {
  suitPieces: preference('suitPieces','Suit pieces preference',[['two-piece','Two-piece'],['three-piece','Three-piece']]),
  fit: preference('fit', 'Fit preference', [['regular', 'Regular'], ['slim', 'Slim'], ['relaxed', 'Relaxed']]),
  collar: preference('collar', 'Collar preference', [['classic', 'Classic collar'], ['spread', 'Spread collar'], ['button-down', 'Button-down collar'], ['stand', 'Stand collar']]),
  cuff: preference('cuff', 'Cuff preference', [['button', 'Button cuff'], ['double', 'Double cuff'], ['no-cuff', 'No cuff']]),
  sleeve: preference('sleeve', 'Sleeve preference', [['long', 'Long sleeve'], ['short', 'Short sleeve'], ['three-quarter', 'Three-quarter sleeve'], ['sleeveless', 'Sleeveless']]),
  neckline: preference('neckline', 'Neckline preference', [['round', 'Round neckline'], ['v-neck', 'V neckline'], ['collared', 'Collared neckline'], ['boat', 'Boat neckline']]),
  silhouette: preference('silhouette', 'Silhouette preference', [['fitted', 'Fitted'], ['straight', 'Straight'], ['relaxed', 'Relaxed'], ['flared', 'Flared']]),
  waist: preference('waist', 'Waist / rise preference', [['high', 'High rise'], ['mid', 'Mid rise'], ['low', 'Low rise']]),
  leg: preference('leg', 'Trouser leg preference', [['straight', 'Straight leg'], ['tapered', 'Tapered leg'], ['wide', 'Wide leg']]),
  pleats: preference('pleats', 'Trouser front preference', [['flat', 'Flat front'], ['pleated', 'Pleated front']]),
  lapel: preference('lapel', 'Lapel preference', [['notch', 'Notch lapel'], ['peak', 'Peak lapel'], ['shawl', 'Shawl lapel']]),
  fastening: preference('fastening', 'Jacket fastening preference', [['single-breasted', 'Single-breasted'], ['double-breasted', 'Double-breasted']])
};
export function customizationFields(categoryId, catalogue) {
  const category = record(catalogue?.categories, categoryId);
  if (!category) return [];
  const fields = category.garment === 'shirt' ? ['collar', 'cuff', 'sleeve', 'fit']
    : category.garment === 'trousers' ? ['fit', 'waist', 'leg', 'pleats']
    : ['suit', 'jacket'].includes(category.garment) ? ['fit', 'lapel', 'fastening'] : [];
  if (category.gender === 'women' && ['shirt', 'suit', 'jacket'].includes(category.garment)) fields.push('neckline', 'silhouette');
  if (category.garment === 'suit') fields.push('suitPieces');
  return fields.map(id => structuredClone(PREFERENCES[id]));
}

function normalizeCustomization(value, categoryId, catalogue, errors) {
  const fields = customizationFields(categoryId, catalogue), out = {};
  if (!keys(value, fields.map(field => field.id), 'Customization preferences', errors)) return out;
  for (const [key, selected] of Object.entries(value)) {
    const field = fields.find(field => field.id === key);
    if (!field || !field.choices.some(choice => choice.id === selected)) errors.push('Choose an approved customization preference for this category.');
    else out[key] = selected;
  }
  return out;
}

function normalizeFabric(fabric, categoryId, catalogue, errors) {
  const out = {};
  if (!keys(fabric, ['choice', 'id', 'patternId', 'colourId'], 'Fabric', errors)) return out;
  if (!['select', 'advice', 'own'].includes(fabric.choice)) errors.push('Choose a fabric preference.'); else out.choice = fabric.choice;
  if (fabric.choice === 'select') {
    const selected = record(catalogue.fabrics, fabric.id);
    if (!selected || selected.selectable !== true || (selected.suitableCategories?.length && !selected.suitableCategories.includes(categoryId))) errors.push('The selected fabric is not approved for this category.');
    else out.id = selected.id;
    for (const [key, pool] of [['patternId', catalogue.patterns], ['colourId', catalogue.colours]]) if (own(fabric, key)) {
      if (!record(pool, fabric[key])) errors.push(`Fabric ${key} is invalid.`); else out[key] = fabric[key];
    }
    if (selected?.colourIds?.length && out.colourId && !selected.colourIds.includes(out.colourId)) errors.push('This colour is not associated with the selected fabric.');
  } else if (['id', 'patternId', 'colourId'].some(key => own(fabric, key))) errors.push('Fabric IDs require the selected-fabric preference.');
  return out;
}

function normalizeComponents(value, catalogue, errors) {
  if (!Array.isArray(value) || value.length > 12) { errors.push('Choose up to twelve outfit component rows.'); return []; }
  return value.map(component => {
    if (!keys(component, ['categoryId', 'quantity', 'fabric', 'customization', 'requirements'], 'Outfit component', errors)) return {};
    const out = {}, category = record(catalogue.categories, component.categoryId);
    if (!category || !['suit', 'shirt', 'trousers', 'jacket'].includes(category.garment)) errors.push('Choose an approved individual clothing category for each outfit component.'); else out.categoryId = category.id;
    if (!integer(component.quantity, 1, MAX_QUANTITY)) errors.push('Outfit component quantity is invalid.'); else out.quantity = component.quantity;
    out.fabric = normalizeFabric(component.fabric, component.categoryId, catalogue, errors);
    if (own(component, 'customization')) out.customization = normalizeCustomization(component.customization, component.categoryId, catalogue, errors);
    if (own(component, 'requirements')) {
      if (!text(component.requirements, 1000)) errors.push('Outfit component requirements are invalid.'); else if (component.requirements.trim()) out.requirements = component.requirements.trim();
    }
    return out;
  });
}

function keys(value, allowed, name, errors) {
  if (!plain(value)) { errors.push(`${name} must be an object.`); return false; }
  for (const key of Object.keys(value)) if (!allowed.includes(key)) errors.push(`${name} contains an unsupported field.`);
  return true;
}

function codeList(value, allowed, name, errors, max = 20) {
  if (!Array.isArray(value) || value.length > max || value.some(v => typeof v !== 'string' || !allowed.includes(v)) || new Set(value).size !== value.length) {
    errors.push(`${name} must contain distinct approved option IDs.`); return [];
  }
  return [...value];
}

function normalizeAppointment(value, catalogue, submission, errors) {
  if (!keys(value, APPOINTMENT_KEYS, 'Appointment', errors)) return {};
  const out = {};
  const required = ['purpose', 'region', 'duration', 'date', 'startTime', 'address', 'participants'];
  if (submission) for (const key of required) if (!own(value, key)) errors.push(`Appointment ${key} is required.`);
  for (const key of ['purpose', 'region']) if (own(value, key)) {
    const allowed = key === 'purpose' ? PURPOSES : ['kigali', 'outside'];
    if (!allowed.includes(value[key])) errors.push(`Appointment ${key} is invalid.`); else out[key] = value[key];
  }
  for (const [key, min, max] of [['duration', 1, 6], ['participants', 1, MAX_QUANTITY]]) if (own(value, key)) {
    if (!integer(value[key], min, max)) errors.push(`Appointment ${key} is invalid.`); else out[key] = value[key];
  }
  if (own(value, 'date')) {
    if (!calendarDate(value.date)) errors.push('Appointment date must be a real calendar date.'); else out.date = value.date;
  }
  if (own(value, 'startTime')) {
    const start = minutes(value.startTime);
    if (start === null || start < 600 || start >= 960 || (out.duration && start + out.duration * 60 > 960)) errors.push('Appointment must fit within 10:00–16:00 Africa/Kigali.');
    else out.startTime = value.startTime;
  }
  for (const [key, max] of [['address', 500], ['workload', 1000], ['orderReference', 100]]) if (own(value, key)) {
    if (!text(value[key], max, key === 'address' && submission ? 1 : 0)) errors.push(`Appointment ${key} is invalid.`);
    else if (value[key].trim()) out[key] = value[key].trim();
  }
  if (own(value, 'activities')) out.activities = codeList(value.activities, (catalogue.onsite?.activities || []).map(a => a.id), 'Appointment activities', errors, 7);
  return out;
}

/** Validate one configuration. Free text remains transient in value; use
 * recoverableQuotation for the strict persistence allowlist. */
export function validateConfiguration(item, catalogue, { submission = false } = {}) {
  const errors = [];
  if (!keys(item, ITEM_KEYS, 'Item', errors)) return { valid: false, errors, value: null };
  if (!catalogue || catalogue.schemaVersion !== 1) return { valid: false, errors: ['Quotation catalogue is unavailable.'], value: null };
  const value = {};
  if (typeof item.id !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/.test(item.id)) errors.push('Item ID is invalid.'); else value.id = item.id;
  if (!KINDS.includes(item.kind)) errors.push('Item service is invalid.'); else value.kind = item.kind;
  if (!integer(item.quantity, 1, item.kind === 'onsite' ? 1 : MAX_QUANTITY)) errors.push('Quantity is invalid.'); else value.quantity = item.quantity;
  const garment = item.kind === 'garment';
  const service = record(catalogue.services, item.kind);
  if (garment) {
    const category = record(catalogue.categories, item.categoryId);
    if (!category) errors.push('Choose an approved clothing category.'); else value.categoryId = category.id;
    if (!['catalogue', 'customer', 'advice'].includes(item.designSource)) errors.push('Choose a design preference.'); else value.designSource = item.designSource;
    if (item.designSource === 'catalogue') {
      // Only the source-backed direct alias registry can join historical photo
      // references to one garment. Normalize before pricing/group aggregation.
      const canonicalId = typeof item.designId === 'string' && plain(catalogue.designAliases) && own(catalogue.designAliases, item.designId) ? catalogue.designAliases[item.designId] : item.designId;
      const design = record(catalogue.designs, canonicalId);
      if (!design || !category || !category.designIds?.includes(design.id) || !design.categoryIds?.includes(category.id)) errors.push('The selected design does not belong to this category.');
      else value.designId = design.id;
      // Only a source-owned design and bounded image index can survive recovery.
      // Never persist a URL, customer text or a reference belonging to another design.
      if (own(item, 'cataloguePhoto') && keys(item.cataloguePhoto, ['designId', 'index'], 'Catalogue photograph', errors)) {
        const photo = item.cataloguePhoto;
        if (!design || design.reviewOnly === true || photo.designId !== design.id || !integer(photo.index, 0, (design.images?.length || 0) - 1) || typeof design.images[photo.index]?.src !== 'string' || !/^\/(?!\/)/.test(design.images[photo.index].src)) errors.push('Choose an approved photograph of the selected catalogue design.');
        else value.cataloguePhoto = { designId: design.id, index: photo.index };
      }
    } else {
      if (own(item, 'designId')) errors.push('A catalogue design requires the catalogue design preference.');
      if (own(item, 'cataloguePhoto')) errors.push('A catalogue photograph requires the catalogue design preference.');
    }
    if (own(item, 'styleContext')) {
      if (typeof item.styleContext !== 'string' || item.styleContext === 'all' || !category?.styles?.some(s=>s.id===item.styleContext)) errors.push('Choose an approved style context for this clothing category.');
      else value.styleContext=item.styleContext;
    }
    value.fabric = normalizeFabric(item.fabric, item.categoryId, catalogue, errors);
    if (own(item, 'customization')) value.customization = normalizeCustomization(item.customization, item.categoryId, catalogue, errors);
    if (own(item, 'components')) {
      if (category?.garment !== 'outfit') errors.push('Component rows apply only to Complete Outfits.');
      else value.components = normalizeComponents(item.components, catalogue, errors);
    }
  } else {
    if (own(item, 'designSource') || own(item, 'designId') || own(item, 'cataloguePhoto') || own(item, 'styleContext') || own(item, 'fabric')) errors.push('Design and fabric configuration applies only to manufactured garments.');
    if (own(item, 'customization') || own(item, 'components')) errors.push('Customization and outfit components apply only to manufactured garments.');
    if (item.kind !== 'onsite') {
      if (!service?.garments?.some(g => g.id === item.categoryId)) errors.push('Choose an approved garment type.'); else value.categoryId = item.categoryId;
    } else if (own(item, 'categoryId')) errors.push('An independent appointment has no garment category.');
  }
  // A material description helps assess an existing garment. It is not a stock,
  // supply, suitability or price claim, and is separate from tailoring fabric.
  if (own(item, 'serviceFabric')) {
    if (!['alterations', 'garment-care'].includes(item.kind)) errors.push('Existing-garment fabric information applies only to alterations and garment care.');
    else if (keys(item.serviceFabric, ['choice', 'id', 'description'], 'Service fabric', errors)) {
      const fabric = item.serviceFabric;
      value.serviceFabric = {};
      if (!['known', 'unknown'].includes(fabric.choice)) errors.push('Choose a known fabric reference or Not Sure.');
      else value.serviceFabric.choice = fabric.choice;
      if (fabric.choice === 'known') {
        const selected = record(catalogue.fabrics, fabric.id) || record(catalogue.educationalFabrics, fabric.id);
        if (!selected) errors.push('Choose an approved fabric information reference.');
        else value.serviceFabric.id = selected.id;
        if (own(fabric, 'description')) errors.push('Use Not Sure to describe an unconfirmed fabric.');
      } else if (fabric.choice === 'unknown') {
        if (own(fabric, 'id')) errors.push('Clear the fabric reference when choosing Not Sure.');
        if (own(fabric, 'description')) {
          if (!text(fabric.description, 500)) errors.push('Service fabric description is invalid.');
          else if (fabric.description.trim()) value.serviceFabric.description = fabric.description.trim();
        }
      }
    }
  }
  value.options = { priority: 'standard', workCodes: [], careCodes: [], checkFix: false, washing: false, delivery: false, ...(garment ? { groupOrder: false } : {}) };
  if (own(item, 'options') && keys(item.options, OPTION_KEYS, 'Options', errors)) {
    const options = item.options;
    if (own(options, 'priority')) {
      if (!['standard', 'express'].includes(options.priority)) errors.push('Priority is invalid.'); else value.options.priority = options.priority;
    }
    for (const key of ['checkFix', 'washing', 'delivery', 'groupOrder']) if (own(options, key)) {
      if (typeof options[key] !== 'boolean' || (key === 'groupOrder' && !garment)) errors.push(`Option ${key} is invalid.`); else value.options[key] = options[key];
    }
    for (const [key, pool] of [['workCodes', service?.workOptions || []], ['careCodes', service?.careOptions || []]]) if (own(options, key)) value.options[key] = codeList(options[key], pool.map(o => o.id), key, errors);
  }
  if (submission && item.kind === 'alterations' && !value.options.workCodes.length && !(typeof item.requirements === 'string' && item.requirements.trim())) errors.push('Describe the alterations or select work to assess.');
  if (submission && item.kind === 'garment-care' && !value.options.careCodes.length) errors.push('Choose at least one garment care assessment.');
  if (own(item, 'requirements')) {
    if (!text(item.requirements, 4000)) errors.push('Requirements are invalid.'); else if (item.requirements.trim()) value.requirements = item.requirements.trim();
  }
  if (own(item, 'appointment')) {
    if (item.kind !== 'onsite') errors.push('Appointment preferences require a separate On-site Service entry.');
    else value.appointment = normalizeAppointment(item.appointment, catalogue, submission, errors);
  }
  else if (item.kind === 'onsite') { if (submission) errors.push('Appointment preferences are required.'); else value.appointment = {}; }
  return { valid: errors.length === 0, errors: unique(errors), value: errors.length ? null : value };
}

/** All seven activities share one region/duration base fee. Linked eligibility,
 * tax, availability and final acceptance always await staff confirmation. */
export function appointmentQuote(appointment, catalogue) {
  const errors = [];
  const normalized = normalizeAppointment(appointment, catalogue || {}, false, errors);
  const unknowns = [];
  const linked = normalized.purpose && normalized.purpose !== 'independent' || Boolean(normalized.orderReference);
  let baseFee = null;
  if (errors.length) unknowns.push(...errors);
  if (linked) unknowns.push('Order-linked eligibility and all applicable charges require staff verification.');
  else if (!normalized.purpose || !normalized.region || !normalized.duration) unknowns.push('Appointment purpose, region and reserved duration require confirmation.');
  else if (!errors.length) {
    const rate = catalogue?.onsite?.rates?.[normalized.region]?.[normalized.duration - 1];
    if (Number.isSafeInteger(rate) && rate > 0) baseFee = rate;
    else unknowns.push('The appointment base rate requires individual quotation.');
  }
  unknowns.push('Tax treatment and the complete payable appointment amount require confirmation.', 'Date, time, workload and availability are preferences awaiting confirmation.');
  return { baseFee, knownSubtotal: baseFee ?? 0, amount: null, status: 'quotation-required', unknowns: unique(unknowns), paymentPercent: linked ? null : normalized.purpose === 'independent' ? 100 : null, eligibility: linked ? 'staff-verification-required' : 'independent', confirmed: false };
}

// Approved future catalogue rows may carry a confirmed unit price. The shipped
// catalogue deliberately has null garment/service prices, never synthetic rates.
function garmentPrice(item, catalogue) {
  // Generic price rows do not authorize a component-to-piece conversion or a
  // customized specification. A separately scoped future approval is needed.
  if (record(catalogue.categories, item.categoryId)?.garment === 'outfit' || Object.keys(item.customization || {}).length) return { amount: null, discountEligible: false };
  const design = record(catalogue.designs, item.designId);
  const fabric = record(catalogue.fabrics, item.fabric?.id);
  // Pattern omissions must never make an unknown/special fabric inherit a
  // regular plain price. Future rows require explicit approval and scope.
  const approved = row => row?.approvalStatus === 'approved' && text(row.approvalReference, 200, 1) && !/[\r\n\t]/.test(row.approvalReference);
  const metadata = fabric?.verifiedCommercialMetadata;
  const verifiedPlain = approved(metadata) && metadata.regularPlain === true && metadata.appearance === 'plain-solid';
  const candidates = (catalogue.rules?.prices || []).filter(row => plain(row) && approved(row) && row.kind === 'garment' && row.designId === item.designId && row.fabricId === item.fabric?.id && row.priority === item.options.priority && typeof row.patternId === 'string' && row.patternId === item.fabric?.patternId && Boolean(record(catalogue.patterns, row.patternId)) && (row.patternId !== 'plain' || verifiedPlain) && (!row.colourId || row.colourId === item.fabric?.colourId));
  const row = candidates.length === 1 ? candidates[0] : null;
  const candidateAmount = row && Number.isSafeInteger(row.unitPrice) && row.unitPrice > 0 ? row.unitPrice * item.quantity : null;
  const amount = Number.isSafeInteger(candidateAmount) ? candidateAmount : null;
  const discountEligible = amount !== null && verifiedPlain && item.fabric?.patternId === 'plain' && row.quantityDiscountEligible === true && design?.quantityDiscountEligible === true && fabric?.quantityDiscountEligible === true && row.specialFabric !== true;
  return { amount, discountEligible };
}

// Future service rates describe one explicitly approved complete work set per
// garment. Never sum overlapping tasks or treat starting-price cards as rates.
function servicePrice(item, catalogue) {
  const sameCodes = (a, b) => Array.isArray(a) && a.every(v => typeof v === 'string') && new Set(a).size === a.length && JSON.stringify([...a].sort()) === JSON.stringify([...(b || [])].sort());
  const fabricId = item.serviceFabric?.choice === 'known' ? item.serviceFabric.id : null;
  if (!fabricId) return null;
  const candidates = (catalogue.rules?.prices || []).filter(row => plain(row)
    && row.kind === item.kind && row.categoryId === item.categoryId
    && row.calculation === 'exact-work-set-per-garment' && row.currency === 'RWF'
    && row.approvalStatus === 'approved' && text(row.approvalReference, 200, 1)
    && !/[\r\n\t]/.test(row.approvalReference)
    && row.fabricId === fabricId && row.priority === item.options.priority
    && sameCodes(row.workCodes, item.options.workCodes) && sameCodes(row.careCodes, item.options.careCodes));
  const row = candidates.length === 1 ? candidates[0] : null;
  const amount = row && Number.isSafeInteger(row.unitPrice) && row.unitPrice > 0 ? row.unitPrice * item.quantity : null;
  return Number.isSafeInteger(amount) ? amount : null;
}

/** Reconstruct the quotation from validated selections and authoritative data.
 * Unknown items stay unknown; knownSubtotal is never a complete payable claim. */
export function summarizeQuotation(items, catalogue, { staging = true } = {}) {
  const errors = [];
  const normalized = [];
  if (!Array.isArray(items) || !items.length || items.length > MAX_ITEMS) errors.push(`Choose between 1 and ${MAX_ITEMS} quotation items.`);
  else for (const item of items) {
    const result = validateConfiguration(item, catalogue);
    if (!result.valid) errors.push(...result.errors); else normalized.push(result.value);
  }
  if (new Set(normalized.map(i => i.id)).size !== normalized.length) errors.push('Quotation item IDs must be distinct.');
  const outfit = item => {
    const category = record(catalogue.categories, item.categoryId);
    return item.kind === 'garment' && (category?.garment === 'outfit' || category?.manufacturedCountRequiresAssessment === true);
  };
  const manufacturedCountRequiresAssessment = normalized.some(outfit);
  const knownGarmentQuantity = normalized.filter(i => i.kind === 'garment' && !outfit(i)).reduce((n, i) => n + i.quantity, 0);
  const garmentQuantity = manufacturedCountRequiresAssessment ? null : knownGarmentQuantity;
  const journey = knownGarmentQuantity > 5 || normalized.some(i => i.kind === 'garment' && (i.categoryId === 'uniforms-group-orders' || i.options.groupOrder)) ? 'group' : manufacturedCountRequiresAssessment ? 'assessment' : 'ordinary';
  const designQuantities = new Map();
  // Ineligible, unpriced or special configurations cannot help another row
  // reach an identical-design discount band.
  const garmentPrices = new Map();
  for (const item of normalized) if (item.kind === 'garment') {
    const price = garmentPrice(item, catalogue); garmentPrices.set(item.id, price);
    if (item.designSource === 'catalogue' && price.discountEligible) designQuantities.set(item.designId, (designQuantities.get(item.designId) || 0) + item.quantity);
  }
  const itemQuotes = normalized.map(item => {
    const unknowns = [];
    let knownSubtotal = 0, discount = 0;
    if (item.kind === 'garment') {
      const price = garmentPrices.get(item.id);
      if (price.amount === null) unknowns.push('Garment, fabric and priority pricing require individual quotation.'); else knownSubtotal += price.amount;
      const quantity = designQuantities.get(item.designId) || 0;
      const band = (catalogue.rules?.quantityDiscounts || []).find(b => quantity >= b.minimum && quantity <= b.maximum);
      if (staging === true && catalogue.rules?.stagingOnly === true && !manufacturedCountRequiresAssessment && journey === 'ordinary' && price.discountEligible && band) discount = Math.round(price.amount * band.percent / 100);
      if (item.fabric.choice !== 'select') unknowns.push('Fabric suitability, supply and pricing require confirmation.');
      if (Object.keys(item.customization || {}).length) unknowns.push('Customization preferences require staff assessment of design, suitability and pricing; no requested option is guaranteed.');
      if (outfit(item)) unknowns.push(record(catalogue.categories, item.categoryId)?.garment === 'outfit' ? 'Complete Outfit components, manufactured garment count and component pricing require staff assessment. Component quantities and photographs do not establish billable garment pieces.' : 'The required pieces, manufactured garment count and component quotation require staff assessment. Photographs, styling and set quantities do not establish billable garment pieces.');
      if (manufacturedCountRequiresAssessment) unknowns.push('Manufactured count requires staff assessment; automatic manufacturing quantity discounts are held pending outfit counting and pricing confirmation.');
    } else if (item.kind !== 'onsite') {
      const amount = servicePrice(item, catalogue);
      if (amount === null) unknowns.push('Garment assessment, selected work and service prices require individual quotation.');
      else { knownSubtotal += amount; unknowns.push('Service amount is an estimate for the approved work set; garment condition, feasibility and final scope require staff assessment.'); }
    }
    if (item.options.checkFix) unknowns.push('Check & Fix is an assessment request; repair scope and charges require approval before work.');
    if (item.options.washing) unknowns.push('Washing suitability and charges require confirmation.');
    if (item.options.delivery) unknowns.push('Delivery eligibility, coverage and any charge require confirmation.');
    if (item.kind === 'onsite' && item.appointment) {
      const quote = appointmentQuote(item.appointment, catalogue);
      knownSubtotal += quote.knownSubtotal; unknowns.push(...quote.unknowns);
    }
    if (journey === 'group' && item.kind === 'garment') unknowns.push('Group requirements and pricing require special assessment; ordinary quantity discounts do not apply.');
    return { id: item.id, knownSubtotal, discount, amount: unknowns.length ? null : knownSubtotal - discount, status: unknowns.length ? 'quotation-required' : 'estimated', unknowns: unique(unknowns) };
  });
  const unknowns = unique([...errors, ...itemQuotes.flatMap(q => q.unknowns)]);
  if (catalogue?.rules?.taxTreatment !== 'confirmed-included') unknowns.push('Tax treatment and the complete payable amount require confirmation.');
  const knownSubtotal = itemQuotes.reduce((n, q) => n + q.knownSubtotal, 0);
  const discount = itemQuotes.reduce((n, q) => n + q.discount, 0);
  return { valid: errors.length === 0, errors: unique(errors), items: normalized, currency: catalogue?.currency || 'RWF', knownSubtotal, discount, amount: unknowns.length ? null : knownSubtotal - discount, status: unknowns.length ? 'quotation-required' : 'estimated', unknowns, garmentQuantity, knownGarmentQuantity, manufacturedCountRequiresAssessment, journey, itemQuotes };
}

/** Persist only authoritative categorical IDs, quantities and boolean options.
 * Neutral regenerated item IDs cannot carry a phone/name supplied by a client.
 * No free text, schedule, participant data or order references are retained. */
export function recoverableQuotation(items, catalogue) {
  if (!Array.isArray(items)) return [];
  const recovered = [];
  for (const input of items.slice(0, MAX_ITEMS)) {
    if (!plain(input)) continue;
    const candidate = { id: `i${recovered.length + 1}`, kind: input.kind, quantity: input.quantity };
    if (own(input, 'cataloguePhoto')) candidate.cataloguePhoto = input.cataloguePhoto;
    if (own(input, 'styleContext')) candidate.styleContext = input.styleContext;
    if (input.kind === 'garment') {
      candidate.categoryId = input.categoryId; candidate.designSource = input.designSource;
      if (input.designSource === 'catalogue') candidate.designId = input.designId;
      candidate.fabric = {};
      if (plain(input.fabric)) for (const key of ['choice', 'id', 'patternId', 'colourId']) if (own(input.fabric, key)) candidate.fabric[key] = input.fabric[key];
      if (plain(input.customization)) candidate.customization = { ...input.customization };
      if (Array.isArray(input.components)) candidate.components = input.components.map(component => {
        if (!plain(component)) return {};
        const safe = { categoryId: component.categoryId, quantity: component.quantity, fabric: {} };
        if (plain(component.fabric)) for (const key of ['choice', 'id', 'patternId', 'colourId']) if (own(component.fabric, key)) safe.fabric[key] = component.fabric[key];
        if (plain(component.customization)) safe.customization = { ...component.customization };
        return safe;
      });
    } else if (input.kind !== 'onsite') {
      candidate.categoryId = input.categoryId;
      if (plain(input.serviceFabric)) {
        candidate.serviceFabric = {};
        for (const key of ['choice', 'id']) if (own(input.serviceFabric, key)) candidate.serviceFabric[key] = input.serviceFabric[key];
      }
    }
    if (plain(input.options)) {
      candidate.options = {};
      for (const key of OPTION_KEYS) if (own(input.options, key)) candidate.options[key] = input.options[key];
    }
    if (input.kind === 'onsite' && plain(input.appointment)) {
      candidate.appointment = {};
      for (const key of ['purpose', 'region', 'duration', 'activities']) if (own(input.appointment, key)) candidate.appointment[key] = input.appointment[key];
    }
    const result = validateConfiguration(candidate, catalogue);
    if (result.valid) recovered.push(result.value);
  }
  return recovered;
}
