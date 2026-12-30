"""Exact Gallery aliases for both existing hosts; no pretend GitHub HTTP301."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
ALIASES = ('collection.html', 'collection.htm')


def outputs():
    document = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex, follow"><link rel="canonical" href="https://mrsewingfashion.com/collections/"><title>Gallery has moved | Mr Sewing Fashion</title><meta http-equiv="refresh" content="0;url=/collections/"><script>location.replace('/collections/'+location.search+location.hash);</script></head><body><p>The Gallery is at <a href="/collections/">/collections/</a>.</p></body></html>\n'''
    return {ROOT / name: document for name in ALIASES}


def http_rules():
    return ''.join('/' + name + ' /collections/ 301\n' for name in ALIASES)
