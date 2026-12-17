"""The mobile derivative is additive; approved original bytes stay intact."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from extend_responsive_delivery import check

proof = check()
data = json.loads((ROOT / '_data/homepage-media.json').read_text())['r7.jpeg']
assert all(any(row['width'] == width for row in data['variants']) for width in [160, 240, 320, 480, 640, 960])
assert proof['bytes'] < next(row['bytes'] for row in data['variants'] if row['width'] == 960)
print('PASS additive high-quality768px derivative, unchanged original, retained existing candidates and mobile density coverage')
