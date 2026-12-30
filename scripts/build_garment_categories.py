#!/usr/bin/env python3
"""Build/check all existing garment categories, without other page generators."""
import argparse
from pathlib import Path

from universal_quotation import catalogue
from phase_two_pages import render_category
from site_seo import finalize
from build_clean_urls import clean_document

ROOT = Path(__file__).resolve().parents[1]


def outputs():
    model = catalogue()
    result = {}
    for category in model['categories']:
        filename = {'mens-suits': 'mensuits.html', 'womens-suits': 'womensuits.html'}.get(category['id'])
        path = ROOT / filename if filename else ROOT / category['route'].strip('/') / 'index.html'
        result[path] = finalize(render_category(category, model), path)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for path, text in outputs().items():
        if args.check:
            if not path.is_file() or path.read_text() != text:
                raise SystemExit('Stale garment category: ' + str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    for name in ['mensuits', 'womensuits']:
        path = ROOT / name / 'index.html'
        text = clean_document(name + '.html')
        if args.check:
            if path.read_text() != text:
                raise SystemExit('Stale garment category clean alias: ' + name)
        else:
            path.write_text(text)
    print('PASS:', len(catalogue()['categories']), 'source-driven garment categories and two compatibility roots synchronized.')


if __name__ == '__main__':
    main()
