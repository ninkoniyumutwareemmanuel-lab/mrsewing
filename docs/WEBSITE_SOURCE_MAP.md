## 1 December implementation completion and new reference photographs

`terms_reader.production_terms_html` supplies the normal effective Terms root; its immutable `/current/` source remains the consent authority. Explicit `/terms-and-conditions/review/` retains the PDF reader. `prepare_release_candidate.STAGING_ONLY_PREFIXES` excludes that entire directory from production; `build_rebuild_preview` admits only the checksum-validated current review PDF and six manifested page images after authentication, with all other documents omitted.

Three exact owner-approved women’s references are registered in the existing collection/category/identity/inventory sources (MS-174–176, original upload d0117202). `media_sorting` uses verified-upload evidence without inventing publication/manufacturing chronology. `homepage_galleries.collection_items` and the women’s featured projection share the same ordered loader; safe optional `fit=contain` reaches both server/client cards. The enquiry prompt lives once in clothing-category-config. New pages have independent canonical/metadata/search-intent records; no Shop publication.

# Latest information architecture — 1 December 2026

Current governing reference: `2026-12-01-01`. Service-specific processes and approved completion estimates stay on each service page. Shared organization and scoped component: `_data/service-information-hub.json` + `scripts/service_information.py` + `_templates/service-information.css`; new `/payments/`, existing `/benefits/` and `/delivery-and-collection/`, concise `/customer-information/` retaining13topic/numeric anchors. Dedicated metadata remains in public-page-seo/search-intent; shared public labels are centrally derived for tracking/search. See `INFORMATION_ARCHITECTURE_IMPLEMENTATION.md` for preservation and verification. Historical architectural notes below are superseded only within the latest owner scope. No Main/production/accounts/budgets change.

# Website source map

## Current architecture — Phase 2B, 28 November 2026

The owner's Service Page Architecture directive supplements the four V1 masters. Four service homepages are Custom Tailoring, Suits, Alterations & Repairs and Garment Care. Combined Repair & Care is an option within the latter two. Shop is included in the development/review schedule; public release and purchasing remain separate decisions. Current authorization ends after the protected Phase 2B review, not Main publication. The Phase 2A notes below are historical where this clarification supersedes them.

| Responsibility | Actual source and consumers |
|---|---|
| Independent Suits information page | `_data/suits-homepage.json`, `scripts/service_homepages.py`, `_templates/service-homepages.css`; `customer_site.outputs()` generates `suits.html`, then `build_clean_urls.py` generates `/suits/index.html`. Suits is removed from the legacy holding-page loop. One approved hero, no gallery |
| Service navigation | `_data/site-shell.json` owns the four destinations. `site_shell.py`, Home service cards and the About service picker reuse them. `/suits/` replaces the temporary Custom Tailoring anchor; old S01 anchors remain compatible |
| Custom Tailoring corrections | Existing `_data/custom-tailoring-content.json` and `custom_tailoring_landing.py`; own fabric/design/both/Special distinctions, direct existing enquiry, shared options, contextual Suits/Alterations/Care cards and published FAQ answers |
| Universal options foundation | `_data/service-options.json`, `scripts/service_options.py`, `_templates/service-options.css`; six Service Options & Convenience summaries derive service-specific timing, transport and charges from `customer-policy-facts.json` through the public visibility adapter. Only S01/Suits are wired now; other service pages remain their own later phases |
| Quotation calculations | `scripts/quotation_commercial.py` projects approved policy facts into `quotationPolicyFacts` JSON and generated `functions/_lib/quotation-commercial-data.js`. The existing browser `quotation-arrangements.js` and server `quotation-details.js` consume the same fees/deadline values. Accepted customer agreements are not rewritten |
| Direct suit quotation | Existing `/request/custom-tailoring/?suit=1`, mode `direct-suit`; existing six-section form, request controller and `/api/selected-design-request`. `_templates/request-context.js` and `request-draft.js` keep its state separate from selected-design and Special enquiries. No second form provider or API |
| Selected suit browsing | Existing `suit_references.py`, collection builder and selection/session/fabric/dialog controllers; parent and Add/Change Designs links now return to `/suits/`, while old routes remain valid. Original IDs/photos/quantities and quotation flow identities remain intact |
| SEO and FAQ ownership | Effective titles/descriptions in `public-page-seo.json`; intent in `seo-search-intent.json`. S01 owns custom clothing, I01 broad suit information, men's/women's/style pages keep distinct intent. Published FAQ answers remain in `customer-faqs.json`, expanded at render time; source links now point to the right owner |
| Offer layout stability | Existing `announcement-bar.css` reserves normal-motion row height before its initializer; reduced-motion/no-JS show all messages statically. No promotion or eligibility change |

For approved shared-rule changes, inspect its source, scope and current quotation consumers, edit the authoritative record, regenerate, run propagation/validation tests and review the published projection. Do not change a copied number in generated HTML/JavaScript. Legacy consumers are migrated deliberately with their page phases; this foundation does not claim a complete CMS, scheduling dashboard or all-site commercial migration.

Verification includes `tests/service_options.py`, `tests/suits_homepage.py`, `tests/direct-suit-validation.mjs`, `tests/direct-suit-form.spec.cjs`, `tests/announcement_layout.cjs`, existing selection/fabric/consent/Shop suites, SEO/sitemap and deterministic build checks. Use only synthetic provider interception on staging. Native uploads remain disabled until the existing private database/storage/staff/spam/privacy/email prerequisites pass; do not show an operational file control meanwhile. Protected preview denies real submissions and advertising traffic.

Preserve the six existing Ads destinations and `/suits.html` → `/suits/` query/hash-compatible migration. Staging is authenticated and noindex; I01's production-source index eligibility is distinct from actual Google indexing. Post-production Search Console inspection and monitoring remain a separately authorized release procedure. Private masters, review credentials, permanent register, screenshots and internal reports remain outside deployed assets.

## 28 November 2026 — current rebuild, through Phase 2A

The four owner-supplied Version 1 masters govern this isolated rebuild. Phase 1 homepage is owner-reviewed; Phase 2A changes only Custom Tailoring and necessary shared form compatibility. The next Suits hub (Phase 2B) is held for explicit approval. Historical recovery/release instructions below remain history and do not authorize Main publication.

| Owner | Source | Consumers / edit workflow |
|---|---|---|
| Shared navigation and footer | `_data/site-shell.json`, `scripts/site_shell.py`, existing shared templates | All rebuilt pages; contact, hours and social facts retain `business.json`, `business-hours.json` and `contact-v2.json` owners |
| Homepage editorial content | `_data/homepage-content.json`, `scripts/homepage_content.py` | Approved Phase 1 homepage; do not duplicate service policies or photo lists |
| S01 Custom Tailoring editorial content | `_data/custom-tailoring-content.json`, `scripts/custom_tailoring_landing.py` | `/services/custom-tailoring/` via `customer_site.service_page`, `build_customer_release.py` and `build_journey.py`; `tailoring_services_hub.py` is a compatibility delegate only |
| S01 styling and hero | `_templates/custom-tailoring-landing.css`, existing shared hero and `_data/service-hero-images.json` | Scoped landing styling; no replacement image or new media registry |
| S01 customer rules | `_data/customer-policy-facts.json` through `customer_policies.facts` and `public_content.public_texts` | Editorial records reference rule keys; change approved facts once, then rebuild and test all consumers. Do not type another independent policy in S01 |
| Suit category orientation | `_data/clothing-category-config.json`, `clothing_categories.active`, existing gated collection loader | Existing `landingRoute` opens the independently accessible men's/women's category. Showroom `url` still derives its filter. Until Phase 2B, preserve the `tailoring-hub-categories` anchor used by shared navigation |
| S01 SEO | `_data/public-page-seo.json`, `_data/seo-search-intent.json` | Unique custom-clothing intent; broad suits belongs to I01 and gender/style searches to their existing pages. URL/canonical and sitemap eligibility preserved |
| Direct custom-clothing enquiry | Existing `/services/custom-tailoring/special-order/`, `_templates/customer-interactions.js` | Reuse the existing form/dialog; same unfinished context reopens in place. New context or a completed submission loads a fresh form. All selected-design, fabric, validation/provider and consent contracts retain their existing owners |
| Protected preview | `_data/rebuild-preview.json`, `_templates/rebuild-preview-worker.js`, `scripts/build_rebuild_preview.py` | Generated `_worker.js`/`_routes.json`; authenticated, noindex/no-store, source denied, submissions and external tracking blocked. Never commit the owner's raw review credential |

Run `python scripts/build_site.py`, its `--check`, `python tests/custom_tailoring_architecture.py`, SEO/sitemap checks and the existing customer browser runner. Browser runner includes `tests/custom_tailoring_landing.cjs` with a real validator and mocked provider; that is not actual inbox-receipt evidence. The permanent development register, master copies, private review link and screenshot/test reports live outside deployed website assets.

For every phase/correction: update the permanent register, test, commit/push **only** `phase1/customer-journey-repairs`, provide the complete private staging link plus branch/commit/results/limits/next phase, then stop for owner review. Keep the pre-rebuild staging backup tag recoverable. Do not alter `main.mrsewing-staging.pages.dev`: the live site still depends on that Main API deployment. No Main, live hosting, advertising or commercial-policy changes are authorized here.

Last reconciled: 25 November 2026. Start with [the dated master register](WEBSITE_RECONCILIATION_2026-11-25.md), `AGENTS.md` and `.github/customer-content-reference/README.md`. The authorized implementation branch is **phase1/customer-journey-repairs**. Main and the official website are read-only during this recovery.

## Sources and generated outputs

Edit the source named below, rebuild, inspect the diff and commit its generated output together. Direct edits to generated HTML/assets can disappear on the next build.

| Area | Authoritative source | Generated/customer destination |
|---|---|---|
| Build orchestration | `scripts/build_site.py` | Root HTML, clean route directories, browser assets, redirects, sitemap |
| Header, footer and navigation | `_templates/homepage-header.html`, `_templates/homepage-footer.html`, `scripts/custom_tailoring.py:component`, `scripts/shared_components.py`, `_data/homepage-guides.json` | Shared rendered navigation; retain responsive controllers and deliberate legacy wrappers |
| Homepage | `scripts/build_homepage.py`, `_templates/homepage-tailoring.html`, `_templates/homepage-tailoring.css`, homepage section templates | `/`, `assets/homepage.js` |
| Homepage photos, order, videos | `scripts/homepage_galleries.py`, `scripts/media_sorting.py`, `scripts/homepage_video_cards.py`, `_data/media-video-records.json`, `_data/collection-designs.json` | Two opposite-direction photo rows, silent video cards or approved fallbacks |
| About / Contact | `scripts/build_about.py`, `_templates/about.html`; `scripts/build_contact.py`, `_templates/contact.html`, `_data/contact-v2.json` | `/about/`, `/contact/` and legacy aliases |
| Services hub | `scripts/tailoring_services_hub.py`, `_templates/tailoring-services-hub.css`, `_data/customer-release.json`, `scripts/customer_site.py`, **generator `scripts/build_journey.py`** | `/services/custom-tailoring/` |
| Other service pages | `_data/customer-release.json`, `scripts/customer_site.py`, `scripts/build_journey.py`, `scripts/garment_care.py` | Alterations, care, mobile, VIP and service-specific detail pages |
| Central Showroom and categories | `scripts/build_collections.py`, `_templates/collections.html`, `_templates/collections.css`, `assets/collections-v3.js`, `_data/clothing-category-config.json`, `scripts/clothing_categories.py` | `/collections/`, `?gender=men` / `?gender=women`, existing men's/women's categories and design details |
| Design and media records | `_data/collection-designs.json`, `_data/collection-id-registry.json`, `_data/collection-image-inventory.json`, `_data/suit-reference-categories.json`, `_data/customer-projects.json` | Approved design/project photographs; originals retain filename/path and exact selection identity |
| Shop catalogue | `_data/shop-products.json`, `_data/shop-public-enquiries.json`, `scripts/shop_catalog.py`, `scripts/public_enquiries.py`, `scripts/build_commerce.py`, `_templates/commerce.*` | `/shop/` and product/category pages; API reconstructs trusted stock/price |
| Shop staging preview | `scripts/shop_preview.py`, `functions/shop/[[path]].js`, `functions/_lib/shop-preview-handler.js` | Host-gated enquiry display; no automatic stock or purchase approval |
| Fabric Guide | `scripts/customer_guides.py`, `scripts/fabric_collections.py`, `_data/fabric-collections.json`, `_templates/fabric-showroom-*.html`, `_templates/fabric-showroom.js`, `_templates/fabric-journey.*`, `_data/fabric-colours.json` | Text-first `/guides/fabrics/` and seven collection pages; see fabric recovery report for selection data contract |
| Measurements Guide | `scripts/customer_guides.py`, `_data/measurement-guide-images.json`, `_data/customer-guide-images.json` | `/measurements/`; approved measurement illustrations are distinct from rejected fabric imagery |
| Policy facts | `_data/customer-policy-facts.json`, `scripts/customer_policies.py` | Shared service-scoped operational wording/placeholders |
| Customer information / order process | `_data/customer-information.json`, `_data/customer-release.json`, `scripts/customer_information.py`, `scripts/customer_site.py` | `/customer-information/`, `/our-process/`, service guidance |
| FAQs / search / schema | `_data/customer-faqs.json`, `scripts/faq_help.py`, `scripts/customer_policies.py` | `/faq/`, topic pages and synchronized answers/search/FAQ JSON-LD |
| Refund / privacy | `scripts/refund_page.py`, `scripts/privacy_page.py`, shared approved facts and existing page data | `/refund-policy/`, `/privacy-policy/` |
| Terms registry and reader | `_data/policy-documents.json`, `scripts/terms_reader.py`, `scripts/render_terms_page_images.py`, `_templates/terms-reader.*` | `/terms-and-conditions/`, exact PDF download and genuine rendered pages; `/terms-and-conditions/current/` preserves effective consent |
| Internal approved prices | `_data/suit-package-prices.json`, `_data/tuxedo-package-prices.json`, `scripts/suit_pricing.py` | Internal quotation inputs; public presentation and Shop prices have separate approval scopes |
| Business settings | `_data/business.json`, `_data/contact-v2.json`, `_data/business-hours.json`, `scripts/sync_business_hours.py`, `scripts/sync_business_schema.py` | Verified identity/contacts/locations/hours; preserve Downtown appointment qualification |
| Selected designs and request context | `_templates/design-selections.js`, `_templates/design-selection-sharing.js`, `_templates/request-context.js`, `_templates/quotation-arrangements.js`, `scripts/selected_designs.py` | Selected Designs → shared fabric → quotation; exact photographs/quantities preserved |
| Quotation / booking / service forms | `scripts/customer_site.py`, `scripts/consultation_form.py`, `_templates/customer-site.js`, relevant request/quotation templates | Existing request/review/explicit-submit journeys and R65 modal wrappers |
| Source boundary / release preparation | `functions/_middleware.js`, `scripts/prepare_release_candidate.py` | Internal source/data 404 on every runtime host. Static hosts require the separate public-only artifact; private compiler inputs are never static assets. Public Git history is unaffected. |
| Receiving pipeline | `functions/api/`, `functions/_lib/selected-design-handler.js`, `functions/_lib/quotation-details.js`, `functions/_lib/fabric-preferences.js`, `scripts/edge/request-data.mjs` | Validated existing provider; mocked in tests; no automatic order/appointment confirmation |
| Consent / analytics | `scripts/whatsapp_consent.py`, `_templates/whatsapp-consent.js` where retained, `_data/meta-pixel.json` and shared interactions | Latest direct WhatsApp flow; forms retain consent; opt-in analytics scoped to approved hosts |
| SEO | `_data/page-seo.json`, `_data/seo-search-intent.json`, `_data/route-aliases.json`, `scripts/site_seo.py`, `scripts/build_public_routes.py` | Canonicals, clean URLs, exact redirects, sitemap, robots, host-scoped staging noindex |
| CI | `.github/workflows/r59-staging-build.yml`, `.github/workflows/terms-reader-qa.yml` | Exact-event, verification-only checks; no automatic generated commits |

The table describes actual responsibilities; it does not grant publication rights or imply every historic source is active. See the recovery reports for obsolete and pending records.

## Owner workflows

**Find a photograph:** search its original filename using `rg -n --fixed-strings 'filename.webp' _data docs`. Check the design ID, original path, view/family, approval/classification and image inventory. Reuse its existing asset rather than duplicating or renaming it. Do not infer ready stock or company authorship.

**Add a clothing category:** use `_data/clothing-category-config.json` plus genuinely eligible designs in the collection records and category assignments. Keep the current two initial categories. Empty/unpublished groups must not appear automatically. Future categories need reviewed garment-specific quotation support, not only a new visible card.

**Change featured homepage media:** use the existing approved homepage gallery/video source and exact publication metadata. Original MP4s are preserved; playback must use validated silent derivatives and matching approved posters. Use the preparation script and tests; never substitute an original with audio when a derivative is missing.

**Update a shared customer rule:** verify scope/date/approval, update the authoritative fact once, use existing placeholders in FAQs/service guidance, preserve service exceptions and prior approvals. Rebuild and test rendered text, search and schema together. New proposals remain pending.

**Update an internal price:** edit the approved internal price record with its source/effective scope; preserve historical quotations. Do not publish it merely by changing a JSON value. Shop products retain their own independently approved price/availability records.

**Replace Terms:** follow [policy document workflow](POLICY_DOCUMENT_WORKFLOW.md). Preserve original bytes and version archives; compare full text/sections, record actual version and approval, render genuine page images, update manifests/download/reader together and test identical bytes. Staging review is separate from contractual activation. A filename or six-page count alone is insufficient.

## Build, test and deployment

Run `python scripts/build_site.py`, then `python scripts/build_site.py --check`. Run the recovery test runner, source/SEO/sitemap checks, PDF/media checks and relevant browser mocks listed in the master register. Review the complete diff and commit both sources and generated outputs. CI uses the event commit and never pushes a generated commit over later work.

Push only `HEAD:phase1/customer-journey-repairs`. Verify its exact Cloudflare check and actual served content at **https://mrsewing-staging.pages.dev/**. Preview URLs are evidence for that deployment, not proof that the permanent address follows the same branch. See [staging deployment workflow](STAGING_DEVELOPMENT_WORKFLOW.md) for required settings/access and production-backend protection.

Main release is a separate owner-authorized process. Do not promote new staging policies or unfinished features automatically.

## Backups and cross-session handoff

The original dirty R54 workspace remains at `/workspace/mrsewing`. Its binary patch/archive and all-ref Git bundle are under `/workspace/recovery/2026-11-25/`; the active clean recovery implementation is `/workspace/mrsewing-recovery`. Keep these distinct. The local `recovery/staging-before-reconciliation-2026-11-25` reference preserves the initial remote staging tip. Do not reset or copy entire older trees over this baseline.

Every future task should record branch/HEAD, owner instruction, applicable source version, unfinished changes, tests, exact deployment evidence and unresolved decisions in the dated reconciliation register before handing off.

## 26 November pre-launch preparation

See [the pre-launch brief](PRELAUNCH_BRIEF_2026-11-26.md). This is release preparation only; no Main merge or production deployment is authorized. `scripts/audit_release_routes.py` and `tests/prelaunch_routes_browser.cjs` create complete local HTTP/rendered canonical evidence outside the checkout. They do not verify Google indexing or actual Cloudflare/production responses.

`python scripts/prepare_release_candidate.py --output /tmp/mrsewing-candidate-unique` prepares a public-only production projection and separately stored runtime compiler inputs, without deploying. `--check` verifies exact public and runtime bytes. Choose a fresh output path; existing candidates are preserved. Production Terms use the existing effective HTML body while staging retains the actual received PDF reader. No PDF activation or effective date is inferred. The final source must be committed and clean before freezing a candidate. Follow the separately authorized hosting/API verification and rollback procedure before any future Main release.

### Final targeted release preparation

Read [the final release brief](FINAL_RELEASE_PREPARATION_2026-11-26.md) and current source `versions/2026-11-26-02`. `_data/shop-release.json` and `scripts/shop_release_hold.py` control temporary Shop navigation/indexing and production-only holding views; the real staging catalogue/APIs/forms remain intact. Restore only after a reviewed decision and regression checks. `_data/advertising-measurement.json` records unavailable Google configuration; `_templates/enquiry-measurement.js` and existing request/WhatsApp hooks emit non-network, non-PII first-party signals only. Google/Meta conversion transport is not activated by adding a signal or changing a configuration label; genuine destination, consent/privacy and external receipt validation are required.

##26November customer experience additions

- Shared labels: `_data/customer-interface-labels.json`, `scripts/customer_interface.py`. Header Services/Guides and keyboard/mobile behavior: `_templates/shared/navigation.js` and `navigation.css`.
- Guided selected-suit dialog: `_templates/tailoring-request-dialog.js`/`.css`, included by `scripts/customer_site.py` in existing design-selection outputs. Same-origin existing routes and actual validators/provider are reused; no second form backend. Existing standalone bookmarks remain supported.
- Compact design/quantity review: `_templates/design-selections.js`/`.css`. Explicit Add/Change handoffs inherit only their own unexpired per-tab draft through `_templates/selection-session.js` and `_templates/request-draft.js`; deliberate independent selections do not inherit another enquiry.
- Service landing renderer: `scripts/service_landings.py`, `_templates/service-landings.css`, `_data/service-contact-actions.json`. WhatsApp number is read from approved business data; existing forms remain available. Legacy unfinished subscription entry routes fall back to VIP, with internal implementation preserved.
- About profile: `_data/about-leadership.json`, `_templates/about-leadership.html`, `scripts/build_about.py`. Missing/unapproved title/biography/portrait never render.
- Audit inventory/SEO comparison: `scripts/audit_customer_experience.py`; full internal review package and evidence are outside deployed app assets under `/workspace/review/2026-11-26/`.
- Regression commands: existing build/check, SEO/sitemap/recovery checks, six backend validation scripts, `tests/analytics_privacy.cjs`, `tests/tailoring_request_dialog.cjs`, `tests/customer_gallery_browser.cjs`, `tests/customer_navigation.spec.cjs`, `tests/home_about_customer_experience.cjs`, `tests/service_landings_browser.cjs`. See the current comprehensive review report for results and limitations.


##27November tracking and conditional release
Current sources:versions/2026-11-27-01; brief docs/TRACKING_IMPLEMENTATION_2026-11-27.md. _data/advertising-measurement.json owns the supplied exact Ads/GTM mapping; scripts/build_tracking_workspace.py generates .github/tracking/gtm-workspace.json for merge/import into the existing container (not automatic account publication). _templates/customer-tracking.js/.css own fresh consent, minimal GTM events, context gates and per-tab attribution; scripts/customer_site.py emits a minimal public runtime configuration. _templates/meta-event-adapter.js reuses the existing dataset and supported browser events, with no invented CAPI credentials. Legacy assets/meta-pixel.js is retired; _templates/customer-interactions.js no longer loads it. Standard contact/provider hooks remain in the existing controllers; all generated outputs are rebuilt.
Privacy disclosure source is _data/customer-release.json plus _data/privacy-layout.json; current Terms legal body remains unchanged. Active account receipt, GTM workspace review/publication, actual isolated provider/inbox and hosting verification are separate gates, never inferred from IDs, mocks or CI. Main is conditionally authorized only after mandatory website gates; otherwise preserve staging and report blockers.


##29November2026 — remaining rebuild completion / shared information

Latest scope/reference: `.github/customer-content-reference/versions/2026-11-29-01/`. Main/live remain protected. Local isolated branch `rebuild/architecture-phase1-2026-11-28` publishes only normal commits to `phase1/customer-journey-repairs`; latest remote staging tracking work must remain an ancestor, never overwritten.

| Customer feature | Editable source / owner | Build / protection |
|---|---|---|
| Service Information & Options | `_data/service-information-hub.json`, `scripts/service_information.py` | Existing `/customer-information/`; approved facts via customer_policies/public_content; numeric legacy anchors retained |
| Shared service buttons | `_data/service-options.json`, `scripts/service_options.py` | Four services link the same full-rule sections; no second commercial authority |
| Navigation / Shop review visibility | `_data/site-shell.json`, `scripts/site_shell.py`, `scripts/custom_tailoring.py` | Authenticated rebuild opt-in in rebuild-preview.json; production projection explicitly strips Shop nav and holds direct routes |
| Mobile dropdown | `_templates/shared/navigation.css` and navigation.js | Header z-index applies with/without optional site-header wrapper; protected Worker browser regression |
| Alterations / Care / Mobile / VIP content | `_data/service-landings-content.json`, scripts/service_landings.py | Dedicated pages preserve distinct scope, requirements, quotes, service-specific timing, related services and existing FAQ records |
| Adaptive service garments | scripts/service_request_fields.py, _templates/customer-site.js, request-draft.js | Existing quotation API; strict functions/_lib/service-details.js reconstructs garments/quantities/options server-side; positive provider acknowledgement only |
| Shop catalogue/enquiry | scripts/build_commerce.py, shop_catalog.py, _templates/commerce.js/css |26fingerprinted enquiry displays;0sale listings; stock/prices/publication records untouched; current Terms acknowledgement before manual WhatsApp handoff |
| Category/style/design/Our Work | scripts/suit_references.py, build_collections.py, build_journey.py, assets/collections-v3.js |28eligible design cards server rendered;12initial JS pagination;5verified project stories; centralized sorting/rights and selections retained |
| Fabric / measurement / About | scripts/customer_guides.py, fabric_collections.py, build_about.py, _templates/about.html |7collections/26styles/17patterns/50illustrative colours; text-first when verified stock imagery unavailable; no invented leadership content |
| Per-page SEO | _data/public-page-seo.json, seo-search-intent.json, seo-keyword-map.json, scripts/site_seo.py |70useful index-eligible canonical production routes; forms/Shop/draft/thin helpers deliberately excluded; authenticated staging noindex independently enforced |
| Google / Meta | Existing advertising-measurement.json, meta-pixel.json, _templates/customer-tracking.js/meta-event-adapter.js |Latest Main PR10 reconciled; consented source mappings preserved. Private Worker blocks all production vendor calls and API writes. No account-side publication or event receipt inferred |
| FAQ search | scripts/faq_help.py + service_information.search_entries |Shared hub section model supplies searchable approved answers; old FAQ IDs and deep links retained |

Run complete build then --check; service_information/service_options +SEO/site-shell/Shop/media/legal/security/regression suites, service-request server validation and existing browser runner (now includes adaptive service requests and gallery/guide completion). CI verifies exact event output, never auto-commits or pushes. Business changes require source approval and new dated references. Future production needs separate owner authorization, real provider/hosting/account verification and rollback plan; do not copy the authenticated rebuild Worker/configuration into Main. Keep private keys, masters, reports and screenshots outside the deployed allowlist.

## Controlled correction phase — reviewed6936bbad

Work is now in a separate checkout on the actual protected branch `phase1/customer-journey-repairs`; the previous reviewed worktree and all earlier work remain preserved. The latest `2026-11-30-01` reference and `docs/CONTROLLED_TECHNICAL_CORRECTIONS_REGISTER.md` narrow implementation to NAV/PAY/consent/validation corrections plus evidence-first CONTENT001–007 review.

- `scripts/service_information.py`: fully route-qualified topic links and one concise, source-attributed tailoring payment notice; full rules stay in the hub. S01 and men's/women's renderers reuse the notice.
- `_templates/customer-tracking.js` and the narrow Meta adapter revocation handler: same-origin consent storage/lifecycle synchronization, revision-bound pending/attribution data, delayed-SDK queue withdrawal and existing identifier/event/dedup protections.
- Existing customer/quotation/commerce controllers and owned API validators: active/inactive field and request-boundary consistency; no new API/provider/business rule or Shop publication.
- Focused NAV/PAY, across-tab consent and frontend/API matrix regressions supplement the full established suite. Scope-preservation tests protect unchanged policies, identifiers, privacy/event definitions, metadata and publication settings.
- `_data/customer-faqs.json`: three factual descriptions corrected; the existing FAQ builder regenerates cards, topic metadata, FAQ schema and search. Approved benefit numbers and existing IDs/links remain unchanged.
- Existing `_data/customer-policy-facts.json.programmes` and `scripts/programme_policies.py` own recorded loyalty/referral/group values and summary conditions; commerce and benefits projections consume them without a calculation or payout engine. The separately reviewed loyalty SEO copy is retained with a source-drift regression guard.
- CONTENT authority review records are decisions/evidence, not automatic public policy changes. A newer proposal or existing page is not proof of approval. Preserve existing explicit approved arrangements unless supersession is verified; owner decisions remain necessary for unresolved conflicts.

Keep detailed private review links, account evidence, keys and technical audit material outside the deployed allowlist. All protected stage submissions/production tracking remain isolated; actual hosting/provider/account verification is a separate layer. Stop for owner review after the tested staging handoff.


## Approved technical optimization — baseline9cb4a07b

- `scripts/build_collections.py`, `_templates/collections.html`/`.css`, `assets/collections-v3.js`: source-derived first-image hints, SSR hydration/eager priorities, stable filter space and cached search processing. Existing photos/rights/order/families remain authoritative.
- `_templates/homepage-corrective.js`: hero-aware idle automatic video scheduling and Save-Data behavior; original media/quality/manual controls are unchanged. `scripts/site_seo.py` inlines the exact small shared styles at the same cascade positions on Home/Showroom only; request style delivery is retained.
- `_templates/tailoring-request-dialog.js`: one conditional progress display, separate from unchanged request payload and analytics step IDs. Shared footer/contact source wrappers use named group semantics.
- `_templates/customer-tracking.js`, `enquiry-measurement.js`, `meta-event-adapter.js`: consent-bound minimal success handoff, receipt/reload deduplication and finite reporting. `scripts/tracking_reporting.py` derives labels from existing public sources; no new catalogue or destination registry. Existing tracking identifiers and privacy/safe-context guards remain protected.
- `scripts/customer_site.py`: generated non-indexable/no-referrer `/enquiry-received/`, safe direct-entry state, no form/customer data. This page alone is never submission evidence. `scripts/site_seo.py` includes bounded local-only health counters from `_templates/technical-health.js`; no messages, stack, URLs, form values, storage or external telemetry.
- `scripts/prepare_release_pair.py` wraps the existing public projection/runtime; `scripts/check_release_health.py` supplies opt-in GET-only checks with local results. See `docs/TECHNICAL_RELEASE_PAIR.md`. Original CNAME bytes pass through the production projection; no DNS or account settings change. Local verification/rollback is separate from actual hosting/provider/inbox/account verification.

Only tested protected staging may be committed/pushed. Keep private credentials, performance reports, evidence and compiled release-pair directories outside public assets. Main/production, advertising accounts/budgets, native uploads and unapproved policies remain held. Stop for owner review after the final handoff.
