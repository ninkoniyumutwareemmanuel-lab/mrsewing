#!/usr/bin/env python3
"""Package and verify the existing public frontend/API pair; never deploy it.

The public/ directory is the static-host artifact. runtime/ is private compiler
input for the existing Pages Functions deployment, never a public asset folder.
Manifests prove local byte consistency, not hosted deployment or inbox receipt.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from prepare_release_candidate import INTERNAL, ROOT, prepare

CONTRACT = {
    'id': 'mrsewing-public-enquiry-v4-terms1',
    'frontendOrigin': 'https://mrsewingfashion.com',
    'apiOrigin': 'https://main.mrsewing-staging.pages.dev',
    'endpoints': ['/api/selected-design-request', '/api/shop-request'],
    'supportedRequestModes': ['selected-suit', 'special', 'direct-suit', 'alterations', 'garment-care',
                              'universal-garment', 'universal-alterations', 'universal-garment-care',
                              'universal-onsite', 'universal-mixed'],
    'submission': 'provider-accepted enquiry only; never an order, payment or appointment confirmation',
}
REQUIRED_PROOFS = set(CONTRACT['supportedRequestModes'])
MAIN_CONTROL_COMMIT = 'd69023f5d6b1aa240696dbf98cb82517b0bc3964'
MAIN_CONTROL_SUPPORTED_MODES = {'selected-suit', 'special'}
TOP_FILES = {'manifest.json', 'pair-manifest.json', 'compatibility-report.json'}


def digest(value):
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def hashes(folder):
    """Reject symlinks and record all files, including unexpected additions."""
    folder = Path(folder)
    if not folder.is_dir() or folder.is_symlink():
        raise ValueError('Missing or unsafe artifact directory')
    values = {}
    for path in sorted(folder.rglob('*')):
        if path.is_symlink():
            raise ValueError('Artifact symlinks are not supported')
        if path.is_file():
            values[path.relative_to(folder).as_posix()] = digest(path.read_bytes())
    return values


def runtime_hashes(root=ROOT):
    root = Path(root)
    return {path.relative_to(root).as_posix(): digest(path.read_bytes())
            for directory in ('functions', 'scripts/edge')
            for path in sorted((root / directory).rglob('*'))
            if path.is_file() and path.suffix in ('.js', '.mjs', '.json')}


def check_proof(proof, runtime):
    if proof.get('contract') != CONTRACT['id'] or proof.get('mainSourceCommit') != MAIN_CONTROL_COMMIT:
        raise ValueError('Compatibility proof must use the current contract and exact recorded Main control')
    if proof.get('status') != 'PASS' or proof.get('realSubmissions') is not False:
        raise ValueError('Passing isolated compatibility evidence is required')
    if proof.get('realAdvertisingEvents') is not False or proof.get('networkRequests') != 0:
        raise ValueError('Compatibility proof must use isolated injected providers')
    if proof.get('runtimeHashes') != runtime:
        raise ValueError('Compatibility proof does not match this backend runtime')
    if proof.get('referralConsent') != {'status':'PASS','newHTTP':200,'newProviderCalls':1,'legacyHTTP':400,'legacyProviderCalls':0}:
        raise ValueError('Exact referral agreement binding and legacy rejection proof required')
    outcomes = {row.get('mode'): row for row in proof.get('results', [])}
    if not REQUIRED_PROOFS <= outcomes.keys():
        raise ValueError('Missing required request compatibility cases')
    for mode in REQUIRED_PROOFS:
        row = outcomes[mode]
        if row.get('staging', {}).get('http') != 200 or row['staging'].get('providerCalls') != 1:
            raise ValueError('The paired backend does not support ' + mode)
        supported = mode in MAIN_CONTROL_SUPPORTED_MODES
        if row.get('mainSnapshot', {}).get('http') != (200 if supported else 400) or row['mainSnapshot'].get('providerCalls') != (1 if supported else 0):
            raise ValueError('The recorded Main control does not match ' + mode)
    if proof.get('failureChecks') != 'PASS':
        raise ValueError('Provider/validation failure regression proof is required')


def pair_identity(payload):
    return digest(canonical(payload))


def verify_pair(output, expected_pair_id=None, root=None):
    """Check a reviewed pair independently of current source (for rollback)."""
    output = Path(output).resolve()
    data = json.loads((output / 'pair-manifest.json').read_text())
    payload = data.get('payload', {})
    if data.get('schemaVersion') != 1 or payload.get('contract') != CONTRACT:
        raise ValueError('Unknown release-pair contract')
    if data.get('deploymentPerformed') is not False or data.get('externalVerification') != {
            'hosting': 'UNVERIFIED', 'providerInboxReceipt': 'UNVERIFIED',
            'platformEventReceipt': 'UNVERIFIED', 'hostedRollback': 'UNVERIFIED'}:
        raise ValueError('Local pair evidence cannot claim external deployment or receipt')
    calculated = pair_identity(payload)
    if data.get('pairId') != calculated or expected_pair_id and expected_pair_id != calculated:
        raise ValueError('Release pair identity mismatch')
    for name in ('public', 'runtime'):
        if hashes(output / name) != payload.get(name + 'Hashes'):
            raise ValueError(name + ' artifact differs from its paired manifest')
    names = {p.name for p in output.iterdir()}
    if names != TOP_FILES | {'public', 'runtime'}:
        raise ValueError('Unexpected files in release pair')
    if any(p.is_symlink() for p in output.iterdir()):
        raise ValueError('Release pair symlinks are not supported')
    if digest((output / 'manifest.json').read_bytes()) != payload.get('candidateManifestSha256'):
        raise ValueError('Candidate manifest differs from the pair')
    if digest((output / 'compatibility-report.json').read_bytes()) != payload.get('compatibilitySha256'):
        raise ValueError('Compatibility evidence differs from the pair')
    proof = json.loads((output / 'compatibility-report.json').read_text())
    check_proof(proof, payload['runtimeHashes'])
    if '_worker.js' in payload['publicHashes']:
        raise ValueError('Private preview Worker must not enter a public release')
    for path in payload['publicHashes']:
        if path != '.nojekyll' and any(part in INTERNAL or part.startswith('.') for part in Path(path).parts):
            raise ValueError('Internal input entered the public artifact')
    if root is not None:
        prepare(output, root=root, mode='production', check=True)
    return data


def prepare_pair(output, compatibility_report, root=ROOT, allow_dirty=False):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output.is_relative_to(root):
        raise ValueError('Pair output must remain outside the deployed checkout')
    proof = json.loads(Path(compatibility_report).read_text())
    runtime = runtime_hashes(root)
    check_proof(proof, runtime)
    try:
        dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=root, text=True).strip())
    except subprocess.CalledProcessError:
        dirty = True
    if dirty and not allow_dirty:
        raise ValueError('Commit reviewed sources before preparing a final pair; use --allow-dirty only for a local draft')
    candidate = prepare(output, root=root, mode='production')
    proof_bytes = (json.dumps(proof, indent=2, ensure_ascii=False) + '\n').encode()
    (output / 'compatibility-report.json').write_bytes(proof_bytes)
    payload = {
        'contract': CONTRACT,
        'sourceCommit': candidate['sourceCommit'],
        'sourceWorkingTreeDirty': candidate['sourceWorkingTreeDirty'],
        'publicHashes': hashes(output / 'public'),
        'runtimeHashes': hashes(output / 'runtime'),
        'candidateManifestSha256': digest((output / 'manifest.json').read_bytes()),
        'compatibilitySha256': digest(proof_bytes),
    }
    result = {
        'schemaVersion': 1,
        'pairId': pair_identity(payload),
        'payload': payload,
        'deploymentPerformed': False,
        'localCompatibility': 'PASS: isolated injected handlers; not provider/inbox receipt',
        'releaseAuthorization': 'Separate owner authorization and actual hosting/provider/rollback gates required',
        'runtimeHandling': 'Private build input only; never serve runtime/ as static content',
        'deploymentSequence': ['Verify/capture the known working frontend/API provider deployment pair',
                               'Deploy and verify this backward-compatible existing API runtime',
                               'Deploy and verify only public/ from the same pairId'],
        'externalVerification': {'hosting': 'UNVERIFIED', 'providerInboxReceipt': 'UNVERIFIED',
                                 'platformEventReceipt': 'UNVERIFIED', 'hostedRollback': 'UNVERIFIED'},
    }
    (output / 'pair-manifest.json').write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n')
    verify_pair(output, result['pairId'], root)
    return result


def rollback_copy(known_pair, destination, expected_pair_id):
    """Rehearse restoring a locally retained pair, never a remote deployment."""
    if not expected_pair_id:
        raise ValueError('Use the independently recorded known-working pair ID')
    known_pair, destination = Path(known_pair).resolve(), Path(destination).resolve()
    if destination.is_relative_to(ROOT.resolve()) or destination == known_pair or destination.is_relative_to(known_pair):
        raise ValueError('Restore drill must remain outside the checkout and retained pair')
    original = verify_pair(known_pair, expected_pair_id)
    if destination.exists():
        raise ValueError('Preserve previous outputs; choose a fresh restore-drill directory')
    shutil.copytree(known_pair, destination, symlinks=False)
    restored = verify_pair(destination, expected_pair_id)
    if restored != original:
        raise ValueError('Restored pair metadata mismatch')
    return {'status': 'PASS', 'scope': 'Local byte-identical restoration drill only',
            'pairId': expected_pair_id, 'filesVerified': len(restored['payload']['publicHashes']) + len(restored['payload']['runtimeHashes']),
            'deploymentPerformed': False, 'hostedRollbackVerified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    create = commands.add_parser('prepare')
    create.add_argument('--output', required=True)
    create.add_argument('--compatibility-report', required=True)
    create.add_argument('--allow-dirty', action='store_true')
    verify = commands.add_parser('verify')
    verify.add_argument('--output', required=True)
    verify.add_argument('--pair-id')
    verify.add_argument('--against-source', action='store_true')
    restore = commands.add_parser('rollback-drill')
    restore.add_argument('--known-pair', required=True)
    restore.add_argument('--output', required=True)
    restore.add_argument('--pair-id', required=True)
    args = parser.parse_args()
    if args.command == 'prepare':
        result = prepare_pair(args.output, args.compatibility_report, allow_dirty=args.allow_dirty)
    elif args.command == 'verify':
        result = verify_pair(args.output, args.pair_id, ROOT if args.against_source else None)
    else:
        result = rollback_copy(args.known_pair, args.output, args.pair_id)
    print(json.dumps({key: result[key] for key in ('pairId', 'status', 'deploymentPerformed', 'hostedRollbackVerified') if key in result}))


if __name__ == '__main__':
    main()
