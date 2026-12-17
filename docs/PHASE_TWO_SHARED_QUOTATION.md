# Shared quotation architecture — protected staging

Owner authority: consolidated Phase Two assignment revised 2 December 2026 and the explicit 3 December Express-assessment decision. Baseline: `6425ad0efee8cff6e40f8d140c344c03634bea92`, branch `phase1/customer-journey-repairs`. This document is internal development guidance, excluded from public artifacts.

## Authoritative sources

- `_data/universal-service-configuration.json`: nine category relationships, four services, included appointment activities, twelve approved base fees and explicit commercial activation holds.
- Existing design catalogue, publication/rights rules, suit categories and portfolio associations: photographs, names, permissions, publication order and verified same-garment relationships. `scripts/universal_quotation.py` projects these into one client/server catalogue. There are 29 unique quotation designs and two historical photograph aliases, `MS-006` and `MS-007` to `MS-005`. All previous reference routes and source records remain.
- Existing Fabric Guide collections, fabric-reference catalogue, colour catalogue and educational classifications: 34 request-only fabric references, 50 illustrative colours and 48 educational entries. Educational examples are not automatically commercially selectable. No new composition, tier, stock or price mappings are inferred.
- Existing policy, payment and benefit sources remain authoritative. Effective Terms HTML is preserved; no effective PDF is registered. Review-only PDF presentation is not contractual activation.

Run `python scripts/build_site.py`, then `python scripts/build_site.py --check`. Generated `assets/universal-quotation-catalogue.json`, `assets/universal-quotation-engine.mjs` and `functions/_lib/universal-quotation-data.js` must agree with their sources. Do not edit generated copies independently.

## One interface and calculation engine

`_templates/universal-quotation.js` and `.css` implement view-only photographs, multi-angle viewing, configuration, fabric information, My Quotation, group routing, the same-page enquiry and held payment presentation. `scripts/universal_experience.py` attaches progressive entry points while preserving native URL fallbacks. `scripts/phase_two_pages.py` renders the shared category and On-site layouts. Existing principal service and information-panel components remain in use.

`scripts/edge/universal-quotation-engine.mjs` validates and normalizes configurations on both client and server. Verified photograph aliases normalize before pricing, quantity aggregation and recovery. Manufactured garments alone determine ordinary/group routing; requested quantities above five are retained. The 5%/10% identical-design experiment is staging-only. Unknown charges remain unknown rather than zero. No actual garment/fabric/service price rows or synthetic test amounts are published.

Selection recovery stores allowlisted catalogue identities, options and quantities only. Names, contacts, addresses, dates, participants, workload, order/payment references and free text stay out of persistent recovery. Terms and fabric dialogs preserve live form state. A refresh therefore deliberately requires private appointment/contact information again.

## Existing API, compatible release pair

The existing `/api/selected-design-request` handler is extended, not replaced. `functions/_lib/universal-quotation.js` validates the universal payload, independently recalculates it, binds effective Terms server-side, emits a request reference only after provider acceptance and returns a bounded summary. Provider acceptance does not establish inbox receipt, a binding quotation, payment or a confirmed appointment.

Request tokens prevent tested concurrent/retry duplication within one isolate for 30 minutes. This is not durable cross-isolate or ambiguous-provider exactly-once delivery. Intake fails closed at its documented memory bounds. Do not claim stronger delivery guarantees without an approved durable mechanism and external evidence.

`scripts/prepare_release_pair.py` contract `mrsewing-public-enquiry-v3-universal1` requires ten compatibility cases against the recorded Main control. The public frontend depends on the existing production API alias `https://main.mrsewing-staging.pages.dev`; it is not a disposable preview. A future authorized release requires the matching backend first and the paired frontend afterward. Rollback restores the known working frontend/API pair. Use the archived matching verifier for historical v2 artifacts, not the v3 verifier as proof of v2 compatibility.

The authenticated staging Worker intentionally holds actual submissions and optional tracking. Browser acceptance uses explicitly isolated provider transports. No real customer enquiries or artificial advertising events are required for regression tests.

## Measurement and activation safeguards

The universal interface reuses existing first-party supporting-event names and one accepted-enquiry signal. The central tracking controller continues to enforce consent, withdrawal, private-DOM, URL/referrer, staging and duplicate protections. Supporting views/selections/progress are not lead conversions. No personal or free-text configuration data enters event parameters. Account identifiers, conversion actions, budgets and external settings remain unchanged.

Standard and Express requests for Alterations and Garment Care are accepted for staff assessment through both quotation channels. Availability, final price and completion require confirmation; no unconfirmed payment is enabled. The13December continuation corrects the older serviceDetails Express restriction using the same existing handler and explicit WhatsApp choice. Standard payload compatibility and all service-specific assessment conditions remain preserved.

Independent On-site appointments include seven activities with no task/personnel surcharge. Region and duration determine approved base fees; final tax treatment, complete payable amounts, feasibility and availability require confirmation. Order-linked complimentary/transport/extended/repeat/mixed rules, cancellation changes, Check & Fix scope, discount stacking and payment recipients remain separately controlled approval items. All real payment methods and binding payment remain inactive.

## Verification and handoff

Existing source, browser, API, consent, policy, SEO and Shop suites remain required. Focused tests are `universal_quotation_catalogue.py`, `universal_quotation_engine.mjs`, `universal_quotation_backend.mjs`, `universal_quotation_tracking.cjs`, `phase_two_pages.py` and `phase_two_browser.cjs`. Browser transports are isolated; screenshots and performance reports belong outside public assets or in protected CI artifacts.

Commit and push only tested protected staging. Record the exact commit, private review URL, actual CI/deployment evidence and external limits in the permanent private register. Main, production, public Shop, native uploads, live payments and advertising accounts are outside this phase's authorization. Stop for owner review after handoff.
