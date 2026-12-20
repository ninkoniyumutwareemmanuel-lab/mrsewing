/* Real protected compiled media boundaries and no-JavaScript fallback.
 * No hosted, physical-device or field-performance claim. */
'use strict';
process.env.PHASE_TWO_QA_SCOPE = 'media';
process.env.REVIEW_ARTIFACTS ||= 'artifacts/image-delivery';
require('./phase_two_browser.cjs');
