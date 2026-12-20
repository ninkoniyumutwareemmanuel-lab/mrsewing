"""Paired artifact integrity, contract evidence and non-deploying rollback drill."""
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from prepare_release_pair import CONTRACT, prepare_pair, rollback_copy, verify_pair


class ReleasePairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.base = Path(cls.folder.name)
        cls.proof = cls.base / 'compatibility.json'
        env = dict(os.environ, PAIR_EVIDENCE_PATH=str(cls.proof))
        subprocess.run(['node', str(ROOT / 'tests/release-pair-compatibility.mjs')], cwd=ROOT, env=env, check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        cls.output = cls.base / 'pair'
        cls.pair = prepare_pair(cls.output, cls.proof, root=ROOT, allow_dirty=True)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_existing_public_runtime_contract_is_paired_without_new_api(self):
        result = verify_pair(self.output, self.pair['pairId'], ROOT)
        self.assertEqual(result['payload']['contract'], CONTRACT)
        self.assertFalse(result['deploymentPerformed'])
        self.assertEqual(len(result['payload']['contract']['endpoints']), 2)
        self.assertNotIn('_worker.js', result['payload']['publicHashes'])
        self.assertNotIn('functions/api/selected-design-request.js', result['payload']['publicHashes'])
        self.assertIn('functions/api/selected-design-request.js', result['payload']['runtimeHashes'])
        self.assertIn('functions/_lib/selected-design-handler.js', result['payload']['runtimeHashes'])
        self.assertIn('functions/_lib/universal-quotation.js', result['payload']['runtimeHashes'])
        self.assertIn('functions/_lib/universal-quotation-data.js', result['payload']['runtimeHashes'])
        self.assertIn('scripts/edge/universal-quotation-engine.mjs', result['payload']['runtimeHashes'])
        self.assertEqual(CONTRACT['id'], 'mrsewing-public-enquiry-v3-universal1')
        self.assertEqual(set(CONTRACT['supportedRequestModes']), {
            'selected-suit', 'special', 'direct-suit', 'alterations', 'garment-care',
            'universal-garment', 'universal-alterations', 'universal-garment-care',
            'universal-onsite', 'universal-mixed'})
        self.assertEqual(result['externalVerification']['providerInboxReceipt'], 'UNVERIFIED')
        if (ROOT / 'CNAME').is_file():
            self.assertEqual((self.output / 'public/CNAME').read_bytes(), (ROOT / 'CNAME').read_bytes())

    def test_mixed_or_changed_frontend_runtime_and_evidence_are_rejected(self):
        paths = ['public/index.html', 'runtime/functions/_lib/selected-design-handler.js', 'compatibility-report.json']
        for name in paths:
            path = self.output / name
            original = path.read_bytes()
            try:
                path.write_bytes(original + b'\nchanged synthetic artifact')
                with self.subTest(name=name), self.assertRaises(ValueError):
                    verify_pair(self.output, self.pair['pairId'])
            finally:
                path.write_bytes(original)
        verify_pair(self.output, self.pair['pairId'])

    def test_compatibility_proof_binds_runtime_and_required_modes(self):
        baseline = json.loads(self.proof.read_text())
        bad_cases = [dict(baseline, realSubmissions=True), dict(baseline, networkRequests=1),
                     dict(baseline, runtimeHashes={}), dict(baseline, results=baseline['results'][:-1]),
                     dict(baseline, contract='mrsewing-public-enquiry-v2-service1'),
                     dict(baseline, mainSourceCommit='0' * 40)]
        wrong_main = json.loads(json.dumps(baseline))
        wrong_main['results'][-1]['mainSnapshot'] = {'http': 200, 'providerCalls': 1}
        bad_cases.append(wrong_main)
        for index, bad in enumerate(bad_cases):
            source = self.base / ('bad-proof-' + str(index) + '.json')
            source.write_text(json.dumps(bad))
            output = self.base / ('bad-output-' + str(index))
            with self.assertRaises(ValueError):
                prepare_pair(output, source, root=ROOT, allow_dirty=True)
            self.assertFalse(output.exists())

    def test_local_rollback_restores_both_reviewed_sides_and_preserves_previous_output(self):
        target = self.base / 'restored-pair'
        result = rollback_copy(self.output, target, self.pair['pairId'])
        self.assertEqual(result['status'], 'PASS')
        self.assertFalse(result['hostedRollbackVerified'])
        self.assertFalse(result['deploymentPerformed'])
        self.assertEqual(verify_pair(target, self.pair['pairId']), verify_pair(self.output, self.pair['pairId']))
        with self.assertRaisesRegex(ValueError, 'identity'):
            rollback_copy(self.output, self.base / 'wrong-pair', '0' * 64)
        with self.assertRaisesRegex(ValueError, 'Preserve'):
            rollback_copy(self.output, target, self.pair['pairId'])

    def test_dirty_final_sources_require_explicit_draft_override(self):
        with patch('prepare_release_pair.subprocess.check_output', return_value=' M synthetic-file\n'):
            with self.assertRaisesRegex(ValueError, 'Commit reviewed'):
                prepare_pair(self.base / 'dirty-final', self.proof, root=ROOT)

    def test_expected_pair_identity_and_no_unexpected_files(self):
        with self.assertRaisesRegex(ValueError, 'identity'):
            verify_pair(self.output, 'f' * 64)
        extra = self.output / 'private-notes.txt'
        try:
            extra.write_text('Synthetic internal notes must not enter a release pair')
            with self.assertRaisesRegex(ValueError, 'Unexpected'):
                verify_pair(self.output, self.pair['pairId'])
        finally:
            extra.unlink()


if __name__ == '__main__':
    unittest.main()
