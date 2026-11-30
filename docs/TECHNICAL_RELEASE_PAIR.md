# Compatible public frontend/API release pair

This is a preparation and recovery procedure. It does not authorize Main,
production deployment, account changes, provider messages or advertising events.
Protected development stays on `phase1/customer-journey-repairs`.

## Existing architecture and compatibility

There is one existing public email-intake API, with these two endpoints:

- `/api/selected-design-request` for supported tailoring and service requests.
- `/api/shop-request` for retained product/referral requests.

Official-origin frontend requests use the existing
`https://main.mrsewing-staging.pages.dev` runtime. Despite its hostname, this is a
production dependency. Do not delete the alias, disable its branch builds or
alter global project bindings as part of a staging update.

The staged backend already supports the rebuilt request modes. No second API or
new provider is required. The pair contract
`mrsewing-public-enquiry-v2-service1` describes these existing payloads:

| Mode | Supported input |
|---|---|
| Selected suit | Existing selection list/fabric preference; quotation details version 2, mode `suit` |
| Special Tailoring | Garment requirements; quotation details version 2, mode `special`; no mandatory website photograph |
| Direct suit | Suit requirements; quotation details version 2, mode `direct-suit`; no compulsory gallery selection |
| Alterations | Service details version 1 with the supported garment/work items |
| Garment Care | Service details version 1 with the supported care items |

Legacy selected-suit requests remain supported. Current tests also cover Terms,
honeypot, origin, contact validation and provider rejection/missing-provider
failure paths. A positive response remains provider-accepted enquiry status,
never an order, appointment, payment or inbox-receipt guarantee.

The regression uses the recorded Main source commit
`d69023f5d6b1aa240696dbf98cb82517b0bc3964` as an offline control. Selected-suit and
Special controls succeed there, while Direct-suit, Alterations and Garment Care
are rejected. All five succeed against the matching staged handler. This is
source-version evidence, not proof of the currently deployed API revision or a
live outage. Recheck then-current Main and actual hosting before a later release.

## Package boundaries and identity

`scripts/prepare_release_pair.py` wraps the existing public-only candidate
generator. It creates an output directory outside the checkout:

| Path | Handling |
|---|---|
| `public/` | Reviewed static-host artifact only; no private preview Worker or compiler/source directories |
| `runtime/` | Existing Pages Functions and edge-module compiler inputs; private build input, never static uploads |
| `manifest.json` | Existing candidate inventory |
| `compatibility-report.json` | Injected, zero-network compatibility evidence bound to every runtime-module hash |
| `pair-manifest.json` | Contract, public/runtime hashes, source commit and deterministic pair ID |

The production projection preserves effective HTML Terms, omits unactivated PDF
documents, keeps the unfinished Shop on its temporary holding/noindex strategy,
and retains host-specific staging noindex rules without a production-wide rule.
The protected all-path Worker must never be deployed to the Main API alias.
The existing `CNAME` is passed through byte-for-byte for static hosts such as
GitHub Pages that use it. This creates no new domain and changes no DNS or
hosting setting. The backend Pages project still uses its separately verified
configuration; do not treat a static `CNAME` file as an instruction to repoint it.

The pair ID binds both artifacts and their proof. Mixed/modified files, altered
evidence, unexpected extra files, symlinks or missing request cases fail checks.
It is an integrity identifier, not a signature or external deployment
attestation. Keep its reviewed value in the private release register. The local
manifest deliberately leaves hosted deployment, inbox/event receipt and hosted
rollback as **UNVERIFIED**; do not edit it to claim those checks passed.

## Preparation and verification

Run generation and the complete established regression suite first, including
actual browser payload/validation tests. Commit the reviewed staging candidate.
Then run the following using a new private directory; these commands never deploy:

```bash
PAIR_EVIDENCE_PATH=/absolute/private/release-review/compatibility.json node tests/release-pair-compatibility.mjs
python scripts/prepare_release_pair.py prepare --output /absolute/private/release-review/pair --compatibility-report /absolute/private/release-review/compatibility.json
python scripts/prepare_release_pair.py verify --output /absolute/private/release-review/pair --against-source
```

The preparation command rejects dirty sources by default. `--allow-dirty` is only
for a labelled local draft/test while other authorized work is in progress; it
does not make a draft releasable. Preserve all previous output directories.
Repeat proof/preparation if generated runtime inputs change. A final package
should record the final clean staging commit, not an earlier work-in-progress
revision. Store evidence outside public assets; no provider key is printed.

## Later authorized deployment sequence

1. Obtain the separate owner release approval and actual hosting/account access.
   Verify the static host, production branch/build/output, public API alias,
   required checks, existing provider destination and environment separation.
   Source configuration and a successful Git push are not deployment proof.
2. Capture the actual known-working frontend **and** API provider deployment IDs,
   commits, build settings and any existing binding dependencies in the private
   release register. Verify that both are retained/restorable. Do not expose
   credential values or customer data.
3. Verify the reviewed pair against source and the stored pair ID. Compile the
   matching `runtime/` using the established Pages Functions process. Preserve
   existing production-origin CORS, provider routing, legacy requests and
   disabled private/upload/storage/payment features. No new environment
   variables are introduced by the pair tooling; verify the existing provider
   configuration without replacing it or enabling private bindings.
4. Deploy/verify the backward-compatible API **before or with** its frontend.
   Use a separately authorized isolated provider destination and correlate
   synthetic acceptance with intended inbox/storage receipt. Do not test by
   notifying real customers or fabricating advertising conversions.
5. Publish only `public/` from the same pair ID through the approved workflow.
   Do not upload the enclosing pair directory or `runtime/` as static assets.
   Do not blindly merge the private staging Worker or bypass branch protections.
6. Inspect actual HTTPS, the served revision, all six Ads destinations, routes,
   customer journeys, privacy/consent, Shop hold, canonicals, robots and sitemap.
   Verify actual provider/account event receipt where access permits. Source and
   mock results are not substitutes. Record all unavailable checks explicitly.

The repository cannot establish current provider settings, hosting credentials,
quota/plan features or live deployment IDs by itself. Existing/free allowances
are preferred; no paid feature or new infrastructure is authorized here.

## Verified local restoration and hosted rollback boundary

The automated test rehearses a byte-identical restore of **both** retained
artifacts into a fresh private directory, verifies their original pair ID, and
rejects a changed/mixed pair. To repeat the local drill after recording the pair
ID, set `REVIEWED_PAIR_ID` to that independently retained value:

```bash
python scripts/prepare_release_pair.py rollback-drill --known-pair /absolute/private/release-review/pair --output /absolute/private/release-review/restored-pair --pair-id "$REVIEWED_PAIR_ID"
python scripts/prepare_release_pair.py verify --output /absolute/private/release-review/restored-pair --pair-id "$REVIEWED_PAIR_ID"
```

This validates local recovery mechanics only. Actual hosted rollback remains an
external requirement until the provider deployment pair and restore controls
are verified. On a later authorized serious request/privacy/indexing regression:

- Restore the retained known-working API/frontend pair together through provider
  rollback or normal reviewed corrective/revert commits.
- Verify the old frontend's requests against its restored compatible API and
  inspect real served content/headers; preserve the existing public API alias.
- Do not force-push/reset Main, delete history, blindly rewind customer data or
  assume a source commit alone identifies the live deployment.
- No database migration or customer-record restoration is part of this release.
  Any future state migration requires its own reviewed recovery procedure.

## Free, opt-in read-only smoke checks

`scripts/check_release_health.py` uses Python's standard library and GET only.
It loads no browser/vendor SDK, submits no forms, accepts no review credential,
follows no cross-origin/query-bearing redirect and sends no data to a monitoring
service. It is not scheduled automatically. Results must remain outside the
checkout. The protected profile checks unauthenticated denial/robots, not the
authenticated content or backend receipt:

```bash
python scripts/check_release_health.py --base-url https://mrsewing-staging.pages.dev --profile protected --output /absolute/private/release-review/protected-health.json
```

The `public` profile checks the six Ads pages' HTTP/canonical/indexing plus
robots/sitemap after a separately authorized release. `--allow-loopback` permits
explicit local fixtures only. Network restrictions produce **BLOCKED**, not a
false pass or an origin-outage claim. Run `python tests/release_health.py` for
fully mocked tests. Existing CI/provider allowances may be used after approval;
no paid service, automatic notification or additional collection endpoint is
introduced.
