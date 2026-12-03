# Controlled final corrections — 2 December 2026

Reviewed baseline `5a65372c4fbe485fbf6ff35b1dbaba83f9ab4b28`; protected staging `phase1/customer-journey-repairs` only. Latest reference `2026-12-02-01` and owner directive govern. No general visual redesign, Main/production/account/budget change or paid service. Dynamic commit/CI/provider proof and private review credentials belong in the private development register, not deployed assets.

## Terms interface and legal boundary

`terms_reader.render` restores Main's image-based full-screen review reader at the existing root and explicit `/terms-and-conditions/review/`. Its original CSS, PDF/page-image bytes and registry remain preserved; only embedded close messaging extends the reader controller. Open/download identify the same registered V1.2 PDF; continuous scrolling, zoom, page counter and mobile/keyboard controls remain.

`terms_reader.decorate_contextual_terms`, called once through the idempotent `site_seo.finalize`, normalizes customer review/consent anchors to the preserved `/terms-and-conditions/current/` fallback and loads one deferred controller. `_templates/contextual-terms.js/css` creates one on-demand native dialog/iframe without serializing forms or storing sensitive customer values. Close/Escape/browser Back restore the previous page and focus; no document action accepts a checkbox. Explicit protected review links stay separate. Current HTML remains byte-identical; Privacy/Refund clauses and current FAQ presentation/answers remain. Ordinary Terms footer/directory entries are removed. Compatibility URLs and hashes survive.

**TERMS-EFFECTIVE-PDF-001 is a production blocker:** registry currentVersion=null and no registered effective PDF; Main V1.2 is staging-review only. No PDF/effective date/approval is manufactured. The contextual effective-document fallback is intentionally NOT claimed to satisfy final PDF-only acceptance. An authorized matching effective PDF plus explicit activation migration is required before that change. `effective_consent_metadata` fingerprints the unchanged HTML and reuses existing server identifier `general-2026-11-05-r6`; generated server metadata is attached after request validation. This records HTML identity, never PDF1.2 or legal review. Existing agreements and API client schema remain unchanged.

## Shared publication and protected Shop

Existing collection records174–176 carry explicit reviewed category placement and protected `shopEnquiry` approval. Names, descriptions, IDs, original WebP files/colours/black backgrounds and upload chronology are unchanged. `public_enquiries.design_reference_enquiries` projects eligible, approved references into the existing Shop enquiry renderer, never `shop-products.json` merchandise. Three statuses retain Available in Stock / Available on Backorder / Out of Stock; these three use **Available on Backorder**, with quotation/confirmation wording. No SKU/price/quantity/variant/stock/completed-work claim or sale API approval is invented. The original26 fingerprinted visual-enquiry records remain distinct and intact.

Shared approved-category publication and ordering feed Men/Women/styles/Showroom/Home/detail/explicit Shop quotations; raw uploads, proposed placements, held rights and unreviewed category assignments do not publish. New explicit publications outside legacy assignments require evidence-backed timezone-aware first-publication metadata. Unknown older dates retain established order; description/Shop-placement edits do not refresh chronology. Men now uses the same audience featured projection as Women, retaining style navigation. Our Work stays verified projects only.

Production Shop holding projection/navigation/noindex and checkout/payment/inventory restrictions remain. `prepare_release_candidate` excludes all review-only documents and private infrastructure; do not blind-merge protected Worker/runtime into production.

## Verification and future visual preparation

Focused tests cover registry/hash/body preservation, Main reader comparison, contextual opening/close/progress/explicit agreement, server-owned identity/forgery, Shop publication/merchandise separation, deterministic ordering/future eligibility, service panels, accessibility and responsive widths. Full configured Python/Node/browser regressions and repeated comparable mobile Lighthouse evidence are required. All external transports use mocks; hosted/provider/account results remain separate.

The complete route/template inventory and proposed representative pages are prepared in private task records. Future visual refinement must be separately approved on representative Home/service/gallery/detail/shared-info/Shop/form/FAQ/policy/About/Contact families before propagation. No visual redesign is performed here.

## Release limitations

No production deployment is authorized. Missing effective PDF, actual rendered staging-origin verification if network-blocked, isolated real provider/inbox receipt, actual hosting/current deployed pair, GTM/Google/Meta receipt and hosted rollback remain explicit gates. Local/CI/source or mock proof cannot substitute for these. Keep public Shop/native uploads and unapproved programmes inactive. Commit/push tested protected staging, provide complete private review link and evidence, update permanent register, then stop for owner review.
