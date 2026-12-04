"""Regression against actual canonical info and installed selector path contract."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import p24r_selector_fix as fix


class SelectorMetadataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=fix.read(fix.ORIGIN/'manifest.json')
        cls.files={row['path']:True for row in cls.manifest['files']}
        cls.info=fix.read(fix.ORIGIN/'runtime_tree'/fix.BASE/'info.json')

    def test_actual_failed_info_reproduces_missing_selector_validation_images(self):
        result=fix.selector_resolution(self.info,self.files)
        self.assertFalse(result['validation_would_pass'])
        self.assertTrue(all(not row['exists'] for row in result['validation_files'][:4]))
        self.assertTrue(result['validation_files'][-1]['exists'])

    def test_all_seven_fixed_ui_references_resolve_same_existing_payloads(self):
        info,edits=fix.transform_info(self.info,self.files)
        self.assertEqual(len(edits),7)
        result=fix.selector_resolution(info,self.files)
        self.assertTrue(result['validation_would_pass'])
        self.assertTrue(all(row['exists'] for row in result['resolved_ui_images']))
        self.assertFalse(result['native_selection_verified'])
        for row in edits:self.assertEqual(fix.BASE+row['after'],row['same_payload'])

    def test_only_authorized_image_values_change_no_spawn_or_scene_identity_edits(self):
        info,edits=fix.transform_info(self.info,self.files)
        restored=copy.deepcopy(info)
        for edit in edits:fix.set_field(restored,edit['field'],edit['before'])
        self.assertEqual(restored,self.info)
        self.assertEqual(info['defaultSpawnPointName'],self.info['defaultSpawnPointName'])
        self.assertEqual([r['objectname'] for r in info['spawnPoints']],[r['objectname'] for r in self.info['spawnPoints']])

    def test_unowned_missing_and_unsafe_images_rejected(self):
        for path in ['/levels/other/image.jpg','../image.jpg','/'+fix.BASE+'missing.jpg','/'+fix.BASE+'../image.jpg']:
            with self.assertRaises(ValueError):fix.level_relative(path,self.files)

    def test_missing_real_preview_payload_is_not_hidden_by_a_fallback(self):
        files=dict(self.files);files.pop(self.info['previews'][0].lstrip('/'))
        with self.assertRaisesRegex(ValueError,'not packaged'):fix.transform_info(self.info,files)

    def test_actual_installed_prefix_and_validation_branches_remain_pinned(self):
        for path,expected in fix.ENGINE.items():self.assertEqual(fix.digest((fix.INSTALL/path).read_bytes()),expected)
        core=(fix.INSTALL/'lua/ge/extensions/core/levels.lua').read_text(encoding='utf-8-sig')
        configurator=(fix.INSTALL/'lua/ge/extensions/freeroam/freeroamConfigurator.lua').read_text(encoding='utf-8-sig')
        self.assertIn("table.insert(newPreviews, l.dir..'/' .. img)",core)
        self.assertIn('if not FS:fileExists(file) then',configurator)
        self.assertIn('currentConfiguration.levelName = defaultLevelName',configurator)

    def test_completed_build_is_never_overwritten(self):
        with self.assertRaisesRegex(ValueError,'fresh ignored'):fix.build(fix.ORIGIN)


if __name__=='__main__':unittest.main()
