"""Regress actual source omissions/evidence extraction, not native simulation."""
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import p33_engine_contracts as contracts


class ActualEngineEvidenceTests(unittest.TestCase):
    def test_actual_source_omissions_preserve_absence_and_counts(self):
        expected = [('gameproject_akina_day_dry.zip', 1047, 1008, 693, 696),
                    ('gameproject_akagi.zip', 1401, 1354, 571, 574)]
        for name, total, statics, missing_pos, missing_rot in expected:
            archive = contracts.SOURCE_DIR / name
            before = contracts.sha256(archive)
            evidence = contracts.source_omissions(archive)
            self.assertEqual(evidence['scene_records'], total)
            c = evidence['classes']['TSStatic']
            self.assertEqual((c['total'], c['omitted_position'], c['omitted_rotationMatrix']),
                             (statics, missing_pos, missing_rot))
            self.assertEqual(contracts.sha256(archive), before)
            for row in evidence['omitted_records']:
                for missing in row['omitted_fields']:
                    self.assertNotIn(missing, row['present_transform'])
            self.assertEqual(evidence['classes']['SFXEmitter']['omitted_position'], 1)
            self.assertEqual(evidence['classes']['SFXEmitter']['omitted_rotationMatrix'], 2)

    def test_installed_calls_are_evidence_not_native_implementation(self):
        observed = contracts.installed_evidence(contracts.INSTALL)
        for row in observed.values():
            self.assertTrue(row['matches'], row['file'])
            self.assertFalse(row['native_implementation_proved'])
            self.assertEqual(contracts.sha256(row['file']), row['sha256'])
            lines = Path(row['file']).read_text(encoding='utf-8-sig').splitlines()
            for match in row['matches']:
                self.assertIn(lines[match['line'] - 1], match['excerpt'])

    def test_historical_native_position_does_not_prove_rotation_or_audio(self):
        path = contracts.ROOT / 'reports/p25_runtime02/session_candidate01/observations.local.json'
        observed = contracts.historical_native_evidence(path)
        self.assertEqual(len(observed['observations']), 2)
        self.assertEqual({row['kind'] for row in observed['observations']}, {'Precheck', 'Final'})
        for row in observed['observations']:
            self.assertEqual(row['omitted_position_TSStatic_witness'], [0, 0, 0])
            self.assertEqual(len(row['terrains']), 2)
        for key in ('rotation_default_proved', 'audio_default_proved', 'terrain_yaw_proved'):
            self.assertFalse(observed[key])


if __name__ == '__main__':
    unittest.main()
