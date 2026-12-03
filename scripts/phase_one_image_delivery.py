"""Responsive delivery for four existing Phase One photographs; originals stay intact.

Normal imports/builds and --check use only Python's standard library. Pillow is
an explicit authoring dependency of --generate, never a visitor/CI dependency.
The existing image-delivery manifest remains the derivative authority.
"""
from pathlib import Path
from html import escape
import argparse
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
SCOPE = 'phase-one-approved-2026-12-02-responsive'
PRINCIPAL = ('custom-tailoring', 'alterations', 'garment-care')
WIDTHS = (320, 480, 768, 1024)


def approved_sources(root=ROOT):
    root = Path(root)
    heroes = json.loads((root / '_data/service-hero-images.json').read_text())['images']
    presentation = json.loads((root / '_data/phase-one-presentation.json').read_text())
    shirt = next(row['illustration'] for row in presentation['categories'] if row['id'] == 'shirts')
    images = [*[heroes[key] for key in PRINCIPAL], shirt]
    for image in images:
        name = image['src'].lstrip('/')
        if not image['src'].startswith('/') or Path(name).name != name or not name.endswith('.webp'):
            raise ValueError('Phase One delivery requires an approved root WebP photograph')
    return {image['src'].lstrip('/'): image for image in images}


def image_dimensions(data):
    """Read WebP's intrinsic dimensions without an image-library build dependency."""
    if data[:4] != b'RIFF' or data[8:12] != b'WEBP':
        raise ValueError('Responsive photograph must be WebP')
    kind = data[12:16]
    if kind == b'VP8X' and len(data) >= 30:
        return 1 + int.from_bytes(data[24:27], 'little'), 1 + int.from_bytes(data[27:30], 'little')
    if kind == b'VP8L' and len(data) >= 25 and data[20] == 0x2f:
        bits = int.from_bytes(data[21:25], 'little')
        return (bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1
    if kind == b'VP8 ' and len(data) >= 30 and data[23:26] == b'\x9d\x01\x2a':
        return int.from_bytes(data[26:28], 'little') & 0x3fff, int.from_bytes(data[28:30], 'little') & 0x3fff
    raise ValueError('Unsupported responsive WebP dimensions')


def verified_entry(name, root=ROOT):
    root = Path(root)
    source = approved_sources(root)[name]
    original = root / name
    data = original.read_bytes()
    authority_hash = source['sha256']
    if hashlib.sha256(data).hexdigest() != authority_hash:
        raise ValueError('Approved original photograph changed: ' + name)
    record = json.loads((root / '_data/image-delivery.json').read_text())[name]
    if record.get('deliveryScope') != SCOPE or record.get('sourceSha256') != authority_hash:
        raise ValueError('Unreviewed responsive photograph source: ' + name)
    size = source['width'], source['height']
    if image_dimensions(data) != size or (record['width'], record['height']) != size or record['originalBytes'] != len(data):
        raise ValueError('Responsive photograph original dimensions differ: ' + name)
    widths = [width for width in WIDTHS if width < size[0]]
    if [row['width'] for row in record['variants']] != widths:
        raise ValueError('Missing or upscaled responsive photograph: ' + name)
    for row in record['variants']:
        path = root / row['src']
        if not row['src'].startswith('assets/images/') or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError('Unsafe responsive photograph path')
        contents = path.read_bytes()
        expected = row['width'], round(size[1] * row['width'] / size[0])
        if (image_dimensions(contents) != expected or row['height'] != expected[1]
                or len(contents) != row['bytes'] or hashlib.sha256(contents).hexdigest() != row['sha256']):
            raise ValueError('Responsive photograph bytes or aspect ratio differ: ' + row['src'])
    return record


def attributes(image, sizes, root=ROOT):
    """Keep original src/alt/size/loading; add only validated responsive candidates."""
    name = image['src'].lstrip('/')
    if name not in approved_sources(root):
        return ''
    record = verified_entry(name, root)
    candidates = [('/' + row['src'], row['width']) for row in record['variants']]
    candidates.append((image['src'], record['width']))
    srcset = ', '.join(src + ' ' + str(width) + 'w' for src, width in candidates)
    return ' srcset="' + escape(srcset, quote=True) + '" sizes="' + escape(sizes, quote=True) + '"'


def generate(root=ROOT):
    # Deliberate authoring command only; ordinary builds validate committed bytes.
    from PIL import Image
    root = Path(root)
    target = root / 'assets/images'
    target.mkdir(exist_ok=True)
    manifest_path = root / '_data/image-delivery.json'
    manifest = json.loads(manifest_path.read_text())
    for name, source in approved_sources(root).items():
        original = root / name
        original_bytes = original.read_bytes()
        if hashlib.sha256(original_bytes).hexdigest() != source['sha256']:
            raise ValueError('Review the approved original before generating: ' + name)
        variants = []
        with Image.open(original) as image:
            if image.size != (source['width'], source['height']):
                raise ValueError('Approved source dimensions changed: ' + name)
            for width in WIDTHS:
                if width >= image.width:
                    continue  # Never upscale or recompress the full-size original.
                height = round(image.height * width / image.width)
                resized = image.resize((width, height), Image.Resampling.LANCZOS)
                path = target / (original.stem + '-' + str(width) + '.webp')
                options = {'quality': 92, 'method': 6}
                if image.info.get('icc_profile'):
                    options['icc_profile'] = image.info['icc_profile']
                resized.save(path, 'WEBP', **options)
                contents = path.read_bytes()
                digest = hashlib.sha256(contents).hexdigest()
                hashed = path.with_name(path.stem + '.' + digest[:10] + path.suffix)
                path.replace(hashed)
                variants.append({'src': hashed.relative_to(root).as_posix(), 'width': width, 'height': height,
                                 'bytes': len(contents), 'sha256': digest})
        manifest[name] = {'width': source['width'], 'height': source['height'], 'originalBytes': len(original_bytes),
                          'variants': variants, 'sourceSha256': source['sha256'], 'deliveryScope': SCOPE,
                          'provenance': 'Aspect-preserving responsive copies of existing owner-approved Phase One photographs; originals retained.',
                          'encoding': 'WebP quality92/method6; Lanczos resize; embedded colour profile retained where present.'}
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n')
    register_derivatives(manifest, root)
    return check(root)


def register_derivatives(manifest, root=ROOT):
    """Record supporting assets without changing garment/publication records."""
    root = Path(root)
    collection_path = root / '_data/collection-image-inventory.json'
    collection = json.loads(collection_path.read_text())
    known = {row['originalImagePath'] for row in collection['images']}
    shop_path = root / '_data/shop-image-inventory.json'
    shop = json.loads(shop_path.read_text())
    shop_known = {row['path'] for row in shop['images']}
    added_shop = 0
    for name in approved_sources(root):
        for row in manifest[name]['variants']:
            if row['src'] not in known:
                collection['images'].append({'originalImagePath': row['src'], 'sourceOriginal': name,
                    'designId': None, 'galleryLocation': None, 'groupedWithOtherPhotographs': False,
                    'provenance': 'not_a_design_record', 'rightsStatus': 'not_assessed_non_garment',
                    'missing': False, 'excludedReason': 'Supporting responsive copy of an existing approved illustration; no garment/merchandise publication.',
                    'legacyReferences': ['_data/image-delivery.json', 'scripts/phase_one_image_delivery.py']})
                known.add(row['src'])
            asset_path = '/' + row['src']
            if asset_path not in shop_known:
                shop['images'].append({'filename': Path(row['src']).name, 'path': asset_path,
                    'sha256': row['sha256'], 'bytes': row['bytes'], 'width': row['width'], 'height': row['height'],
                    'decoded': True, 'error': None, 'role': 'optimised derivative/supporting website asset',
                    'proposedProductName': None, 'proposedCategory': None, 'matchedShopIds': [],
                    'publishedShopIds': [], 'existingSuitReferenceIds': [], 'missingInformation': []})
                shop_known.add(asset_path)
                added_shop += 1
    for key in ['webpFiles', 'decoded', 'supportingOrExcluded']:
        shop['totals'][key] += added_shop
    collection_path.write_text(json.dumps(collection, indent=2, ensure_ascii=False) + '\n')
    shop_path.write_text(json.dumps(shop, indent=2, ensure_ascii=False) + '\n')


def check(root=ROOT):
    records = {name: verified_entry(name, root) for name in approved_sources(root)}
    print('PASS: four unchanged approved originals and ' + str(sum(len(row['variants']) for row in records.values()))
          + ' source-hashed responsive photographs; no Pillow required for validation.')
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--generate', action='store_true', help='Explicit authoring operation; requires existing Pillow')
    mode.add_argument('--check', action='store_true', help='Validate committed originals/derivatives using standard library only')
    args = parser.parse_args()
    generate() if args.generate else check()
