"""Append one appropriately sized derivative; never replace approved originals.

Generation deliberately uses the same Lanczos/AVIF82/4:4:4 settings as the
existing homepage media authoring command. Ordinary checks need no Pillow.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[1]
NAME = 'r7.jpeg'
WIDTH = 768


def register_derivative(root, entry):
    """Reuse the existing source identity/rights; this is not a new design."""
    path = root / '_data/collection-image-inventory.json'
    inventory = json.loads(path.read_text())
    target = next(v['src'] for v in entry['variants'] if v['width'] == WIDTH)
    if any(row['originalImagePath'] == target for row in inventory['images']):
        return
    previous = next(v['src'] for v in entry['variants'] if v['width'] == 960)
    parent = next(row for row in inventory['images'] if row['originalImagePath'] == previous)
    assert parent['sourceOriginal'] == NAME
    inventory['images'].append({**parent, 'originalImagePath': target})
    path.write_text(json.dumps(inventory, indent=2) + '\n')


def check(root=ROOT):
    root = Path(root)
    entry = json.loads((root / '_data/homepage-media.json').read_text())[NAME]
    proof = entry['responsiveExtension']
    original = (root / NAME).read_bytes()
    assert hashlib.sha256(original).hexdigest() == proof['sourceSha256']
    assert len(original) == entry['originalBytes']
    variants = entry['variants']
    assert [v['width'] for v in variants] == sorted({v['width'] for v in variants})
    row = next(v for v in variants if v['width'] == WIDTH)
    path = root / row['src']
    assert path.resolve().is_relative_to((root / 'assets/homepage').resolve())
    contents = path.read_bytes()
    assert b'avif' in contents[:32]
    assert hashlib.sha256(contents).hexdigest() == proof['sha256']
    assert len(contents) == row['bytes'] == proof['bytes']
    assert proof['width'] == WIDTH and proof['height'] == round(entry['height'] * WIDTH / entry['width'])
    assert proof['quality'] == 82 and proof['subsampling'] == '4:4:4'
    assert proof['resampling'] == 'LANCZOS' and row['psnr'] >= 35
    assert WIDTH > (412 * 1.75), 'Candidate must cover the measured mobile density'
    inventory = json.loads((root / '_data/collection-image-inventory.json').read_text())['images']
    child = next(v for v in inventory if v['originalImagePath'] == row['src'])
    parent_path = next(v['src'] for v in variants if v['width'] == 960)
    parent = next(v for v in inventory if v['originalImagePath'] == parent_path)
    assert {k: v for k, v in child.items() if k != 'originalImagePath'} == {k: v for k, v in parent.items() if k != 'originalImagePath'}
    return proof


def generate(root=ROOT):
    from PIL import Image, ImageOps, ImageChops, ImageStat
    root = Path(root)
    manifest_path = root / '_data/homepage-media.json'
    manifest = json.loads(manifest_path.read_text())
    entry = manifest[NAME]
    if any(v['width'] == WIDTH for v in entry['variants']):
        register_derivative(root, entry)
        return check(root)
    source = root / NAME
    original = source.read_bytes()
    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened)
        assert image.size == (entry['width'], entry['height'])
        resized = image.resize((WIDTH, round(image.height * WIDTH / image.width)), Image.Resampling.LANCZOS)
        temporary = root / 'assets/homepage/r7-768.authoring.avif'
        assert not temporary.exists()
        try:
            resized.save(temporary, 'AVIF', quality=82, speed=6, max_threads=2, subsampling='4:4:4')
            contents = temporary.read_bytes()
            digest = hashlib.sha256(contents).hexdigest()
            target = temporary.with_name('r7-768.' + digest[:10] + '.avif')
            assert not target.exists(), 'Never overwrite a published derivative'
            temporary.rename(target)
            with Image.open(target) as decoded:
                assert decoded.size == resized.size
                rms = ImageStat.Stat(ImageChops.difference(resized.convert('RGB'), decoded.convert('RGB'))).rms
            mse = sum(v * v for v in rms) / 3
            psnr = 10 * math.log10(255 ** 2 / mse) if mse else 99.0
            assert psnr >= 35
            entry['variants'].append({'width': WIDTH, 'src': target.relative_to(root).as_posix(), 'bytes': len(contents), 'psnr': psnr})
            entry['variants'].sort(key=lambda row: row['width'])
            entry['responsiveExtension'] = {'sourceSha256': hashlib.sha256(original).hexdigest(), 'sha256': digest,
                'width': WIDTH, 'height': resized.height, 'bytes': len(contents), 'quality': 82,
                'subsampling': '4:4:4', 'resampling': 'LANCZOS', 'reason': 'Appropriate mobile hero density; original and existing variants retained'}
            manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
            register_derivative(root, entry)
        finally:
            if temporary.exists():
                temporary.unlink()
    return check(root)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--generate', action='store_true')
    args = parser.parse_args()
    print(json.dumps(generate() if args.generate else check(), indent=2))
