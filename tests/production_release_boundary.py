#!/usr/bin/env python3
"""Isolated production-build boundary checks; no deployment or network transport."""
from pathlib import Path
import json
import os
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from production_runtime_build import publish_runtime_assets
from prepare_release_candidate import projection
import subprocess


class ProductionReleaseBoundaryTests(unittest.TestCase):
    def test_public_release_marker_identifies_exact_source(self):
        files, _ = projection(ROOT, mode='production')
        marker = json.loads(files['build-info.json'])
        commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        self.assertEqual(marker['commit'], commit)
        self.assertEqual(marker['branch'], 'main')

    def fixture(self, parent):
        root = Path(parent) / "source"
        root.mkdir()
        files = {
            "index.html": b"<main>Unprojected staging presentation</main>",
            "shop/index.html": b"<main>Staging Shop enquiry</main>",
            "terms-and-conditions/index.html": b"<main>Staging review reader</main>",
            "terms-and-conditions/current/index.html": b"<main>Effective agreement</main>",
            "terms-and-conditions/review/index.html": b"<main>Review only</main>",
            "assets/policy-documents/terms-and-conditions/1.2.pdf": b"review-only fixture",
            "assets/review-fixtures/shirt.webp": b"illustration fixture",
            "assets/stale-unreferenced.webp": b"not in approved public closure",
            "assets/scripts/unlisted.js": b"not a protected root compiler input",
            "assets/_data/private.json": b"unlisted nested source fixture",
            "assets/approved.webp": b"approved original fixture",
            "_worker.js": b"protected all-path preview Worker",
            "_routes.json": b'{"version":1,"include":["/*"],"exclude":[]}',
            "functions/_middleware.js": b"private source guard fixture",
            "functions/api/selected-design-request.js": b"existing API handler fixture",
            "scripts/edge/customer-requests.mjs": b"existing API compiler input fixture",
            "_data/rebuild-preview.json": b'{"enabled":true}',
            "_templates/rebuild-preview-worker.js": b"protected template fixture",
            "tests/sentinel.py": b"private test compiler source fixture",
            "docs/private-notes.md": b"internal fixture",
            ".github/workflows/production-release.yml": b"workflow fixture",
            ".git": b"gitdir: /private/existing-worktree-metadata\n",
        }
        for name, data in files.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        return root, files

    def projected(self):
        return {
            "index.html": b"<main>Approved production presentation</main>",
            "shop/index.html": b"<main>The online Shop is temporarily unavailable.</main>",
            "terms-and-conditions/index.html": b"<main>Effective agreement</main>",
            "terms-and-conditions/current/index.html": b"<main>Effective agreement</main>",
            "assets/approved.webp": b"approved original fixture",
            "robots.txt": b"User-agent: *\nAllow: /\n",
            "CNAME": b"mrsewingfashion.com\n",
            ".nojekyll": b"",
        }

    def projection(self, expected_root, values):
        def produce(*, root, mode):
            self.assertEqual(Path(root).resolve(), expected_root.resolve())
            self.assertEqual(mode, "production")
            return dict(values), []
        return produce

    def snapshot(self, root):
        return {str(p.relative_to(root)): p.read_bytes()
                for p in root.rglob("*") if p.is_file() and not p.is_symlink()}

    def test_exact_public_bytes_replace_staging_and_remove_unapproved_static_files(self):
        with tempfile.TemporaryDirectory() as parent:
            root, original = self.fixture(parent)
            public = self.projected()
            publish_runtime_assets(root=root, projection_fn=self.projection(root, public))
            for name, expected in public.items():
                self.assertEqual((root / name).read_bytes(), expected, name)
            for name in (
                "_worker.js", "_routes.json", "terms-and-conditions/review/index.html",
                "assets/policy-documents/terms-and-conditions/1.2.pdf",
                "assets/review-fixtures/shirt.webp", "assets/stale-unreferenced.webp",
                "assets/scripts/unlisted.js", "assets/_data/private.json",
            ):
                self.assertFalse((root / name).exists(), name)
            self.assertNotIn(b"Staging", (root / "index.html").read_bytes())
            self.assertEqual(original["assets/approved.webp"],
                             (root / "assets/approved.webp").read_bytes())

    def test_private_inputs_and_git_metadata_survive_for_existing_functions_compile(self):
        with tempfile.TemporaryDirectory() as parent:
            root, original = self.fixture(parent)
            private = {name: data for name, data in original.items()
                       if name.split("/", 1)[0] in {
                           "functions", "scripts", "_data", "_templates", "tests", "docs", ".github", ".git"}}
            publish_runtime_assets(root=root, projection_fn=self.projection(root, self.projected()))
            for name, expected in private.items():
                self.assertEqual((root / name).read_bytes(), expected, name)
            # The publication adapter retains compiler inputs; the existing
            # runtime source guard, rather than a static copy, protects them.
            middleware = (ROOT / "functions/_middleware.js").read_text()
            for name in ("functions", "scripts", "_data", "_templates", "tests", "docs", ".github", ".git"):
                self.assertIn("'" + name + "'", middleware)
            self.assertIn("status:404", middleware)

    def test_unrelated_outside_file_is_never_changed(self):
        with tempfile.TemporaryDirectory() as parent:
            root, _ = self.fixture(parent)
            outside = Path(parent) / "outside-sentinel.txt"
            outside.write_bytes(b"outside the build root")
            publish_runtime_assets(root=root, projection_fn=self.projection(root, self.projected()))
            self.assertEqual(outside.read_bytes(), b"outside the build root")

    def test_file_and_directory_symlinks_fail_before_cleanup(self):
        for directory, location in ((False, "assets/unsafe-link"),
                                    (True, "assets/unsafe-link"),
                                    (False, "assets/.git/unsafe-link"),
                                    (False, "functions/unsafe-link")):
            with self.subTest(directory=directory, location=location), tempfile.TemporaryDirectory() as parent:
                root, _ = self.fixture(parent)
                outside = Path(parent) / "outside"
                if directory:
                    outside.mkdir()
                    (outside / "sentinel").write_bytes(b"outside")
                else:
                    outside.write_bytes(b"outside")
                link = root / location
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(outside, target_is_directory=directory)
                before = self.snapshot(root)
                with self.assertRaises((ValueError, RuntimeError)):
                    publish_runtime_assets(root=root, projection_fn=self.projection(root, self.projected()))
                self.assertEqual(self.snapshot(root), before)
                self.assertTrue(link.is_symlink())
                self.assertEqual((outside / "sentinel").read_bytes() if directory else outside.read_bytes(), b"outside")

    def test_projection_cannot_reintroduce_preview_or_private_paths(self):
        invalid = ("_worker.js", "_routes.json", "functions/leak.js", "_data/leak.json",
                   "assets/policy-documents/terms-and-conditions/1.2.pdf",
                   "terms-and-conditions/review/index.html", "assets/review-fixtures/leak.webp")
        for path in invalid:
            with self.subTest(path=path), tempfile.TemporaryDirectory() as parent:
                root, _ = self.fixture(parent)
                values = self.projected()
                values[path] = b"must not become public"
                before = self.snapshot(root)
                with self.assertRaises((ValueError, RuntimeError)):
                    publish_runtime_assets(root=root, projection_fn=self.projection(root, values))
                self.assertEqual(self.snapshot(root), before)

    def test_escaping_paths_fail_before_mutating_build_or_outside(self):
        for path in ("../outside-sentinel.txt", "/absolute-unapproved.txt", "assets/../../outside-sentinel.txt"):
            with self.subTest(path=path), tempfile.TemporaryDirectory() as parent:
                root, _ = self.fixture(parent)
                outside = Path(parent) / "outside-sentinel.txt"
                outside.write_bytes(b"outside")
                values = self.projected()
                values[path] = b"must not escape"
                before = self.snapshot(root)
                with self.assertRaises((ValueError, RuntimeError)):
                    publish_runtime_assets(root=root, projection_fn=self.projection(root, values))
                self.assertEqual(self.snapshot(root), before)
                self.assertEqual(outside.read_bytes(), b"outside")

    def test_main_runtime_dispatch_preserves_staging_preview_and_check_mode(self):
        cases = (
            ({"CF_PAGES": "1", "CF_PAGES_BRANCH": "main"}, False, 1, 0),
            ({"CF_PAGES": "1", "CF_PAGES_BRANCH": "main"}, True, 0, 0),
            ({"GITHUB_REF_NAME": "main"}, False, 0, 0),
            ({"CF_PAGES": "1", "CF_PAGES_BRANCH": "phase1/customer-journey-repairs"}, False, 0, 1),
        )
        for env, checking, runtime_calls, preview_calls in cases:
            with self.subTest(env=env, checking=checking), \
                 patch.dict(os.environ, env, clear=True), \
                 patch.object(sys, "argv", ["build_site.py"] + (["--check"] if checking else [])), \
                 patch("subprocess.run") as command, \
                 patch("production_runtime_build.publish_runtime_assets", return_value={"publicFiles": 8}) as publish:
                runpy.run_path(str(ROOT / "scripts/build_site.py"), run_name="__production_build_dispatch_test__")
                self.assertEqual(publish.call_count, runtime_calls)
                preview = [call for call in command.call_args_list
                           if any(str(item).endswith("build_rebuild_preview.py") for item in call.args[0])]
                self.assertEqual(len(preview), preview_calls)
                if runtime_calls:
                    called = [str(item) for invocation in command.call_args_list for item in invocation.args[0]]
                    self.assertFalse(any(item.endswith('build_collections.py') for item in called))
                    self.assertTrue(any(item.endswith('seo_core_services.py') for item in called))



if __name__ == "__main__":
    unittest.main()
