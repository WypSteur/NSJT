"""Static helper/API evidence checks. These do not execute native BeamNG Lua."""
import hashlib
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT/'tools/nsjtP35R2Integrated.lua'
INSTALL = Path(r'D:\SteamLibrary\steamapps\common\BeamNG.drive')
CONTRACT = Path(r'D:\NotSoJapanToge_Geodata\p35r2\protocol01\contract.json')


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tokens(source):
    """Lexical block/delimiter check, intentionally not a full Lua parser."""
    pattern = re.compile(r'--\[\[.*?\]\]|--[^\n]*|\[\[.*?\]\]|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_][A-Za-z_0-9]*|[{}()\[\]]', re.S)
    for match in pattern.finditer(source):
        token = match.group(0)
        if token.startswith(('--', '"', "'", '[[')): continue
        yield token


class HelperStaticEvidenceTests(unittest.TestCase):
    def test_consumed_helper_is_preserved_and_new_identity_is_distinct(self):
        self.assertEqual(sha(ROOT/'tools/nsjtP35RIntegrated.lua'), 'e1b9b8bfc9f33f827b8355a60f077f05fbc75838bc94d5fe61a484e73683cb80')
        text = HELPER.read_text()
        self.assertIn("'/lua/ge/extensions/nsjtP35R2Integrated.contract.json'", text)
        self.assertIn("'nsjt-p35r2-integrated-contract/1'", text)
        self.assertNotIn('P35RI_', text)
        self.assertNotIn('P35RR_', text)
        self.assertNotRegex(text, r'\b(?:dofile|require|loadfile)\s*\(')

    def test_lexical_blocks_and_delimiters_balance(self):
        blocks = []; brackets = []; expected = {')': '(', '}': '{', ']': '['}
        for token in tokens(HELPER.read_text()):
            if token in ('function', 'if', 'do', 'repeat'): blocks.append(token)
            elif token == 'end':
                self.assertTrue(blocks, 'Unexpected end'); self.assertNotEqual(blocks.pop(), 'repeat')
            elif token == 'until': self.assertEqual(blocks.pop(), 'repeat')
            elif token in ('(', '{', '['): brackets.append(token)
            elif token in expected: self.assertEqual(brackets.pop(), expected[token])
        self.assertEqual(blocks, []); self.assertEqual(brackets, [])

    def test_installed_screenshot_getters_and_hook_are_real(self):
        installed = (INSTALL/'lua/ge/screenshot.lua').read_text()
        self.assertIn('M.getScreenshotJobsSnapshotJson = getScreenshotJobsSnapshotJson', installed)
        self.assertIn("extensions.hook('onScreenshotAllDone')", installed)
        self.assertIn("p.jobType = \"full\"", installed)
        self.assertIn('bufferType = "color"', installed)
        self.assertIn('j.phase = \'done\'', installed)
        general = (INSTALL/'lua/ge/extensions/core/input/actions/general.json').read_text()
        self.assertIn('screenshot.doScreenshot()', general)
        browser = (INSTALL/'lua/ge/extensions/editor/assetBrowser.lua').read_text()
        self.assertIn('file.filestats = FS:stat(file.path)', browser)
        self.assertIn('file.filestats.filesize', browser)
        self.assertIn('FS:findFiles(root ..', installed)
        system = (INSTALL/'lua/ge/extensions/mcp/tools/system.lua').read_text()
        self.assertIn('FS:native2Virtual(p)', system)

    def test_no_capture_publish_vehicle_or_scene_mutators(self):
        text = HELPER.read_text()
        self.assertNotRegex(text, r'screenshot\.(?:doScreenshot|take\w*ScreenShot|createScreenshotTracked|publish|setDebugTracingEnabled|clearScreenshotJobs)\s*\(')
        self.assertNotRegex(text, r':(?:setPosition|setTransform|setScale|setField|delete|registerObject)\s*\(')
        self.assertNotRegex(text, r'\b(?:jsonWriteFile|writeFile|createObject|spawn\.safeTeleport)\s*\(')
        self.assertNotIn('FS:directoryCreate(', text)
        self.assertIn('core_camera.setPosRot(', text)

    def test_actual_evidence_contract_is_pinned_with_exact_four_classifications(self):
        contract = json.loads(CONTRACT.read_text()); text = HELPER.read_text(); binding = contract['evidence_binding']
        for key in ('receipt_sha256', 'native_log_sha256', 'package_sha256', 'executable_sha256'):
            self.assertIn(binding[key], text)
        self.assertEqual(contract['ray_methods'], ['physics', 'game_collision', 'game_render'])
        self.assertEqual(len(contract['ray_queries']), 20)
        discrepant = {e['id'] for e in contract['physics_expectations'] if e['classification'] == 'observed_z0_query_behavior'}
        self.assertEqual(discrepant, {'akina_outside', 'akina_unrotated_only', 'zero_far_a', 'zero_far_b'})
        self.assertIn('discrepancyCount~=4', text)
        self.assertIn('q.start_m[3]~=5 or q.end_m[3]~=-5', text)
        self.assertIn("precheck('finite_geometry',finitePassed,40", text)
        self.assertIn("precheck('physics_pattern',physicsPassed,20", text)

    def test_image_gate_tracks_native_completion_while_effective_camera_is_held(self):
        text = HELPER.read_text()
        self.assertIn('function M.onScreenshotAllDone()', text)
        self.assertIn("job.phase=='done' and job.result==0", text)
        self.assertIn("job.type=='full' and job.bufferType=='color'", text)
        self.assertIn('p.file_baseline[path] or usedImages[path]', text)
        self.assertIn('stat.filesize<=0', text)
        self.assertIn("kind='camera_image'", text)
        self.assertIn("emit('P35R2_IMAGE_RECORDED'", text)
        self.assertIn('not cameraMatches(current,p.spec)', text)
        self.assertIn("pending.phase~='await_image'", text)
        self.assertIn('frame<=p.ready_frame', text)
        self.assertIn('seenViews[p.spec.id]=true;pending=nil', text)

    def test_installed_reset_hook_is_retained_as_hard_stop(self):
        installed = (INSTALL/'lua/ge/extensions/core/camera.lua').read_text()
        self.assertIn('M.onVehicleResetted = onVehicleResetted', installed)
        text = HELPER.read_text()
        self.assertIn('function M.onVehicleResetted(id)', text)
        self.assertIn('vehicle_resets=resetEvents', text)
        self.assertIn("stop('Test vehicle reset", text)

    def test_camera_instructions_match_contract_order_and_arrival_gate(self):
        contract = json.loads(CONTRACT.read_text()); text = HELPER.read_text()
        wrapper = (ROOT/'tools/p35r2_native.ps1').read_text()
        ids = re.findall(r'Integrated\.view\("([a-z_]+)"\)', wrapper)
        self.assertEqual(ids, [v['id'] for v in contract['views']])
        view = text.split('function M.view(id)', 1)[1].split('function M.resume()', 1)[0]
        self.assertLess(view.index('nextCheckpoint<=#c.checkpoints'), view.index('commands.setFreeCamera()'))
        self.assertLess(view.index('id~=required'), view.index('commands.setFreeCamera()'))
        resume = text.split('function M.resume()', 1)[1].split('function M.finish()', 1)[0]
        self.assertLess(resume.index('not seenViews[e.id]'), resume.index('commands.setGameCamera()'))


if __name__ == '__main__': unittest.main()
