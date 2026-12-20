/* Comprehensive actual compiled-page visual evidence. All authentication and
 * HTTP isolation is supplied by the shared protected-browser harness. The
 * separate private assistant image review is required for visual acceptance. */
'use strict';
process.env.PHASE_TWO_QA_SCOPE = 'visual';
process.env.REVIEW_ARTIFACTS ||= '/workspace/mrsewing-rebuild-records/phase-two-corrections-2026-12-04/browser/pages';
require('./phase_two_browser.cjs');
