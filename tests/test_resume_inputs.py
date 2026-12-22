import tempfile
import unittest
from pathlib import Path

from src.pipeline.build_reel import _fingerprint, _cache_hit


class ResumeInputs(unittest.TestCase):
    def test_scene_tail_and_replaced_wav(self):
        with tempfile.TemporaryDirectory() as d:
            for filename in ['scene.js', 'voice.wav']:
                path = Path(d) / filename
                path.write_bytes(b'x' * 3000 + b'a')
                before = _fingerprint([], [path])
                path.write_bytes(b'x' * 3000 + b'b')
                self.assertNotEqual(before, _fingerprint([], [path]))

    def test_partial_or_changed_output_invalidates_stage(self):
        with tempfile.TemporaryDirectory() as d:
            paths = [Path(d) / n for n in ['audio.wav', 'timing.json']]
            for p in paths:
                p.write_bytes(b'123')
            stage = dict(status='DONE', hash='key', outputs=_fingerprint([], paths))
            self.assertTrue(_cache_hit(stage, 'key', paths))
            self.assertFalse(_cache_hit(stage, 'other', paths))
            paths[1].write_bytes(b'321')
            self.assertFalse(_cache_hit(stage, 'key', paths))
            paths[1].unlink()
            self.assertFalse(_cache_hit(stage, 'key', paths))
