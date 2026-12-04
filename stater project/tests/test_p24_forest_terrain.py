import copy
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import p24_forest_terrain as compiler


STALE_KEY = "ASPHALT-51011c0e-adbb-44f0-8f9e-6d4592296b43"
# This permits exercising the success path; it is explicitly not a production
# disposition or evidence that BeamNG ignores the source duplicate.
TEST_DISPOSITION = {STALE_KEY: {
    "reason": "TEST FIXTURE ONLY: exercise explicit exclusion and provenance",
    "evidence": "test_p24_forest_terrain.py; no source-native conclusion"}}


class ActualAkinaForestTerrainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not compiler.SOURCE.exists() or not compiler.PREPARED.exists():
            raise unittest.SkipTest("Private Akina source ZIP/P2.2 preparation not locally supplied")
        cls.requirements = compiler.inspect_requirements()
        cls.paths = {}
        for index, entry in enumerate(cls.requirements["asset_references"]):
            # Omit the genuinely missing stale texture; passing an invented
            # mapping must never be required by the positive fixture.
            if not entry["source_member_exists"]:
                continue
            suffix = {"terrain": ".ter", "shape": ".dae", "texture": ".dds"}[entry["kind"]]
            cls.paths[compiler.normalize_path(entry["source_path"])] = (
                "/levels/not_so_japan_toge/art/test_resources/" + str(index) + suffix)
        cls.compiled = compiler.compile_forest_terrain(
            cls.paths, provenance_only_terrain_definitions=TEST_DISPOSITION)
        with zipfile.ZipFile(compiler.SOURCE) as source:
            cls.source_forests = {name: source.read(name) for name in sorted(source.namelist())
                                  if name.endswith(".forest4.json")}
            cls.source_definitions = json.loads(source.read(compiler.DEFINITION_MEMBER))
            cls.source_terrain = source.read(compiler.TERRAIN_MEMBER)

    def test_all_real_44024_attributes_and_exact_source_text_complement_survive(self):
        report = self.compiled["report"]
        self.assertEqual(report["counts"], compiler.EXPECTED)
        self.assertEqual(len(report["forest_placements"]), 44024)
        self.assertEqual(len(report["forest_files"]), 20)
        stable_index = 0
        for file in report["forest_files"]:
            old_lines = self.source_forests[file["source_member"]].decode().splitlines()
            new_lines = self.compiled["files"][file["canonical_member"]].decode().splitlines()
            self.assertEqual(len(old_lines), len(new_lines))
            for source_line, (before_text, after_text) in enumerate(zip(old_lines, new_lines), 1):
                before, after = json.loads(before_text), json.loads(after_text)
                self.assertEqual(before["pos"], after["pos"])
                self.assertEqual(before["rotationMatrix"], after["rotationMatrix"])
                self.assertEqual(before["scale"], after["scale"])
                self.assertEqual(before["ctxid"], after["ctxid"])
                self.assertEqual({k: v for k, v in before.items() if k != "type"},
                                 {k: v for k, v in after.items() if k != "type"})
                strip_type = lambda text: re.sub(r'("type"\s*:\s*)"[^"]*"', r'\1"TYPE"', text)
                self.assertEqual(strip_type(before_text), strip_type(after_text))
                ledger = report["forest_placements"][stable_index]
                self.assertEqual(ledger["stable_index"], stable_index)
                self.assertEqual(ledger["source_member"], file["source_member"])
                self.assertEqual(ledger["source_line"], source_line)
                self.assertEqual(ledger["output_line"], source_line)
                self.assertEqual(ledger["canonical_type"], after["type"])
                stable_index += 1
        self.assertEqual(stable_index, 44024)

    def test_all_twenty_definition_physical_wind_and_omitted_fields_survive(self):
        definitions = json.loads(next(value for key, value in self.compiled["files"].items()
                                     if key.endswith("managedItemData.json")))
        self.assertEqual(len(definitions), 20)
        for key, before in self.source_definitions.items():
            new_name = self.compiled["forest_type_names"][key]
            after = definitions[new_name]
            self.assertEqual(after["name"], new_name)
            self.assertEqual(after["internalName"], new_name)
            self.assertEqual({k: v for k, v in before.items() if k not in compiler.IDENTITY_FIELDS},
                             {k: v for k, v in after.items() if k not in compiler.IDENTITY_FIELDS})
            self.assertEqual(after["shapeFile"], self.paths[compiler.normalize_path(before["shapeFile"])])
        self.assertEqual(len(self.compiled["report"]["forest_definitions"]), 20)

    def test_resource_dedup_does_not_dedup_types_or_any_placement(self):
        paths = dict(self.paths)
        for key in paths:
            if paths[key].endswith(".dae"):
                paths[key] = "/levels/not_so_japan_toge/art/test_resources/shared.dae"
        result = compiler.compile_forest_terrain(paths, provenance_only_terrain_definitions=TEST_DISPOSITION)
        self.assertEqual(len(result["forest_type_names"]), 20)
        self.assertEqual(len(set(result["forest_type_names"].values())), 20)
        self.assertEqual(len(result["report"]["forest_placements"]), 44024)
        self.assertEqual(len([key for key in result["files"] if key.endswith(".forest4.json")]), 20)

    def test_terrain_is_exact_binary_with_pinned_typed_asphalt_lookup(self):
        report = self.compiled["report"]["terrain"]
        emitted = self.compiled["files"][report["canonical_member"]]
        self.assertEqual(emitted, self.source_terrain)
        self.assertEqual(hashlib.sha256(emitted).hexdigest(),
                         "cec7446f08428f7dd5fb1bb06ccbfe4d0630c104f7e757ab3b519cef80a11104")
        self.assertEqual(report["material_names"], ["ASPHALT"])
        self.assertEqual(report["stored_height_u16_min"], 16384)
        self.assertEqual(report["stored_height_u16_max"], 16384)
        self.assertEqual(report["layer_histogram"], {"0": 65536})
        source_scene = report["scene_records"][0]["record"]
        self.assertEqual(source_scene["position"], [-752.116699, 3202.08301, 0])
        self.assertEqual(source_scene["squareSize"], 14)
        self.assertEqual(source_scene["maxHeight"], 0)
        self.assertEqual(source_scene["rotationMatrix"],
                         [0.999999881, 0, 0, 0, 0.999999821, 0, 0, 0, 0.999999881])
        materials = list(self.compiled["terrain_material_definitions"].values())
        self.assertEqual(len(materials), 1)
        self.assertEqual(materials[0]["class"], "TerrainMaterial")
        self.assertEqual(materials[0]["internalName"], "ASPHALT")
        self.assertEqual(materials[0]["groundmodelName"], "ASPHALT")
        self.assertEqual(materials[0]["persistentId"], "51011c0e-adbb-44f0-8f9e-6d4592296b43")
        self.assertFalse(self.compiled["report"]["runtime_verified"])

    def test_authoring_pointer_explicitly_retained_and_unknown_fields_blocked(self):
        terrain = self.compiled["report"]["terrain"]
        output = json.loads(self.compiled["files"][terrain["canonical_metadata_member"]])
        self.assertNotIn("heightmapImage", output)
        self.assertIn("heightmapImage", terrain["source_metadata"])
        self.assertEqual(terrain["metadata_references"][0]["required"], False)
        self.assertIn("documentation.beamng.com", terrain["metadata_references"][0]["evidence"])
        self.assertEqual(terrain["material_definitions"][1]["disposition"], "explicit-provenance-only")
        self.assertEqual(terrain["material_definitions"][1]["source_key"], STALE_KEY)
        self.assertIn("source_definition", terrain["material_definitions"][1])
        source = compiler._load_source(None)
        source["terrain_metadata"]["unexpectedRuntimeImage"] = "/levels/source/unknown.png"
        with patch.object(compiler, "_load_source", return_value=source):
            with self.assertRaisesRegex(ValueError, "Unhandled terrain metadata resource field"):
                compiler.inspect_requirements()

    def test_blocked_engineering_tree_retains_all_terrain_definitions_without_winner(self):
        result = compiler.compile_forest_terrain(self.paths, defer_terrain_registration=True)
        self.assertFalse(result["report"]["ready"])
        self.assertTrue(result["report"]["terrain_registration_deferred"])
        self.assertFalse(result["report"]["runtime_verified"])
        self.assertEqual(result["terrain_material_definitions"], {})
        self.assertEqual(len(result["report"]["forest_placements"]), 44024)
        self.assertEqual(result["report"]["counts"]["forest_types"], 20)
        terrain = result["report"]["terrain"]
        self.assertEqual(result["files"][terrain["canonical_member"]], self.source_terrain)
        self.assertEqual(len(terrain["material_definitions"]), 2)
        for entry in terrain["material_definitions"]:
            self.assertEqual(entry["disposition"], "blocked-pending-typed-registration")
            self.assertIn("source_definition", entry)
        blockers = result["report"]["blockers"]
        self.assertEqual(blockers[0]["code"], "TERRAIN_TYPED_REGISTRATION_UNRESOLVED")
        self.assertEqual(len(blockers[0]["required_references"]), 2)

    def test_missing_runtime_texture_is_not_assumed_authoring_only(self):
        with self.assertRaisesRegex(ValueError, "Unresolved required resource path.*st_kamuro_judge"):
            compiler.compile_forest_terrain(self.paths)
        missing = [entry for entry in self.requirements["asset_references"] if not entry["source_member_exists"]]
        self.assertEqual(len(missing), 1)
        self.assertTrue(missing[0]["required"])

    def test_missing_forest_shape_and_foreign_level_mapping_rejected(self):
        paths = dict(self.paths)
        forest_path = compiler.normalize_path(self.source_definitions[next(iter(self.source_definitions))]["shapeFile"])
        del paths[forest_path]
        with self.assertRaisesRegex(ValueError, "Unresolved required resource path"):
            compiler.compile_forest_terrain(paths, provenance_only_terrain_definitions=TEST_DISPOSITION)
        paths[forest_path] = "/levels/foreign/art/tree.dae"
        with self.assertRaisesRegex(ValueError, "inside the canonical current level"):
            compiler.compile_forest_terrain(paths, provenance_only_terrain_definitions=TEST_DISPOSITION)

    def test_duplicate_binary_material_lookup_and_unsupported_disposition_rejected(self):
        paths = dict(self.paths)
        paths["levels/st_kamuro_judge/art/terrain/lookimterrainlol.dds"] = (
            "/levels/not_so_japan_toge/art/test_resources/second.dds")
        with self.assertRaisesRegex(ValueError, "Ambiguous duplicate TerrainMaterial internalName"):
            compiler.compile_forest_terrain(paths)
        with self.assertRaisesRegex(ValueError, "needs explicit reason and evidence"):
            compiler.compile_forest_terrain(self.paths, provenance_only_terrain_definitions={STALE_KEY: {}})

    def test_type_identity_collision_cannot_merge_definitions(self):
        names = {key: "NSJT_DUPLICATE" for key in self.source_definitions}
        with self.assertRaisesRegex(ValueError, "may not be merged"):
            compiler.compile_forest_terrain(self.paths, names, provenance_only_terrain_definitions=TEST_DISPOSITION)

    def test_prepared_count_loss_transform_and_reference_mutation_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            prepared = Path(temporary)
            (prepared / "manifests").mkdir()
            for relative in ("prepared_forest.jsonl", "prepared_forest_types.json",
                             "manifests/akina_forest_sources.json", "manifests/akina_terrain.json"):
                shutil.copyfile(compiler.PREPARED / relative, prepared / relative)
            target = prepared / "prepared_forest.jsonl"
            lines = target.read_text(encoding="utf-8").splitlines()
            target.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "placement differs"):
                compiler.inspect_requirements(prepared_dir=prepared)
            changed = json.loads(lines[0])
            changed["pos"][0] += 0.001
            target.write_text(json.dumps(changed) + "\n" + "\n".join(lines[1:]) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "placement differs at stable index 0"):
                compiler.inspect_requirements(prepared_dir=prepared)
            changed = json.loads(lines[0])
            changed["type"] = "MISSING_TYPE"
            target.write_text(json.dumps(changed) + "\n" + "\n".join(lines[1:]) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "placement differs at stable index 0"):
                compiler.inspect_requirements(prepared_dir=prepared)

    def test_determinism_and_source_archive_immutability(self):
        before = compiler._file_sha(compiler.SOURCE)
        result = compiler.compile_forest_terrain(self.paths, provenance_only_terrain_definitions=TEST_DISPOSITION)
        self.assertEqual(result, self.compiled)
        self.assertEqual(compiler._file_sha(compiler.SOURCE), before)
        self.assertEqual(before, compiler.SOURCE_SHA256)


if __name__ == "__main__":
    unittest.main()
