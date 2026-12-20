# Owner-authorized production release — 20 December 2026

The owner explicitly confirmed merging the existing staging release into Main
after being told that this triggers production publication and that independent
hosted verification and mobile performance targets remain unresolved. This
authorization applies to this release; it does not activate pending commercial
rules, review-only legal documents, payments, public Shop, uploads or redesigns.

Release sources: Main `d69023f5d6b1aa240696dbf98cb82517b0bc3964` and staging
`4c3ba4178c0fcd4e9ccc18c6a6d8eb53bab10757`. The latter includes the direct
project-to-Fabric selection correction after the eight-photo a75 release.
The four separately paused navigation/redesign edits are excluded.

Main must publish the existing production projection, never the raw protected
staging tree. `production-release.yml` uploads only the public frontend from
the existing paired exporter and waits for the same commit's successful
existing Cloudflare API deployment before GitHub Pages publication. GitHub
Pages must use its Actions source, preserving the existing domain and HTTPS.
No DNS, advertising account or payment configuration change is required.

For the existing Main Cloudflare build, `build_site.py` skips the protected
preview compiler and uses the same public projection on its disposable build
directory. It removes the private all-path Worker, review static assets and
unpublished content while retaining the existing Functions compiler inputs.
The source middleware protects those inputs; no second API is introduced.

The projection preserves the effective agreement and policies, temporary Shop
holding pages and approved media. Version 1.2 remains review-only. Staging
quantity discounts and owner-review illustrations are excluded from production.
The Legacy project retains eight approved originals and its full-suit cover.

Provider deployment status is distinct from actual served-origin verification,
inbox receipt, advertising-account receipt and hosted rollback. Keep those
limitations explicit. Private source bundles and exact prior deployment
references are retained outside public artifacts. Any rollback requires the
matching frontend/API review; do not force-reset Main or downgrade records.
