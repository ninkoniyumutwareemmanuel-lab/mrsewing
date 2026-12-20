#!/usr/bin/env python3
"""Run independent mocked browser checks and expose exact failures in CI summary.

Every failed check still fails the job; other checks continue to provide useful
diagnostics. Only test output/synthetic data is written, never credentials.
"""
from pathlib import Path
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts/browser-checks'
CHECKS = [
    ('homepage', 'tests/r59_tailoring_browser.cjs', 'artifacts/r59-browser'),
    ('terms', 'tests/terms_popup_browser.cjs', 'artifacts/r55-terms'),
    ('fabric', 'tests/recovery-fabric-browser.cjs', 'artifacts/recovery-fabric'),
    ('direct-project-fabric', 'tests/direct-project-fabric.cjs', 'artifacts/direct-project-fabric'),
    ('legacy-journeys', 'tests/recovery_journeys.cjs', 'artifacts/recovery-journeys'),
    ('guided-dialog', 'tests/tailoring_request_dialog.cjs', 'artifacts/tailoring-dialog'),
    ('custom-tailoring', 'tests/custom_tailoring_landing.cjs', 'artifacts/custom-tailoring'),
    ('direct-suit', 'tests/direct-suit-form.spec.cjs', 'artifacts/direct-suit'),
    ('announcement-layout', 'tests/announcement_layout.cjs', 'artifacts/announcement-layout'),
    ('gallery', 'tests/customer_gallery_browser.cjs', 'artifacts/gallery-experience'),
    ('shop', 'tests/shop_customer_experience.cjs', 'artifacts/shop-customer'),
    ('home-about', 'tests/home_about_customer_experience.cjs', 'artifacts/home-about'),
    ('architecture-homepage', 'tests/architecture_homepage.cjs', 'artifacts/architecture-homepage'),
    ('services', 'tests/service_landings_browser.cjs', 'artifacts/services'),
    ('information-architecture', 'tests/information_architecture_browser.cjs', 'artifacts/information-architecture'),
    ('fabric-design-combinations', 'tests/tailoring_fabric_design_combinations.cjs', 'artifacts/fabric-design-combinations'),
    ('new-womens-references', 'tests/new_womens_references_browser.cjs', 'artifacts/new-womens-references'),
    ('service-requests', 'tests/service-request-browser.cjs', 'artifacts/service-requests'),
    ('rebuild-guides', 'tests/rebuild-gallery-guides.cjs', 'artifacts/rebuild-guides'),
    ('navigation', 'tests/customer_navigation.spec.cjs', 'artifacts/navigation'),
    ('ads-sitelinks', 'tests/final_release_sitelinks.cjs', 'artifacts/ads-sitelinks'),
    ('tracking', 'tests/tracking_browser.cjs', 'artifacts/tracking'),
    ('tracking-receipt', 'tests/tracking_receipt_browser.cjs', 'artifacts/tracking-receipt'),
    ('consent-tabs', 'tests/tracking_consent_tabs.cjs', 'artifacts/consent-tabs'),
    ('validation-consistency', 'tests/validation-consistency.spec.cjs', 'artifacts/validation-consistency'),
    ('shop-quantity-parity', 'tests/shop-quantity-parity.spec.cjs', 'artifacts/shop-quantity-parity'),
    ('shop-email-parity', 'tests/shop-email-parity.spec.cjs', 'artifacts/shop-email-parity'),
    ('contextual-terms', 'tests/contextual_terms_browser.cjs', 'artifacts/contextual-terms'),
    ('phase-one-acceptance', 'tests/phase_one_acceptance.cjs', 'artifacts/phase-one-acceptance'),
    ('phase-two', 'tests/phase_two_browser.cjs', 'artifacts/phase-two'),
    ('phase-two-configuration', 'tests/phase_two_configuration_browser.cjs', 'artifacts/phase-two-configuration'),
    ('mobile-quotation-controls', 'tests/mobile_quotation_controls.cjs', 'artifacts/mobile-quotation-controls'),
    ('phase-two-visual', 'tests/phase_two_visual_browser.cjs', 'artifacts/phase-two-visual'),
    ('meta-transport', 'tests/meta_transport_browser.cjs', 'artifacts/meta-transport'),
    ('legacy-intake', 'tests/legacy-intake-browser.cjs', 'artifacts/legacy-intake'),
    ('direct-enquiry', 'tests/direct-enquiry-browser.cjs', 'artifacts/direct-enquiry'),
    ('legacy-direct-forms', 'tests/legacy-direct-forms-browser.cjs', 'artifacts/legacy-direct-forms'),
    ('image-delivery', 'tests/image_delivery_browser.cjs', 'artifacts/image-delivery'),
    ('legacy-graduation', 'tests/legacy_graduation_browser.cjs', 'artifacts/legacy-graduation'),
]
# Full-page captures cover every declared route at four widths, including
# decoding lazy images and writing mobile/desktop screenshots.
# Actual viewport traversal and real-image captures cover six views plus two no-JS contexts.
TIMEOUTS = {'phase-two-visual': 1200, 'image-delivery': 600}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    summary = Path(os.environ['GITHUB_STEP_SUMMARY']) if os.environ.get('GITHUB_STEP_SUMMARY') else OUT / 'summary.md'
    results = []
    for name, script, artifacts in CHECKS:
        env = dict(os.environ)
        env['REVIEW_ARTIFACTS'] = artifacts
        env['RECOVERY_EVIDENCE_DIR'] = artifacts
        env['SERVICE_REQUEST_EVIDENCE'] = artifacts
        base_url = env.get('REVIEW_BASE_URL') or env.get('BASE_URL') or 'http://127.0.0.1:8020'
        env.setdefault('BASE_URL', base_url)
        env.setdefault('REVIEW_BASE_URL', base_url)
        start = time.monotonic()
        timeout = TIMEOUTS.get(name, 240)
        try:
            result = subprocess.run(['node', script], cwd=ROOT, env=env, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
            code, output = result.returncode, result.stdout
        except subprocess.TimeoutExpired as error:
            code = 124
            output = (error.stdout or b'').decode() if isinstance(error.stdout, bytes) else (error.stdout or '')
            output += f'\nBrowser check exceeded {timeout} seconds.\n'
        (OUT / (name + '.log')).write_text(output)
        row = {'name': name, 'script': script, 'exitCode': code,
               'status': 'PASS' if code == 0 else 'FAIL', 'seconds': round(time.monotonic() - start, 2)}
        results.append(row)
        print(f"{row['status']}: {name} ({row['seconds']}s)", flush=True)
        with summary.open('a') as stream:
            stream.write(f"\n### {name}: {row['status']}\n\n`node {script}` — exit {code}\n")
            if code:
                stream.write('\n```text\n' + output[-7000:].replace('```', "'''") + '\n```\n')
        (OUT / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    return int(any(row['exitCode'] != 0 for row in results))


if __name__ == '__main__':
    sys.exit(main())
