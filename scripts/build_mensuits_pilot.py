#!/usr/bin/env python3
"""Build only the owner-approved Men's Suits pilot and its existing clean route."""
import argparse
from pathlib import Path
from phase_two_pages import render_category
from mensuits_pilot import outputs
from site_seo import finalize
from build_clean_urls import clean_document

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--check', action='store_true')
args = parser.parse_args()
generated = outputs()
generated[ROOT / 'mensuits.html'] = finalize(render_category('mens-suits'), ROOT / 'mensuits.html')
for path, text in generated.items():
    if args.check:
        if not path.is_file() or path.read_text() != text:
            raise SystemExit('Stale Men\'s Suits pilot: ' + str(path.relative_to(ROOT)))
    else:
        path.write_text(text)
path = ROOT / 'mensuits/index.html'
text = clean_document('mensuits.html')
if args.check:
    if path.read_text() != text:
        raise SystemExit('Stale clean Men\'s Suits route')
else:
    path.write_text(text)
print('PASS: only Men\'s Suits pilot, root compatibility source and scoped asset synchronized.')
