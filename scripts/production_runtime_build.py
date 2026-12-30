#!/usr/bin/env python3
"""Apply the existing public projection to a disposable Main Pages build.

Compiler inputs remain behind the existing Functions source boundary. This
module never deploys, changes bindings, or touches an external directory.
"""
from pathlib import Path, PurePosixPath

from prepare_release_candidate import (INTERNAL, ROOT, STAGING_ONLY_ASSET_PREFIXES,
                                       STAGING_ONLY_PREFIXES, projection)


def publish_runtime_assets(root=ROOT, *, projection_fn=None):
    root = Path(root).resolve()
    # Validate before mutation, including links in private compiler inputs.
    for path in root.rglob('*'):
        if path.relative_to(root).parts[0] == '.git':
            continue
        if path.is_symlink():
            raise ValueError('Production build does not accept symlinks: ' + str(path.relative_to(root)))
    files, _ = (projection_fn or projection)(root=root, mode='production')
    from terms_reader import public_contract_assets
    approved_contract_assets=public_contract_assets(root)
    for name, data in files.items():
        path = PurePosixPath(name)
        if (path.is_absolute() or '..' in path.parts or '\\' in name or
                any(part in INTERNAL for part in path.parts) or
                (name != '.nojekyll' and any(part.startswith('.') for part in path.parts)) or
                name in ('_worker.js', '_routes.json') or
                name.startswith(STAGING_ONLY_PREFIXES + STAGING_ONLY_ASSET_PREFIXES) or
                ((name.startswith('assets/policy-documents/')or name.lower().endswith('.pdf'))and name not in approved_contract_assets) or not isinstance(data, bytes)):
            raise ValueError('Invalid public production output: ' + name)
    if 'index.html' not in files:
        raise ValueError('Production projection must include its homepage')
    removed = []
    for path in list(root.rglob('*')):
        rel = path.relative_to(root)
        # Keep source/compiler inputs for the subsequent Functions compiler.
        # The matching middleware rejects every INTERNAL path over HTTP.
        if rel.parts[0] in INTERNAL:
            continue
        if path.is_file() and rel.as_posix() not in files:
            path.unlink()
            removed.append(rel.as_posix())
    for name, data in files.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    if (root / '_worker.js').exists() or (root / '_routes.json').exists():
        raise ValueError('Protected preview runtime survived production build')
    return {'publicFiles': len(files), 'removedStaticFiles': sorted(removed),
            'privateCompilerInputsRetained': True, 'deploymentPerformed': False}
