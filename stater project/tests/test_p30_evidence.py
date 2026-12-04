import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from p30_ports import save_catalog

class PortEvidencePreservationTests(unittest.TestCase):
    def test_same_measurements_retain_existing_serialization_and_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'catalog.json';path.write_bytes(b'{"measured":1}\n')
            before=path.stat().st_mtime_ns;save_catalog(path,{'measured':1})
            self.assertEqual(path.read_bytes(),b'{"measured":1}\n');self.assertEqual(path.stat().st_mtime_ns,before)

    def test_differing_measurements_cannot_overwrite_frozen_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'catalog.json';save_catalog(path,{'measured':1});before=path.read_bytes()
            with self.assertRaisesRegex(ValueError,'fresh output'):save_catalog(path,{'measured':2})
            self.assertEqual(path.read_bytes(),before)

if __name__=='__main__':unittest.main()
