/* Server-owned audit context for the preserved effective HTML agreement.
 * This is not authorization or activation of a review PDF. No customer data,
 * acceptance timestamps or new agreement conditions are invented here.
 */
import {effectiveTerms} from './terms-consent-data.js';

export function applyEffectiveTerms(fields) {
  fields['Terms Version'] = effectiveTerms.id;
  fields['Terms Document Type'] = effectiveTerms.kind;
  fields['Terms Document Route'] = effectiveTerms.route;
  fields['Terms Document SHA256'] = effectiveTerms.sha256;
  return fields;
}
