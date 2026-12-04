"""Actual frozen P34 observations: review regressions, never launch the game."""
import json
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import p34_result_review as review


class ActualP34Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = review.r.load(review.r.PLAN)
        cls.text = review.r.read_runtime_log(Path(p['sessions']['Diagnostic'])/'runtime/beamng.log')
        cls.observed = review.records(cls.text, 'P34_OBSERVATION|')
        with zipfile.ZipFile(p['package']['path']) as z:
            cls.contract = json.loads(z.read('levels/not_so_japan_toge/p34_contract.json'))

    def test_actual_capture_is_complete_even_with_failed_collection(self):
        self.assertEqual(len(self.observed), 9)
        self.assertEqual(len(review.records(self.text, 'P34_VIEW|')), 4)
        self.assertIn('P34_CAPTURE_COMPLETE|', self.text)
        self.assertNotIn('P34_STOP|', self.text)

    def test_yaw_failure_is_not_hidden_by_reference_success(self):
        rows = {o['name']: o for o in self.observed if o['kind'] == 'terrain'}
        for c in self.contract['terrains']:
            self.assertEqual(review.yaw_agrees(rows[c['name']], c), c['kind'] == 'reference')

    def test_executed_commands_are_not_parsed_as_observations(self):
        self.assertEqual(review.records('1|I|GELua.ui_console.exec| P34_OBSERVATION|bad', 'P34_OBSERVATION|'), [])

    def test_existing_review_is_never_overwritten(self):
        with self.assertRaisesRegex(ValueError, 'New review directory'):
            review.recover(review.r.EVIDENCE)


if __name__ == '__main__':
    unittest.main()
