/* Shared browser/server quotation rules. Catalogue amounts are authoritative;
 * this engine never accepts prices, paid status or eligibility from a client.
 * Estimates and appointment preferences never confirm an order or payable sum.
 */
const ITEM_KEYS = ['id', 'kind', 'designSource', 'designId', 'categoryId', 'quantity', 'fabric', 'options', 'requirements', 'appointment'];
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
    } else if (own(item, 'designId')) errors.push('A catalogue design requires the catalogue design preference.');
    if (keys(item.fabric, ['choice', 'id', 'patternId', 'colourId'], 'Fabric', errors)) {
      const fabric = item.fabric;
      value.fabric = {};
      if (!['select', 'advice', 'own'].includes(fabric.choice)) errors.push('Choose a fabric preference.'); else value.fabric.choice = fabric.choice;
      if (fabric.choice === 'select') {
        const selected = record(catalogue.fabrics, fabric.id);
        if (!selected || selected.selectable !== true || (selected.suitableCategories?.length && !selected.suitableCategories.includes(item.categoryId))) errors.push('The selected fabric is not approved for this category.');
        else value.fabric.id = selected.id;
        for (const [key, pool] of [['patternId', catalogue.patterns], ['colourId', catalogue.colours]]) if (own(fabric, key)) {
          if (!record(pool, fabric[key])) errors.push(`Fabric ${key} is invalid.`); else value.fabric[key] = fabric[key];
        }
        if (selected?.colourIds?.length && value.fabric.colourId && !selected.colourIds.includes(value.fabric.colourId)) errors.push('This colour is not associated with the selected fabric.');
      } else if (['id', 'patternId', 'colourId'].some(k => own(fabric, k))) errors.push('Fabric IDs require the selected-fabric preference.');
    }
  } else {
    if (own(item, 'designSource') || own(item, 'designId') || own(item, 'fabric')) errors.push('Design and fabric configuration applies only to manufactured garments.');
    if (item.kind !== 'onsite') {
      if (!service?.garments?.some(g => g.id === item.categoryId)) errors.push('Choose an approved garment type.'); else value.categoryId = item.categoryId;
    } else if (own(item, 'categoryId')) errors.push('An independent appointment has no garment category.');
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
  if (own(item, 'appointment')) value.appointment = normalizeAppointment(item.appointment, catalogue, submission, errors);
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
  const design = record(catalogue.designs, item.designId);
  const fabric = record(catalogue.fabrics, item.fabric?.id);
  const candidates = (catalogue.rules?.prices || []).filter(row => row.kind === 'garment' && row.designId === item.designId && row.fabricId === item.fabric?.id && (row.priority || 'standard') === item.options.priority && (!row.patternId || row.patternId === item.fabric?.patternId) && (!row.colourId || row.colourId === item.fabric?.colourId));
  const row = candidates.length === 1 ? candidates[0] : null;
  const approved = row?.approvalStatus === 'approved' || row?.approvalStatus === 'approved-test';
  const amount = approved && Number.isSafeInteger(row.unitPrice) && row.unitPrice > 0 ? row.unitPrice * item.quantity : null;
  const discountEligible = amount !== null && row.quantityDiscountEligible === true && design?.quantityDiscountEligible === true && fabric?.quantityDiscountEligible === true && row.specialFabric !== true;
  return { amount: Number.isSafeInteger(amount) ? amount : null, discountEligible };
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
  const garmentQuantity = normalized.filter(i => i.kind === 'garment').reduce((n, i) => n + i.quantity, 0);
  const journey = garmentQuantity > 5 || normalized.some(i => i.kind === 'garment' && (i.categoryId === 'uniforms-group-orders' || i.options.groupOrder)) ? 'group' : 'ordinary';
  const designQuantities = new Map();
  for (const item of normalized) if (item.kind === 'garment' && item.designSource === 'catalogue') designQuantities.set(item.designId, (designQuantities.get(item.designId) || 0) + item.quantity);
  const itemQuotes = normalized.map(item => {
    const unknowns = [];
    let knownSubtotal = 0, discount = 0;
    if (item.kind === 'garment') {
      const price = garmentPrice(item, catalogue);
      if (price.amount === null) unknowns.push('Garment, fabric and priority pricing require individual quotation.'); else knownSubtotal += price.amount;
      const quantity = designQuantities.get(item.designId) || 0;
      const band = (catalogue.rules?.quantityDiscounts || []).find(b => quantity >= b.minimum && quantity <= b.maximum);
      if (staging === true && catalogue.rules?.stagingOnly === true && journey === 'ordinary' && price.discountEligible && band) discount = Math.round(price.amount * band.percent / 100);
      if (item.fabric.choice !== 'select') unknowns.push('Fabric suitability, supply and pricing require confirmation.');
    } else if (item.kind !== 'onsite') unknowns.push('Garment assessment, selected work and service prices require individual quotation.');
    if (item.options.checkFix) unknowns.push('Check & Fix is an assessment request; repair scope and charges require approval before work.');
    if (item.options.washing) unknowns.push('Washing suitability and charges require confirmation.');
    if (item.options.delivery) unknowns.push('Delivery eligibility, coverage and any charge require confirmation.');
    if (item.appointment) {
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
  return { valid: errors.length === 0, errors: unique(errors), items: normalized, currency: catalogue?.currency || 'RWF', knownSubtotal, discount, amount: unknowns.length ? null : knownSubtotal - discount, status: unknowns.length ? 'quotation-required' : 'estimated', unknowns, garmentQuantity, journey, itemQuotes };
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
    if (input.kind === 'garment') {
      candidate.categoryId = input.categoryId; candidate.designSource = input.designSource;
      if (input.designSource === 'catalogue') candidate.designId = input.designId;
      candidate.fabric = {};
      if (plain(input.fabric)) for (const key of ['choice', 'id', 'patternId', 'colourId']) if (own(input.fabric, key)) candidate.fabric[key] = input.fabric[key];
    } else if (input.kind !== 'onsite') candidate.categoryId = input.categoryId;
    if (plain(input.options)) {
      candidate.options = {};
      for (const key of OPTION_KEYS) if (own(input.options, key)) candidate.options[key] = input.options[key];
    }
    if (plain(input.appointment)) {
      candidate.appointment = {};
      for (const key of ['purpose', 'region', 'duration', 'activities']) if (own(input.appointment, key)) candidate.appointment[key] = input.appointment[key];
    }
    const result = validateConfiguration(candidate, catalogue);
    if (result.valid) recovered.push(result.value);
  }
  return recovered;
}
