# Shared photograph publication

Owner authority:17 December2026 photo-publication instruction and the exact uploads in `a9c3e598566825556a115ceab36ef50300c4dadf` and `7cdf9bbe4f2dda3c916701aa4a7b4ee5cc8d93f0`. Protected staging only. No native upload system, second database, public Shop, checkout, price or production activation is introduced.

## One garment, one image sequence

`_data/collection-designs.json` owns each garment's stable identity, reviewed categories, description, complete photograph sequence and first-publication timestamp. Put the approved cover first within that garment. Other photographs remain views/styling references of that one record, not separate products or billable garments.

A new completed project can use `sourceDesignId` in `_data/customer-projects.json`. The project keeps its own slug, completion evidence, customer-publication permission and relevant `serviceRoutes`. `scripts/project_catalog.py` resolves its title, description, images and publication date from the canonical garment. Do not copy an independent image list or contradictory publication date into a linked project. Legacy independent project records and their URLs remain supported unchanged.

The link is explicit and validated. File arrival or similar appearance does not establish completed work, customer permission, category placement, stock or a shared garment. Held/unapproved designs, missing completion/permission evidence, conflicting dates, duplicate linked projects and missing source assets fail closed. References classified as design inspiration cannot become completed-work projects through this link.

## Newest first

Every new approved record needs timezone-aware `published_at` plus `published_at_evidence`, assigned once for its first authorized website publication. `scripts/media_sorting.py` remains the shared authority. Sorting happens before filtering, pagination and preview limits, with stable ID ties. A caption edit or rebuild does not reset the garment's first-publication date. When a genuinely new photo is approved, record its own `published_at`, evidence and explicit `publicationPermission` in the canonical image entry. The shared sorter promotes the entire family by its latest approved photo publication while retaining its cover and view order. An unapproved or unproved image date does not promote the record. Never use filenames or filesystem modification dates as publication authority.

Historical records with missing first-publication evidence retain their established migration order; their old dates are not fabricated. A new timestamp does not approve a held image or override a photograph/merchandise publication gate.

## Automatic destinations

Once the canonical record and its permissions/metadata are approved, the existing generators provide:

- Existing relevant Home travelling garment galleries. The existing Home hero/design is preserved; unused optional completed-work preview helpers are not claimed as additional rendered Home sections.
- Showroom/Outfits, garment details, relevant audience/style collections and Latest Designs previews.
- One Our Work card and dedicated project page, including every associated photograph, canonical/social metadata and sitemap eligibility.
- Relevant ceremony/graduation service previews through explicit approved `serviceRoutes`; no unrelated project is assigned by visual inference.
- Shared photograph viewing and My Quotation configuration under the canonical garment identity.
- Protected Shop listing/category/detail only when the existing `shopEnquiry` approval is enabled. Eligible reference enquiries remain Available on Backorder, quotation-only, without invented SKU, stock, variations or prices. Genuine completed work is labelled separately from design inspiration; the original customer's garment is not offered for sale.

No separate photograph list is maintained on each destination. New published designs must have reviewed category metadata; raw uploads are not automatically published merchandise. Shop navigation/indexing/checkout restrictions remain independent of photo publication.

## Source images and responsive delivery

Keep exact owner-approved originals. Record every original and derivative in `_data/collection-image-inventory.json` using the existing inventory structure and retain source associations, permission and provenance. Do not bypass `validate_inventory_paths` or hide unknown images from it. Owner upload-only commits can fail this validation until their approved paths and metadata are registered.

Use `_data/image-delivery.json` for responsive WebP derivatives, preserving aspect ratio, colour, background and all visible content. No upscaling or unnecessary crop. Keep original bytes and a full-size fallback. Publish a derivative only when its quality and transfer benefit are reviewed. The same delivery entries supply project, collection and protected Shop photographs; individual pages do not maintain copies. Shop references retain responsive candidates for every angle.

Before publication, inspect exact files, grouping, garment details, all visible people/information and documented permission. Use descriptive alt text for each actual view; do not infer identities, customer history or manufacturing details from an image. Keep any unverified image out of rendered surfaces while preserving its original file/history.

## Legacy Navy Graduation Suit

Canonical `MS-177`; one project `/our-work/legacy-navy-graduation-suit/` and one protected Shop reference. The exact owner description remains unchanged. The first five approved originals are ordered cover03, portrait01, duo02, academic04, angled05. Append the three Midnight Navy cap/standing/seated styling photographs. Their alt text and project/Shop note identify the navy blazer with cream trousers rather than describing them as matching navy-trouser angles. The original full-suit cover remains first.

The owner explicitly confirmed permission for both people and visible names in the Legacy photographs, including the duo, and approved the three additional project photographs. This records owner-provided permission, not an independent third-party rights audit. No photograph is substituted, removed or altered. The Photography Handbook has not yet been supplied; its additional export, composition or brand-specific requirements cannot be certified until inspected.

## Build and review

After the single source/permission/inventory update, run `python scripts/build_site.py` then `python scripts/build_site.py --check`. Run the existing publication/media/Shop/SEO/privacy/API regression and the focused `project_publication_link.py`, `photo_publication_delivery.py`, `legacy_graduation_publication.py --rendered` suites. Verify actual mobile/desktop viewer, every angle, quotation context and no broken images or unintended additions. Keep external message/ad transports isolated.

Commit/push only the tested protected staging branch. Report exact revision, complete changed-file list, placements, screenshots, tests, responsive/original hashes, CI/provider status and actual hosted-access limitations. Do not equate source/CI/provider success with actual hosted verification, indexing, inbox receipt, advertising receipt or owner acceptance. No Main or production publication is authorized.
