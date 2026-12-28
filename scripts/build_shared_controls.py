#!/usr/bin/env python3
"""Synchronize only shared controls in existing customer outputs; no page redesign."""
import argparse
from pathlib import Path
import subprocess
from service_experience import decorate, outputs as information_outputs
from universal_experience import decorate as quotation, outputs as quotation_outputs
from suits_review import outputs as suits_outputs
from site_seo import route_for
from image_scheduling import finalize as schedule_images

ROOT = Path(__file__).resolve().parents[1]


def outputs():
    # Reuse the same finalization decorators invoked by all ordinary builders.
    out = information_outputs() | quotation_outputs() | suits_outputs()
    names = subprocess.check_output(['git', 'ls-files', '*.html'], cwd=ROOT, text=True).splitlines()
    for name in names:
        if name.startswith(('_', '.', 'docs/', 'tests/', 'functions/')):
            continue
        path = ROOT / name
        source = path.read_text()
        if '<body' not in source:
            continue
        current = decorate(source, path)
        if current != source or 'data-information-tab="edge"' in current:
            # Keep the existing final asset slot used by site_seo.finalize;
            # otherwise a later normal Home build would reorder these tags.
            out[path] = schedule_images(quotation(current, path), route_for(path))
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    generated = outputs()
    changed = 0
    for path, source in generated.items():
        if not path.exists() or path.read_text() != source:
            changed += 1
            if args.check:
                raise SystemExit('Stale shared controls: ' + str(path.relative_to(ROOT)))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source)
    print('PASS: shared controls synchronized; ' + str(len(generated)) + ' checked outputs, ' + str(changed) + ' changed.')
