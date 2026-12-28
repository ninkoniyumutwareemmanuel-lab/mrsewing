"""Suits page presentation; service controls are owned by the shared component."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ('suits-review.css',)


def decorate(source):
    marker = 'class="tailoring-page customer-site"'
    if source.count(marker) != 1:
        raise ValueError('Expected one customer-site body for Suits presentation')
    source = source.replace(marker, 'class="tailoring-page customer-site suits-review-page"', 1)
    return source.replace('</head>', '<link rel="stylesheet" href="/assets/suits-review.css"></head>', 1)


def outputs():
    return {ROOT / 'assets' / name: (ROOT / '_templates' / name).read_text() for name in ASSETS}
