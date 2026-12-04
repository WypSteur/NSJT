import tempfile
from pathlib import Path
import unittest
import zipfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from audit_map_archives import classify, suspicious_zip_path, inventory_directory


class AuditTests(unittest.TestCase):
    def test_classification(self):
        self.assertEqual(classify("levels/map/art/terrains/main.materials.json"), "materials")
        self.assertEqual(classify("levels/map/main.forestbrushes4.json"), "forest")
        self.assertEqual(classify("levels/map/main.ter"), "terrain")

    def test_suspicious_path(self):
        self.assertTrue(suspicious_zip_path("../../bad.txt"))
        self.assertTrue(suspicious_zip_path("C:\\evil\\file.txt"))
        self.assertFalse(suspicious_zip_path("levels/akina/info.json"))

    def test_inventory_conflicts_and_no_extraction(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            with zipfile.ZipFile(directory / 'one.zip', 'w') as z:
                z.writestr('levels/demo/art/road.dae', b'mesh one')
                z.writestr('levels/demo/textures/leaf.dds', b'tex')
            with zipfile.ZipFile(directory / 'two.zip', 'w') as z:
                z.writestr('levels/demo/art/road.dae', b'different road')
            report = inventory_directory(directory)
            self.assertEqual(report['archive_count'], 2)
            self.assertEqual(len(report['possible_cross_archive_path_conflicts']), 1)
            self.assertTrue(report['possible_cross_archive_path_conflicts'][0]['differing_crc_or_size'])
            self.assertFalse((directory / 'levels').exists())

if __name__ == '__main__':
    unittest.main()
