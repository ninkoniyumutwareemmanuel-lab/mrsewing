import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { validateConfiguration, summarizeQuotation, appointmentQuote, recoverableQuotation } from '../scripts/edge/universal-quotation-engine.mjs';

const catalogue = JSON.parse(await readFile(new URL('../assets/universal-quotation-catalogue.json', import.meta.url), 'utf8'));
const clone = value => structuredClone(value);
const design = catalogue.designs.find(d => d.categoryIds.includes('mens-suits'));
const secondDesign = catalogue.designs.find(d => d.id !== design.id && d.categoryIds.includes('mens-suits'));
const garment = (quantity = 1, extra = {}) => ({ id: 'g1', kind: 'garment', categoryId: 'mens-suits', designSource: 'catalogue', designId: design.id, quantity, fabric: { choice: 'select', id: catalogue.fabrics[0].id, colourId: 'black', patternId: 'plain' }, ...extra });
const appointment = (extra = {}) => ({ purpose: 'independent', region: 'kigali', duration: 1, date: '2026-12-20', startTime: '10:00', address: 'Example appointment address', participants: 1, activities: [], ...extra });
const onsite = (extra = {}) => ({ id: 's1', kind: 'onsite', quantity: 1, appointment: appointment(), ...extra });
const valid = (item, submission = false) => assert.equal(validateConfiguration(item, catalogue, { submission }).valid, true, JSON.stringify(validateConfiguration(item, catalogue, { submission }).errors));
const invalid = (item, submission = false) => assert.equal(validateConfiguration(item, catalogue, { submission }).valid, false, JSON.stringify(item));

// Twelve approved bases: seven activities and workload never add a charge.
for (const region of ['kigali', 'outside']) for (let duration = 1; duration <= 6; duration++) {
  const p = appointment({ region, duration });
  valid(onsite({ appointment: p }), true);
  const expected = catalogue.onsite.rates[region][duration - 1];
  for (const changed of [p, { ...p, activities: catalogue.onsite.activities.map(a => a.id), participants: 900, workload: 'Assessment pending' }]) {
    const quote = appointmentQuote(changed, catalogue);
    assert.equal(quote.baseFee, expected); assert.equal(quote.knownSubtotal, expected);
    assert.equal(quote.amount, null); assert.equal(quote.paymentPercent, 100); assert.equal(quote.confirmed, false);
  }
}
valid(onsite({ appointment: {} }));
invalid(onsite({ appointment: {} }), true);
for (const date of ['2026-02-29', '2026-04-31', '2026-13-01', '2026-00-01', '2026-12-00', '2026-12-32', '2026-1-01', '2026-12-20T10:00:00Z']) invalid(onsite({ appointment: appointment({ date }) }), true);
valid(onsite({ appointment: appointment({ date: '2028-02-29' }) }), true);
for (const startTime of ['09:59', '16:00', '24:00', '10:60', '10:0', '10:00Z']) invalid(onsite({ appointment: appointment({ startTime }) }), true);
invalid(onsite({ appointment: appointment({ duration: 6, startTime: '10:01' }) }), true);
valid(onsite({ appointment: appointment({ duration: 1, startTime: '15:00' }) }), true);
for (const value of [0, 7, 1.5, '2', null, true, Infinity]) invalid(onsite({ appointment: appointment({ duration: value }) }));
for (const purpose of ['custom-tailoring', 'alterations', 'garment-care']) {
  const quote = appointmentQuote(appointment({ purpose }), catalogue);
  assert.equal(quote.baseFee, null); assert.equal(quote.knownSubtotal, 0); assert.equal(quote.eligibility, 'staff-verification-required'); assert.equal(quote.paymentPercent, null);
}
assert.equal(appointmentQuote(appointment({ orderReference: 'CLAIM-ONLY' }), catalogue).baseFee, null);

// Missing money remains unknown; no garment/care/alteration amount becomes zero.
for (const item of [garment(), { id: 'a1', kind: 'alterations', categoryId: 'suit', quantity: 1, options: { workCodes: ['shortening'] } }, { id: 'c1', kind: 'garment-care', categoryId: 'shirt', quantity: 1, options: { careCodes: ['cleaning'] } }]) {
  valid(item, true);
  const summary = summarizeQuotation([item], catalogue);
  assert.equal(summary.valid, true); assert.equal(summary.knownSubtotal, 0); assert.equal(summary.amount, null); assert.equal(summary.status, 'quotation-required');
}
const mixed = summarizeQuotation([garment(), onsite()], catalogue);
assert.equal(mixed.knownSubtotal, 100000); assert.equal(mixed.amount, null); assert.equal(mixed.garmentQuantity, 1);

// Synthetic confirmed rates exist only in this fixture, never generated assets.
const fixture = clone(catalogue);
fixture.rules.taxTreatment = 'confirmed-included';
fixture.fabrics[0].quantityDiscountEligible = true;
fixture.rules.prices = [design, secondDesign].map(d => ({ kind: 'garment', designId: d.id, fabricId: fixture.fabrics[0].id, priority: 'standard', unitPrice: 100000, approvalStatus: 'approved-test', quantityDiscountEligible: true }));
for (const [quantity, discount] of [[1, 0], [2, 10000], [3, 15000], [4, 40000], [5, 50000]]) {
  const summary = summarizeQuotation([garment(quantity)], fixture);
  assert.equal(summary.discount, discount); assert.equal(summary.amount, quantity * 100000 - discount); assert.equal(summary.journey, 'ordinary');
}
const variants = [garment(1), garment(1, { id: 'g2', fabric: { ...garment().fabric, colourId: 'white' } })];
assert.equal(summarizeQuotation(variants, fixture).discount, 10000);
// Verified historical photo references resolve to one garment identity before
// recovery, pricing and cross-configuration identical-design quantity discounts.
const canonicalGraduation = catalogue.designs.find(d => d.id === 'MS-005');
assert(canonicalGraduation && !catalogue.designs.some(d => ['MS-006', 'MS-007'].includes(d.id)));
assert.deepEqual(catalogue.designAliases, { 'MS-006': 'MS-005', 'MS-007': 'MS-005' });
const aliasFixture = clone(fixture);
aliasFixture.rules.prices = [{kind:'garment',designId:'MS-005',fabricId:aliasFixture.fabrics[0].id,priority:'standard',unitPrice:100000,approvalStatus:'approved-test',quantityDiscountEligible:true}];
const aliasItem = (designId, index) => garment(1, {id:'alias'+index,designId,categoryId:canonicalGraduation.categoryIds.find(id => id !== 'uniforms-group-orders') || 'uniforms-group-orders'});
const aliasVariants = ['MS-005','MS-006','MS-007'].map(aliasItem);
const aliasSummary = summarizeQuotation(aliasVariants, aliasFixture);
assert.equal(aliasSummary.valid,true);assert.equal(aliasSummary.journey,'ordinary');assert.equal(aliasSummary.discount,15000);
assert.deepEqual(aliasSummary.items.map(item => item.designId), ['MS-005','MS-005','MS-005']);
assert.deepEqual(recoverableQuotation(aliasVariants, catalogue).map(item => item.designId), ['MS-005','MS-005','MS-005']);
for (const designId of ['MS-006','MS-007']) {
  const normalized=validateConfiguration(aliasItem(designId,1),catalogue,{submission:true});
  assert.equal(normalized.valid,true);assert.equal(normalized.value.designId,'MS-005');
}
const unknownAlias = clone(catalogue);unknownAlias.designAliases['unverified-photo']='unpublished-canonical';
assert.equal(validateConfiguration(aliasItem('unverified-photo',1),unknownAlias).valid,false);
assert.equal(summarizeQuotation([garment(1), garment(1, { id: 'g2', designId: secondDesign.id })], fixture).discount, 0);
assert.equal(summarizeQuotation([garment(2)], fixture, { staging: false }).discount, 0);
assert.equal(summarizeQuotation([garment(2, { options: { delivery: true } })], fixture).discount, 10000);
assert.equal(summarizeQuotation([garment(2, { options: { delivery: true } })], fixture).amount, null);
for (const groupItems of [[garment(6)], [garment(3), garment(3, { id: 'g2', designId: secondDesign.id })], [garment(1, { options: { groupOrder: true } })]]) {
  const summary = summarizeQuotation(groupItems, fixture);
  assert.equal(summary.journey, 'group'); assert.equal(summary.discount, 0); assert.equal(summary.items.length, groupItems.length); assert.equal(summary.amount, null);
}
assert.equal(summarizeQuotation([garment(1, { categoryId: 'uniforms-group-orders', designSource: 'advice', designId: undefined })], fixture).valid, false);
const uniforms = garment(1, { categoryId: 'uniforms-group-orders', designSource: 'advice' }); delete uniforms.designId;
assert.equal(summarizeQuotation([uniforms], fixture).journey, 'group');
assert.equal(summarizeQuotation([garment(5), { id: 'c1', kind: 'garment-care', categoryId: 'shirt', quantity: 500 }], fixture).journey, 'ordinary');
assert.equal(summarizeQuotation([garment(5)], fixture).journey, 'ordinary');
const specialFixture = clone(fixture); specialFixture.rules.prices[0].specialFabric = true;
assert.equal(summarizeQuotation([garment(2)], specialFixture).discount, 0);
const unconfirmedFixture = clone(fixture); unconfirmedFixture.fabrics[0].quantityDiscountEligible = false;
assert.equal(summarizeQuotation([garment(2)], unconfirmedFixture).discount, 0);

// Strict shape/type validation fails closed; malformed data does not throw.
for (const value of [null, [], 'item', 3, { ...garment(), price: 1 }, { ...garment(), paid: true }, JSON.parse('{"__proto__":{},"id":"x"}')]) invalid(value);
for (const quantity of [0, -1, 10000, true, '2', null, 1.5, NaN, Infinity]) invalid(garment(quantity));
for (const patch of [{ unitPrice: 1 }, { eligible: true }, { discount: 100 }, { priority: 'free' }, { groupOrder: 'yes' }, { careCodes: ['dry-cleaning'] }, { workCodes: ['shortening'] }, { delivery: 1 }, { careCodes: ['cleaning', 'cleaning'] }]) invalid(garment(1, { options: patch }));
for (const patch of [{ paid: true }, { verified: true }, { baseFee: 0 }, { endTime: '16:00' }, { activities: ['unknown'] }, { address: {} }, { participants: '2' }]) invalid(onsite({ appointment: appointment(patch) }));
invalid(garment(1, { fabric: { choice: 'select', id: 'unknown' } }));
invalid(garment(1, { fabric: { choice: 'advice', colourId: 'black' } }));
invalid(garment(1, { designId: 'unknown' }));
invalid(garment(1, { requirements: {} }));
invalid({ id: 'a', kind: 'alterations', quantity: 1, categoryId: 'suit', requirements: {} }, true);
invalid(onsite({ options: { groupOrder: false } }));
assert.equal(summarizeQuotation([], catalogue).valid, false);
assert.equal(summarizeQuotation(Array.from({ length: 51 }, (_, n) => garment(1, { id: `g${n}` })), catalogue).valid, false);
assert.equal(summarizeQuotation([garment(), garment()], catalogue).valid, false);
const malformedValues = [null, true, false, 0, 1, -1, '', 'x', [], {}, ['x'], { x: 'x' }];
for (const kind of ['garment', 'alterations', 'garment-care', 'onsite']) for (const key of ['id', 'quantity', 'categoryId', 'designSource', 'designId', 'fabric', 'options', 'requirements', 'appointment']) for (const value of malformedValues) {
  const item = { id: 'malformed', kind, quantity: 1, categoryId: 'suit', [key]: value };
  assert.doesNotThrow(() => validateConfiguration(item, catalogue, { submission: true }));
  assert.doesNotThrow(() => recoverableQuotation([item], catalogue));
}
for (const value of malformedValues) assert.doesNotThrow(() => appointmentQuote(value, catalogue));

// Persistence is a fresh allowlist; no hidden PII in IDs, schedule or free text.
const sensitive = garment(2, { id: 'Phone250700000000', requirements: 'PRIVATE-NAME EMAIL@example.test', appointment: appointment({ workload: 'PRIVATE-WORK', orderReference: 'PRIVATE-ORDER' }), arbitraryPII: 'PRIVATE-OTHER' });
const recovered = recoverableQuotation([sensitive], catalogue);
assert.equal(recovered.length, 1); assert.equal(recovered[0].id, 'i1');
const encoded = JSON.stringify(recovered);
for (const secret of ['PRIVATE', '@', '250700000000', 'address', 'date', 'startTime', 'orderReference', 'workload', 'participants', 'requirements']) assert.ok(!encoded.includes(secret), secret);
assert.equal(recovered[0].quantity, 2); assert.equal(recovered[0].fabric.colourId, 'black');
assert.equal(recoverableQuotation([{ ...sensitive, categoryId: 'PRIVATE-NAME' }], catalogue).length, 0);
assert.equal(recoverableQuotation([{ ...sensitive, fabric: { choice: 'select', id: 'PRIVATE-NAME' } }], catalogue).length, 0);
assert.deepEqual(recoverableQuotation(null, catalogue), []);
assert.equal(recoverableQuotation([onsite({ appointment: {} })], catalogue)[0].appointment.date, undefined);

console.log('PASS universal quotation engine: 12 rates, schedule, groups/discounts, missing prices, strict validation and safe recovery');
